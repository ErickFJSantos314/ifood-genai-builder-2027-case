"""Auditoria somente leitura do banco Cloud SQL após Etapa 1."""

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
    tables = [
        "pracas",
        "restaurantes",
        "ml_qualificacao",
        "prospeccao_eventos",
        "planos_operacao_cliente",
        "kpis_snapshots",
    ]
    with get_connection() as conn:
        with conn.cursor() as cur:
            print("=== Contagem por tabela ===")
            for table in tables:
                cur.execute(f"SELECT COUNT(*) FROM {table};")
                count = cur.fetchone()[0]
                print(f" - {table}: {count}")

            print("\n=== Quebra de adesão, divulgação no salão e dark kitchens ===")
            cur.execute(
                """
                SELECT
                    COUNT(*) AS total,
                    COUNT(*) FILTER (WHERE status_adesao = 'adepto') AS adeptos,
                    COUNT(*) FILTER (WHERE status_adesao = 'nao_adepto') AS nao_adeptos,
                    COUNT(*) FILTER (WHERE status_adesao = 'adepto' AND divulga_no_salao) AS adeptos_divulgam,
                    COUNT(*) FILTER (WHERE status_adesao = 'nao_adepto' AND is_dark_kitchen) AS nao_adeptos_dark_kitchen,
                    COUNT(*) FILTER (WHERE status_adesao = 'nao_adepto' AND sobrecarga_pico_pct >= 82) AS nao_adeptos_pico_alto
                FROM restaurantes;
                """
            )
            row = cur.fetchone()
            total, adeptos, nao_adeptos, divulgam, dk_na, pico_na = row
            pct_adeptos = 100.0 * adeptos / total if total else 0
            pct_divulgam = 100.0 * divulgam / adeptos if adeptos else 0
            pct_dk = 100.0 * dk_na / nao_adeptos if nao_adeptos else 0
            print(
                f" - Total={total} | Adeptos={adeptos} ({pct_adeptos:.1f}%) | Não adeptos={nao_adeptos}\n"
                f" - Adeptos que divulgam no salão={divulgam}/{adeptos} ({pct_divulgam:.1f}%)\n"
                f" - Dark kitchens entre não adeptos={dk_na}/{nao_adeptos} ({pct_dk:.1f}%)\n"
                f" - Não adeptos com sobrecarga pico >= 82%={pico_na}"
            )

            print("\n=== Distribuição por status_rollout ===")
            cur.execute(
                """
                SELECT
                    p.status_rollout,
                    COUNT(r.id) AS restaurantes,
                    COUNT(*) FILTER (WHERE r.status_adesao = 'adepto') AS adeptos,
                    ROUND(100.0 * COUNT(*) FILTER (WHERE r.status_adesao = 'adepto') / NULLIF(COUNT(r.id), 0), 2) AS taxa_adepto_pct,
                    COUNT(*) FILTER (WHERE r.is_dark_kitchen) AS dark_kitchens
                FROM pracas p
                LEFT JOIN restaurantes r ON r.praca_id = p.id
                GROUP BY p.status_rollout
                ORDER BY restaurantes DESC;
                """
            )
            for r in cur.fetchall():
                print(f" - {r[0]:15s} | rest={r[1]:4d} | adeptos={r[2]:3d} ({r[3]}%) | dark_kitchens={r[4]:3d}")

            print("\n=== KPIs por praça (vw_kpis_por_praca) ===")
            cur.execute(
                """
                SELECT praca_codigo, cidade, status_rollout, total_restaurantes,
                       total_adeptos, taxa_adesao_pct, taxa_divulgacao_salao_pct, pct_dark_kitchens
                FROM vw_kpis_por_praca;
                """
            )
            for r in cur.fetchall():
                print(
                    f" - {r[0]:4s} ({r[1]:15s} | {r[2]:14s}): total={r[3]:3d}, "
                    f"adeptos={r[4]:3d} ({r[5]}%), divulga_salao={r[6]}%, dk={r[7]}%"
                )

            print("\n=== Auditoria vw_dataset_ml ===")
            cur.execute(
                """
                SELECT
                    COUNT(*) AS total,
                    COUNT(*) FILTER (WHERE status_rollout IS NULL OR ticket_medio_delivery IS NULL OR is_dark_kitchen IS NULL) AS com_nulos
                FROM vw_dataset_ml;
                """
            )
            ml_total, ml_nulls = cur.fetchone()
            print(f" - vw_dataset_ml: {ml_total} linhas | linhas com nulos críticos={ml_nulls}")


if __name__ == "__main__":
    main()
