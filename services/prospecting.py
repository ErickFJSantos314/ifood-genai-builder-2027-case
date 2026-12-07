"""Orquestrador Qualificação -> Prospecção (WhatsApp) -> Operação Personalizada do Cliente."""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Any

from psycopg.types.json import Jsonb

from ml.pipeline import get_db_connection
from services.ai_copilot import (
    enrich_playbook_structure,
    generate_personalized_playbook,
    generate_whatsapp_invite_copy,
)
from services.eligibility import evaluate_eligibility, simulate_operation_impact
from services.enrichment import verify_maps_and_cnpj


ALLOWED_FUNNEL_STATUS = {
    "elegivel_fila",
    "convite_enviado",
    "convite_lido",
    "diagnostico_iniciado",
    "simulacao_concluida",
    "ativado_comer_fora",
    "recusado",
    "descartado_sem_fit",
}


def _row_to_dict(cur, row) -> dict[str, Any]:
    cols = [d.name for d in cur.description]
    d = dict(zip(cols, row))
    for k, v in list(d.items()):
        if hasattr(v, "__float__") and not isinstance(v, (bool, int, float)):
            d[k] = float(v)
    return d


def get_restaurant_full(restaurante_id: int) -> dict[str, Any]:
    """Retorna ficha completa do restaurante (cadastro + praça + ML + plano + histórico)."""
    with get_db_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT
                    r.*,
                    p.codigo AS praca_codigo,
                    p.cidade,
                    p.uf,
                    p.regiao,
                    p.status_rollout,
                    p.densidade_usuarios_comer_fora,
                    p.meta_usuarios_2028,
                    ml.modelo_versao,
                    ml.probabilidade_fit,
                    ml.score_fit,
                    ml.faixa_prioridade,
                    ml.elegivel_regra_negocio,
                    ml.motivo_bloqueio_regra,
                    ml.risco_canibalizacao,
                    ml.fatores_explicativos,
                    ml.avaliado_em
                FROM restaurantes r
                JOIN pracas p ON p.id = r.praca_id
                LEFT JOIN ml_qualificacao ml ON ml.restaurante_id = r.id
                WHERE r.id = %s;
                """,
                (restaurante_id,),
            )
            row = cur.fetchone()
            if not row:
                raise ValueError(f"Restaurante id={restaurante_id} não encontrado.")
            rest = _row_to_dict(cur, row)

            cur.execute(
                """
                SELECT id, status_elegibilidade, estagio_plano, janelas_recomendadas,
                       alertas_operacionais, playbook_ativo, simulacao_parametros,
                       progresso_pct, updated_at
                FROM planos_operacao_cliente
                WHERE restaurante_id = %s;
                """,
                (restaurante_id,),
            )
            plano_row = cur.fetchone()
            plano = _row_to_dict(cur, plano_row) if plano_row else None

            cur.execute(
                """
                SELECT id, leva_campanha, canal, status_funil,
                       mensagem_enviada, resposta_parceiro, payload_enriquecimento, criado_em
                FROM prospeccao_eventos
                WHERE restaurante_id = %s
                ORDER BY criado_em DESC, id DESC
                LIMIT 25;
                """,
                (restaurante_id,),
            )
            eventos = [_row_to_dict(cur, ev) for ev in cur.fetchall()]

    if plano:
        eligibility_ref = evaluate_eligibility(rest)
        sim_params = plano.get("simulacao_parametros") or {}
        sim_ref = sim_params.get("resultado_projecao") or simulate_operation_impact(rest)
        plano["playbook_ativo"] = enrich_playbook_structure(
            plano.get("playbook_ativo"), rest, eligibility_ref, sim_ref
        )

    rest["plano_operacao"] = plano
    rest["eventos_prospeccao"] = eventos
    return rest


def list_qualified_candidates(
    praca_codigo: str | None = None,
    faixa_prioridade: str | None = "1a_leva",
    risco_canibalizacao: str | None = None,
    limit: int = 50,
) -> list[dict[str, Any]]:
    """Lista candidatos filtrados de vw_painel_interno_resumo para o Painel Interno."""
    clauses = ["1=1"]
    params: list[Any] = []
    if praca_codigo:
        clauses.append("praca_codigo = %s")
        params.append(praca_codigo)
    if faixa_prioridade:
        clauses.append("faixa_prioridade = %s")
        params.append(faixa_prioridade)
    if risco_canibalizacao:
        clauses.append("risco_canibalizacao = %s")
        params.append(risco_canibalizacao)

    params.append(int(limit))
    sql = f"""
        SELECT *
        FROM vw_painel_interno_resumo
        WHERE {' AND '.join(clauses)}
        ORDER BY score_fit DESC NULLS LAST, pedidos_delivery_mes DESC
        LIMIT %s;
    """
    with get_db_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(sql, params)
            return [_row_to_dict(cur, row) for row in cur.fetchall()]


def save_or_refresh_client_plan(
    restaurante_id: int,
    capacidade_alocada_pct: int | None = None,
    proteger_pico_delivery: bool | None = None,
    meta_conversao_recorrentes_pct: float | None = None,
    checklist_updates: dict[str, bool] | None = None,
    use_ai: bool = True,
) -> dict[str, Any]:
    """Calcula elegibilidade/simulação/playbook, preserva checklist e persiste em planos_operacao_cliente."""
    rest = get_restaurant_full(restaurante_id)
    existing_plan = rest.get("plano_operacao") or {}
    existing_sim = existing_plan.get("simulacao_parametros") or {}
    existing_playbook = existing_plan.get("playbook_ativo") or {}

    eligibility = evaluate_eligibility(rest)

    cap_pct = (
        int(capacidade_alocada_pct)
        if capacidade_alocada_pct is not None
        else int(
            existing_sim.get(
                "capacidade_alocada_pct",
                25 if eligibility["status_elegibilidade"] == "pronto_gradual_vales" else 40,
            )
        )
    )
    proteger_pico = (
        bool(proteger_pico_delivery)
        if proteger_pico_delivery is not None
        else bool(
            existing_sim.get(
                "proteger_pico_delivery",
                eligibility["risco_canibalizacao"] != "baixo",
            )
        )
    )
    meta_conv = (
        float(meta_conversao_recorrentes_pct)
        if meta_conversao_recorrentes_pct is not None
        else float(existing_sim.get("meta_conversao_recorrentes_pct", 12.0))
    )

    simulation = simulate_operation_impact(
        rest,
        capacidade_alocada_pct=cap_pct,
        proteger_pico_delivery=proteger_pico,
        meta_conversao_recorrentes_pct=meta_conv,
    )

    # Gera novo playbook ou preserva checklist existente aplicando updates
    if existing_playbook and isinstance(existing_playbook.get("checklist"), list) and checklist_updates is not None:
        playbook = enrich_playbook_structure(dict(existing_playbook), rest, eligibility, simulation)
    else:
        playbook = generate_personalized_playbook(rest, eligibility, simulation, use_ai=use_ai)

    existing_done_map = {
        str(item.get("id")): bool(item.get("concluido", False))
        for item in (existing_playbook.get("checklist") or [])
        if isinstance(item, dict) and item.get("id")
    }
    existing_done_by_phase = {
        int(item.get("fase_ordem") or (idx + 1)): bool(item.get("concluido", False))
        for idx, item in enumerate(existing_playbook.get("checklist") or [])
        if isinstance(item, dict)
    }
    if checklist_updates:
        existing_done_map.update({str(k): bool(v) for k, v in checklist_updates.items()})

    checklist = playbook.get("checklist") or []
    for idx, item in enumerate(checklist):
        item_id = str(item.get("id", ""))
        fase_ordem = int(item.get("fase_ordem") or (idx + 1))
        if item_id in existing_done_map:
            item["concluido"] = existing_done_map[item_id]
        elif checklist_updates is None and fase_ordem in existing_done_by_phase:
            item["concluido"] = existing_done_by_phase[fase_ordem]

    total_itens = len(checklist)
    concluidos = sum(1 for item in checklist if item.get("concluido"))
    progresso_checklist = (100.0 * concluidos / total_itens) if total_itens else 0.0

    if concluidos == 0:
        estagio = eligibility["estagio_sugerido"]
    elif total_itens > 0 and concluidos == total_itens:
        estagio = "operacao_ativa" if eligibility["pode_prospectar_comer_fora"] else "otimizacao_recorrencia"
    else:
        estagio = (
            "piloto_janelas_ociosas"
            if eligibility["status_elegibilidade"] == "pronto_gradual_vales"
            else "preparacao_salao"
        )

    progresso_pct = round(min(100.0, max(0.0, progresso_checklist)), 2)

    sim_params = {
        "capacidade_alocada_pct": cap_pct,
        "proteger_pico_delivery": proteger_pico,
        "meta_conversao_recorrentes_pct": meta_conv,
        "resultado_projecao": simulation,
    }

    upsert_sql = """
        INSERT INTO planos_operacao_cliente (
            restaurante_id,
            status_elegibilidade,
            estagio_plano,
            janelas_recomendadas,
            alertas_operacionais,
            playbook_ativo,
            simulacao_parametros,
            progresso_pct,
            updated_at
        )
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, NOW())
        ON CONFLICT (restaurante_id) DO UPDATE SET
            status_elegibilidade = EXCLUDED.status_elegibilidade,
            estagio_plano = EXCLUDED.estagio_plano,
            janelas_recomendadas = EXCLUDED.janelas_recomendadas,
            alertas_operacionais = EXCLUDED.alertas_operacionais,
            playbook_ativo = EXCLUDED.playbook_ativo,
            simulacao_parametros = EXCLUDED.simulacao_parametros,
            progresso_pct = EXCLUDED.progresso_pct,
            updated_at = NOW()
        RETURNING id, updated_at;
    """
    with get_db_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                upsert_sql,
                (
                    restaurante_id,
                    eligibility["status_elegibilidade"],
                    estagio,
                    Jsonb(eligibility["janelas_recomendadas"]),
                    Jsonb(eligibility["alertas_operacionais"]),
                    Jsonb(playbook),
                    Jsonb(sim_params),
                    progresso_pct,
                ),
            )
            plan_id, updated_at = cur.fetchone()
        conn.commit()

    return {
        "id": plan_id,
        "restaurante_id": restaurante_id,
        "status_elegibilidade": eligibility["status_elegibilidade"],
        "estagio_plano": estagio,
        "risco_canibalizacao": eligibility["risco_canibalizacao"],
        "janelas_recomendadas": eligibility["janelas_recomendadas"],
        "alertas_operacionais": eligibility["alertas_operacionais"],
        "playbook_ativo": playbook,
        "simulacao_parametros": sim_params,
        "progresso_pct": progresso_pct,
        "updated_at": updated_at.isoformat() if updated_at else None,
    }


def dispatch_whatsapp_invite(
    restaurante_id: int,
    leva_campanha: str = "Leva_1_2026_Q4",
    canal: str = "whatsapp_api",
    use_ai: bool = True,
) -> dict[str, Any]:
    """Valida Maps/CNPJ + elegibilidade e dispara convite (ou bloqueia sem fit), gravando no Cloud SQL."""
    rest = get_restaurant_full(restaurante_id)
    enrichment = verify_maps_and_cnpj(rest)
    eligibility = evaluate_eligibility(rest)

    if not eligibility["pode_prospectar_comer_fora"]:
        motivo = (
            eligibility["alertas_operacionais"][0]["mensagem"]
            if eligibility["alertas_operacionais"]
            else f"Bloqueado por elegibilidade: {eligibility['status_elegibilidade']}"
        )
        payload = {
            "enrichment": enrichment,
            "gate_bloqueio": {
                "status_elegibilidade": eligibility["status_elegibilidade"],
                "motivo": motivo,
            },
        }
        with get_db_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    INSERT INTO prospeccao_eventos (
                        restaurante_id, leva_campanha, canal, status_funil,
                        mensagem_enviada, resposta_parceiro, payload_enriquecimento
                    )
                    VALUES (%s, %s, %s, 'descartado_sem_fit', NULL, %s, %s)
                    RETURNING id, criado_em;
                    """,
                    (restaurante_id, leva_campanha, canal, motivo, Jsonb(payload)),
                )
                ev_id, criado_em = cur.fetchone()
            conn.commit()

        return {
            "disparado": False,
            "restaurante_id": restaurante_id,
            "codigo_parceiro": rest["codigo_parceiro"],
            "status_funil": "descartado_sem_fit",
            "motivo_bloqueio": motivo,
            "evento_id": ev_id,
            "criado_em": criado_em.isoformat(),
            "enrichment": enrichment,
        }

    invite_copy = generate_whatsapp_invite_copy(rest, eligibility, enrichment, use_ai=use_ai)
    wamid = f"wamid.HBgM5511{uuid.uuid4().hex[:14].upper()}"
    payload = {
        "enrichment": enrichment,
        "whatsapp_dispatch": {
            "mode": "whatsapp_cloud_api",
            "wamid_sintetico": wamid,
            "template_name": invite_copy["template_name"],
            "cta_url": invite_copy["cta_url_simulada"],
            "fonte_geracao": invite_copy["fonte_geracao"],
            "prompt_versao": invite_copy["prompt_versao"],
            "disparado_em_utc": datetime.now(timezone.utc).isoformat(),
        },
    }

    with get_db_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO prospeccao_eventos (
                    restaurante_id, leva_campanha, canal, status_funil,
                    mensagem_enviada, resposta_parceiro, payload_enriquecimento
                )
                VALUES (%s, %s, %s, 'convite_enviado', %s, NULL, %s)
                RETURNING id, criado_em;
                """,
                (restaurante_id, leva_campanha, canal, invite_copy["mensagem"], Jsonb(payload)),
            )
            ev_id, criado_em = cur.fetchone()
        conn.commit()

    # Pré-monta o Painel do Cliente para quando o restaurante clicar no link de diagnóstico
    plano = save_or_refresh_client_plan(restaurante_id, use_ai=use_ai)

    return {
        "disparado": True,
        "restaurante_id": restaurante_id,
        "codigo_parceiro": rest["codigo_parceiro"],
        "status_funil": "convite_enviado",
        "evento_id": ev_id,
        "wamid_sintetico": wamid,
        "mensagem_enviada": invite_copy["mensagem"],
        "fonte_geracao": invite_copy["fonte_geracao"],
        "criado_em": criado_em.isoformat(),
        "plano_id": plano["id"],
        "enrichment": enrichment,
    }


def advance_funnel_stage(
    restaurante_id: int,
    novo_status: str,
    resposta_parceiro: str | None = None,
    leva_campanha: str = "Leva_1_2026_Q4",
    canal: str = "whatsapp_api",
) -> dict[str, Any]:
    """Avança o estágio de prospecção no funil e sincroniza ativação se concluída."""
    if novo_status not in ALLOWED_FUNNEL_STATUS:
        raise ValueError(f"Status inválido '{novo_status}'. Permitidos: {sorted(ALLOWED_FUNNEL_STATUS)}")

    with get_db_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO prospeccao_eventos (
                    restaurante_id, leva_campanha, canal, status_funil,
                    mensagem_enviada, resposta_parceiro, payload_enriquecimento
                )
                VALUES (%s, %s, %s, %s, NULL, %s, %s)
                RETURNING id, criado_em;
                """,
                (
                    restaurante_id,
                    leva_campanha,
                    canal,
                    novo_status,
                    resposta_parceiro,
                    Jsonb({"transicao_manual": True}),
                ),
            )
            ev_id, criado_em = cur.fetchone()

            if novo_status == "ativado_comer_fora":
                cur.execute(
                    """
                    UPDATE restaurantes
                    SET status_adesao = 'adepto',
                        data_adesao_comer_fora = COALESCE(data_adesao_comer_fora, CURRENT_DATE),
                        updated_at = NOW()
                    WHERE id = %s;
                    """,
                    (restaurante_id,),
                )
                cur.execute(
                    """
                    UPDATE ml_qualificacao
                    SET faixa_prioridade = 'ja_adepto',
                        avaliado_em = NOW()
                    WHERE restaurante_id = %s;
                    """,
                    (restaurante_id,),
                )
        conn.commit()

    return {
        "evento_id": ev_id,
        "restaurante_id": restaurante_id,
        "novo_status": novo_status,
        "criado_em": criado_em.isoformat(),
    }
