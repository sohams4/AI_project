
from sqlalchemy import text
from database.db_connection import engine

print("\nPOSTGRESQL TIMEOUT VERIFICATION")
print("=" * 50)

try:
    with engine.connect() as connection:

        result = connection.execute(text("""
            SELECT
                current_user,
                current_database(),

                current_setting(
                    'idle_in_transaction_session_timeout'
                ) AS idle_transaction_timeout,

                current_setting(
                    'idle_session_timeout'
                ) AS idle_session_timeout,

                current_setting(
                    'lock_timeout'
                ) AS lock_timeout,

                current_setting(
                    'statement_timeout'
                ) AS statement_timeout,

                current_setting(
                    'idle_in_transaction_session_timeout'
                )::interval = INTERVAL '60 seconds'
                    AS idle_transaction_ok,

                current_setting(
                    'idle_session_timeout'
                )::interval = INTERVAL '5 minutes'
                    AS idle_session_ok,

                current_setting(
                    'lock_timeout'
                )::interval = INTERVAL '2 seconds'
                    AS lock_timeout_ok,

                current_setting(
                    'statement_timeout'
                )::interval = INTERVAL '15 seconds'
                    AS statement_timeout_ok;
        """))

        row = result.fetchone()

        print("\nDatabase connection successful!")
        print("Current user:", row[0])
        print("Database:", row[1])

        print("\nEffective timeout settings:")
        print("Idle transaction timeout:", row[2])
        print("Idle session timeout:", row[3])
        print("Lock timeout:", row[4])
        print("Statement timeout:", row[5])

        checks = {
            "Idle transaction timeout": row[6],
            "Idle session timeout": row[7],
            "Lock timeout": row[8],
            "Statement timeout": row[9],
        }

        print("\nVERIFICATION RESULTS")
        print("-" * 50)

        for setting, passed in checks.items():
            print(f"{setting}: {'PASS' if passed else 'FAIL'}")

        if all(checks.values()):
            print("\nOverall result: ALL CHECKS PASSED")
        else:
            print("\nOverall result: SOME CHECKS FAILED")

except Exception as error:
    print("\nDatabase verification failed.")
    print("Error:", error)

finally:
    print("\nVerification script finished.")
