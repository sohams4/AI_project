
import os
import sys

import psycopg2
from psycopg2.extras import execute_values
from sqlalchemy import text

from database.db_connection import engine


BATCH_SIZE = 5000

ASSIGNMENT_COLUMNS = [
    "InvoiceNo", "StockCode", "Description", "Quantity",
    "InvoiceDate", "UnitPrice", "CustomerID", "Country",
    "missing_description", "missing_customer_id",
    "negative_quantity", "invalid_price", "cancelled_invoice"
]

CHAT_COLUMNS = [
    "id", "session_id", "question",
    "answer", "generated_sql", "created_at"
]


def migrate_table(source_conn, target_conn, table, columns):
    column_sql = ", ".join(f'"{c}"' for c in columns)
    insert_sql = (
        f'INSERT INTO public."{table}" ({column_sql}) VALUES %s'
    )

    result = source_conn.execution_options(
        stream_results=True
    ).execute(text(f'SELECT {column_sql} FROM public."{table}"'))

    total = 0

    while True:
        rows = result.fetchmany(BATCH_SIZE)

        if not rows:
            break

        with target_conn.cursor() as target_cursor:
            execute_values(
                target_cursor,
                insert_sql,
                [tuple(row) for row in rows],
                page_size=1000
            )

        total += len(rows)
        print(f"{table}: transferred {total:,} records")

    result.close()
    return total


def main():
    neon_url = os.getenv("NEON_DATABASE_URL")

    if not neon_url:
        raise ValueError("NEON_DATABASE_URL is not configured.")

    source_conn = engine.connect()
    target_conn = None

    try:
        target_conn = psycopg2.connect(
            neon_url,
            connect_timeout=10
        )

        target_conn.autocommit = False

        with target_conn.cursor() as cur:
            cur.execute("""
    SELECT tablename
    FROM pg_tables
    WHERE schemaname = 'public'
      AND tablename IN ('Assignment', 'ChatHistory')

    UNION ALL

    SELECT relname
    FROM pg_class
    WHERE relnamespace = 'public'::regnamespace
      AND relkind = 'S'
      AND relname = 'ChatHistory_id_seq'
""")

            existing = [row[0] for row in cur.fetchall()]

            if existing:
                raise RuntimeError(
                    f"Target tables already exist: {existing}. "
                    "Migration cancelled; no existing data was deleted."
                )

            cur.execute("""
                CREATE TABLE public."Assignment" (
                    "InvoiceNo" TEXT,
                    "StockCode" TEXT,
                    "Description" TEXT,
                    "Quantity" INTEGER,
                    "InvoiceDate" TIMESTAMP,
                    "UnitPrice" NUMERIC(10,2),
                    "CustomerID" NUMERIC,
                    "Country" TEXT,
                    "missing_description" BOOLEAN,
                    "missing_customer_id" BOOLEAN,
                    "negative_quantity" BOOLEAN,
                    "invalid_price" BOOLEAN,
                    "cancelled_invoice" BOOLEAN
                )
            """)

            cur.execute("""
                CREATE SEQUENCE public."ChatHistory_id_seq"
            """)

            cur.execute("""
                CREATE TABLE public."ChatHistory" (
                    id INTEGER NOT NULL
                        DEFAULT nextval(
                            '"public"."ChatHistory_id_seq"'::regclass
                        ),
                    session_id VARCHAR(255) NOT NULL,
                    question TEXT NOT NULL,
                    answer TEXT,
                    generated_sql TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    CONSTRAINT "ChatHistory_pkey" PRIMARY KEY (id)
                )
            """)

            cur.execute("""
                ALTER SEQUENCE public."ChatHistory_id_seq"
                OWNED BY public."ChatHistory".id
            """)

        print("\nStarting Assignment migration...")
        assignment_count = migrate_table(
            source_conn, target_conn,
            "Assignment", ASSIGNMENT_COLUMNS
        )

        print("\nStarting ChatHistory migration...")
        chat_count = migrate_table(
            source_conn, target_conn,
            "ChatHistory", CHAT_COLUMNS
        )

        with target_conn.cursor() as cur:
            cur.execute("""
                SELECT setval(
                    '"public"."ChatHistory_id_seq"'::regclass,
                    COALESCE(
                        (SELECT MAX(id) FROM public."ChatHistory"),
                        1
                    ),
                    EXISTS (
                        SELECT 1 FROM public."ChatHistory"
                    )
                )
            """)

            cur.execute('SELECT COUNT(*) FROM public."Assignment"')
            target_assignment = cur.fetchone()[0]

            cur.execute('SELECT COUNT(*) FROM public."ChatHistory"')
            target_chat = cur.fetchone()[0]

            if target_assignment != assignment_count:
                raise RuntimeError("Assignment count verification failed.")

            if target_chat != chat_count:
                raise RuntimeError("ChatHistory count verification failed.")

        target_conn.commit()

        print("\nMIGRATION SUCCESSFUL")
        print("Assignment records:", f"{assignment_count:,}")
        print("ChatHistory records:", f"{chat_count:,}")
        print("Both record counts verified.")

    except Exception:
        if target_conn:
            target_conn.rollback()
        print("\nMigration failed. Neon transaction rolled back.")
        raise

    finally:
        source_conn.close()

        if target_conn:
            target_conn.close()


if __name__ == "__main__":
    main()
