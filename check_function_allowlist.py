
from sqlglot import parse_one, exp


queries = {

    "Arithmetic":
        "SELECT quantity * unitprice FROM public.online_retail",

    "Division":
        "SELECT unitprice / NULLIF(quantity, 0) FROM public.online_retail",

    "Date subtraction":
        "SELECT invoicedate - INTERVAL '7 days' FROM public.online_retail",

    "String concatenation":
        "SELECT country || ' retail' FROM public.online_retail",

    "Type conversion":
        "SELECT CAST(unitprice AS NUMERIC) FROM public.online_retail",

    "CASE expression":
        """
        SELECT
            CASE
                WHEN quantity > 10 THEN 'High'
                ELSE 'Low'
            END
        FROM public.online_retail
        """,

    "Window function":
        """
        SELECT
            country,
            ROW_NUMBER() OVER (
                PARTITION BY country
                ORDER BY quantity DESC
            )
        FROM public.online_retail
        """,

    "Ranking function":
        """
        SELECT
            RANK() OVER (
                ORDER BY unitprice DESC
            )
        FROM public.online_retail
        """,

    "Conditional aggregate":
        """
        SELECT
            COUNT(*) FILTER (
                WHERE quantity > 0
            )
        FROM public.online_retail
        """,

}


print("\nSQLGLOT ANALYTICAL EXPRESSION INVESTIGATION")
print("=" * 65)

for name, query in queries.items():

    print(f"\nTesting: {name}")

    try:

        tree = parse_one(query, read="postgres")

        print("Root expression:", type(tree).__name__)

        expression_types = sorted({
            type(node).__name__
            for node in tree.walk()
        })

        print("Expression classes:", expression_types)

        print(
            "Normalized SQL:",
            tree.sql(dialect="postgres")
        )

    except Exception as error:

        print(
            "PARSING ERROR:",
            type(error).__name__,
            error
        )


print("\nANALYTICAL EXPRESSION INVESTIGATION COMPLETED")
