"""API FastAPI da Ponte Restaurante-iFood (iFood Comer Fora) conectada ao Cloud SQL."""

from __future__ import annotations

import json
import math
from datetime import date, datetime
from decimal import Decimal
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException, Query
from fastapi.encoders import jsonable_encoder
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from ml.pipeline import get_db_connection
from services import (
    advance_funnel_stage,
    chat_with_bagzinho,
    dispatch_batch_whatsapp,
    dispatch_whatsapp_invite,
    evaluate_eligibility,
    evaluate_partner_onboarding,
    generate_portfolio_csv,
    generate_portfolio_pdf,
    get_crm_meta,
    get_lead_detail_and_messages,
    get_restaurant_full,
    list_crm_leads,
    revalidate_and_rescore_restaurant,
    save_or_refresh_client_plan,
    send_crm_message,
    send_crm_template,
    simulate_operation_impact,
    update_crm_lead,
    verify_maps_and_cnpj,
)


ROOT_DIR = Path(__file__).resolve().parent.parent
MODELS_METRICS_PATH = ROOT_DIR / "models" / "model_metrics.json"
FRONTEND_DIST_DIR = ROOT_DIR / "frontend" / "dist"


def _serialize_value(val: Any) -> Any:
    if isinstance(val, Decimal):
        return float(val)
    if isinstance(val, (datetime, date)):
        return val.isoformat()
    return val


def _rows_to_dicts(cur, rows) -> list[dict[str, Any]]:
    cols = [d.name for d in cur.description]
    out: list[dict[str, Any]] = []
    for row in rows:
        out.append({c: _serialize_value(v) for c, v in zip(cols, row)})
    return out


class RevalidatePayload(BaseModel):
    override: dict[str, Any] | None = None
    persist_changes: bool = False


class ProspectPayload(BaseModel):
    leva_campanha: str = "Leva_1_2026_Q4"
    canal: str = "whatsapp_api"
    use_ai: bool = True


class FunnelPayload(BaseModel):
    novo_status: str
    resposta_parceiro: str | None = None
    leva_campanha: str = "Leva_1_2026_Q4"
    canal: str = "whatsapp_api"


class SimulatePayload(BaseModel):
    capacidade_alocada_pct: int = Field(default=35, ge=10, le=80)
    proteger_pico_delivery: bool = True
    meta_conversao_recorrentes_pct: float = Field(default=12.0, ge=1.0, le=50.0)


class PlanPayload(BaseModel):
    capacidade_alocada_pct: int | None = Field(default=None, ge=10, le=80)
    proteger_pico_delivery: bool | None = None
    meta_conversao_recorrentes_pct: float | None = Field(default=None, ge=1.0, le=50.0)
    checklist_updates: dict[str, bool] | None = None
    use_ai: bool = True


class CrmSendTextPayload(BaseModel):
    text: str
    operator_name: str = "Marina Silva"


class CrmSendTemplatePayload(BaseModel):
    template_name: str
    operator_name: str | None = "Marina Silva"


class CrmUpdateLeadPayload(BaseModel):
    stage: str | None = None
    assigned_operator: str | None = "__KEEP__"
    ticket_status: str | None = None
    tags: list[str] | None = None
    notes: str | None = None


class BatchDispatchPayload(BaseModel):
    restaurante_ids: list[int]
    template_name: str = "comer_fora_convite_1a_leva"
    delay_seconds: float = Field(default=1.5, ge=0.5, le=10.0)
    assign_to: str = "general"
    operator_name: str = "Marina Silva"


class OnboardingFormPayload(BaseModel):
    formato_atendimento: str = "salao_e_delivery"
    capacidade_lugares: int = Field(default=30, ge=0, le=400)
    endereco_e_fachada_confirmados: bool = True
    movimento_pico_noturno: str = "moderado"
    proteger_pico_delivery: bool = True
    capacidade_alocada_pct: int = Field(default=30, ge=10, le=75)
    persist_changes: bool = True


class BagzinhoChatPayload(BaseModel):
    message: str | None = None
    state: dict[str, Any] | None = None
    persist_on_complete: bool = True
    mode: str = "diagnostic"
    attachment_base64: str | None = None
    attachment_mime_type: str | None = None


app = FastAPI(
    title="Ponte Restaurante-iFood (iFood Comer Fora) API",
    version="1.0.0",
    description="API de qualificação ML, prospecção e copiloto operacional persistida no Cloud SQL PostgreSQL.",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/health")
def health() -> dict[str, Any]:
    try:
        with get_db_connection() as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT 1;")
                db_ok = cur.fetchone()[0] == 1
    except Exception as exc:
        raise HTTPException(status_code=503, detail=f"Falha ao conectar ao Cloud SQL: {exc}") from exc

    model_exists = (ROOT_DIR / "models" / "hgb_fit_model.joblib").exists()
    return {
        "status": "ok" if (db_ok and model_exists) else "degraded",
        "database": "cloud_sql_postgres_connected" if db_ok else "error",
        "ml_model_ready": model_exists,
        "data_mode": "100%_synthetic",
    }


@app.get("/api/kpis/overview")
def kpis_overview() -> dict[str, Any]:
    with get_db_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT
                    COUNT(*) AS total_restaurantes,
                    COUNT(*) FILTER (WHERE status_adesao = 'adepto') AS total_adeptos,
                    COUNT(*) FILTER (WHERE status_adesao = 'nao_adepto') AS total_nao_adeptos,
                    COUNT(*) FILTER (WHERE status_adesao = 'adepto' AND divulga_no_salao) AS adeptos_divulgam_salao,
                    COUNT(*) FILTER (WHERE is_dark_kitchen) AS total_dark_kitchens,
                    COUNT(*) FILTER (WHERE faixa_prioridade = '1a_leva') AS qualificados_1a_leva,
                    COUNT(*) FILTER (WHERE faixa_prioridade = 'levas_seguintes') AS qualificados_levas_seguintes,
                    COUNT(*) FILTER (WHERE status_adesao = 'nao_adepto' AND risco_canibalizacao = 'alto') AS nao_adeptos_risco_alto,
                    ROUND(AVG(score_fit) FILTER (WHERE faixa_prioridade = '1a_leva'), 2) AS score_medio_1a_leva
                FROM vw_painel_interno_resumo;
                """
            )
            resumo_row = _rows_to_dicts(cur, [cur.fetchone()])[0]

            cur.execute(
                """
                SELECT
                    COUNT(*) FILTER (WHERE status_funil IN ('convite_enviado', 'convite_lido', 'diagnostico_iniciado', 'simulacao_concluida', 'ativado_comer_fora')) AS convites_enviados,
                    COUNT(*) FILTER (WHERE status_funil IN ('diagnostico_iniciado', 'simulacao_concluida', 'ativado_comer_fora')) AS diagnosticos_iniciados,
                    COUNT(*) FILTER (WHERE status_funil IN ('simulacao_concluida', 'ativado_comer_fora')) AS simulacoes_concluidas,
                    COUNT(*) FILTER (WHERE status_funil = 'ativado_comer_fora') AS ativacoes_confirmadas,
                    COUNT(*) FILTER (WHERE status_funil = 'descartado_sem_fit') AS bloqueios_sem_fit
                FROM prospeccao_eventos;
                """
            )
            funil_row = _rows_to_dicts(cur, [cur.fetchone()])[0]

            cur.execute("SELECT * FROM vw_kpis_por_praca;")
            por_praca = _rows_to_dicts(cur, cur.fetchall())

            cur.execute(
                """
                SELECT
                    data_referencia,
                    total_restaurantes_base,
                    total_adeptos,
                    adeptos_divulgam_salao,
                    elegiveis_1a_leva,
                    convites_enviados,
                    simulacoes_concluidas,
                    ativacoes_confirmadas,
                    usuarios_ativos_comer_fora_proj,
                    sla_delivery_preservado_pct
                FROM kpis_snapshots
                WHERE praca_id IS NULL
                ORDER BY data_referencia ASC;
                """
            )
            serie_historica = _rows_to_dicts(cur, cur.fetchall())

            cur.execute(
                """
                SELECT faixa_prioridade, COUNT(*) AS qtd, ROUND(AVG(score_fit), 2) AS score_medio
                FROM ml_qualificacao
                GROUP BY faixa_prioridade
                ORDER BY qtd DESC;
                """
            )
            dist_faixas = _rows_to_dicts(cur, cur.fetchall())

            cur.execute(
                """
                SELECT ml.risco_canibalizacao, COUNT(*) AS qtd
                FROM ml_qualificacao ml
                JOIN restaurantes r ON r.id = ml.restaurante_id
                WHERE r.status_adesao = 'nao_adepto'
                GROUP BY ml.risco_canibalizacao
                ORDER BY qtd DESC;
                """
            )
            dist_risco = _rows_to_dicts(cur, cur.fetchall())

    model_metrics = {}
    if MODELS_METRICS_PATH.exists():
        model_metrics = json.loads(MODELS_METRICS_PATH.read_text(encoding="utf-8"))

    total_adep = resumo_row["total_adeptos"] or 1
    taxa_div = round(100.0 * (resumo_row["adeptos_divulgam_salao"] or 0) / total_adep, 1)
    latest_snap = serie_historica[-1] if serie_historica else {}

    resumo = {
        **resumo_row,
        **funil_row,
        "taxa_divulgacao_salao_pct": taxa_div,
        "usuarios_ativos_atuais": latest_snap.get("usuarios_ativos_comer_fora_proj", 3225000),
        "usuarios_base_2025": 2500000,
        "meta_usuarios_2028": 5000000,
        "sla_delivery_preservado_pct": latest_snap.get("sla_delivery_preservado_pct", 98.7),
    }

    return jsonable_encoder(
        {
            "resumo": resumo,
            "por_praca": por_praca,
            "serie_historica": serie_historica,
            "distribuicao_faixas": dist_faixas,
            "distribuicao_risco": dist_risco,
            "model_metrics": model_metrics,
        }
    )


def _build_restaurante_filters(
    search: str | None = None,
    praca_codigo: str | None = None,
    status_rollout: str | None = None,
    status_adesao: str | None = None,
    tipo_operacao: str | None = None,
    faixa_prioridade: str | None = None,
    risco_canibalizacao: str | None = None,
    apenas_sem_divulgacao: bool = False,
    score_min: float | None = None,
    score_max: float | None = None,
    ultimo_status_prospeccao: str | None = None,
) -> tuple[str, list[Any], str]:
    clauses = ["1=1"]
    params: list[Any] = []
    labels: list[str] = []

    if search and search.strip():
        like = f"%{search.strip()}%"
        clauses.append(
            "(nome_fantasia ILIKE %s OR codigo_parceiro ILIKE %s OR bairro ILIKE %s OR categoria_culinaria ILIKE %s)"
        )
        params.extend([like, like, like, like])
        labels.append(f"busca={search.strip()}")
    if praca_codigo:
        clauses.append("praca_codigo = %s")
        params.append(praca_codigo)
        labels.append(f"praca={praca_codigo}")
    if status_rollout:
        clauses.append("status_rollout = %s")
        params.append(status_rollout)
        labels.append(f"rollout={status_rollout}")
    if status_adesao:
        clauses.append("status_adesao = %s")
        params.append(status_adesao)
        labels.append(f"adesao={status_adesao}")
    if tipo_operacao:
        clauses.append("tipo_operacao = %s")
        params.append(tipo_operacao)
        labels.append(f"operacao={tipo_operacao}")
    if faixa_prioridade:
        clauses.append("faixa_prioridade = %s")
        params.append(faixa_prioridade)
        labels.append(f"prioridade={faixa_prioridade}")
    if risco_canibalizacao:
        clauses.append("risco_canibalizacao = %s")
        params.append(risco_canibalizacao)
        labels.append(f"pico={risco_canibalizacao}")
    if apenas_sem_divulgacao:
        clauses.append("status_adesao = 'adepto' AND divulga_no_salao = FALSE")
        labels.append("ativos_sem_divulgacao_salao")
    if score_min is not None:
        clauses.append("score_fit >= %s")
        params.append(score_min)
    if score_max is not None:
        clauses.append("score_fit <= %s")
        params.append(score_max)
    if ultimo_status_prospeccao:
        clauses.append("ultimo_status_prospeccao = %s")
        params.append(ultimo_status_prospeccao)

    desc = ", ".join(labels) if labels else "Base completa"
    return " AND ".join(clauses), params, desc


@app.get("/api/restaurantes")
def list_restaurantes(
    search: str | None = None,
    praca_codigo: str | None = None,
    status_rollout: str | None = None,
    status_adesao: str | None = None,
    tipo_operacao: str | None = None,
    faixa_prioridade: str | None = None,
    risco_canibalizacao: str | None = None,
    apenas_sem_divulgacao: bool = False,
    score_min: float | None = Query(default=None, ge=0, le=100),
    score_max: float | None = Query(default=None, ge=0, le=100),
    ultimo_status_prospeccao: str | None = None,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
) -> dict[str, Any]:
    where_sql, params, _ = _build_restaurante_filters(
        search, praca_codigo, status_rollout, status_adesao, tipo_operacao,
        faixa_prioridade, risco_canibalizacao, apenas_sem_divulgacao,
        score_min, score_max, ultimo_status_prospeccao,
    )
    offset = (page - 1) * page_size

    with get_db_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(f"SELECT COUNT(*) FROM vw_painel_interno_resumo WHERE {where_sql};", params)
            total = int(cur.fetchone()[0])

            cur.execute(
                f"""
                SELECT *
                FROM vw_painel_interno_resumo
                WHERE {where_sql}
                ORDER BY
                    CASE faixa_prioridade
                        WHEN '1a_leva' THEN 1
                        WHEN 'levas_seguintes' THEN 2
                        WHEN 'ja_adepto' THEN 3
                        ELSE 4
                    END,
                    score_fit DESC NULLS LAST,
                    pedidos_delivery_mes DESC
                LIMIT %s OFFSET %s;
                """,
                [*params, page_size, offset],
            )
            items = _rows_to_dicts(cur, cur.fetchall())

            cur.execute(
                "SELECT codigo, cidade, uf, status_rollout FROM pracas ORDER BY status_rollout, cidade;"
            )
            pracas = _rows_to_dicts(cur, cur.fetchall())

    total_pages = max(1, math.ceil(total / page_size))
    return jsonable_encoder(
        {
            "items": items,
            "total": total,
            "page": page,
            "page_size": page_size,
            "total_pages": total_pages,
            "pracas": pracas,
        }
    )


def _fetch_export_rows(where_sql: str, params: list[Any]) -> list[dict[str, Any]]:
    with get_db_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                f"""
                SELECT *
                FROM vw_painel_interno_resumo
                WHERE {where_sql}
                ORDER BY
                    CASE faixa_prioridade
                        WHEN '1a_leva' THEN 1
                        WHEN 'levas_seguintes' THEN 2
                        WHEN 'ja_adepto' THEN 3
                        ELSE 4
                    END,
                    score_fit DESC NULLS LAST,
                    pedidos_delivery_mes DESC
                LIMIT 2500;
                """,
                params,
            )
            return _rows_to_dicts(cur, cur.fetchall())


@app.get("/api/restaurantes/export.csv")
def export_restaurantes_csv(
    search: str | None = None,
    praca_codigo: str | None = None,
    status_rollout: str | None = None,
    status_adesao: str | None = None,
    tipo_operacao: str | None = None,
    faixa_prioridade: str | None = None,
    risco_canibalizacao: str | None = None,
    apenas_sem_divulgacao: bool = False,
    score_min: float | None = Query(default=None, ge=0, le=100),
    score_max: float | None = Query(default=None, ge=0, le=100),
    ultimo_status_prospeccao: str | None = None,
) -> Response:
    where_sql, params, _ = _build_restaurante_filters(
        search, praca_codigo, status_rollout, status_adesao, tipo_operacao,
        faixa_prioridade, risco_canibalizacao, apenas_sem_divulgacao,
        score_min, score_max, ultimo_status_prospeccao,
    )
    items = _fetch_export_rows(where_sql, params)
    csv_bytes = generate_portfolio_csv(items)
    return Response(
        content=csv_bytes,
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": 'attachment; filename="carteira_comer_fora.csv"'},
    )


@app.get("/api/restaurantes/export.pdf")
def export_restaurantes_pdf(
    search: str | None = None,
    praca_codigo: str | None = None,
    status_rollout: str | None = None,
    status_adesao: str | None = None,
    tipo_operacao: str | None = None,
    faixa_prioridade: str | None = None,
    risco_canibalizacao: str | None = None,
    apenas_sem_divulgacao: bool = False,
    score_min: float | None = Query(default=None, ge=0, le=100),
    score_max: float | None = Query(default=None, ge=0, le=100),
    ultimo_status_prospeccao: str | None = None,
) -> Response:
    where_sql, params, desc = _build_restaurante_filters(
        search, praca_codigo, status_rollout, status_adesao, tipo_operacao,
        faixa_prioridade, risco_canibalizacao, apenas_sem_divulgacao,
        score_min, score_max, ultimo_status_prospeccao,
    )
    items = _fetch_export_rows(where_sql, params)
    pdf_bytes = generate_portfolio_pdf(items, filters_desc=desc)
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": 'attachment; filename="relatorio_carteira_comer_fora.pdf"'},
    )


@app.get("/api/restaurantes/{restaurante_id}")
def get_restaurante_detail(restaurante_id: int) -> dict[str, Any]:
    try:
        rest = get_restaurant_full(restaurante_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc

    with get_db_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT id, telefone_whatsapp, stage, assigned_operator, ticket_status, tags, notes, last_inbound_at
                FROM crm_leads
                WHERE restaurante_id = %s;
                """,
                (restaurante_id,),
            )
            crm_row = cur.fetchone()
            crm_lead = _rows_to_dicts(cur, [crm_row])[0] if crm_row else None
    rest["crm_lead"] = crm_lead

    eligibility = evaluate_eligibility(rest)
    enrichment = verify_maps_and_cnpj(rest)
    sim_padrao = simulate_operation_impact(
        rest,
        capacidade_alocada_pct=25 if eligibility["status_elegibilidade"] == "pronto_gradual_vales" else 40,
        proteger_pico_delivery=eligibility["risco_canibalizacao"] != "baixo",
        meta_conversao_recorrentes_pct=12.0,
    )
    return jsonable_encoder(
        {
            "restaurante": rest,
            "eligibility": eligibility,
            "enrichment": enrichment,
            "simulacao_padrao": sim_padrao,
        }
    )


@app.post("/api/restaurantes/{restaurante_id}/revalidate")
def revalidate_restaurante(restaurante_id: int, payload: RevalidatePayload) -> dict[str, Any]:
    try:
        res = revalidate_and_rescore_restaurant(
            restaurante_id=restaurante_id,
            override=payload.override,
            persist_changes=payload.persist_changes,
        )
        return jsonable_encoder(res)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@app.post("/api/restaurantes/{restaurante_id}/prospect")
def prospect_restaurante(restaurante_id: int, payload: ProspectPayload) -> dict[str, Any]:
    try:
        res = dispatch_whatsapp_invite(
            restaurante_id=restaurante_id,
            leva_campanha=payload.leva_campanha,
            canal=payload.canal,
            use_ai=payload.use_ai,
        )
        return jsonable_encoder(res)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@app.post("/api/restaurantes/{restaurante_id}/funnel")
def update_funnel(restaurante_id: int, payload: FunnelPayload) -> dict[str, Any]:
    try:
        res = advance_funnel_stage(
            restaurante_id=restaurante_id,
            novo_status=payload.novo_status,
            resposta_parceiro=payload.resposta_parceiro,
            leva_campanha=payload.leva_campanha,
            canal=payload.canal,
        )
        return jsonable_encoder(res)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/api/restaurantes/{restaurante_id}/simulate")
def simulate_restaurante(restaurante_id: int, payload: SimulatePayload) -> dict[str, Any]:
    try:
        rest = get_restaurant_full(restaurante_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc

    sim = simulate_operation_impact(
        rest,
        capacidade_alocada_pct=payload.capacidade_alocada_pct,
        proteger_pico_delivery=payload.proteger_pico_delivery,
        meta_conversao_recorrentes_pct=payload.meta_conversao_recorrentes_pct,
    )
    return jsonable_encoder(sim)


@app.post("/api/restaurantes/{restaurante_id}/plan")
def save_client_plan(restaurante_id: int, payload: PlanPayload) -> dict[str, Any]:
    try:
        plan = save_or_refresh_client_plan(
            restaurante_id=restaurante_id,
            capacidade_alocada_pct=payload.capacidade_alocada_pct,
            proteger_pico_delivery=payload.proteger_pico_delivery,
            meta_conversao_recorrentes_pct=payload.meta_conversao_recorrentes_pct,
            checklist_updates=payload.checklist_updates,
            use_ai=payload.use_ai,
        )
        return jsonable_encoder(plan)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@app.post("/api/restaurantes/{restaurante_id}/onboarding/form")
def submit_onboarding_form(restaurante_id: int, payload: OnboardingFormPayload) -> dict[str, Any]:
    try:
        res = evaluate_partner_onboarding(
            restaurante_id=restaurante_id,
            answers=payload.model_dump(exclude={"persist_changes"}),
            persist_changes=payload.persist_changes,
            canal_origem="formulario",
        )
        return jsonable_encoder(res)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@app.post("/api/restaurantes/{restaurante_id}/bagzinho/chat")
def bagzinho_chat_endpoint(restaurante_id: int, payload: BagzinhoChatPayload) -> dict[str, Any]:
    try:
        res = chat_with_bagzinho(
            restaurante_id=restaurante_id,
            message=payload.message,
            state=payload.state,
            persist_on_complete=payload.persist_on_complete,
            mode=payload.mode,
            attachment_base64=payload.attachment_base64,
            attachment_mime_type=payload.attachment_mime_type,
        )
        return jsonable_encoder(res)
    except ValueError as exc:
        detail = str(exc)
        status_code = 400 if "mídia" in detail.lower() or "base64" in detail.lower() else 404
        raise HTTPException(status_code=status_code, detail=detail) from exc


@app.get("/api/ml/what-if")
def ml_what_if(
    threshold_1a_leva: float = Query(default=70.0, ge=40.0, le=95.0),
    incluir_expansao: bool = Query(default=False),
) -> dict[str, Any]:
    rollout_allowed = ("ativa", "em_expansao") if incluir_expansao else ("ativa",)
    with get_db_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT
                    p.codigo AS praca_codigo,
                    p.cidade,
                    p.status_rollout,
                    COUNT(*) AS elegiveis_1a_leva,
                    ROUND(AVG(ml.score_fit), 2) AS score_medio
                FROM restaurantes r
                JOIN pracas p ON p.id = r.praca_id
                JOIN ml_qualificacao ml ON ml.restaurante_id = r.id
                WHERE r.status_adesao = 'nao_adepto'
                  AND ml.elegivel_regra_negocio = TRUE
                  AND p.status_rollout = ANY(%s)
                  AND ml.score_fit >= %s
                  AND r.cnpj_sede_bate_endereco = TRUE
                  AND r.sinais_maps_status = 'confirmado_salao'
                  AND ml.risco_canibalizacao <> 'alto'
                GROUP BY p.codigo, p.cidade, p.status_rollout
                ORDER BY elegiveis_1a_leva DESC;
                """,
                (list(rollout_allowed), threshold_1a_leva),
            )
            por_praca = _rows_to_dicts(cur, cur.fetchall())

    total = sum(int(r["elegiveis_1a_leva"]) for r in por_praca)
    weighted_sum = sum(
        int(r["elegiveis_1a_leva"]) * float(r["score_medio"] or 0) for r in por_praca
    )
    score_medio = round(weighted_sum / total, 2) if total else 0.0

    return jsonable_encoder(
        {
            "threshold_1a_leva": threshold_1a_leva,
            "incluir_expansao": incluir_expansao,
            "total_1a_leva": total,
            "score_medio": score_medio,
            "por_praca": por_praca,
        }
    )


@app.get("/api/demo-presets")
def demo_presets() -> dict[str, Any]:
    queries = [
        (
            "1a_leva_top",
            "1ª Leva Ideal",
            "Salão confirmado + alto fit ML",
            """
            SELECT restaurante_id, codigo_parceiro, nome_fantasia, cidade, praca_codigo, score_fit, faixa_prioridade
            FROM vw_painel_interno_resumo
            WHERE faixa_prioridade = '1a_leva'
            ORDER BY score_fit DESC
            LIMIT 1;
            """,
        ),
        (
            "salao_pico_alto",
            "Salão c/ Pico Alto",
            "Risco de canibalização — plano gradual",
            """
            SELECT restaurante_id, codigo_parceiro, nome_fantasia, cidade, praca_codigo, score_fit, faixa_prioridade
            FROM vw_painel_interno_resumo
            WHERE status_adesao = 'nao_adepto'
              AND is_dark_kitchen = FALSE
              AND possui_espaco_fisico = TRUE
              AND status_rollout = 'ativa'
              AND risco_canibalizacao = 'alto'
            ORDER BY score_fit DESC
            LIMIT 1;
            """,
        ),
        (
            "adepto_sem_divulgacao",
            "Adepto s/ Divulgação",
            "Já ativo, mas sem QR/retorno no salão",
            """
            SELECT restaurante_id, codigo_parceiro, nome_fantasia, cidade, praca_codigo, score_fit, faixa_prioridade
            FROM vw_painel_interno_resumo
            WHERE status_adesao = 'adepto'
              AND divulga_no_salao = FALSE
              AND is_dark_kitchen = FALSE
            ORDER BY pedidos_delivery_mes DESC
            LIMIT 1;
            """,
        ),
        (
            "dark_kitchen_alto_volume",
            "Dark Kitchen Bloqueada",
            "Alto volume delivery sem salão físico",
            """
            SELECT restaurante_id, codigo_parceiro, nome_fantasia, cidade, praca_codigo, score_fit, faixa_prioridade
            FROM vw_painel_interno_resumo
            WHERE is_dark_kitchen = TRUE
            ORDER BY pedidos_delivery_mes DESC
            LIMIT 1;
            """,
        ),
        (
            "fora_praca_ativa",
            "Fora de Praça Ativa",
            "Bom salão em praça planejada",
            """
            SELECT restaurante_id, codigo_parceiro, nome_fantasia, cidade, praca_codigo, score_fit, faixa_prioridade
            FROM vw_painel_interno_resumo
            WHERE status_rollout = 'planejada'
              AND possui_espaco_fisico = TRUE
              AND is_dark_kitchen = FALSE
            ORDER BY score_fit DESC
            LIMIT 1;
            """,
        ),
    ]

    presets = []
    with get_db_connection() as conn:
        with conn.cursor() as cur:
            for key, label, desc, sql in queries:
                cur.execute(sql)
                row = cur.fetchone()
                if row:
                    item = _rows_to_dicts(cur, [row])[0]
                    item["preset_key"] = key
                    item["preset_label"] = label
                    item["preset_desc"] = desc
                    presets.append(item)
    return jsonable_encoder({"presets": presets})


# =============================================================================
# Endpoints CRM Integrado (Inbox WhatsApp, Kanban, Lote e Caixa Geral/Minha Caixa)
# =============================================================================

@app.get("/api/crm/meta")
def crm_meta() -> dict[str, Any]:
    return jsonable_encoder(get_crm_meta())


@app.get("/api/crm/leads")
def crm_leads(
    box: str = Query(default="general"),
    operator_name: str | None = None,
    unassigned_only: bool = False,
    search: str | None = None,
    stage: str | None = None,
    ticket_status: str | None = None,
) -> dict[str, Any]:
    return jsonable_encoder(
        list_crm_leads(
            box=box,
            operator_name=operator_name,
            unassigned_only=unassigned_only,
            search=search,
            stage=stage,
            ticket_status=ticket_status,
        )
    )


@app.get("/api/crm/leads/{restaurante_id}/messages")
def crm_lead_messages(restaurante_id: int) -> dict[str, Any]:
    try:
        return jsonable_encoder(get_lead_detail_and_messages(restaurante_id))
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@app.post("/api/crm/leads/{restaurante_id}/send-text")
def crm_send_text(restaurante_id: int, payload: CrmSendTextPayload) -> dict[str, Any]:
    try:
        return jsonable_encoder(send_crm_message(restaurante_id, payload.text, payload.operator_name))
    except PermissionError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@app.post("/api/crm/leads/{restaurante_id}/send-template")
def crm_send_template(restaurante_id: int, payload: CrmSendTemplatePayload) -> dict[str, Any]:
    try:
        return jsonable_encoder(
            send_crm_template(restaurante_id, payload.template_name, payload.operator_name)
        )
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@app.patch("/api/crm/leads/{restaurante_id}")
def crm_patch_lead(restaurante_id: int, payload: CrmUpdateLeadPayload) -> dict[str, Any]:
    try:
        return jsonable_encoder(
            update_crm_lead(
                restaurante_id=restaurante_id,
                stage=payload.stage,
                assigned_operator=payload.assigned_operator,
                ticket_status=payload.ticket_status,
                tags=payload.tags,
                notes=payload.notes,
            )
        )
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@app.post("/api/crm/batch-dispatch")
def crm_batch_dispatch(payload: BatchDispatchPayload) -> dict[str, Any]:
    try:
        return jsonable_encoder(
            dispatch_batch_whatsapp(
                restaurante_ids=payload.restaurante_ids,
                template_name=payload.template_name,
                delay_seconds=payload.delay_seconds,
                assign_to=payload.assign_to,
                operator_name=payload.operator_name,
            )
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


# Servir frontend buildado (produção / Cloud Run)
if FRONTEND_DIST_DIR.exists():
    assets_dir = FRONTEND_DIST_DIR / "assets"
    if assets_dir.exists():
        app.mount("/assets", StaticFiles(directory=str(assets_dir)), name="assets")

    @app.get("/{full_path:path}")
    def serve_spa(full_path: str):
        if full_path.startswith("api/"):
            raise HTTPException(status_code=404, detail="Endpoint não encontrado")
        target = FRONTEND_DIST_DIR / full_path
        if full_path and target.exists() and target.is_file():
            return FileResponse(str(target))
        return FileResponse(str(FRONTEND_DIST_DIR / "index.html"))
