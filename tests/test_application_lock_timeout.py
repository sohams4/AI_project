
import time

import pytest

from sqlalchemy import text
from sqlalchemy.exc import DBAPIError

from database.db_connection import engine

from ai.sql_assistant import LOCK_TIMEOUT_MS


def test_application_lock_timeout_enforcement():

    print("\nDATAPILOT AI LOCK TIMEOUT ENFORCEMENT")
    print("=" * 55)

    # Fixed, dedicated advisory lock key for this test.
    lock_key_1 = 18473
    lock_key_2 = 90210

    setup_connection = engine.connect()

    try:

        # ------------------------------------------
        # 1. CONNECTION A ACQUIRES ADVISORY LOCK
        # ------------------------------------------

        setup_transaction = setup_connection.begin()

        setup_connection.execute(
            text(
                "SELECT pg_advisory_xact_lock("
                ":key1, :key2)"
            ),
            {
                "key1": lock_key_1,
                "key2": lock_key_2,
            }
        )

        print(
            "\nPASS: Connection A acquired advisory lock."
        )

        # ------------------------------------------
        # 2. CONNECTION B ATTEMPTS SAME LOCK
        # ------------------------------------------

        with engine.connect() as blocked_connection:

            start_time = time.monotonic()

            with pytest.raises(DBAPIError) as error:

                with blocked_connection.begin():

                    # Application-style read-only transaction.
                    blocked_connection.execute(
                        text("SET TRANSACTION READ ONLY")
                    )

                    # Apply application lock timeout.
                    blocked_connection.execute(
                        text(
                            "SET LOCAL lock_timeout = "
                            f"'{LOCK_TIMEOUT_MS}ms'"
                        )
                    )

                    # This must wait for Connection A.
                    blocked_connection.execute(
                        text(
                            "SELECT pg_advisory_xact_lock("
                            ":key1, :key2)"
                        ),
                        {
                            "key1": lock_key_1,
                            "key2": lock_key_2,
                        }
                    )

            elapsed = time.monotonic() - start_time

            # --------------------------------------
            # 3. VERIFY POSTGRESQL LOCK CANCELLATION
            # --------------------------------------

            original_error = error.value.orig

            sqlstate = getattr(
                original_error,
                "pgcode",
                None
            )

            print("\nPostgreSQL SQLSTATE:", sqlstate)

            print(
                "Elapsed time:",
                round(elapsed, 2),
                "seconds"
            )

            assert sqlstate == "55P03", (
                "Expected PostgreSQL lock timeout "
                "SQLSTATE 55P03."
            )

            assert elapsed >= 1.5, (
                "Lock timeout occurred earlier than expected."
            )

            assert elapsed < 8, (
                "Lock timeout took unexpectedly long."
            )

            print(
                "PASS: PostgreSQL cancelled the blocked "
                "advisory lock request."
            )

            # --------------------------------------
            # 4. VERIFY CONNECTION RECOVERY
            # --------------------------------------

            result = blocked_connection.execute(
                text("SELECT 1")
            ).scalar_one()

            assert result == 1

            blocked_connection.rollback()

            print(
                "PASS: Connection B recovered successfully."
            )

        # ------------------------------------------
        # 5. RELEASE CONNECTION A LOCK
        # ------------------------------------------

        setup_transaction.rollback()

        print(
            "PASS: Connection A released its advisory lock."
        )

    finally:

        if setup_connection.in_transaction():
            setup_connection.rollback()

        setup_connection.close()

    print("\nLOCK TIMEOUT TEST COMPLETED")
