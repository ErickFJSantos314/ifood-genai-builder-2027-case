"""Testes end-to-end para a Aba 3.4 (Plano de Implantação Visual e Guiado) contra Cloud SQL."""

from __future__ import annotations

import json
import sys
import urllib.request
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from ml.pipeline import get_db_connection

BASE = "http://127.0.0.1:8080"
OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))


def get_json(path: str):
    req = urllib.request.Request(f"{BASE}{path}", method="GET")
    with OPENER.open(req, timeout=30) as resp:
        assert resp.status == 200
        return json.loads(resp.read().decode("utf-8"))


def post_json(path: str, payload: dict):
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        f"{BASE}{path}",
        data=data,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with OPENER.open(req, timeout=30) as resp:
        assert resp.status == 200
        return json.loads(resp.read().decode("utf-8"))


def main() -> None:
    print("1/4 Testando enriquecimento visual do playbook nos 5 perfis operacionais...")
    presets = get_json("/api/demo-presets")["presets"]
    assert len(presets) >= 4
    for p in presets:
        rid = p["restaurante_id"]
        detail = get_json(f"/api/restaurantes/{rid}")
        plano = detail["restaurante"].get("plano_operacao")
        if plano:
            pb = plano["playbook_ativo"]
            assert isinstance(pb.get("fases_macro"), list) and len(pb["fases_macro"]) == 4, (
                f"Esperava 4 fases_macro em {p['preset_key']}"
            )
            assert len(pb.get("checklist", [])) >= 4
            for st in pb["checklist"]:
                assert st.get("por_que_importa"), f"Sem por_que_importa em {p['preset_key']}"
                assert st.get("criterio_pronto"), f"Sem criterio_pronto em {p['preset_key']}"
                assert isinstance(st.get("passo_a_passo"), list) and len(st["passo_a_passo"]) >= 3
                assert st.get("dica_ouro"), f"Sem dica_ouro em {p['preset_key']}"
        # Também valida geração determinística via POST simulado no perfil Dark Kitchen
        if p["preset_key"] == "dark_kitchen_alto_volume":
            pb_dk = plano["playbook_ativo"] if plano else post_json(f"/api/restaurantes/{rid}/plan", {"use_ai": False})["playbook_ativo"]
            assert "salão" in pb_dk["diretriz_anti_canibalizacao"].lower() or "delivery" in pb_dk["diretriz_anti_canibalizacao"].lower()
    print(f" OK -> {len(presets)} perfis operacionais validados com 4 fases, descrições e passo a passo.")

    print("\n2/4 Testando persistência de marcação/desmarcação de etapas em planos_operacao_cliente...")
    sample_id = presets[0]["restaurante_id"]
    before_detail = get_json(f"/api/restaurantes/{sample_id}")
    plano_antes = before_detail["restaurante"].get("plano_operacao")
    checklist_antes = {
        it["id"]: bool(it.get("concluido", False))
        for it in (plano_antes.get("playbook_ativo", {}).get("checklist", []) if plano_antes else [])
    }

    try:
        p0 = post_json(f"/api/restaurantes/{sample_id}/plan", {"use_ai": False})
        steps = p0["playbook_ativo"]["checklist"]
        assert len(steps) == 4

        # Marca 2 de 4 etapas -> 50%
        p_half = post_json(
            f"/api/restaurantes/{sample_id}/plan",
            {"checklist_updates": {steps[0]["id"]: True, steps[1]["id"]: True}, "use_ai": False},
        )
        assert float(p_half["progresso_pct"]) == 50.0, f"Esperado 50.0, obtido {p_half['progresso_pct']}"

        # Recarrega via GET simulando F5 do navegador
        reloaded = get_json(f"/api/restaurantes/{sample_id}")["restaurante"]["plano_operacao"]
        assert float(reloaded["progresso_pct"]) == 50.0
        assert reloaded["playbook_ativo"]["checklist"][0]["concluido"] is True
        assert reloaded["playbook_ativo"]["checklist"][1]["concluido"] is True
        print(" OK -> Marcação de etapas persistida e confirmada após recarga GET.")

        print("\n3/4 Testando botão Atualizar Roteiro preservando etapas já concluídas...")
        p_regen = post_json(f"/api/restaurantes/{sample_id}/plan", {"use_ai": False})
        assert float(p_regen["progresso_pct"]) == 50.0
        assert p_regen["playbook_ativo"]["checklist"][0]["concluido"] is True
        assert p_regen["playbook_ativo"]["checklist"][1]["concluido"] is True

        # Marca todas -> 100%
        all_done = {s["id"]: True for s in p_regen["playbook_ativo"]["checklist"]}
        p_full = post_json(
            f"/api/restaurantes/{sample_id}/plan",
            {"checklist_updates": all_done, "use_ai": False},
        )
        assert float(p_full["progresso_pct"]) == 100.0
        print(" OK -> Atualizar Roteiro manteve progresso em 50% e conclusão total atingiu 100%.")
    finally:
        print("\n4/4 Restaurando estado prévio do restaurante testado...")
        if plano_antes is None:
            with get_db_connection() as conn:
                with conn.cursor() as cur:
                    cur.execute("DELETE FROM planos_operacao_cliente WHERE restaurante_id = %s;", (sample_id,))
                conn.commit()
        else:
            post_json(
                f"/api/restaurantes/{sample_id}/plan",
                {"checklist_updates": checklist_antes, "use_ai": False},
            )
    print(" OK -> Todos os 4 cenários da Aba Plano de Implantação passaram!")


if __name__ == "__main__":
    main()
