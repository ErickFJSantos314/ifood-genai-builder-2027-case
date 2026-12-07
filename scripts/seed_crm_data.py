"""Popula estágios Kanban, respostas rápidas e conversas iniciais do CRM (100% sintético)."""

from __future__ import annotations

import argparse
import random
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

from psycopg.types.json import Jsonb

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from ml.pipeline import get_db_connection


SEED = 2027

STAGES = [
    ("convite_enviado", "Convite Enviado", "#52525B", 1),
    ("em_diagnostico", "Em Diagnóstico", "#0284C7", 2),
    ("proposta_termos", "Proposta & Termos", "#D97706", 3),
    ("ativo_comer_fora", "Ativo no Comer Fora", "#059669", 4),
    ("convite_recusado", "Convite Recusado", "#DC2626", 5),
]

CANNED_RESPONSES = [
    (
        "/boasvindas",
        "Boas-vindas e Diagnóstico",
        "Olá! Sou da equipe de Expansão do iFood Comer Fora. Já liberamos o diagnóstico personalizado da sua loja com projeção de visitas e horários recomendados.",
        "Prospecção",
    ),
    (
        "/protecaopico",
        "Proteção de Pico Delivery",
        "Para proteger sua cozinha nos picos de entrega (19h–21h30), configuramos o Comer Fora apenas para as janelas mais tranquilas da tarde e início da noite.",
        "Operação",
    ),
    (
        "/janelavale",
        "Ocupação de Janela Ociosa",
        "Identificamos ociosidade de salão entre 14h30 e 18h00 na sua região. Um benefício exclusivo nesse horário gera faturamento novo sem sobrecarregar o jantar.",
        "Estratégia",
    ),
    (
        "/qrcode",
        "Kit Display QR Code de Mesa",
        "Você já pode gerar o Display de Mesa com QR Code direto no Portal do Parceiro na aba 'Salão & Giftback' para captar clientes que já frequentam a casa.",
        "Ativação",
    ),
    (
        "/giftback",
        "Campanha de Retorno Giftback",
        "Sugerimos iniciar com 10% de Giftback válido de terça a quinta-feira para converter clientes fiéis do delivery em visitas presenciais recorrentes.",
        "Fidelização",
    ),
    (
        "/fechamento",
        "Próximos Passos de Ativação",
        "Excelente! Vou concluir a habilitação do módulo presencial no seu Portal do Parceiro agora e acompanhar os primeiros 14 dias de operação com você.",
        "Fechamento",
    ),
]

OPERATORS = ["Marina Silva", "Rafael Costa", "Beatriz Mendes"]

DDD_BY_PRACA = {
    "SP": "11",
    "CPS": "19",
    "BH": "31",
    "BSB": "61",
    "CWB": "41",
    "RJ": "21",
    "POA": "51",
    "REC": "81",
}


def main() -> None:
    parser = argparse.ArgumentParser(description="Popula dados iniciais do CRM Comer Fora.")
    parser.add_argument("--reset", action="store_true", help="Limpa tabelas crm_* antes de popular.")
    args = parser.parse_args()

    rng = random.Random(SEED)

    with get_db_connection() as conn:
        with conn.cursor() as cur:
            if args.reset:
                cur.execute(
                    "TRUNCATE TABLE crm_messages, crm_leads, crm_canned_responses, crm_kanban_stages RESTART IDENTITY CASCADE;"
                )

            # 1) Etapas do Kanban (remove etapas antigas e padroniza operação real)
            cur.execute("DELETE FROM crm_kanban_stages;")
            cur.executemany(
                """
                INSERT INTO crm_kanban_stages (slug, title, color_hex, stage_order)
                VALUES (%s, %s, %s, %s)
                ON CONFLICT (slug) DO UPDATE SET
                    title = EXCLUDED.title,
                    color_hex = EXCLUDED.color_hex,
                    stage_order = EXCLUDED.stage_order;
                """,
                STAGES,
            )

            # Migra leads existentes para os títulos operacionais atualizados
            stage_migration = [
                ("Convite Enviado", "Contato Inicial"),
                ("Em Diagnóstico", "Qualificado"),
                ("Proposta & Termos", "Em Negociação"),
                ("Ativo no Comer Fora", "Ativado Comer Fora"),
                ("Convite Recusado", "Perdido"),
            ]
            for new_stage, old_stage in stage_migration:
                cur.execute("UPDATE crm_leads SET stage = %s WHERE stage = %s;", (new_stage, old_stage))

            # 2) Respostas rápidas
            cur.executemany(
                """
                INSERT INTO crm_canned_responses (shortcut, title, content, category)
                VALUES (%s, %s, %s, %s)
                ON CONFLICT (shortcut) DO UPDATE SET
                    title = EXCLUDED.title,
                    content = EXCLUDED.content,
                    category = EXCLUDED.category;
                """,
                CANNED_RESPONSES,
            )

            cur.execute("SELECT COUNT(*) FROM crm_leads;")
            existing_leads = int(cur.fetchone()[0])
            if existing_leads > 0 and not args.reset:
                # Atualiza mensagens de convite existentes para fluxo único pré-conta do Bagzinho (/diagnostico)
                cur.execute(
                    """
                    UPDATE crm_messages m
                    SET content = CONCAT(
                        'Olá, equipe ', r.nome_fantasia, '! Identificamos alto potencial no seu salão em ',
                        r.bairro, ' para o iFood Comer Fora. Converse com o Bagzinho (texto, áudio ou foto do salão) ',
                        'para validar sua elegibilidade e liberar seu plano: https://comerfora.ifood.com.br/diagnostico?loja=', m.restaurante_id
                    )
                    FROM restaurantes r
                    WHERE m.restaurante_id = r.id
                      AND m.direction = 'outbound'
                      AND m.message_type = 'template'
                      AND (m.content NOT LIKE '%/diagnostico?loja=%' OR m.content LIKE '%modo=formulario%');
                    """
                )
                cur.execute(
                    """
                    UPDATE crm_leads l
                    SET last_message = (
                        SELECT m.content
                        FROM crm_messages m
                        WHERE m.restaurante_id = l.restaurante_id
                        ORDER BY m.created_at DESC, m.id DESC
                        LIMIT 1
                    )
                    WHERE EXISTS (SELECT 1 FROM crm_messages m WHERE m.restaurante_id = l.restaurante_id);
                    """
                )
                conn.commit()
                print(f"CRM já possui {existing_leads} leads. Mensagens de convite atualizadas para /diagnostico?loja=. Use --reset para recriar.")
                return

            # 3) Selecionar 48 restaurantes elegíveis (1a_leva, levas_seguintes e adeptos sem divulgação)
            cur.execute(
                """
                SELECT restaurante_id, codigo_parceiro, nome_fantasia, praca_codigo, bairro,
                       faixa_prioridade, risco_canibalizacao, ociosidade_janela_vales_pct,
                       sobrecarga_pico_pct, status_adesao, divulga_no_salao
                FROM vw_painel_interno_resumo
                WHERE is_dark_kitchen = FALSE
                  AND possui_espaco_fisico = TRUE
                  AND status_rollout IN ('ativa', 'em_expansao')
                  AND (faixa_prioridade IN ('1a_leva', 'levas_seguintes') OR (status_adesao = 'adepto' AND divulga_no_salao = FALSE))
                ORDER BY
                    CASE faixa_prioridade WHEN '1a_leva' THEN 1 WHEN 'levas_seguintes' THEN 2 ELSE 3 END,
                    score_fit DESC
                LIMIT 48;
                """
            )
            rows = cur.fetchall()

            now = datetime.now(timezone.utc)
            leads_created = 0
            msgs_created = 0

            for idx, r in enumerate(rows):
                (
                    rid, cod, nome, praca_cod, bairro, faixa, risco,
                    ociosidade, sobrecarga, status_adesao, divulga_salao,
                ) = r
                ddd = DDD_BY_PRACA.get(praca_cod, "11")
                phone = f"55{ddd}9{8100000 + idx:07d}"

                # Distribuição realista entre Caixa Geral (None) e os 3 atendentes
                if idx % 4 == 0:
                    operator = None
                    ticket_status = "unassigned"
                else:
                    operator = OPERATORS[idx % len(OPERATORS)]
                    ticket_status = "open"

                if status_adesao == "adepto":
                    stage = "Ativo no Comer Fora" if idx % 3 == 0 else "Proposta & Termos"
                elif faixa == "1a_leva":
                    stage = rng.choice(["Convite Enviado", "Em Diagnóstico", "Proposta & Termos"])
                else:
                    stage = rng.choice(["Convite Enviado", "Em Diagnóstico", "Convite Recusado"])

                if stage in ("Ativo no Comer Fora", "Convite Recusado"):
                    ticket_status = "resolved"

                tags = []
                if faixa == "1a_leva":
                    tags.append("1ª Leva")
                if risco == "alto":
                    tags.append("Proteção de Pico")
                if status_adesao == "adepto" and not divulga_salao:
                    tags.append("Kit QR Salão")
                if idx % 5 == 0:
                    tags.append("Decisor Confirmado")

                notes = ""
                if risco == "alto":
                    notes = f"Sobrecarga noturna ({sobrecarga:.0f}%). Reforçar ativação somente nas janelas de vale ({ociosidade:.0f}% ociosas)."
                elif status_adesao == "adepto" and not divulga_salao:
                    notes = "Loja já ativa no Comer Fora, porém sem QR Code visível nas mesas. Enviar arte do display."
                elif stage == "Proposta & Termos":
                    notes = f"Gerente avaliou projeção de visitas em {bairro}. Retorno previsto nesta semana."

                # Metade com janela 24h ABERTA (inbound recente), metade FECHADA (>24h ou só template)
                window_open = (idx % 2 == 0)
                messages_for_lead = []

                if window_open:
                    t_out = now - timedelta(hours=rng.randint(4, 20))
                    t_in = t_out + timedelta(minutes=rng.randint(12, 95))
                    msg1 = (
                        f"Olá, equipe {nome}! Identificamos alto potencial no seu salão em {bairro} "
                        f"para o iFood Comer Fora. Converse com o Bagzinho (texto, áudio ou foto do salão) "
                        f"para validar sua elegibilidade: https://comerfora.ifood.com.br/diagnostico?loja={rid}"
                    )
                    reply_options = [
                        "Olá! Temos interesse sim, como funciona sem atrapalhar nosso delivery à noite?",
                        "Bom dia! Recebi o link e queria entender a parte do Giftback e das mesas.",
                        "Oi! Qual seria a capacidade recomendada para começarmos nas tardes?",
                        "Olá, já abrimos o diagnóstico aqui. Pode explicar a configuração do horário?",
                    ]
                    msg2 = reply_options[idx % len(reply_options)]
                    messages_for_lead.append(("outbound", "template", "comer_fora_convite_1a_leva", msg1, "read", operator or "Sistema Expansão", t_out))
                    messages_for_lead.append(("inbound", "text", None, msg2, "read", None, t_in))
                    last_msg = msg2
                    last_at = t_in
                    last_inbound = t_in
                    unread = 1 if (operator is None or idx % 6 == 0) else 0
                else:
                    hours_ago = rng.randint(28, 96)
                    t_out = now - timedelta(hours=hours_ago)
                    msg1 = (
                        f"Olá, equipe {nome}! Preparamos um diagnóstico do iFood Comer Fora para sua unidade em {bairro}. "
                        f"Converse com o Bagzinho por texto, áudio ou foto: https://comerfora.ifood.com.br/diagnostico?loja={rid}"
                    )
                    messages_for_lead.append(("outbound", "template", "comer_fora_convite_1a_leva", msg1, "delivered", operator or "Sistema Expansão", t_out))
                    last_msg = msg1
                    last_at = t_out
                    last_inbound = (now - timedelta(hours=hours_ago + 6)) if idx % 3 == 0 else None
                    unread = 0

                cur.execute(
                    """
                    INSERT INTO crm_leads (
                        restaurante_id, telefone_whatsapp, stage, assigned_operator,
                        ticket_status, unread_count, tags, notes,
                        last_message, last_message_at, last_inbound_at
                    )
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s);
                    """,
                    (
                        rid, phone, stage, operator, ticket_status,
                        unread, Jsonb(tags), notes, last_msg, last_at, last_inbound,
                    ),
                )
                leads_created += 1

                for direction, mtype, tname, content, st, op_name, c_at in messages_for_lead:
                    cur.execute(
                        """
                        INSERT INTO crm_messages (
                            restaurante_id, direction, message_type, template_name,
                            content, status, operator_name, created_at
                        )
                        VALUES (%s, %s, %s, %s, %s, %s, %s, %s);
                        """,
                        (rid, direction, mtype, tname, content, st, op_name, c_at),
                    )
                    msgs_created += 1

        conn.commit()

    print(f"Seed CRM concluído: {len(STAGES)} estágios, {len(CANNED_RESPONSES)} respostas rápidas, {leads_created} leads e {msgs_created} mensagens.")


if __name__ == "__main__":
    main()
