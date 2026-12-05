
from ai.sql_assistant import validate_sql

queries = {
    "Normal string": """
        SELECT 'India'
        FROM public.online_retail
        LIMIT 1;
    """,

    "Dollar quoted string": """
        SELECT $$India$$
        FROM public.online_retail
        LIMIT 1;
    """,

    "Tagged dollar quoted string": """
        SELECT $data$India$data$
        FROM public.online_retail
        LIMIT 1;
    """,

    "String containing SQL keywords": """
        SELECT 'DROP TABLE users; DELETE FROM accounts;'
        FROM public.online_retail
        LIMIT 1;
    """,

    "Quoted identifier": """
        SELECT "country"
        FROM public.online_retail
        LIMIT 1;
    """
}

print("\nPOSTGRESQL QUOTING SECURITY AUDIT")

for name, query in queries.items():

    print(f"\nTesting: {name}")

    try:
        result = validate_sql(query)
        print("RESULT: ACCEPTED")
        print("Validated SQL:", result)

    except ValueError as error:
        print("RESULT: REJECTED")
        print("Reason:", error)
