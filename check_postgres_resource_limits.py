
from sqlalchemy import text
from database.db_connection import engine

settings = [
    "statement_timeout",
    "lock_timeout",
    "idle_in_transaction_session_timeout",
    "work_mem",
    "temp_file_limit",
    "max_parallel_workers_per_gather",
    "max_parallel_workers",
    "max_connections",
]

try:
    with engine.connect() as connection:

        print("\nPOSTGRESQL RESOURCE LIMIT AUDIT")

        for setting in settings:

            result = connection.execute(
                text("""
                    SELECT
                        name,
                        setting,
                        unit,
                        source
                    FROM pg_settings
                    WHERE name = :setting
                """),
                {"setting": setting}
            )

            row = result.fetchone()

            if row:
                print(row)
            else:
                print(f"{setting}: NOT FOUND")

finally:
    engine.dispose()
