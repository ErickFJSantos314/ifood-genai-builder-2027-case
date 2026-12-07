"""Testes end-to-end da Etapa 3 contra o Cloud SQL PostgreSQL (limpando rastros de teste ao final)."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from ml.pipeline import get_db_connection
from services import (
    dispatch_whatsapp_invite,
    get_restaurant_full,
    list_qualified_candidates,
    revalidate_and_rescore_restaurant,
    save_or_refresh_client_plan,
    simulate_operation_impact,
)


TEST_LEVA = "Teste_Verificacao_Etapa3"


def _find_sample_ids() -> dict[str, int]:
    with get_db_connection() as conn:
        with conn.cursor() as cur:
            # 1) Dark kitchen com maior volume de pedidos
            cur.execute(
                """
                SELECT restaurante_id
                FROM vw_painel_interno_resumo
                WHERE is_dark_kitchen = TRUE
                ORDER BY pedidos_delivery_mes DESC
                LIMIT 1;
                """
            )
            dk_id = cur.fetchone()[0]

            # 2) Candidato da 1a_leva sem plano prévio (para testar criação limpa + limpeza)
            cur.execute(
                """
                SELECT v.restaurante_id
                FROM vw_painel_interno_resumo v
                LEFT JOIN planos_operacao_cliente pl ON pl.restaurante_id = v.restaurante_id
                WHERE v.faixa_prioridade = '1a_leva'
                  AND pl.id IS NULL
                ORDER BY v.score_fit DESC
                LIMIT 1;
                """
            )
            row_1a = cur.fetchone()
            if not row_1a:
                cur.execute(
                    """
                    SELECT restaurante_id
                    FROM vw_painel_interno_resumo
                    WHERE faixa_prioridade = '1a_leva'
                    ORDER BY score_fit DESC
                    LIMIT 1;
                    """
                )
                row_1a = cur.fetchone()
            first_wave_id = row_1a[0]

            # 3) Salão com sobrecarga de pico >= 82%
            cur.execute(
                """
                SELECT restaurante_id
                FROM vw_painel_interno_resumo
                WHERE status_adesao = 'nao_adepto'
                  AND is_dark_kitchen = FALSE
                  AND possui_espaco_fisico = TRUE
                  AND sobrecarga_pico_pct >= 82
                ORDER BY sobrecarga_pico_pct DESC
                LIMIT 1;
                """
            )
            pico_id = cur.fetchone()[0]

    return {
        "dark_kitchen_id": int(dk_id),
        "first_wave_id": int(first_wave_id),
        "pico_alto_id": int(pico_id),
    }


def main() -> None:
    ids = _find_sample_ids()
    dk_id = ids["dark_kitchen_id"]
    fw_id = ids["first_wave_id"]
    pico_id = ids["pico_alto_id"]

    # Snapshot do estado prévio do plano para restaurar ao final se não existia
    fw_before = get_restaurant_full(fw_id)
    had_plan_before = fw_before["plano_operacao"] is not None

    try:
        print("=== 1/5 Teste de Bloqueio (Dark Kitchen de alto volume) ===")
        res_dk = dispatch_whatsapp_invite(dk_id, leva_campanha=TEST_LEVA, use_ai=False)
        assert res_dk["disparado"] is False, "Dark kitchen NÃO pode disparar convite WhatsApp!"
        assert res_dk["status_funil"] == "descartado_sem_fit"
        print(f" OK -> Bloqueado: {res_dk['codigo_parceiro']} | motivo: {res_dk['motivo_bloqueio']}")

        print("\n=== 2/5 Teste de Disparo + Criação de Plano (1ª Leva) ===")
        candidates = list_qualified_candidates(faixa_prioridade="1a_leva", limit=5)
        assert len(candidates) > 0, "Deveria haver candidatos da 1a_leva!"
        res_fw = dispatch_whatsapp_invite(fw_id, leva_campanha=TEST_LEVA, use_ai=False)
        assert res_fw["disparado"] is True, "Candidato da 1a_leva deveria disparar convite!"
        assert res_fw["status_funil"] == "convite_enviado"
        assert res_fw["plano_id"] is not None
        print(
            f" OK -> Disparado: {res_fw['codigo_parceiro']} | wamid={res_fw['wamid_sintetico']} "
            f"| plano_id={res_fw['plano_id']}"
        )

        print("\n=== 3/5 Teste de Proteção Anti-Canibalização (Salão com pico alto) ===")
        rest_pico = get_restaurant_full(pico_id)
        sim_protegido = simulate_operation_impact(
            rest_pico, capacidade_alocada_pct=30, proteger_pico_delivery=True
        )
        sim_sem_protecao = simulate_operation_impact(
            rest_pico, capacidade_alocada_pct=50, proteger_pico_delivery=False
        )
        assert sim_sem_protecao["alerta_canibalizacao_critico"] is True
        assert sim_sem_protecao["sla_delivery_projetado_pct"] < sim_protegido["sla_delivery_projetado_pct"]
        print(
            f" OK -> {rest_pico['codigo_parceiro']} (sobrecarga={rest_pico['sobrecarga_pico_pct']}%): "
            f"SLA protegido={sim_protegido['sla_delivery_projetado_pct']}% vs "
            f"sem proteção={sim_sem_protecao['sla_delivery_projetado_pct']}% (alerta crítico={sim_sem_protecao['alerta_canibalizacao_critico']})"
        )

        print("\n=== 4/5 Teste de Revalidação Maps/CNPJ + Re-score ML em Tempo Real ===")
        res_rescore = revalidate_and_rescore_restaurant(
            fw_id,
            override={
                "sinais_maps_status": "sem_atendimento_local",
                "maps_fotos_salao_detectadas": 0,
                "is_dark_kitchen": True,
                "possui_espaco_fisico": False,
                "capacidade_lugares": 0,
            },
            persist_changes=False,
        )
        score_antes = res_rescore["antes"]["score_fit"]
        score_depois = res_rescore["depois"]["score_fit"]
        assert score_depois < 20.0 and score_depois < score_antes
        assert res_rescore["depois"]["faixa_prioridade"] == "nao_priorizar_agora"
        assert res_rescore["depois"]["elegivel_regra_negocio"] is False
        print(
            f" OK -> {res_rescore['codigo_parceiro']}: score {score_antes:.2f} ({res_rescore['antes']['faixa_prioridade']}) "
            f"-> {score_depois:.2f} ({res_rescore['depois']['faixa_prioridade']}) com override sintético (sem sujar banco)"
        )

        print("\n=== 5/5 Teste de Persistência Contínua (Checklist no Painel do Cliente) ===")
        plano_atual = get_restaurant_full(fw_id)["plano_operacao"]
        checklist_ids = [item["id"] for item in plano_atual["playbook_ativo"]["checklist"]]
        assert len(checklist_ids) >= 2
        updated_plan = save_or_refresh_client_plan(
            fw_id,
            checklist_updates={checklist_ids[0]: True, checklist_ids[1]: True},
            use_ai=False,
        )
        reloaded = get_restaurant_full(fw_id)["plano_operacao"]
        assert float(reloaded["progresso_pct"]) >= 50.0
        assert reloaded["playbook_ativo"]["checklist"][0]["concluido"] is True
        assert reloaded["playbook_ativo"]["checklist"][1]["concluido"] is True
        print(
            f" OK -> Checklist persistido no Cloud SQL: {reloaded['estagio_plano']} "
            f"| progresso={reloaded['progresso_pct']}%"
        )

    finally:
        # Limpeza dos registros criados exclusivamente para o teste
        with get_db_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    "DELETE FROM prospeccao_eventos WHERE leva_campanha = %s;",
                    (TEST_LEVA,),
                )
                if not had_plan_before:
                    cur.execute(
                        "DELETE FROM planos_operacao_cliente WHERE restaurante_id = %s;",
                        (fw_id,),
                    )
            conn.commit()
        print("\nLimpeza de eventos de teste concluída. Todos os 5 cenários da Etapa 3 passaram!")


if __name__ == "__main__":
    main()
