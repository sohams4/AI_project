
import pytest

from sqlalchemy import text

from database.db_connection import engine
from ai.sql_assistant import execute_sql


# ==================================================
# TEST 1: SUCCESSFUL TRANSACTION CLEANUP
# ==================================================

def test_successful_transaction_cleanup():

    print("\nTEST: SUCCESSFUL TRANSACTION CLEANUP")

    initial_checked_out = engine.pool.checkedout()

    columns, rows = execute_sql("""
        SELECT COUNT(*) AS total_records
        FROM public."Assignment"
    """)

    assert rows[0][0] == 536641

    assert engine.pool.checkedout() == initial_checked_out

    print("PASS: Query executed successfully.")
    print("PASS: Connection returned to pool.")


# ==================================================
# TEST 2: DATABASE ERROR CLEANUP
# ==================================================

def test_database_error_transaction_cleanup():

    print("\nTEST: DATABASE ERROR CLEANUP")

    initial_checked_out = engine.pool.checkedout()

    with pytest.raises(Exception):

        execute_sql("""
            SELECT *
            FROM public."Assignment"
            WHERE nonexistent_column = 1
        """)

    assert engine.pool.checkedout() == initial_checked_out

    print("PASS: PostgreSQL rejected invalid SQL.")
    print("PASS: Transaction cleanup completed.")
    print("PASS: No connection remained checked out.")


# ==================================================
# TEST 3: CONNECTION REUSE AFTER DATABASE ERROR
# ==================================================

def test_connection_reuse_after_database_error():

    print("\nTEST: CONNECTION REUSE AFTER DATABASE ERROR")

    initial_checked_out = engine.pool.checkedout()

    with pytest.raises(Exception):

        execute_sql("""
            SELECT *
            FROM public."Assignment"
            WHERE nonexistent_column = 1
        """)

    # Execute another query using the application engine.
    with engine.connect() as connection:

        result = connection.execute(
            text("SELECT 1")
        ).scalar_one()

    assert result == 1

    assert engine.pool.checkedout() == initial_checked_out

    print("PASS: Failed query handled.")
    print("PASS: Subsequent database query succeeded.")
    print("PASS: Connection returned to pool.")
# ==================================================
# TEST 4: SQL VALIDATION FAILURE CLEANUP
# ==================================================

def test_sql_validation_failure_does_not_acquire_connection():

    print("\nTEST: SQL VALIDATION FAILURE CLEANUP")

    initial_checked_out = engine.pool.checkedout()

    with pytest.raises(ValueError):

        execute_sql("""
            SELECT *
            FROM public.unauthorized_table
        """)

    final_checked_out = engine.pool.checkedout()

    assert final_checked_out == initial_checked_out

    print("PASS: Unauthorized table rejected.")
    print("PASS: Database connection was not acquired.")
    print("PASS: Connection pool unchanged.")
    
# ==================================================
# TEST 5: STATEMENT TIMEOUT CLEANUP
# ==================================================

def test_statement_timeout_cleanup():

    print("\nTEST: STATEMENT TIMEOUT CLEANUP")

    initial_checked_out = engine.pool.checkedout()

    with pytest.raises(Exception):

        execute_sql("""
            SELECT *
            FROM public."Assignment"
            CROSS JOIN (
                SELECT pg_sleep(15)
            ) AS delay
        """)

    assert engine.pool.checkedout() == initial_checked_out

    # Verify subsequent database connectivity.

    with engine.connect() as connection:

        health = connection.execute(
            text("SELECT 1")
        ).scalar_one()

    assert health == 1

    assert engine.pool.checkedout() == initial_checked_out

    print("PASS: Statement timeout handled.")
    print("PASS: Transaction cleanup completed.")
    print("PASS: Subsequent query succeeded.")
    print("PASS: No connection leak detected.")
