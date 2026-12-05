
from ai.sql_assistant import validate_sql

queries = {
    "Allowed schema-qualified table": """
        SELECT country
        FROM public.online_retail
        LIMIT 1;
    """,

    "Unauthorized schema": """
        SELECT country
        FROM information_schema.tables
        LIMIT 1;
    """,

    "Quoted allowed schema and table": """
        SELECT country
        FROM "public"."online_retail"
        LIMIT 1;
    """,

    "Schema-qualified dangerous function": """
        SELECT pg_catalog.pg_sleep(1)
        FROM public.online_retail;
    """,

    "Mixed-case dangerous function": """
        SELECT PG_SLEEP(1)
        FROM public.online_retail;
    """,

    "Function with quoted name": """
        SELECT pg_catalog."pg_sleep"(1)
        FROM public.online_retail;
    """
}

print("\nPOSTGRESQL IDENTIFIER SECURITY AUDIT")

for name, query in queries.items():

    print(f"\nTesting: {name}")

    try:
        result = validate_sql(query)
        print("RESULT: ACCEPTED")
        print("Validated SQL:", result)

    except ValueError as error:
        print("RESULT: REJECTED")
        print("Reason:", error)

    except Exception as error:
        print("UNEXPECTED ERROR:", type(error).__name__, error)

