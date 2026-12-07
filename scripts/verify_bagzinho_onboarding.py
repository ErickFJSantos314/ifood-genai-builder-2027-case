"""Testes automatizados para Onboarding Dual (Formulário Manual vs. Bagzinho PLN) e Assets."""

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
    return OPENER.open(req, timeout=30)


def get_json(path: str):
    with req_raw("GET", path) as resp:
        assert resp.status == 200
        return json.loads(resp.read().decode("utf-8"))


def post_json(path: str, payload: dict):
    with req_raw("POST", path, payload) as resp:
        assert resp.status == 200
        return json.loads(resp.read().decode("utf-8"))


def main() -> None:
    print("1/6 Testando assets oficiais (/bagzinho.jpg e /favicon.svg)...")
    with req_raw("GET", "/bagzinho.jpg") as r_img:
        assert r_img.status == 200
        img_bytes = r_img.read()
        assert len(img_bytes) > 10000
    with req_raw("GET", "/favicon.svg") as r_fav:
        assert r_fav.status == 200
        fav_svg = r_fav.read().decode("utf-8")
        assert 'viewBox="0 0 64 64"' in fav_svg and 'y="19.5"' in fav_svg
    print(f" OK -> /bagzinho.jpg ({len(img_bytes)} bytes) e /favicon.svg servidos corretamente.")

    print("\n2/6 Testando templates WhatsApp com fluxo único para /diagnostico?loja= (sem formulário)...")
    meta = get_json("/api/crm/meta")
    invite_tpl = next(t for t in meta["templates"] if t["name"] == "comer_fora_convite_1a_leva")
    assert "/diagnostico?loja=" in invite_tpl["body"]
    assert "modo=formulario" not in invite_tpl["body"]
    print(" OK -> Templates de convite direcionam diretamente ao Bagzinho em /diagnostico.")

    with get_db_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT restaurante_id
                FROM vw_painel_interno_resumo
                WHERE faixa_prioridade = '1a_leva'
                ORDER BY score_fit DESC
                LIMIT 1;
                """
            )
            sample_id = int(cur.fetchone()[0])

    print(f"\n3/6 Testando Formulário Manual (/onboarding/form) para restaurante id={sample_id}...")
    form_payload = {
        "formato_atendimento": "salao_e_delivery",
        "capacidade_lugares": 48,
        "endereco_e_fachada_confirmados": True,
        "movimento_pico_noturno": "intenso",
        "proteger_pico_delivery": True,
        "capacidade_alocada_pct": 30,
        "persist_changes": False,
    }
    res_form = post_json(f"/api/restaurantes/{sample_id}/onboarding/form", form_payload)
    assert res_form["canal_origem"] == "formulario"
    assert res_form["answers_aplicadas"]["capacidade_lugares"] == 48
    print(
        f" OK -> Formulário: status={res_form['eligibility']['status_elegibilidade']}, "
        f"score={res_form['revalidacao']['score_fit']}, "
        f"receita=R$ {res_form['simulacao']['receita_incremental_mensal_brl']}"
    )

    print("\n4/6 Testando conversa multi-turno com o Bagzinho (/bagzinho/chat) com linguagem natural equivalente...")
    c0 = post_json(f"/api/restaurantes/{sample_id}/bagzinho/chat", {"persist_on_complete": False})
    assert c0["completed"] is False and "Bagzinho" in c0["reply"]

    turns = [
        "Temos salão presencial com mesas e delivery também",
        "São 12 mesas de 4 lugares aqui na casa",
        "Sim, o endereço e a fachada com placa estão confirmados",
        "À noite lota bastante, queremos proteger o pico do delivery",
        "Vamos liberar 30% das mesas inicialmente",
    ]
    state = c0["state"]
    final_chat = None
    for t in turns:
        resp = post_json(
            f"/api/restaurantes/{sample_id}/bagzinho/chat",
            {"message": t, "state": state, "persist_on_complete": False},
        )
        state = resp["state"]
        final_chat = resp

    assert final_chat is not None and final_chat["completed"] is True
    res_bag = final_chat["diagnosis_result"]
    assert res_bag is not None and res_bag["canal_origem"] == "bagzinho"

    assert res_bag["eligibility"]["status_elegibilidade"] == res_form["eligibility"]["status_elegibilidade"]
    assert res_bag["revalidacao"]["score_fit"] == res_form["revalidacao"]["score_fit"]
    assert (
        res_bag["simulacao"]["receita_incremental_mensal_brl"]
        == res_form["simulacao"]["receita_incremental_mensal_brl"]
    )
    assert (
        res_bag["simulacao"]["atendimentos_presenciais_mes"]
        == res_form["simulacao"]["atendimentos_presenciais_mes"]
    )
    print(" OK -> Equivalência exata confirmada: Formulário Manual e Bagzinho PLN retornaram o mesmo resultado!")

    print("\n5/6 Testando detecção imediata de Cozinha Exclusiva Delivery via Bagzinho PLN...")
    dk_chat = post_json(
        f"/api/restaurantes/{sample_id}/bagzinho/chat",
        {
            "message": "Não temos salão, somos cozinha fechada só para delivery",
            "state": c0["state"],
            "persist_on_complete": False,
        },
    )
    assert dk_chat["completed"] is True
    assert dk_chat["diagnosis_result"]["eligibility"]["status_elegibilidade"] == "nao_elegivel_dark_kitchen"
    print(" OK -> Cozinha exclusiva delivery identificada em 1 turno sem perguntas desnecessárias.")

    print("\n6/6 Testando dúvida aberta pós-diagnóstico com o Bagzinho...")
    faq_chat = post_json(
        f"/api/restaurantes/{sample_id}/bagzinho/chat",
        {
            "message": "Como funciona o Giftback sem atrapalhar meu pico?",
            "state": final_chat["state"],
            "persist_on_complete": False,
        },
    )
    assert faq_chat["completed"] is True
    assert "Giftback" in faq_chat["reply"] or "check-in" in faq_chat["reply"]
    print(" OK -> Dúvida pós-diagnóstico respondida com contexto da loja!")
    print("\nTodos os 6 testes do Onboarding Dual + Bagzinho passaram!")


if __name__ == "__main__":
    main()
