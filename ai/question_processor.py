
import re

from ai.llm_client import generate_response
from ai.sql_assistant import validate_sql, execute_sql
from ai.sql_semantic_validator import validate_sql_semantics


# ==================================================
# DATABASE SCHEMA
# ==================================================

DATABASE_SCHEMA = """
Table: public."Assignment"

Columns:
- "InvoiceNo" TEXT
- "StockCode" TEXT
- "Description" TEXT
- "Quantity" INTEGER
- "InvoiceDate" TIMESTAMP
- "UnitPrice" NUMERIC
- "CustomerID" NUMERIC
- "Country" TEXT
- "missing_description" BOOLEAN
- "missing_customer_id" BOOLEAN
- "negative_quantity" BOOLEAN
- "invalid_price" BOOLEAN
- "cancelled_invoice" BOOLEAN

Business rules:

1. Net recorded revenue:
   SUM("Quantity" * "UnitPrice")
   across all records.

2. Valid sales revenue:
   SUM("Quantity" * "UnitPrice")
   WHERE "cancelled_invoice" = FALSE
   AND "invalid_price" = FALSE
   AND "Quantity" > 0.

3. Returns:
   Records where "Quantity" < 0.

4. Report returns separately when relevant.

5. Cancelled invoices must be excluded from
   valid sales revenue.

6. Do not confuse net recorded revenue from
   valid sales revenue.

7. Do not assume all returns are cancelled invoices.
"""


# ==================================================
# SQL GENERATION
# ==================================================

def generate_sql(question):
    """Generate PostgreSQL SQL using Gemini."""

    if not isinstance(question, str) or not question.strip():
        raise ValueError("Question cannot be empty.")

    prompt = f"""
You are the SQL generation engine for DataPilot AI.

DATABASE SCHEMA:
{DATABASE_SCHEMA}

STRICT RULES:

1. Generate only SELECT queries.
2. Only access public."Assignment".
3. Never invent database tables or columns.
4. Use exact quoted column names.
5. Generate PostgreSQL-compatible SQL.
6. Do not generate multiple statements.
7. Do not use markdown code fences.
8. Return only SQL.
9. Do not include explanations.
10. Follow all business rules.
11. Use valid sales filters when asking
    for valid sales revenue.
12. Use all records when asking for
    net recorded revenue.
13. Do not exclude returns unless the
    question specifically asks for valid sales.
14. Use appropriate GROUP BY and ORDER BY.
15. Use LIMIT when the user requests top N results.

User question:
{question}
"""

    response = generate_response(prompt)

    if not isinstance(response, str):
        raise ValueError("Gemini returned an invalid response.")

    sql = response.strip()

    # Remove Markdown SQL code fences.

    sql = re.sub(
        r"^```(?:sql)?\s*",
        "",
        sql,
        flags=re.IGNORECASE
    )

    sql = re.sub(
        r"\s*```$",
        "",
        sql
    )

    if not sql:
        raise ValueError("Gemini generated empty SQL.")

    return sql.strip()


# ==================================================
# QUESTION PROCESSOR
# ==================================================

def process_question(question):
    """
    Generate SQL, validate security and semantics,
    execute the query, and generate a business answer.
    """

    if not isinstance(question, str) or not question.strip():
        raise ValueError("Question cannot be empty.")

    # STEP 1: Generate SQL

    sql = generate_sql(question)

    # STEP 2: Security validation

    safe_sql = validate_sql(sql)

    # STEP 3: Business semantic validation

    semantic_sql = validate_sql_semantics(
        question,
        safe_sql
    )

    # STEP 4: Execute validated SQL

    columns, rows = execute_sql(semantic_sql)

    # STEP 5: Interpret actual database results

    interpretation_prompt = f"""
You are DataPilot AI, a professional
business intelligence and data analytics assistant.

Answer the user's question using ONLY
the actual SQL query results.

USER QUESTION:
{question}

SQL EXECUTED:
{semantic_sql}

RESULT COLUMNS:
{columns}

ACTUAL QUERY RESULTS:
{rows}

INSTRUCTIONS:

1. Give a clear and accurate answer.
2. Use actual values from SQL results.
3. Never invent numbers or facts.
4. Explain important business insights briefly.
5. Format monetary values clearly.
6. Use £ as the currency symbol for this
   UK retail dataset.
7. Distinguish net recorded revenue from
   valid sales revenue.
8. Explain whether returns are included.
9. Do not claim that a result is valid sales
   revenue unless the SQL uses the required
   valid sales filters.
10. Present rankings in descending order
    when appropriate.
11. If no records are returned, explain that
    no matching records were found.
12. Keep the answer professional and readable.

Return the final business answer.
"""

    # STEP 6: Generate final answer

    answer = generate_response(interpretation_prompt)

    if not isinstance(answer, str):
        raise ValueError("Gemini generated an invalid answer.")

    if not answer.strip():
        raise ValueError("Gemini generated an empty answer.")

    return {
        "question": question,
        "sql": semantic_sql,
        "columns": columns,
        "results": rows,
        "answer": answer
    }


# ==================================================
# MANUAL TESTING
# ==================================================

if __name__ == "__main__":

    print("\n" + "=" * 55)
    print("       DATAPILOT AI - GEMINI SQL ASSISTANT")
    print("=" * 55)

    question = input("\nAsk a data analytics question: ")

    try:

        result = process_question(question)

        print("\n" + "=" * 55)
        print("GENERATED AND VALIDATED SQL")
        print("=" * 55)

        print(result["sql"])

        print("\n" + "=" * 55)
        print("QUERY RESULTS")
        print("=" * 55)

        print("Columns:", result["columns"])

        for row in result["results"]:
            print(row)

        print("\n" + "=" * 55)
        print("DATAPILOT AI ANSWER")
        print("=" * 55)

        print(result["answer"])

        print("\n" + "=" * 55)
        print("QUESTION PROCESSED SUCCESSFULLY")
        print("=" * 55)

    except Exception as error:

        print("\n" + "=" * 55)
        print("ERROR")
        print("=" * 55)

        print(str(error))
