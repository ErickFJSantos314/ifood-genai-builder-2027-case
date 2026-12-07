"""Auditoria somente leitura dos resultados de ML gravados no Cloud SQL."""

from __future__ import annotations

import os
from pathlib import Path

import psycopg
from dotenv import load_dotenv


ROOT_DIR = Path(__file__).resolve().parent.parent


def get_connection() -> psycopg.Connection:
    load_dotenv(ROOT_DIR / ".env")
    return psycopg.connect(
        host=os.environ["DB_HOST"],
        port=int(os.environ.get("DB_PORT", "5432")),
        dbname=os.environ["DB_NAME"],
        user=os.environ["DB_USER"],
        password=os.environ["DB_PASSWORD"],
        sslmode=os.environ.get("DB_SSLMODE", "require"),
        options="-c client_encoding=UTF8",
    )


def main() -> None:
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT COUNT(*) FROM ml_qualificacao;")
            total_ml = cur.fetchone()[0]
            assert total_ml == 2500, f"Esperado 2500 linhas em ml_qualificacao, encontrado {total_ml}"
            print(f"Total em ml_qualificacao: {total_ml}")

            print("\n=== Distribuição por faixa_prioridade ===")
            cur.execute(
                """
                SELECT
                    faixa_prioridade,
                    COUNT(*) AS qtd,
                    ROUND(AVG(score_fit), 2) AS score_medio,
                    ROUND(MIN(score_fit), 2) AS score_min,
                    ROUND(MAX(score_fit), 2) AS score_max
                FROM ml_qualificacao
                GROUP BY faixa_prioridade
                ORDER BY qtd DESC;
                """
            )
            for r in cur.fetchall():
                print(f" - {r[0]:20s} | qtd={r[1]:4d} | score_medio={r[2]} (min={r[3]}, max={r[4]})")

            print("\n=== Distribuição por risco_canibalizacao (não adeptos) ===")
            cur.execute(
                """
                SELECT ml.risco_canibalizacao, COUNT(*)
                FROM ml_qualificacao ml
                JOIN restaurantes r ON r.id = ml.restaurante_id
                WHERE r.status_adesao = 'nao_adepto'
                GROUP BY ml.risco_canibalizacao
                ORDER BY COUNT(*) DESC;
                """
            )
            for r in cur.fetchall():
                print(f" - {r[0]:10s}: {r[1]}")

            # Asserts de invariantes de negócio
            cur.execute(
                """
                SELECT
                    COUNT(*) FILTER (
                        WHERE is_dark_kitchen AND faixa_prioridade IN ('1a_leva', 'levas_seguintes')
                    ) AS dk_priorizadas,
                    COUNT(*) FILTER (
                        WHERE status_rollout IN ('planejada', 'nao_disponivel')
                          AND faixa_prioridade IN ('1a_leva', 'levas_seguintes')
                    ) AS fora_praca_priorizados,
                    COUNT(*) FILTER (
                        WHERE risco_canibalizacao = 'alto' AND faixa_prioridade = '1a_leva'
                    ) AS risco_alto_1a_leva,
                    COUNT(*) FILTER (
                        WHERE jsonb_array_length(fatores_explicativos) = 0
                    ) AS sem_fatores
                FROM vw_painel_interno_resumo;
                """
            )
            dk_p, fora_p, risco_1a, sem_fat = cur.fetchone()
            print(
                f"\n=== Checagem de guardrails ===\n"
                f" - Dark kitchens em 1a/seguintes levas: {dk_p}\n"
                f" - Fora de praça ativa em 1a/seguintes levas: {fora_p}\n"
                f" - Risco alto de canibalização na 1a leva: {risco_1a}\n"
                f" - Registros sem fatores explicativos: {sem_fat}"
            )
            assert dk_p == 0, f"Falha: {dk_p} dark kitchens foram priorizadas!"
            assert fora_p == 0, f"Falha: {fora_p} restaurantes fora de praça foram priorizados!"
            assert risco_1a == 0, f"Falha: {risco_1a} restaurantes de risco alto entraram na 1a leva!"

            print("\n=== Score médio por perfil (não adeptos vs adeptos) ===")
            cur.execute(
                """
                SELECT
                    CASE
                        WHEN r.status_adesao = 'adepto' THEN 'Adepto (padrão)'
                        WHEN r.is_dark_kitchen THEN 'Não adepto - Dark Kitchen'
                        WHEN p.status_rollout IN ('planejada', 'nao_disponivel') THEN 'Não adepto - Fora de praça ativa'
                        WHEN ml.faixa_prioridade = '1a_leva' THEN 'Não adepto - 1ª Leva'
                        WHEN ml.risco_canibalizacao = 'alto' THEN 'Não adepto - Salão c/ pico alto'
                        ELSE 'Não adepto - Demais'
                    END AS perfil,
                    COUNT(*) AS qtd,
                    ROUND(AVG(ml.score_fit), 2) AS score_medio
                FROM restaurantes r
                JOIN pracas p ON p.id = r.praca_id
                JOIN ml_qualificacao ml ON ml.restaurante_id = r.id
                GROUP BY 1
                ORDER BY score_medio DESC;
                """
            )
            for r in cur.fetchall():
                print(f" - {r[0]:36s} | qtd={r[1]:4d} | score_medio={r[2]}")

            print("\n=== Top 5 restaurantes da 1ª Leva ===")
            cur.execute(
                """
                SELECT codigo_parceiro, nome_fantasia, praca_codigo, score_fit,
                       risco_canibalizacao, fatores_explicativos
                FROM vw_painel_interno_resumo
                WHERE faixa_prioridade = '1a_leva'
                ORDER BY score_fit DESC, pedidos_delivery_mes DESC
                LIMIT 5;
                """
            )
            for r in cur.fetchall():
                top_f = [f["descricao"] for f in (r[5] or [])[:3]]
                print(f" - {r[0]} | {r[1]} ({r[2]}) | score={r[3]} | risco={r[4]}")
                for desc in top_f:
                    print(f"      * {desc}")

            print("\n=== Exemplo de bloqueio (Dark Kitchen de alto volume) ===")
            cur.execute(
                """
                SELECT codigo_parceiro, nome_fantasia, praca_codigo, pedidos_delivery_mes,
                       score_fit, faixa_prioridade, motivo_bloqueio_regra
                FROM vw_painel_interno_resumo
                WHERE is_dark_kitchen = TRUE
                ORDER BY pedidos_delivery_mes DESC
                LIMIT 1;
                """
            )
            dk = cur.fetchone()
            print(
                f" - {dk[0]} | {dk[1]} ({dk[2]}) | pedidos/mês={dk[3]} | "
                f"score_ml_puro={dk[4]} | faixa={dk[5]} | bloqueio={dk[6]}"
            )

            print("\n=== Exemplo de alerta (Salão com sobrecarga de pico alta) ===")
            cur.execute(
                """
                SELECT codigo_parceiro, nome_fantasia, praca_codigo, sobrecarga_pico_pct,
                       score_fit, faixa_prioridade, risco_canibalizacao
                FROM vw_painel_interno_resumo
                WHERE status_adesao = 'nao_adepto'
                  AND is_dark_kitchen = FALSE
                  AND possui_espaco_fisico = TRUE
                  AND status_rollout = 'ativa'
                  AND risco_canibalizacao = 'alto'
                ORDER BY score_fit DESC
                LIMIT 1;
                """
            )
            pico = cur.fetchone()
            print(
                f" - {pico[0]} | {pico[1]} ({pico[2]}) | sobrecarga_pico={pico[3]}% | "
                f"score={pico[4]} | faixa={pico[5]} | risco={pico[6]}"
            )

            print("\n=== KPIs por praça atualizados com ML ===")
            cur.execute(
                """
                SELECT praca_codigo, status_rollout, total_restaurantes,
                       total_adeptos, qualificados_1a_leva, score_medio_nao_adeptos
                FROM vw_kpis_por_praca;
                """
            )
            for r in cur.fetchall():
                print(
                    f" - {r[0]:4s} ({r[1]:14s}): total={r[2]:3d} | adeptos={r[3]:3d} | "
                    f"1a_leva={r[4]:3d} | score_medio_na={r[5]}"
                )


if __name__ == "__main__":
    main()
