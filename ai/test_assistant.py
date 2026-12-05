import pandas as pd

from ai.question_processor import generate_sql
from ai.sql_assistant import validate_sql, execute_sql


def ask_datapilot(question):

    """
    Convert natural-language questions into SQL,
    validate queries, execute them, and display results.
    """

    print("\n" + "=" * 70)
    print("DataPilot AI - Analytics Assistant")
    print("=" * 70)

    print(f"\nYour Question: {question}")

    try:

        # STEP 1: Generate SQL
        print("\n[STEP 1] Generating SQL...")

        sql_query = generate_sql(question)

        if not sql_query:
            print("\nSorry! I cannot understand this question yet.")
            return

        print("\nGenerated SQL:")
        print("-" * 70)
        print(sql_query)

        # STEP 2: Validate SQL
        print("\n[STEP 2] Validating SQL...")

        safe_query = validate_sql(sql_query)

        print("SQL validation successful!")

        # STEP 3: Execute SQL
        print("\n[STEP 3] Executing SQL against PostgreSQL...")

        columns, rows = execute_sql(safe_query)

        # STEP 4: Display results
        print("\n[STEP 4] Query Results")
        print("-" * 70)

        if not rows:

            print("No records found.")
            return

        # Convert SQLAlchemy rows into pandas DataFrame
        df = pd.DataFrame(
            [tuple(row) for row in rows],
            columns=list(columns)
        )

        # Display results
        print(df.to_string(index=False))

        print("\nNumber of rows returned:", len(df))

        print("\nColumn names:")
        print(list(df.columns))

        print("\nDataPilot AI query completed successfully!")

    except ValueError as error:

        print("\nQuestion or SQL validation error:")
        print(str(error))

    except Exception as error:

        print("\nAn error occurred while processing your question.")
        print("Error details:", str(error))


def main():

    print("\n" + "=" * 70)
    print("WELCOME TO DATAPILOT AI")
    print("Natural Language to SQL Analytics Assistant")
    print("=" * 70)

    # Test questions
    test_questions = [

        "Show me the top 10 countries by revenue.",

        "Which are the top 10 products?",

        "What is the total revenue?",

        "Show me the top 10 customers.",

        "How many cancelled invoices?",

        "Show monthly revenue."

    ]

    # Process all questions
    for question in test_questions:

        ask_datapilot(question)

    print("\n" + "=" * 70)
    print("ALL TEST QUESTIONS PROCESSED")
    print("=" * 70)


if __name__ == "__main__":

    main()
