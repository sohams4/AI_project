
from sqlalchemy import text
from database.db_connection import engine


SETTINGS = [
    "statement_timeout",
    "lock_timeout",
    "idle_in_transaction_session_timeout",
    "work_mem",
    "temp_file_limit",
    "max_parallel_workers_per_gather",
    "max_parallel_workers",
    "max_connections",
]


def main():
    print("\nPOSTGRESQL EFFECTIVE RESOURCE LIMIT AUDIT")

    with engine.connect() as connection:

        identity = connection.execute(text("""
            SELECT
                current_database(),
                current_user,
                session_user,
                version()
        """)).fetchone()

        print("\nDATABASE CONNECTION")
        print("Database:", identity[0])
        print("Current role:", identity[1])
        print("Session role:", identity[2])
        print("PostgreSQL:", identity[3])

        print("\nEFFECTIVE SESSION SETTINGS")

        for setting in SETTINGS:
            result = connection.execute(
                text("""
                    SELECT
                        name,
                        setting,
                        unit,
                        source,
                        reset_val,
                        context
                    FROM pg_settings
                    WHERE name = :setting
                """),
                {"setting": setting}
            ).fetchone()

            if result:
                print(result)

        print("\nROLE AND DATABASE CONFIGURATION")

        configurations = connection.execute(text("""
            SELECT
                COALESCE(d.datname, '*') AS database_name,
                COALESCE(r.rolname, '*') AS role_name,
                s.setconfig
            FROM pg_db_role_setting s
            LEFT JOIN pg_database d
                ON d.oid = s.setdatabase
            LEFT JOIN pg_roles r
                ON r.oid = s.setrole
            WHERE
                d.datname = current_database()
                OR s.setdatabase = 0
            ORDER BY database_name, role_name
        """)).fetchall()

        if configurations:
            for item in configurations:
                print(item)
        else:
            print("No database/role-specific configuration found.")

    print("\nAUDIT COMPLETED")


if __name__ == "__main__":
    main()
