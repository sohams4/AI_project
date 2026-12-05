
from sqlalchemy import text
from database.db_connection import engine

print("\nDATAPILOT AI - CONNECTION CLEANUP TEST")
print("=" * 50)

try:
    # Check the initial connection pool status
    print("\nInitial pool status:")
    print(engine.pool.status())

    # First connection
    with engine.connect() as connection:
        result = connection.execute(text("SELECT 1")).scalar()
        print("\nFirst connection result:", result)

    print("\nAfter first connection closes:")
    print(engine.pool.status())

    # Second connection
    with engine.connect() as connection:
        result = connection.execute(text("SELECT 2")).scalar()
        print("\nSecond connection result:", result)

    print("\nAfter second connection closes:")
    print(engine.pool.status())

    print("\nCONNECTION CLEANUP TEST COMPLETED")

except Exception as error:
    print("\nCONNECTION CLEANUP TEST FAILED")
    print("Error:", error)

finally:
    print("\nTest finished.")
