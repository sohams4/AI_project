
import pytest

from sqlalchemy import text
from sqlalchemy.exc import DBAPIError

from database.db_connection import engine

from ai.sql_assistant import (
    QUERY_TIMEOUT_MS,
    LOCK_TIMEOUT_MS,
)


def test_statement_timeout_enforcement_and_connection_recovery():

    """
    Verify PostgreSQL actually cancels a query when the
    application-configured statement timeout is exceeded.

    This is an isolated database-level test. It deliberately
    bypasses the application's SQL validator and does not
    change the production SQL allowlist.
    """

    print("\nDATAPILOT AI STATEMENT TIMEOUT ENFORCEMENT")
    print("=" * 55)

    with engine.connect() as connection:

        # ------------------------------------------
        # 1. EXECUTE CONTROLLED TIMEOUT TEST
        # ------------------------------------------

        with pytest.raises(DBAPIError) as error:

            with connection.begin():

                connection.execute(
                    text("SET TRANSACTION READ ONLY")
                )

                connection.execute(
                    text(
                        "SET LOCAL statement_timeout = "
                        f"'{QUERY_TIMEOUT_MS}ms'"
                    )
                )

                connection.execute(
                    text(
                        "SET LOCAL lock_timeout = "
                        f"'{LOCK_TIMEOUT_MS}ms'"
                    )
                )

                # Fixed test delay exceeds the 10-second
                # application statement timeout.

                connection.execute(
                    text("SELECT pg_sleep(12)")
                )

        # ------------------------------------------
        # 2. VERIFY POSTGRESQL CANCELLATION
        # ------------------------------------------

        original_error = error.value.orig

        sqlstate = getattr(
            original_error,
            "pgcode",
            None
        )

        print("\nPostgreSQL SQLSTATE:", sqlstate)

        assert sqlstate == "57014", (
            "Expected PostgreSQL query cancellation "
            "due to statement timeout."
        )

        print(
            "PASS: PostgreSQL cancelled the query "
            "after the configured statement timeout."
        )

        # ------------------------------------------
        # 3. VERIFY CONNECTION RECOVERY
        # ------------------------------------------

        result = connection.execute(
            text("SELECT 1")
        ).scalar_one()

        assert result == 1

        print(
            "PASS: Database connection remains usable "
            "after timeout and transaction rollback."
        )

        # Close the transaction started by SELECT 1.
        connection.rollback()

    print("\nSTATEMENT TIMEOUT TEST COMPLETED")


