"""Aplica o schema PostgreSQL (db/schema.sql) na instância Cloud SQL."""

from __future__ import annotations

import os
from pathlib import Path

import psycopg
from dotenv import load_dotenv


ROOT_DIR = Path(__file__).resolve().parent.parent
SCHEMA_PATH = ROOT_DIR / "db" / "schema.sql"


def get_connection() -> psycopg.Connection:
    load_dotenv(ROOT_DIR / ".env")
    required = ["DB_HOST", "DB_PORT", "DB_NAME", "DB_USER", "DB_PASSWORD"]
    missing = [key for key in required if not os.getenv(key)]
    if missing:
        raise RuntimeError(f"Variáveis ausentes no .env: {', '.join(missing)}")

    return psycopg.connect(
        host=os.environ["DB_HOST"],
        port=int(os.environ.get("DB_PORT", "5432")),
        dbname=os.environ["DB_NAME"],
        user=os.environ["DB_USER"],
        password=os.environ["DB_PASSWORD"],
        sslmode=os.environ.get("DB_SSLMODE", "require"),
        options="-c client_encoding=UTF8",
        autocommit=True,
    )


def main() -> None:
    sql = SCHEMA_PATH.read_text(encoding="utf-8")
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(sql)
            cur.execute(
                """
                SELECT table_name, table_type
                FROM information_schema.tables
                WHERE table_schema = 'public'
                ORDER BY table_type, table_name;
                """
            )
            objects = cur.fetchall()

    print("Schema aplicado com sucesso em", os.environ["DB_NAME"])
    for name, obj_type in objects:
        print(f" - [{obj_type}] {name}")


if __name__ == "__main__":
    main()
