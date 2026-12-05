
from sqlalchemy import text

from database.db_connection import engine


SETTINGS = [
    "idle_in_transaction_session_timeout",
    "statement_timeout",
    "lock_timeout",
    "idle_session_timeout",
    "transaction_timeout",
]


def main():

    print("=" * 65)
    print("DATAPILOT AI - IDLE TRANSACTION POLICY AUDIT")
    print("=" * 65)

    try:

        with engine.connect() as connection:

            # ----------------------------------
            # 1. DATABASE IDENTITY
            # ----------------------------------

            print("\n1. DATABASE IDENTITY")

            identity = connection.execute(
                text("""
                    SELECT
                        current_user,
                        session_user,
                        current_database()
                """)
            ).fetchone()

            print("Current user:", identity[0])
            print("Session user:", identity[1])
            print("Database:", identity[2])

            # ----------------------------------
            # 2. EFFECTIVE POSTGRESQL SETTINGS
            # ----------------------------------

            print("\n2. EFFECTIVE POSTGRESQL SETTINGS")

            for setting in SETTINGS:

                result = connection.execute(
                    text("""
                        SELECT
                            name,
                            setting,
                            unit,
                            source
                        FROM pg_settings
                        WHERE name = :setting
                    """),
                    {"setting": setting}
                ).fetchone()

                if result:
                    print(result)
                else:
                    print(setting, "not available")

            # ----------------------------------
            # 3. ROLE CONFIGURATION
            # ----------------------------------

            print("\n3. ROLE-SPECIFIC CONFIGURATION")

            role_settings = connection.execute(
                text("""
                    SELECT
                        rolname,
                        rolconfig
                    FROM pg_roles
                    WHERE rolname = current_user
                """)
            ).fetchone()

            print(role_settings)

            # ----------------------------------
            # 4. DATABASE-SPECIFIC CONFIGURATION
            # ----------------------------------

            print("\n4. DATABASE-SPECIFIC CONFIGURATION")

            database_settings = connection.execute(
                text("""
                    SELECT
                        d.datname,
                        r.rolname,
                        s.setconfig
                    FROM pg_db_role_setting s
                    JOIN pg_database d
                        ON d.oid = s.setdatabase
                    LEFT JOIN pg_roles r
                        ON r.oid = s.setrole
                    WHERE d.datname = current_database()
                    ORDER BY r.rolname NULLS FIRST
                """)
            ).fetchall()

            if database_settings:

                for setting in database_settings:
                    print(setting)

            else:

                print(
                    "No database-specific settings configured."
                )

            # ----------------------------------
            # 5. TRANSACTION STATUS
            # ----------------------------------

            print("\n5. TRANSACTION STATUS")

            transaction_status = connection.execute(
                text("""
                    SELECT
                        current_setting(
                            'transaction_read_only'
                        )
                """)
            ).scalar_one()

            print(
                "Transaction read-only:",
                transaction_status
            )

        # ----------------------------------
        # AUDIT COMPLETED
        # ----------------------------------

        print("\n" + "=" * 65)
        print("IDLE TRANSACTION POLICY AUDIT COMPLETED")
        print("=" * 65)

    except Exception:

        print("\nAUDIT FAILED")
        raise

    finally:

        engine.dispose()


if __name__ == "__main__":
    main()
