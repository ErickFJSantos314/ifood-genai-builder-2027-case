"""Serviço integrado de CRM (WhatsApp Inbox, Funil Kanban, Lote e Caixa Geral/Minha Caixa)."""

from __future__ import annotations

import uuid
from datetime import datetime, timedelta, timezone
from typing import Any

from psycopg.types.json import Jsonb

from ml.pipeline import get_db_connection
from services.eligibility import evaluate_eligibility


CRM_OPERATORS = ["Marina Silva", "Rafael Costa", "Beatriz Mendes"]

TEMPLATES_HSM = [
    {
        "name": "comer_fora_convite_1a_leva",
        "label": "Convite 1ª Leva — Salão Completo",
        "category": "MARKETING",
        "allow_active": False,
        "body": (
            "Olá, equipe {{nome_fantasia}}! Identificamos alto potencial no seu salão em {{bairro}} ({{cidade}}) "
            "para o iFood Comer Fora. Converse com o Bagzinho (pode mandar texto, áudio ou foto do salão) "
            "para validar sua elegibilidade e gerar seu plano: https://comerfora.ifood.com.br/diagnostico?loja={{id}}"
        ),
    },
    {
        "name": "comer_fora_gradual_vales",
        "label": "Ativação Gradual — Proteção de Pico",
        "category": "UTILITY",
        "allow_active": False,
        "body": (
            "Olá, {{nome_fantasia}}! Preparamos um plano gradual do iFood Comer Fora para ocupar horários calmos "
            "em {{bairro}} sem concorrer com seu delivery. Fale com o Bagzinho por texto, áudio ou foto "
            "para iniciar seu diagnóstico: https://comerfora.ifood.com.br/diagnostico?loja={{id}}"
        ),
    },
    {
        "name": "comer_fora_reativacao_diagnostico",
        "label": "Reabertura 24h — Lembrete de Diagnóstico",
        "category": "UTILITY",
        "allow_active": True,
        "body": (
            "Oi, equipe {{nome_fantasia}}! Seu diagnóstico de elegibilidade do iFood Comer Fora em {{bairro}} "
            "continua disponível. Converse com o Bagzinho por texto, áudio ou foto para ativar sua loja: "
            "https://comerfora.ifood.com.br/diagnostico?loja={{id}}"
        ),
    },
    {
        "name": "comer_fora_implantacao_qr",
        "label": "Kit Salão & Giftback — Parceiro Ativo",
        "category": "UTILITY",
        "allow_active": True,
        "body": (
            "Olá, {{nome_fantasia}}! Seu display de mesa com QR Code e o consultor Bagzinho "
            "já estão liberados no Portal do Parceiro: https://comerfora.ifood.com.br/parceiro?loja={{id}}"
        ),
    },
]

TEMPLATES_BY_NAME = {t["name"]: t for t in TEMPLATES_HSM}

DDD_BY_PRACA = {
    "SP": "11",
    "CPS": "19",
    "BH": "31",
    "BSB": "61",
    "CWB": "41",
    "RJ": "21",
    "POA": "51",
    "REC": "81",
    "FOR": "85",
    "SSA": "71",
    "GYN": "62",
    "FLN": "48",
}


def _row_to_dict(cur, row) -> dict[str, Any]:
    cols = [d.name for d in cur.description]
    out: dict[str, Any] = {}
    for col, val in zip(cols, row):
        if hasattr(val, "__float__") and not isinstance(val, (bool, int, float)):
            out[col] = float(val)
        elif isinstance(val, datetime):
            out[col] = val.isoformat()
        else:
            out[col] = val
    return out


def _is_window_open(last_inbound_at: datetime | str | None) -> bool:
    if not last_inbound_at:
        return False
    if isinstance(last_inbound_at, str):
        dt = datetime.fromisoformat(last_inbound_at)
    else:
        dt = last_inbound_at
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return (datetime.now(timezone.utc) - dt) <= timedelta(hours=24)


def _render_template(template_name: str, rest: dict[str, Any]) -> str:
    tpl = TEMPLATES_BY_NAME.get(template_name) or TEMPLATES_HSM[0]
    text = tpl["body"]
    replacements = {
        "{{nome_fantasia}}": str(rest.get("nome_fantasia", "Parceiro")),
        "{{bairro}}": str(rest.get("bairro", "seu bairro")),
        "{{cidade}}": str(rest.get("cidade", "sua cidade")),
        "{{id}}": str(rest.get("id", rest.get("restaurante_id", ""))),
    }
    for k, v in replacements.items():
        text = text.replace(k, v)
    return text


def _synthetic_phone(rest_id: int, praca_codigo: str) -> str:
    ddd = DDD_BY_PRACA.get(praca_codigo, "11")
    return f"55{ddd}9{8200000 + (rest_id % 900000):07d}"


def get_crm_meta() -> dict[str, Any]:
    with get_db_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT id, slug, title, color_hex, stage_order FROM crm_kanban_stages ORDER BY stage_order ASC;"
            )
            stages = [_row_to_dict(cur, r) for r in cur.fetchall()]

            cur.execute(
                "SELECT id, shortcut, title, content, category FROM crm_canned_responses ORDER BY id ASC;"
            )
            canned = [_row_to_dict(cur, r) for r in cur.fetchall()]

    return {
        "stages": stages,
        "canned_responses": canned,
        "templates": TEMPLATES_HSM,
        "operators": CRM_OPERATORS,
    }


def list_crm_leads(
    box: str = "general",
    operator_name: str | None = None,
    unassigned_only: bool = False,
    search: str | None = None,
    stage: str | None = None,
    ticket_status: str | None = None,
) -> dict[str, Any]:
    clauses = ["1=1"]
    params: list[Any] = []

    if box == "mine" and operator_name:
        clauses.append("l.assigned_operator = %s")
        params.append(operator_name)
    elif box == "general" and unassigned_only:
        clauses.append("l.assigned_operator IS NULL")

    if search and search.strip():
        like = f"%{search.strip()}%"
        clauses.append(
            "(r.nome_fantasia ILIKE %s OR r.codigo_parceiro ILIKE %s OR p.cidade ILIKE %s OR l.telefone_whatsapp ILIKE %s OR l.tags::text ILIKE %s)"
        )
        params.extend([like, like, like, like, like])

    if stage:
        clauses.append("l.stage = %s")
        params.append(stage)

    if ticket_status:
        clauses.append("l.ticket_status = %s")
        params.append(ticket_status)

    where_sql = " AND ".join(clauses)

    with get_db_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                f"""
                SELECT
                    l.id AS lead_id,
                    l.restaurante_id,
                    l.telefone_whatsapp,
                    l.stage,
                    l.assigned_operator,
                    l.ticket_status,
                    l.unread_count,
                    l.tags,
                    l.notes,
                    l.last_message,
                    l.last_message_at,
                    l.last_inbound_at,
                    r.codigo_parceiro,
                    r.nome_fantasia,
                    r.bairro,
                    r.categoria_culinaria,
                    r.tipo_operacao,
                    r.status_adesao,
                    r.divulga_no_salao,
                    p.codigo AS praca_codigo,
                    p.cidade,
                    p.uf,
                    ml.score_fit,
                    ml.faixa_prioridade,
                    ml.risco_canibalizacao
                FROM crm_leads l
                JOIN restaurantes r ON r.id = l.restaurante_id
                JOIN pracas p ON p.id = r.praca_id
                LEFT JOIN ml_qualificacao ml ON ml.restaurante_id = r.id
                WHERE {where_sql}
                ORDER BY l.last_message_at DESC NULLS LAST, l.id DESC;
                """,
                params,
            )
            items = [_row_to_dict(cur, row) for row in cur.fetchall()]
            for item in items:
                item["window_24h_open"] = _is_window_open(item.get("last_inbound_at"))

            # Contadores para as caixas (Caixa Geral vs Minha Caixa)
            cur.execute(
                """
                SELECT
                    COUNT(*) AS total_geral,
                    COUNT(*) FILTER (WHERE assigned_operator IS NULL) AS total_sem_responsavel,
                    COUNT(*) FILTER (WHERE assigned_operator = %s) AS total_minha_caixa
                FROM crm_leads;
                """,
                (operator_name or "",),
            )
            c_row = cur.fetchone()

    return {
        "items": items,
        "counts": {
            "total_geral": int(c_row[0]),
            "total_sem_responsavel": int(c_row[1]),
            "total_minha_caixa": int(c_row[2]),
        },
    }


def get_lead_detail_and_messages(restaurante_id: int) -> dict[str, Any]:
    with get_db_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "UPDATE crm_leads SET unread_count = 0 WHERE restaurante_id = %s;",
                (restaurante_id,),
            )
            cur.execute(
                """
                SELECT
                    l.*,
                    r.codigo_parceiro,
                    r.nome_fantasia,
                    r.bairro,
                    r.categoria_culinaria,
                    r.tipo_operacao,
                    r.status_adesao,
                    r.capacidade_lugares,
                    p.codigo AS praca_codigo,
                    p.cidade,
                    p.uf,
                    ml.score_fit,
                    ml.faixa_prioridade,
                    ml.risco_canibalizacao
                FROM crm_leads l
                JOIN restaurantes r ON r.id = l.restaurante_id
                JOIN pracas p ON p.id = r.praca_id
                LEFT JOIN ml_qualificacao ml ON ml.restaurante_id = r.id
                WHERE l.restaurante_id = %s;
                """,
                (restaurante_id,),
            )
            lead_row = cur.fetchone()
            if not lead_row:
                raise ValueError(f"Lead CRM não encontrado para restaurante_id={restaurante_id}")
            lead = _row_to_dict(cur, lead_row)
            lead["window_24h_open"] = _is_window_open(lead.get("last_inbound_at"))

            cur.execute(
                """
                SELECT id, restaurante_id, direction, message_type, template_name,
                       content, status, operator_name, created_at
                FROM crm_messages
                WHERE restaurante_id = %s
                ORDER BY created_at ASC, id ASC;
                """,
                (restaurante_id,),
            )
            messages = [_row_to_dict(cur, r) for r in cur.fetchall()]
        conn.commit()

    return {"lead": lead, "messages": messages}


def send_crm_message(restaurante_id: int, text: str, operator_name: str) -> dict[str, Any]:
    clean_text = (text or "").strip()
    if not clean_text:
        raise ValueError("A mensagem não pode ficar vazia.")

    with get_db_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT last_inbound_at, assigned_operator FROM crm_leads WHERE restaurante_id = %s;",
                (restaurante_id,),
            )
            row = cur.fetchone()
            if not row:
                raise ValueError("Conversa não encontrada no CRM. Envie primeiro um Template HSM.")
            last_inbound_at, current_op = row
            if not _is_window_open(last_inbound_at):
                raise PermissionError(
                    "Janela de 24 horas encerrada pela regra da Meta. Selecione e envie um Template HSM aprovado para reabrir o atendimento."
                )

            next_op = current_op or operator_name
            cur.execute(
                """
                INSERT INTO crm_messages (
                    restaurante_id, direction, message_type, template_name,
                    content, status, operator_name
                )
                VALUES (%s, 'outbound', 'text', NULL, %s, 'read', %s)
                RETURNING id, created_at;
                """,
                (restaurante_id, clean_text, operator_name),
            )
            msg_id, created_at = cur.fetchone()

            cur.execute(
                """
                UPDATE crm_leads
                SET last_message = %s,
                    last_message_at = %s,
                    assigned_operator = %s,
                    ticket_status = CASE WHEN ticket_status = 'unassigned' THEN 'open' ELSE ticket_status END,
                    unread_count = 0,
                    updated_at = NOW()
                WHERE restaurante_id = %s;
                """,
                (clean_text, created_at, next_op, restaurante_id),
            )
        conn.commit()

    return {
        "id": msg_id,
        "restaurante_id": restaurante_id,
        "direction": "outbound",
        "message_type": "text",
        "content": clean_text,
        "operator_name": operator_name,
        "created_at": created_at.isoformat(),
    }


def _fetch_restaurant_eligibility_row(cur, restaurante_id: int) -> dict[str, Any] | None:
    cur.execute(
        """
        SELECT r.*, p.codigo AS praca_codigo, p.cidade, p.uf, p.status_rollout
        FROM restaurantes r
        JOIN pracas p ON p.id = r.praca_id
        WHERE r.id = %s;
        """,
        (restaurante_id,),
    )
    row = cur.fetchone()
    if not row:
        return None
    return _row_to_dict(cur, row)


def send_crm_template(
    restaurante_id: int,
    template_name: str,
    operator_name: str | None = None,
    assign_operator: bool = True,
) -> dict[str, Any]:
    tpl = TEMPLATES_BY_NAME.get(template_name)
    if not tpl:
        raise ValueError(f"Template HSM inválido: {template_name}")

    with get_db_connection() as conn:
        with conn.cursor() as cur:
            rest = _fetch_restaurant_eligibility_row(cur, restaurante_id)
            if not rest:
                raise ValueError(f"Restaurante id={restaurante_id} não encontrado.")

            eligibility = evaluate_eligibility(rest)
            if not eligibility["pode_prospectar_comer_fora"]:
                motivo = (
                    eligibility["alertas_operacionais"][0]["mensagem"]
                    if eligibility["alertas_operacionais"]
                    else f"Bloqueado por elegibilidade: {eligibility['status_elegibilidade']}"
                )
                return {
                    "sent": False,
                    "restaurante_id": restaurante_id,
                    "nome_fantasia": rest["nome_fantasia"],
                    "codigo_parceiro": rest["codigo_parceiro"],
                    "motivo_bloqueio": motivo,
                }

            if rest["status_adesao"] == "adepto" and not tpl["allow_active"]:
                return {
                    "sent": False,
                    "restaurante_id": restaurante_id,
                    "nome_fantasia": rest["nome_fantasia"],
                    "codigo_parceiro": rest["codigo_parceiro"],
                    "motivo_bloqueio": "Loja já ativa no Comer Fora. Use o template 'Kit Salão & Giftback'.",
                }

            rendered = _render_template(template_name, rest)
            phone = _synthetic_phone(restaurante_id, rest["praca_codigo"])
            op_assigned = operator_name if assign_operator and operator_name else None
            ticket_st = "open" if op_assigned else "unassigned"

            cur.execute(
                """
                INSERT INTO crm_leads (
                    restaurante_id, telefone_whatsapp, stage, assigned_operator,
                    ticket_status, unread_count, last_message, last_message_at
                )
                VALUES (%s, %s, 'Convite Enviado', %s, %s, 0, %s, NOW())
                ON CONFLICT (restaurante_id) DO UPDATE SET
                    last_message = EXCLUDED.last_message,
                    last_message_at = NOW(),
                    assigned_operator = COALESCE(crm_leads.assigned_operator, EXCLUDED.assigned_operator),
                    ticket_status = CASE
                        WHEN crm_leads.assigned_operator IS NULL AND EXCLUDED.assigned_operator IS NOT NULL THEN 'open'
                        ELSE crm_leads.ticket_status
                    END,
                    updated_at = NOW();
                """,
                (restaurante_id, phone, op_assigned, ticket_st, rendered),
            )

            cur.execute(
                """
                INSERT INTO crm_messages (
                    restaurante_id, direction, message_type, template_name,
                    content, status, operator_name
                )
                VALUES (%s, 'outbound', 'template', %s, %s, 'delivered', %s)
                RETURNING id, created_at;
                """,
                (restaurante_id, template_name, rendered, operator_name or "Sistema Expansão"),
            )
            msg_id, created_at = cur.fetchone()

            wamid = f"wamid.HBgM5511{uuid.uuid4().hex[:14].upper()}"
            cur.execute(
                """
                INSERT INTO prospeccao_eventos (
                    restaurante_id, leva_campanha, canal, status_funil,
                    mensagem_enviada, payload_enriquecimento
                )
                VALUES (%s, 'Disparo_CRM_HSM', 'whatsapp_api', 'convite_enviado', %s, %s);
                """,
                (
                    restaurante_id,
                    rendered,
                    Jsonb({"template_name": template_name, "wamid": wamid, "operator": operator_name}),
                ),
            )
        conn.commit()

    return {
        "sent": True,
        "message_id": msg_id,
        "wamid": wamid,
        "restaurante_id": restaurante_id,
        "nome_fantasia": rest["nome_fantasia"],
        "codigo_parceiro": rest["codigo_parceiro"],
        "content": rendered,
        "created_at": created_at.isoformat(),
    }


def dispatch_batch_whatsapp(
    restaurante_ids: list[int],
    template_name: str,
    delay_seconds: float,
    assign_to: str,
    operator_name: str,
) -> dict[str, Any]:
    unique_ids = list(dict.fromkeys(int(x) for x in restaurante_ids))
    if not unique_ids:
        raise ValueError("Selecione ao menos um restaurante para o disparo em lote.")
    if len(unique_ids) > 200:
        raise ValueError("Limite de segurança: máximo de 200 estabelecimentos por lote.")

    assign_op = operator_name if assign_to == "mine" else None
    results: list[dict[str, Any]] = []
    sent_count = 0
    blocked_count = 0

    for rid in unique_ids:
        res = send_crm_template(
            restaurante_id=rid,
            template_name=template_name,
            operator_name=assign_op or operator_name,
            assign_operator=(assign_to == "mine"),
        )
        if res["sent"]:
            sent_count += 1
        else:
            blocked_count += 1
        results.append(res)

    return {
        "total": len(unique_ids),
        "sent_count": sent_count,
        "blocked_count": blocked_count,
        "template_name": template_name,
        "delay_seconds": delay_seconds,
        "assign_to": assign_to,
        "results": results,
    }


def update_crm_lead(
    restaurante_id: int,
    stage: str | None = None,
    assigned_operator: str | None = "__KEEP__",
    ticket_status: str | None = None,
    tags: list[str] | None = None,
    notes: str | None = None,
) -> dict[str, Any]:
    with get_db_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT id FROM crm_leads WHERE restaurante_id = %s;", (restaurante_id,))
            exists = cur.fetchone() is not None
            if not exists:
                rest = _fetch_restaurant_eligibility_row(cur, restaurante_id)
                if not rest:
                    raise ValueError(f"Restaurante id={restaurante_id} não encontrado.")
                phone = _synthetic_phone(restaurante_id, rest["praca_codigo"])
                cur.execute(
                    """
                    INSERT INTO crm_leads (
                        restaurante_id, telefone_whatsapp, stage, ticket_status,
                        last_message, last_message_at
                    )
                    VALUES (%s, %s, 'Convite Enviado', 'unassigned', 'Ficha aberta no CRM', NOW());
                    """,
                    (restaurante_id, phone),
                )

            updates: list[str] = ["updated_at = NOW()"]
            params: list[Any] = []
            if stage is not None:
                updates.append("stage = %s")
                params.append(stage)
            if assigned_operator != "__KEEP__":
                updates.append("assigned_operator = %s")
                params.append(assigned_operator if assigned_operator else None)
                if assigned_operator and ticket_status is None:
                    updates.append("ticket_status = CASE WHEN ticket_status = 'unassigned' THEN 'open' ELSE ticket_status END")
            if ticket_status is not None:
                updates.append("ticket_status = %s")
                params.append(ticket_status)
            if tags is not None:
                updates.append("tags = %s")
                params.append(Jsonb(tags))
            if notes is not None:
                updates.append("notes = %s")
                params.append(notes)

            params.append(restaurante_id)
            cur.execute(
                f"UPDATE crm_leads SET {', '.join(updates)} WHERE restaurante_id = %s RETURNING *;",
                params,
            )
            lead_dict = _row_to_dict(cur, cur.fetchone())
            lead_dict["window_24h_open"] = _is_window_open(lead_dict.get("last_inbound_at"))

            if stage == "Ativo no Comer Fora":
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
                    "UPDATE ml_qualificacao SET faixa_prioridade = 'ja_adepto', avaliado_em = NOW() WHERE restaurante_id = %s;",
                    (restaurante_id,),
                )
        conn.commit()

    return lead_dict
