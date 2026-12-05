
from ai.sql_assistant import validate_sql

print("\nDATA-MODIFYING CTE SECURITY CHECK")

queries = {
    "UPDATE inside CTE": """
        WITH changed AS (
            UPDATE public.online_retail
            SET quantity = quantity
            WHERE FALSE
            RETURNING quantity
        )
        SELECT quantity
        FROM public.online_retail;
    """,

    "DELETE inside CTE": """
        WITH removed AS (
            DELETE FROM public.online_retail
            WHERE FALSE
            RETURNING quantity
        )
        SELECT quantity
        FROM public.online_retail;
    """,

    "Normal SELECT CTE": """
        WITH sales AS (
            SELECT country
            FROM public.online_retail
        )
        SELECT country
        FROM sales;
    """
}

for name, query in queries.items():

    print(f"\nTesting: {name}")

    try:
        result = validate_sql(query)
        print("RESULT: ACCEPTED")
        print("Validated SQL:", result)

    except ValueError as error:
        print("RESULT: REJECTED")
        print("Reason:", error)
