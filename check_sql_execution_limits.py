
from sqlalchemy import text

from database.db_connection import engine

from ai.sql_assistant import (
    QUERY_TIMEOUT_MS,
    LOCK_TIMEOUT_MS,
    execute_sql,
)


def main():

    print("\nDATAPILOT AI EXECUTION LIMIT AUDIT")
    print("=" * 55)

    # --------------------------------------------------
    # 1. APPLICATION CONFIGURATION
    # --------------------------------------------------

    print("\n1. APPLICATION CONFIGURATION")

    print("QUERY_TIMEOUT_MS:", QUERY_TIMEOUT_MS)
    print("LOCK_TIMEOUT_MS:", LOCK_TIMEOUT_MS)

    # --------------------------------------------------
    # 2. EFFECTIVE TRANSACTION SETTINGS
    # --------------------------------------------------

    print("\n2. CHECKING EFFECTIVE TRANSACTION SETTINGS")

    with engine.connect() as connection:

        with connection.begin():

            connection.execute(
                text("SET TRANSACTION READ ONLY")
            )

            connection.execute(
                text(
                    "SET LOCAL search_path = pg_catalog, public"
                )
            )

            connection.execute(
                text(
                    f"SET LOCAL statement_timeout = "
                    f"'{QUERY_TIMEOUT_MS}ms'"
                )
            )

            connection.execute(
                text(
                    f"SET LOCAL lock_timeout = "
                    f"'{LOCK_TIMEOUT_MS}ms'"
                )
            )

            settings = connection.execute(
                text("""
                    SELECT
                        name,
                        setting,
                        unit,
                        source
                    FROM pg_settings
                    WHERE name IN (
                        'statement_timeout',
                        'lock_timeout',
                        'idle_in_transaction_session_timeout',
                        'work_mem',
                        'temp_file_limit',
                        'max_parallel_workers_per_gather'
                    )
                    ORDER BY name
                """)
            ).fetchall()

            for setting in settings:
                print(setting)

            # --------------------------------------------------
            # 3. READ-ONLY TRANSACTION VERIFICATION
            # --------------------------------------------------

            print("\n3. TRANSACTION READ-ONLY STATUS")

            read_only = connection.execute(
                text("SHOW transaction_read_only")
            ).scalar_one()

            print("transaction_read_only:", read_only)

            # --------------------------------------------------
            # 4. SEARCH PATH VERIFICATION
            # --------------------------------------------------

            print("\n4. SEARCH PATH")

            search_path = connection.execute(
                text("SHOW search_path")
            ).scalar_one()

            print("search_path:", search_path)

    # --------------------------------------------------
    # 5. NORMAL APPLICATION EXECUTION
    # --------------------------------------------------

    print("\n5. CHECKING NORMAL APPLICATION EXECUTION")

    test_query = """
        SELECT COUNT(*)
        FROM public.online_retail
    """

    columns, rows = execute_sql(test_query)

    print("Columns:", columns)
    print("Rows:", rows)

    # --------------------------------------------------
    # 6. COMPLETION
    # --------------------------------------------------

    print("\n" + "=" * 55)
    print("EXECUTION LIMIT AUDIT COMPLETED")


if __name__ == "__main__":
    main()
