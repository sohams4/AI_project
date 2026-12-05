
import pytest

from sqlalchemy.exc import DBAPIError

from ai.sql_assistant import execute_sql


# ==================================================
# DATAPILOT AI
# APPLICATION-LEVEL READ-ONLY SECURITY TESTS
# ==================================================


def test_application_executes_readonly_select():

    """
    Verify that normal SELECT queries execute
    successfully through the application.
    """

    query = """
        SELECT COUNT(*) AS total_records
        FROM public."Assignment"
    """

    columns, rows = execute_sql(query)

    assert "total_records" in columns
    assert len(rows) == 1
    assert rows[0][0] == 536641

    print("\nPASS: Normal SELECT executed successfully.")


def test_application_enforces_readonly_transaction():

    """
    Verify PostgreSQL read-only transaction enforcement.

    SELECT FOR UPDATE is a SELECT statement, but PostgreSQL
    prohibits row locking inside a read-only transaction.

    This test exercises the actual application execution path.
    """

    query = """
        SELECT *
        FROM public."Assignment"
        LIMIT 1
        FOR UPDATE
    """

    with pytest.raises(DBAPIError) as error:

        execute_sql(query)

    error_message = str(error.value).lower()

    assert "read-only transaction" in error_message

    print(
        "\nPASS: PostgreSQL rejected SELECT FOR UPDATE "
        "inside the application read-only transaction."
    )
