
import time

from sqlalchemy import text
from database.db_connection import engine


def test_stale_connection():

    print("\nDATAPILOT AI - STALE CONNECTION TEST")
    print("=" * 50)

    try:
        print("\nStep 1: Establish database connection")

        with engine.connect() as connection:
            initial_pid = connection.execute(
                text("SELECT pg_backend_pid()")
            ).scalar()

            print("Initial PostgreSQL backend PID:", initial_pid)

        print("\nStep 2: Waiting 310 seconds...")
        print("PostgreSQL idle session timeout is 5 minutes.")

        time.sleep(310)

        print("\nStep 3: Requesting a connection from SQLAlchemy")

        with engine.connect() as connection:
            new_pid = connection.execute(
                text("SELECT pg_backend_pid()")
            ).scalar()

            print("New PostgreSQL backend PID:", new_pid)

            health = connection.execute(
                text("SELECT 1")
            ).scalar()

            print("Database health check:", health)

        print("\nSTALE CONNECTION TEST COMPLETED")

    except Exception as error:
        print("\nSTALE CONNECTION TEST FAILED")
        raise

    finally:
        print("\nTest finished.")
