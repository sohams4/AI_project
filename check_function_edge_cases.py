
from sqlglot import parse_one, exp

queries = {
    "PG_BACKEND_PID": """
        SELECT pg_backend_pid()
        FROM public.online_retail
    """,

    "PG_SLEEP": """
        SELECT pg_sleep(1)
        FROM public.online_retail
    """,

    "VERSION": """
        SELECT VERSION()
        FROM public.online_retail
    """,

    "LOWER": """
        SELECT LOWER(country)
        FROM public.online_retail
    """
}

print("\nSQLGLOT FUNCTION NAME AUDIT")
print("=" * 55)

for name, query in queries.items():

    print(f"\nTesting: {name}")

    tree = parse_one(query, read="postgres")

    for node in tree.walk():

        if isinstance(node, exp.Func):

            print("Expression class:", type(node).__name__)
            print("Function name:", node.name)
            print("SQL representation:", node.sql(dialect="postgres"))

            print("-" * 35)

print("\nAUDIT COMPLETED")
