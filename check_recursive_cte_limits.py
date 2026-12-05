
from sqlalchemy import text

from database.db_connection import engine
from ai.sql_assistant import execute_sql, validate_sql


def main():

    print("\nDATAPILOT AI RECURSIVE CTE AUDIT")

    query = """
    WITH RECURSIVE numbers(n) AS (

        SELECT 1
        FROM (
            SELECT 1
            FROM public.online_retail
            LIMIT 1
        ) AS seed

        UNION ALL

        SELECT n + 1
        FROM numbers
        WHERE n < 1000
    )

    SELECT
        COUNT(*) AS generated_rows,
        MIN(n) AS minimum_value,
        MAX(n) AS maximum_value
    FROM numbers;
"""

    print("\n1. SQL VALIDATION")

    validated_query = validate_sql(query)

    print("Recursive CTE accepted:", bool(validated_query))

    print("\n2. APPLICATION EXECUTION")

    columns, rows = execute_sql(query)

    print("Columns:", columns)
    print("Results:", rows)

    print("\n3. POSTGRESQL RESOURCE SETTINGS")

    with engine.connect() as connection:

        settings = connection.execute(text("""
            SELECT
                name,
                setting,
                unit
            FROM pg_settings
            WHERE name IN (
                'statement_timeout',
                'work_mem',
                'temp_file_limit',
                'max_parallel_workers_per_gather'
            )
            ORDER BY name
        """)).fetchall()

        for setting in settings:
            print(setting)

    print("\nRECURSIVE CTE AUDIT COMPLETED")


if __name__ == "__main__":
    main()
