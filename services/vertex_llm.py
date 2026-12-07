"""Cliente unificado para Google Cloud Vertex AI (Gemini 3 Flash e Text Embeddings)."""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import threading
import time
from typing import Any

from dotenv import load_dotenv
from google import genai
from google.genai import types
from google.oauth2.credentials import Credentials


DEFAULT_PROJECT_ID = "project-628efe12-83cc-4c8b-9df"
DEFAULT_LOCATION = "global"
DEFAULT_GEMINI_MODEL = "gemini-3-flash-preview"
DEFAULT_EMBEDDING_MODEL = "text-embedding-005"

_CLIENT_LOCK = threading.Lock()
_CACHED_TOKEN: str | None = None
_CACHED_TOKEN_EXPIRY: float = 0.0
_CACHED_ADC_CREDS: Any = None
_ADC_CHECKED: bool = False


def _resolve_oauth_credentials(project: str) -> Any | None:
    """Resolve token OAuth da CLI gcloud (cache 45 min) ou ADC (Cloud Run / workload identity)."""
    global _CACHED_TOKEN, _CACHED_TOKEN_EXPIRY, _CACHED_ADC_CREDS, _ADC_CHECKED

    with _CLIENT_LOCK:
        now = time.time()
        if _CACHED_TOKEN and now < _CACHED_TOKEN_EXPIRY:
            return Credentials(token=_CACHED_TOKEN)

        gcloud_bin = shutil.which("gcloud") or shutil.which("gcloud.cmd")
        if gcloud_bin:
            try:
                token = subprocess.check_output(
                    [gcloud_bin, "auth", "print-access-token", "--quiet"],
                    text=True,
                    timeout=15,
                ).strip()
                if token:
                    _CACHED_TOKEN = token
                    _CACHED_TOKEN_EXPIRY = now + 45 * 60
                    return Credentials(token=token)
            except Exception:
                pass

        if not _ADC_CHECKED:
            _ADC_CHECKED = True
            try:
                import google.auth

                creds, _ = google.auth.default(
                    scopes=["https://www.googleapis.com/auth/cloud-platform"]
                )
                if creds is not None:
                    if getattr(creds, "quota_project_id", None) is None and hasattr(creds, "with_quota_project"):
                        creds = creds.with_quota_project(project)
                    _CACHED_ADC_CREDS = creds
            except Exception:
                _CACHED_ADC_CREDS = None

        return _CACHED_ADC_CREDS


def _get_vertex_client() -> genai.Client | None:
    """Retorna genai.Client configurado para Vertex AI (ou API Key se fornecida)."""
    load_dotenv()
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    if api_key:
        return genai.Client(api_key=api_key)

    project = os.getenv("GCP_PROJECT_ID", DEFAULT_PROJECT_ID).strip() or DEFAULT_PROJECT_ID
    location = os.getenv("VERTEX_LOCATION", DEFAULT_LOCATION).strip() or DEFAULT_LOCATION
    creds = _resolve_oauth_credentials(project)
    if creds is None:
        return None
    return genai.Client(vertexai=True, project=project, location=location, credentials=creds)


def _extract_json_dict(raw_text: str) -> dict[str, Any] | None:
    text = (raw_text or "").strip()
    if not text:
        return None
    # Remove eventuais cercas ```json ... ```
    text = re.sub(r"^```(?:json)?\s*", "", text, flags=re.IGNORECASE)
    text = re.sub(r"\s*```$", "", text)
    try:
        parsed = json.loads(text)
        return parsed if isinstance(parsed, dict) else None
    except Exception:
        match = re.search(r"\{.*\}", text, flags=re.DOTALL)
        if not match:
            return None
        try:
            parsed = json.loads(match.group(0))
            return parsed if isinstance(parsed, dict) else None
        except Exception:
            return None


def call_vertex_gemini_json(
    system_instruction: str,
    user_prompt: str,
    temperature: float = 0.25,
    max_output_tokens: int = 2048,
    timeout_sec: float = 30.0,
    media_parts: list[tuple[bytes, str]] | None = None,
) -> dict[str, Any] | None:
    """Executa geração estruturada JSON via Vertex AI Gemini com fallback silencioso."""
    load_dotenv()
    client = _get_vertex_client()
    if client is None:
        return None

    model_name = (
        os.getenv("VERTEX_GEMINI_MODEL", DEFAULT_GEMINI_MODEL).strip()
        or DEFAULT_GEMINI_MODEL
    )

    config = types.GenerateContentConfig(
        system_instruction=system_instruction,
        response_mime_type="application/json",
        temperature=temperature,
        max_output_tokens=max(2048, max_output_tokens),
        thinking_config=types.ThinkingConfig(thinking_budget=256),
        http_options=types.HttpOptions(timeout=int(timeout_sec * 1000)),
    )

    contents: Any = (
        [types.Part.from_bytes(data=raw_bytes, mime_type=mime) for raw_bytes, mime in media_parts]
        + [user_prompt]
        if media_parts
        else user_prompt
    )

    for attempt in range(2):
        try:
            response = client.models.generate_content(
                model=model_name,
                contents=contents,
                config=config,
            )
            return _extract_json_dict(response.text or "")
        except Exception as exc:
            msg = str(exc)
            if attempt == 0 and ("429" in msg or "RESOURCE_EXHAUSTED" in msg or "401" in msg):
                if "401" in msg:
                    global _CACHED_TOKEN, _CACHED_TOKEN_EXPIRY
                    with _CLIENT_LOCK:
                        _CACHED_TOKEN = None
                        _CACHED_TOKEN_EXPIRY = 0.0
                    client = _get_vertex_client()
                    if client is None:
                        return None
                time.sleep(0.8)
                continue
            return None
    return None


def embed_texts_vertex(texts: list[str]) -> list[list[float]] | None:
    """Gera embeddings vetoriais via Vertex AI (text-embedding-005, 768 dims)."""
    if not texts:
        return []
    load_dotenv()
    client = _get_vertex_client()
    if client is None:
        return None

    embed_model = (
        os.getenv("VERTEX_EMBEDDING_MODEL", DEFAULT_EMBEDDING_MODEL).strip()
        or DEFAULT_EMBEDDING_MODEL
    )
    try:
        response = client.models.embed_content(
            model=embed_model,
            contents=texts,
        )
        embeddings = getattr(response, "embeddings", None) or []
        vectors = [list(e.values) for e in embeddings if getattr(e, "values", None)]
        return vectors if len(vectors) == len(texts) else None
    except Exception:
        return None
