
import time

import pytest

from sqlalchemy import create_engine, text
from sqlalchemy.pool import NullPool

from database.db_connection import DATABASE_URL


def test_stale_connection_recovery():

    print("\nDATAPILOT AI - STALE CONNECTION RECOVERY")
    print("=" * 55)

    # --------------------------------------------------
    # 1. TARGET ENGINE
    # --------------------------------------------------

    target_engine = create_engine(
        DATABASE_URL,
        pool_size=1,
        max_overflow=0,
        pool_pre_ping=True,
        pool_recycle=240,
        pool_timeout=10,
        connect_args={
            "connect_timeout": 10,
        },
    )

    # --------------------------------------------------
    # 2. ADMINISTRATIVE ENGINE
    # --------------------------------------------------

    # NullPool ensures a separate physical connection.
    # This connection is never stored in a connection pool.

    admin_engine = create_engine(
        DATABASE_URL,
        poolclass=NullPool,
        connect_args={
            "connect_timeout": 10,
        },
    )

    try:

        # --------------------------------------------------
        # STEP 1: ESTABLISH TARGET CONNECTION
        # --------------------------------------------------

        print("\nSTEP 1: Establish target connection")

        with target_engine.connect() as connection:

            old_pid = connection.execute(
                text("SELECT pg_backend_pid()")
            ).scalar_one()

            print("Original backend PID:", old_pid)

        print("PASS: Target connection returned to pool.")

        assert target_engine.pool.checkedin() == 1

        # --------------------------------------------------
        # STEP 2: TERMINATE TARGET CONNECTION
        # --------------------------------------------------

        print("\nSTEP 2: Terminate target PostgreSQL session")

        with admin_engine.connect() as admin_connection:

            admin_pid = admin_connection.execute(
                text("SELECT pg_backend_pid()")
            ).scalar_one()

            print("Administrative backend PID:", admin_pid)

            assert admin_pid != old_pid, (
                "Administrative connection must be "
                "different from target connection."
            )

            terminated = admin_connection.execute(
                text(
                    "SELECT pg_terminate_backend(:pid)"
                ),
                {"pid": old_pid},
            ).scalar_one()

            admin_connection.commit()

            print("Termination result:", terminated)

            assert terminated is True, (
                "PostgreSQL did not terminate the target session."
            )

        print("PASS: Target session terminated.")

        # --------------------------------------------------
        # STEP 3: REQUEST STALE POOLED CONNECTION
        # --------------------------------------------------

        print("\nSTEP 3: Request pooled connection")

        start_time = time.monotonic()

        with target_engine.connect() as connection:

            new_pid = connection.execute(
                text("SELECT pg_backend_pid()")
            ).scalar_one()

            health = connection.execute(
                text("SELECT 1")
            ).scalar_one()

        elapsed = time.monotonic() - start_time

        print("Original backend PID:", old_pid)
        print("Replacement backend PID:", new_pid)
        print("Health check:", health)
        print("Recovery time:", round(elapsed, 3), "seconds")

        # --------------------------------------------------
        # STEP 4: VERIFY RECOVERY
        # --------------------------------------------------

        print("\nSTEP 4: Verify stale connection recovery")

        assert new_pid != old_pid, (
            "Stale connection was not replaced."
        )

        assert health == 1

        assert elapsed < 10

        print("PASS: SQLAlchemy detected stale connection.")
        print("PASS: Replacement connection established.")
        print("PASS: Replacement connection is operational.")

        # --------------------------------------------------
        # STEP 5: VERIFY CONNECTION CLEANUP
        # --------------------------------------------------

        print("\nSTEP 5: Verify connection pool cleanup")

        assert target_engine.pool.checkedout() == 0

        print(target_engine.pool.status())

        print("PASS: Connection returned to target pool.")

        print("\nSTALE CONNECTION RECOVERY TEST PASSED")

    finally:

        admin_engine.dispose()
        target_engine.dispose()

        print("\nBoth test engines disposed.")


