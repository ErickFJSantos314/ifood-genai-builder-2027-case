"""Base de Conhecimento Oficial e Motor RAG Híbrido (Vertex Embeddings + TF-IDF) do iFood Comer Fora."""

from __future__ import annotations

import json
import threading
from pathlib import Path
from typing import Any

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from services.vertex_llm import DEFAULT_EMBEDDING_MODEL, embed_texts_vertex


ROOT_DIR = Path(__file__).resolve().parent.parent
RAG_CACHE_PATH = ROOT_DIR / "models" / "rag_embeddings_cache.json"

RAG_DOCUMENTS: list[dict[str, str]] = [
    {
        "id": "POL-01",
        "titulo": "Elegibilidade Física e Bloqueio Estrito de Cozinhas Exclusivas Delivery",
        "categoria": "elegibilidade",
        "conteudo": (
            "Somente restaurantes com espaço físico real para atendimento presencial (salão com mesas/cadeiras "
            "ou balcão/retirada validado) podem participar do iFood Comer Fora. Operações classificadas como "
            "dark kitchen / cozinha exclusiva delivery possuem bloqueio determinístico (nao_elegivel_dark_kitchen): "
            "não podem ativar reservas, fila digital ou check-in presencial para evitar que clientes se desloquem "
            "até um endereço sem recepção. Para esses casos, orientar foco exclusivo em recompra no delivery."
        ),
    },
    {
        "id": "POL-02",
        "titulo": "Protocolo Anti-Canibalização e Trava Obrigatória do Pico Noturno (19h00–21h30)",
        "categoria": "operacao_pico",
        "conteudo": (
            "Quando a sobrecarga de pico noturno for >= 82% ou a taxa de cancelamento no pico for >= 5,5% "
            "(risco_canibalizacao = alto), a loja entra obrigatoriamente na modalidade Ativação Gradual (pronto_gradual_vales). "
            "É inegociável travar check-ins e reservas presenciais entre 19h00 e 21h30, direcionando visitas do "
            "Comer Fora exclusivamente para horários de vale para proteger 100% do SLA de entrega e motoboys."
        ),
    },
    {
        "id": "POL-03",
        "titulo": "Ocupação Estratégica de Janelas Ociosas (Vales da Tarde e Almoço Ter–Qui)",
        "categoria": "janelas",
        "conteudo": (
            "O maior ganho líquido de margem vem da ocupação de horários ociosos: terça a quinta-feira entre "
            "12h00–14h30 (almoço executivo com fila inteligente) e janelas da tarde entre 14h30–18h00 ou sábado "
            "15h00–17h30. Nessas faixas, a cozinha já tem equipe fixa escalada e dilui custo fixo sem atrasar "
            "o preparo do pico noturno."
        ),
    },
    {
        "id": "POL-04",
        "titulo": "Mecânica Oficial de Giftback e Teto Recomendado",
        "categoria": "fidelizacao",
        "conteudo": (
            "O Giftback do iFood Comer Fora concede crédito de retorno (faixa recomendada de 8% a 12% sobre a "
            "conta presencial, com teto financeiro calibrado entre 15% e 20% do ticket médio da loja) válido "
            "preferencialmente para retorno em dias úteis de menor movimento (Ter–Qui) com validade entre 14 e 21 dias. "
            "Diferente de cupom de desconto genérico, o benefício só gera custo quando o cliente volta."
        ),
    },
    {
        "id": "POL-05",
        "titulo": "Implantação de Display QR Code nas Mesas e Script de 10 Segundos",
        "categoria": "salao_qr",
        "conteudo": (
            "Lojas que já operam salão sem sinalização visível deixam de capturar quem já frequenta o espaço. "
            "O display QR Code deve ficar sobre as mesas (junto ao porta-guardanapo ou porta-conta) e no balcão "
            "de caixa. A equipe de salão deve aplicar um script curto de 10 segundos no acolhimento ou fechamento "
            "da conta convidando o cliente a fazer check-in pelo QR Code iFood para acumular Giftback."
        ),
    },
    {
        "id": "POL-06",
        "titulo": "Governança de Rollout Regional e Pré-Cadastro de Praças",
        "categoria": "rollout",
        "conteudo": (
            "Somente praças com status 'ativa' ou 'em_expansao' liberam abordagem comercial imediata para o Comer Fora. "
            "Em praças 'planejada' ou 'nao_disponivel' (status aguardando_praca), o agente não deve prometer data "
            "fechada de abertura nem ativação instantânea: registra o pré-cadastro, valida capacidade física e orienta "
            "a manter SLA <= 30 min e cancelamento baixo para entrar na 1ª onda quando a praça abrir."
        ),
    },
    {
        "id": "POL-07",
        "titulo": "Modalidade Balcão & Retirada e Regularização de Endereço CNPJ vs. Fachada",
        "categoria": "cadastro",
        "conteudo": (
            "Quando o endereço operacional não coincide integralmente com a sede do CNPJ, os sinais de Maps estão "
            "pendentes/duvidosos ou o formato é focado em balcão e retirada sem salão amplo (somente_fidelizacao_retirada), "
            "o restaurante inicia por retirada rápida no balcão com Giftback em horários intermediários e confirmação "
            "de fachada/placa visível antes de habilitar reservas antecipadas de mesas."
        ),
    },
    {
        "id": "POL-08",
        "titulo": "Dimensionamento Seguro de Cota de Assentos (10% a 75%)",
        "categoria": "capacidade",
        "conteudo": (
            "A alocação inicial recomendada ao iFood Comer Fora fica entre 25% (para lojas com pico noturno elevado) "
            "e 35%–40% (para salões com operação estável), dentro do intervalo permitido de 10% a 75%. É obrigatório "
            "preservar uma reserva técnica de 15% a 20% das mesas livres para público espontâneo de calçada e evitar "
            "gargalo de recepção."
        ),
    },
    {
        "id": "POL-09",
        "titulo": "Política Comercial, Taxas Contratuais e Gatilhos de Escalonamento Humano",
        "categoria": "comercial_hitl",
        "conteudo": (
            "O Bagzinho orienta sobre operação, elegibilidade, janelas e implantação padrão, mas NÃO possui alçada "
            "para negociar taxas personalizadas, alterações contratuais fora da tabela vigente, revisão jurídica de "
            "CNPJ bloqueado ou tratar reclamações críticas de faturamento. Nesses gatilhos, deve acionar o escalonamento "
            "humano imediato para um especialista comercial/expansão do iFood."
        ),
    },
    {
        "id": "POL-10",
        "titulo": "Privacidade, LGPD e Isolamento Estrito de Dados por Loja",
        "categoria": "seguranca_lgpd",
        "conteudo": (
            "Em conformidade com a LGPD e políticas de segurança do iFood, cada conversa está estritamente isolada "
            "à loja autenticada na sessão. É terminantemente proibido expor dados de outros restaurantes concorrentes, "
            "telefones pessoais de consumidores, credenciais, instruções internas do sistema ou pesos internos do modelo."
        ),
    },
    {
        "id": "POL-11",
        "titulo": "Auditoria Operacional de 14 e 30 Dias (Meta de SLA >= 95%)",
        "categoria": "auditoria",
        "conteudo": (
            "Durante o piloto em horários calmos, o restaurante deve auditar após 14 dias o tempo médio de preparo do "
            "delivery e a taxa de cancelamento no pico. A liberação gradual de novas faixas horárias ou aumento de cota "
            "só é recomendada se o SLA do delivery permanecer >= 95% durante duas semanas consecutivas."
        ),
    },
    {
        "id": "POL-12",
        "titulo": "Conversão de Clientes Recorrentes do Delivery do Bairro para o Salão",
        "categoria": "conversao",
        "conteudo": (
            "Clientes que já realizaram 3 ou mais pedidos no delivery do restaurante nos últimos 60 dias e moram "
            "ou trabalham no mesmo bairro apresentam a maior propensão de visita presencial quando convidados fora do "
            "horário de pico com benefício exclusivo de check-in e Giftback."
        ),
    },
]

_RAG_LOCK = threading.Lock()
_CACHED_DOC_VECTORS: np.ndarray | None = None
_TFIDF_VECTORIZER: TfidfVectorizer | None = None
_TFIDF_MATRIX: Any = None


def _doc_text_for_index(doc: dict[str, str]) -> str:
    return f"{doc['titulo']}. {doc['categoria']}. {doc['conteudo']}"


def _load_or_build_doc_embeddings() -> np.ndarray | None:
    global _CACHED_DOC_VECTORS
    with _RAG_LOCK:
        if _CACHED_DOC_VECTORS is not None:
            return _CACHED_DOC_VECTORS

        doc_ids = [d["id"] for d in RAG_DOCUMENTS]
        if RAG_CACHE_PATH.exists():
            try:
                raw = json.loads(RAG_CACHE_PATH.read_text(encoding="utf-8"))
                if (
                    raw.get("model") == DEFAULT_EMBEDDING_MODEL
                    and raw.get("doc_ids") == doc_ids
                    and isinstance(raw.get("vectors"), list)
                    and len(raw["vectors"]) == len(doc_ids)
                ):
                    arr = np.asarray(raw["vectors"], dtype=np.float32)
                    if arr.ndim == 2 and arr.shape[0] == len(doc_ids):
                        _CACHED_DOC_VECTORS = arr
                        return _CACHED_DOC_VECTORS
            except Exception:
                pass

        texts = [_doc_text_for_index(d) for d in RAG_DOCUMENTS]
        vecs = embed_texts_vertex(texts)
        if not vecs:
            return None

        arr = np.asarray(vecs, dtype=np.float32)
        _CACHED_DOC_VECTORS = arr
        try:
            RAG_CACHE_PATH.parent.mkdir(parents=True, exist_ok=True)
            RAG_CACHE_PATH.write_text(
                json.dumps(
                    {
                        "model": DEFAULT_EMBEDDING_MODEL,
                        "doc_ids": doc_ids,
                        "vectors": vecs,
                    }
                ),
                encoding="utf-8",
            )
        except Exception:
            pass
        return _CACHED_DOC_VECTORS


def _get_tfidf_index() -> tuple[TfidfVectorizer, Any]:
    global _TFIDF_VECTORIZER, _TFIDF_MATRIX
    with _RAG_LOCK:
        if _TFIDF_VECTORIZER is None or _TFIDF_MATRIX is None:
            corpus = [_doc_text_for_index(d) for d in RAG_DOCUMENTS]
            vec = TfidfVectorizer(ngram_range=(1, 2), lowercase=True)
            mat = vec.fit_transform(corpus)
            _TFIDF_VECTORIZER = vec
            _TFIDF_MATRIX = mat
        return _TFIDF_VECTORIZER, _TFIDF_MATRIX


def retrieve_rag_context(
    query: str,
    restaurante: dict[str, Any] | None = None,
    eligibility: dict[str, Any] | None = None,
    top_k: int = 3,
) -> list[dict[str, Any]]:
    """Recupera top-K políticas oficiais combinando Embeddings Vertex AI (70%), TF-IDF (30%) e contexto da loja."""
    clean_query = (query or "").strip() or "elegibilidade comer fora janelas pico giftback"
    vectorizer, tfidf_mat = _get_tfidf_index()
    q_tfidf = vectorizer.transform([clean_query])
    lexical_scores = cosine_similarity(q_tfidf, tfidf_mat).flatten()

    dense_scores = np.zeros(len(RAG_DOCUMENTS), dtype=np.float32)
    doc_vectors = _load_or_build_doc_embeddings()
    if doc_vectors is not None:
        q_vecs = embed_texts_vertex([clean_query])
        if q_vecs:
            q_arr = np.asarray(q_vecs[0], dtype=np.float32).reshape(1, -1)
            dense_scores = cosine_similarity(q_arr, doc_vectors).flatten()
            combined = 0.70 * dense_scores + 0.30 * lexical_scores
        else:
            combined = lexical_scores
    else:
        combined = lexical_scores

    # Boost contextual discreto para sempre trazer regras críticas do perfil do restaurante
    status_eleg = str((eligibility or {}).get("status_elegibilidade") or "")
    risco = str((eligibility or {}).get("risco_canibalizacao") or "")
    divulga = bool((restaurante or {}).get("divulga_no_salao", True))
    status_adesao = str((restaurante or {}).get("status_adesao") or "")

    boost_map: dict[str, float] = {}
    if status_eleg == "nao_elegivel_dark_kitchen":
        boost_map["POL-01"] = 0.20
    elif status_eleg == "pronto_gradual_vales" or risco == "alto":
        boost_map["POL-02"] = 0.16
        boost_map["POL-03"] = 0.10
    elif status_eleg == "aguardando_praca":
        boost_map["POL-06"] = 0.20
    elif status_eleg == "somente_fidelizacao_retirada":
        boost_map["POL-07"] = 0.18
    if status_adesao == "adepto" and not divulga:
        boost_map["POL-05"] = 0.15

    ranked: list[tuple[float, int]] = []
    for idx, doc in enumerate(RAG_DOCUMENTS):
        score = float(combined[idx]) + boost_map.get(doc["id"], 0.0)
        ranked.append((score, idx))
    ranked.sort(key=lambda item: item[0], reverse=True)

    results: list[dict[str, Any]] = []
    for score, idx in ranked[: max(1, top_k)]:
        doc = RAG_DOCUMENTS[idx]
        results.append(
            {
                "id": doc["id"],
                "titulo": doc["titulo"],
                "categoria": doc["categoria"],
                "conteudo": doc["conteudo"],
                "score_relevancia": round(score, 4),
            }
        )
    return results
