
from ai.sql_assistant import validate_sql

queries = {
    "CURRENT_DATABASE": """
        SELECT CURRENT_DATABASE()
        FROM public.online_retail
    """,

    "CURRENT_USER": """
        SELECT CURRENT_USER
        FROM public.online_retail
    """,

    "VERSION": """
        SELECT VERSION()
        FROM public.online_retail
    """,

    "PG_BACKEND_PID": """
        SELECT pg_backend_pid()
        FROM public.online_retail
    """,

    "PG_SLEEP": """
        SELECT pg_sleep(1)
        FROM public.online_retail
    """
}

print("\nPOSTGRESQL FUNCTION VALIDATION AUDIT")
print("=" * 55)

for name, query in queries.items():

    print(f"\nTesting: {name}")

    try:
        validate_sql(query)
        print("RESULT: ACCEPTED")

    except ValueError as error:
        print("RESULT: REJECTED")
        print("Reason:", error)

    except Exception as error:
        print("UNEXPECTED ERROR:", type(error).__name__, error)

print("\nFUNCTION VALIDATION AUDIT COMPLETED")
