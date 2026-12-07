"""Smoke test automatizado da API FastAPI e SPA da Etapa 4."""

from __future__ import annotations

import json
import urllib.request


BASE = "http://127.0.0.1:8080"
OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))


def get_json(path: str):
    with OPENER.open(f"{BASE}{path}", timeout=20) as resp:
        assert resp.status == 200, f"GET {path} retornou {resp.status}"
        return json.loads(resp.read().decode("utf-8"))


def post_json(path: str, payload: dict):
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        f"{BASE}{path}",
        data=data,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with OPENER.open(req, timeout=20) as resp:
        assert resp.status == 200, f"POST {path} retornou {resp.status}"
        return json.loads(resp.read().decode("utf-8"))


def main() -> None:
    print("1/6 Testando /api/health...")
    health = get_json("/api/health")
    assert health["status"] == "ok", health
    print(" OK ->", health)

    print("2/6 Testando /api/kpis/overview...")
    ov = get_json("/api/kpis/overview")
    assert ov["resumo"]["total_restaurantes"] == 2500
    assert len(ov["por_praca"]) == 12
    print(" OK -> total_restaurantes=", ov["resumo"]["total_restaurantes"], "| 1a_leva=", ov["resumo"]["qualificados_1a_leva"])

    print("3/6 Testando /api/restaurantes (filtros & paginação)...")
    lst = get_json("/api/restaurantes?faixa_prioridade=1a_leva&page=1&page_size=5")
    assert lst["total"] >= 100 and len(lst["items"]) == 5
    sample_id = lst["items"][0]["restaurante_id"]
    print(" OK -> total 1a_leva=", lst["total"], "| sample_id=", sample_id)

    print("4/6 Testando /api/demo-presets e /api/ml/what-if...")
    presets = get_json("/api/demo-presets")
    assert len(presets["presets"]) == 5
    wi = get_json("/api/ml/what-if?threshold_1a_leva=65&incluir_expansao=true")
    assert wi["total_1a_leva"] > lst["total"]
    print(" OK -> 5 presets | what-if(65, expansao=true)=", wi["total_1a_leva"])

    print("5/6 Testando ficha, simulador e revalidação sem sujar banco...")
    det = get_json(f"/api/restaurantes/{sample_id}")
    assert det["restaurante"]["id"] == sample_id
    sim = post_json(
        f"/api/restaurantes/{sample_id}/simulate",
        {"capacidade_alocada_pct": 40, "proteger_pico_delivery": True, "meta_conversao_recorrentes_pct": 14},
    )
    assert sim["viavel_salao"] is True and sim["receita_incremental_mensal_brl"] > 0
    rev = post_json(
        f"/api/restaurantes/{sample_id}/revalidate",
        {"override": {"is_dark_kitchen": True, "possui_espaco_fisico": False, "sinais_maps_status": "sem_atendimento_local", "maps_fotos_salao_detectadas": 0}, "persist_changes": False},
    )
    assert rev["depois"]["faixa_prioridade"] == "nao_priorizar_agora"
    print(" OK -> receita_proj=R$", sim["receita_incremental_mensal_brl"], "| reval score=", rev["depois"]["score_fit"])

    print("6/6 Testando entrega da SPA em /, /diagnostico, /parceiro/login, /parceiro, /interno/login e /interno ...")
    for route in ("/", "/diagnostico", "/parceiro/login", "/parceiro", "/interno/login", "/interno"):
        with OPENER.open(f"{BASE}{route}", timeout=10) as resp:
            html = resp.read().decode("utf-8")
            assert resp.status == 200 and "iFood Comer Fora" in html, f"Rota {route} falhou"
    print(" OK -> Todas as rotas da SPA servidas com sucesso! Todos os testes da Etapa 4 passaram.")


if __name__ == "__main__":
    main()
