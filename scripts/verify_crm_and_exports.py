"""Validação ponta a ponta do CRM (Inbox 24h, Kanban, Caixa Geral/Minha Caixa, Lote e PDF/CSV)."""

from __future__ import annotations

import json
import sys
import urllib.error
import urllib.request
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from ml.pipeline import get_db_connection


BASE = "http://127.0.0.1:8080"
OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))


def req_raw(method: str, path: str, payload: dict | None = None):
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    headers = {"Content-Type": "application/json"} if payload is not None else {}
    req = urllib.request.Request(f"{BASE}{path}", data=data, headers=headers, method=method)
    return OPENER.open(req, timeout=25)


def get_json(path: str):
    with req_raw("GET", path) as resp:
        assert resp.status == 200
        return json.loads(resp.read().decode("utf-8"))


def post_json(path: str, payload: dict):
    with req_raw("POST", path, payload) as resp:
        assert resp.status == 200
        return json.loads(resp.read().decode("utf-8"))


def patch_json(path: str, payload: dict):
    with req_raw("PATCH", path, payload) as resp:
        assert resp.status == 200
        return json.loads(resp.read().decode("utf-8"))


def main() -> None:
    print("1/6 Testando exportação CSV e PDF com filtros...")
    with req_raw("GET", "/api/restaurantes/export.csv?faixa_prioridade=1a_leva") as r_csv:
        assert r_csv.status == 200
        csv_bytes = r_csv.read()
        csv_text = csv_bytes.decode("utf-8-sig")
        lines = [l for l in csv_text.splitlines() if l.strip()]
        assert len(lines) > 100 and "Restaurante" in lines[0]
    with req_raw("GET", "/api/restaurantes/export.pdf?faixa_prioridade=1a_leva") as r_pdf:
        assert r_pdf.status == 200
        pdf_bytes = r_pdf.read()
        assert pdf_bytes.startswith(b"%PDF-1.") and len(pdf_bytes) > 2000
    print(f" OK -> CSV ({len(lines)} linhas) e PDF ({len(pdf_bytes)} bytes) gerados com sucesso.")

    print("\n2/6 Testando Caixa Geral vs Minha Caixa...")
    geral = get_json("/api/crm/leads?box=general&operator_name=Marina%20Silva")
    minha = get_json("/api/crm/leads?box=mine&operator_name=Marina%20Silva")
    assert geral["counts"]["total_geral"] >= 48
    assert minha["counts"]["total_minha_caixa"] > 0
    assert all(l["assigned_operator"] == "Marina Silva" for l in minha["items"])
    print(
        f" OK -> Caixa Geral={geral['counts']['total_geral']} | "
        f"Sem dono={geral['counts']['total_sem_responsavel']} | "
        f"Minha Caixa (Marina)={minha['counts']['total_minha_caixa']}"
    )

    print("\n3/6 Testando regra da Janela de 24h (bloqueio de texto livre + liberação com Template HSM)...")
    closed_lead = next(l for l in geral["items"] if not l["window_24h_open"])
    open_lead = next(l for l in geral["items"] if l["window_24h_open"])

    blocked_400 = False
    try:
        post_json(
            f"/api/crm/leads/{closed_lead['restaurante_id']}/send-text",
            {"text": "Tentativa fora da janela", "operator_name": "Marina Silva"},
        )
    except urllib.error.HTTPError as err:
        assert err.code == 400
        blocked_400 = True
    assert blocked_400, "Deveria bloquear texto livre quando janela 24h está fechada!"

    # Envio na janela aberta (depois limpamos a mensagem de teste)
    msg_open = post_json(
        f"/api/crm/leads/{open_lead['restaurante_id']}/send-text",
        {"text": "[TESTE_CRM_OPEN_WINDOW] Confirmação rápida", "operator_name": "Marina Silva"},
    )
    assert msg_open["id"] > 0
    print(" OK -> Janela fechada bloqueou (HTTP 400) e janela aberta enviou (HTTP 200).")

    print("\n4/6 Testando Observações e movimentação de Kanban (PATCH /api/crm/leads/{id})...")
    prev_stage = open_lead["stage"]
    prev_notes = open_lead["notes"]
    prev_operator = open_lead["assigned_operator"]
    patched = patch_json(
        f"/api/crm/leads/{open_lead['restaurante_id']}",
        {"stage": "Proposta & Termos", "notes": "Nota de teste integrada"},
    )
    assert patched["stage"] == "Proposta & Termos" and patched["notes"] == "Nota de teste integrada"
    # Restaurar estado original do lead de teste
    patch_json(
        f"/api/crm/leads/{open_lead['restaurante_id']}",
        {"stage": prev_stage, "notes": prev_notes, "assigned_operator": prev_operator or ""},
    )
    print(" OK -> Observações e etapa Kanban atualizadas e restauradas.")

    print("\n5/6 Testando Disparo em Lote (1a_leva + Dark Kitchen barrada)...")
    with get_db_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT restaurante_id FROM vw_painel_interno_resumo WHERE faixa_prioridade = '1a_leva' ORDER BY score_fit DESC LIMIT 1;"
            )
            fw_id = int(cur.fetchone()[0])
            cur.execute(
                "SELECT restaurante_id FROM vw_painel_interno_resumo WHERE is_dark_kitchen = TRUE ORDER BY pedidos_delivery_mes DESC LIMIT 1;"
            )
            dk_id = int(cur.fetchone()[0])

    batch_res = post_json(
        "/api/crm/batch-dispatch",
        {
            "restaurante_ids": [fw_id, dk_id],
            "template_name": "comer_fora_convite_1a_leva",
            "delay_seconds": 1.5,
            "assign_to": "mine",
            "operator_name": "Marina Silva",
        },
    )
    assert batch_res["total"] == 2
    assert batch_res["sent_count"] == 1 and batch_res["blocked_count"] == 1
    print(f" OK -> Lote: {batch_res['sent_count']} enviado, {batch_res['blocked_count']} barrado (Dark Kitchen).")

    print("\n6/6 Limpando rastros de teste no Cloud SQL...")
    with get_db_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("DELETE FROM crm_messages WHERE id = %s OR content LIKE '[TESTE_CRM_OPEN_WINDOW]%%';", (msg_open["id"],))
            cur.execute(
                "DELETE FROM crm_messages WHERE restaurante_id = %s AND created_at > NOW() - INTERVAL '2 minutes' AND content LIKE %s;",
                (fw_id, "%Identificamos alto potencial no seu salão%"),
            )
            cur.execute(
                "DELETE FROM prospeccao_eventos WHERE leva_campanha = 'Disparo_CRM_HSM' AND restaurante_id = %s;",
                (fw_id,),
            )
            cur.execute(
                """
                UPDATE crm_leads l
                SET
                    last_message = COALESCE(
                        (
                            SELECT m.content
                            FROM crm_messages m
                            WHERE m.restaurante_id = l.restaurante_id
                            ORDER BY m.created_at DESC, m.id DESC
                            LIMIT 1
                        ),
                        ''
                    ),
                    last_message_at = (
                        SELECT m.created_at
                        FROM crm_messages m
                        WHERE m.restaurante_id = l.restaurante_id
                        ORDER BY m.created_at DESC, m.id DESC
                        LIMIT 1
                    )
                WHERE l.restaurante_id IN (%s, %s)
                   OR l.last_message LIKE '[TESTE_CRM_OPEN_WINDOW]%%';
                """,
                (open_lead["restaurante_id"], fw_id),
            )
        conn.commit()
    print(" OK -> Todos os 6 testes do CRM, Lote e Exportação passaram!")


if __name__ == "__main__":
    main()
