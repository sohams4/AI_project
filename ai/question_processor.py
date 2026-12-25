import re

from ai.llm_client import generate_response
from ai.sql_assistant import validate_sql, execute_sql
from ai.sql_semantic_validator import validate_sql_semantics


DATABASE_SCHEMA = """
Table: public."Assignment"

Columns:
"InvoiceNo", "StockCode", "Description",
"Quantity", "InvoiceDate", "UnitPrice",
"CustomerID", "Country", "invalid_price",
"cancelled_invoice"

Valid sales:
cancelled_invoice = FALSE
invalid_price = FALSE
Quantity > 0

Revenue:
SUM("Quantity" * "UnitPrice")
"""


# ==================================================
# DIRECT SQL FALLBACK
# ==================================================

def get_fallback_query(question):

    q = question.lower()

    valid_filter = """
        WHERE "cancelled_invoice" = FALSE
          AND "invalid_price" = FALSE
          AND "Quantity" > 0
    """

    # MONTHLY REVENUE

    if (
        "month" in q
        and ("revenue" in q or "sales" in q)
    ):

        sql = """
            SELECT
                DATE_TRUNC(
                    'month',
                    "InvoiceDate"
                ) AS month,

                ROUND(
                    SUM(
                        "Quantity" * "UnitPrice"
                    ),
                    2
                ) AS revenue

            FROM public."Assignment"

            WHERE "cancelled_invoice" = FALSE
              AND "invalid_price" = FALSE
              AND "Quantity" > 0

            GROUP BY DATE_TRUNC(
                'month',
                "InvoiceDate"
            )

            ORDER BY month
        """

        return sql, True, "Monthly valid sales revenue"

    # TOP 10 CUSTOMERS

    if (
        "customer" in q
        and ("top" in q or "highest" in q)
        and ("revenue" in q or "sales" in q)
    ):

        sql = """
            SELECT
                "CustomerID" AS customerid,

                ROUND(
                    SUM(
                        "Quantity" * "UnitPrice"
                    ),
                    2
                ) AS revenue

            FROM public."Assignment"

            WHERE "cancelled_invoice" = FALSE
              AND "invalid_price" = FALSE
              AND "Quantity" > 0
              AND "CustomerID" IS NOT NULL

            GROUP BY "CustomerID"

            ORDER BY revenue DESC

            LIMIT 10
        """

        return sql, True, "Top 10 customers by valid sales revenue"

    # TOP 10 PRODUCTS

    if (
        ("product" in q or "products" in q)
        and ("top" in q or "highest" in q)
        and ("revenue" in q or "sales" in q)
    ):

        sql = """
            SELECT
                "StockCode" AS stockcode,

                MAX("Description") AS description,

                ROUND(
                    SUM(
                        "Quantity" * "UnitPrice"
                    ),
                    2
                ) AS revenue

            FROM public."Assignment"

            WHERE "cancelled_invoice" = FALSE
              AND "invalid_price" = FALSE
              AND "Quantity" > 0

            GROUP BY "StockCode"

            ORDER BY revenue DESC

            LIMIT 10
        """

        return sql, True, "Top 10 products by valid sales revenue"

    # TOP 10 COUNTRIES

    if (
        "countr" in q
        and ("top" in q or "highest" in q)
        and ("revenue" in q or "sales" in q)
    ):

        sql = """
            SELECT
                "Country" AS country,

                ROUND(
                    SUM(
                        "Quantity" * "UnitPrice"
                    ),
                    2
                ) AS revenue

            FROM public."Assignment"

            WHERE "cancelled_invoice" = FALSE
              AND "invalid_price" = FALSE
              AND "Quantity" > 0

            GROUP BY "Country"

            ORDER BY revenue DESC

            LIMIT 10
        """

        return sql, True, "Top 10 countries by valid sales revenue"

    # RETURNED TRANSACTIONS

    if "return" in q:

        sql = """
            SELECT
                "InvoiceNo",
                "StockCode",
                "Description",
                "Quantity",
                "InvoiceDate",
                "UnitPrice",
                "CustomerID",
                "Country"

            FROM public."Assignment"

            WHERE "Quantity" < 0

            ORDER BY "InvoiceDate" DESC

            LIMIT 1000
        """

        return sql, False, "Returned transactions"

    return None


# ==================================================
# SQL GENERATION USING GEMINI
# ==================================================

def generate_sql(question):

    if not isinstance(question, str) or not question.strip():
        raise ValueError("Question cannot be empty.")

    prompt = f"""
You are the SQL generation engine for DataPilot AI.

DATABASE SCHEMA:
{DATABASE_SCHEMA}

Rules:
1. Generate only SELECT queries.
2. Use only public."Assignment".
3. Use exact quoted column names.
4. Generate PostgreSQL SQL.
5. Generate only one statement.
6. Never invent columns.
7. Apply valid sales filters when requested.
8. Return SQL only.

User question:
{question}
"""

    response = generate_response(prompt)

    if not isinstance(response, str):
        raise ValueError("Gemini returned an invalid response.")

    sql = response.strip()

    sql = re.sub(
        r"^```(?:sql)?\s*",
        "",
        sql,
        flags=re.IGNORECASE
    )

    sql = re.sub(r"\s*```$", "", sql)

    if not sql:
        raise ValueError("Gemini generated empty SQL.")

    return sql.strip()


# ==================================================
# QUESTION PROCESSOR
# ==================================================

def process_question(question):

    if not isinstance(question, str) or not question.strip():
        raise ValueError("Question cannot be empty.")

    # STEP 1: Try direct PostgreSQL fallback first.

    fallback = get_fallback_query(question)

    if fallback is not None:

        sql, is_valid_sales, description = fallback

        safe_sql = validate_sql(sql)

        # Force valid-sales semantic checks for fallback
        # revenue queries, including top-N questions.

        semantic_question = (
            "valid sales revenue " + question
            if is_valid_sales
            else question
        )

        semantic_sql = validate_sql_semantics(
            semantic_question,
            safe_sql
        )

        columns, rows = execute_sql(semantic_sql)

        if not rows:

            answer = "No matching records were found."

        else:

            answer = (
                f"{description} retrieved successfully. "
                f"The database returned {len(rows)} result rows. "
                "All monetary calculations use the database results."
            )

        return {
            "question": question,
            "sql": semantic_sql,
            "columns": columns,
            "results": rows,
            "answer": answer
        }

    # STEP 2: Use Gemini for other questions.

    sql = generate_sql(question)

    safe_sql = validate_sql(sql)

    semantic_sql = validate_sql_semantics(
        question,
        safe_sql
    )

    # STEP 3: Execute SQL.

    columns, rows = execute_sql(semantic_sql)

    # STEP 4: Generate business explanation.

    interpretation_prompt = f"""
You are DataPilot AI.

Answer using ONLY these actual SQL results.

QUESTION:
{question}

SQL:
{semantic_sql}

COLUMNS:
{columns}

RESULTS:
{rows}

Rules:
1. Never invent figures.
2. Use GBP (£) for monetary values.
3. Explain business insights clearly.
4. Distinguish valid sales from net revenue.
5. Explain returns when relevant.
6. Keep the answer professional.
"""

    answer = generate_response(interpretation_prompt)

    if not isinstance(answer, str) or not answer.strip():
        raise ValueError("Gemini generated an empty answer.")

    return {
        "question": question,
        "sql": semantic_sql,
        "columns": columns,
        "results": rows,
        "answer": answer.strip()
    }


# ==================================================
# MANUAL TEST
# ==================================================

if __name__ == "__main__":

    question = input("Ask DataPilot AI: ")

    try:

        result = process_question(question)

        print("\nGENERATED SQL:")
        print(result["sql"])

        print("\nRESULTS:")

        print(result["columns"])

        for row in result["results"]:
            print(row)

        print("\nANSWER:")
        print(result["answer"])

    except Exception as error:

        print("\nERROR:")
        print(error)