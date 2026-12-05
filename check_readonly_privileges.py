
from sqlalchemy import text
from database.db_connection import engine

try:
    with engine.connect() as connection:

        print("\nREADONLY ROLE PRIVILEGE AUDIT")

        query = text("""
            SELECT
                grantee,
                table_schema,
                table_name,
                privilege_type
            FROM information_schema.role_table_grants
            WHERE grantee = 'datapilot_readonly'
            ORDER BY table_schema, table_name, privilege_type;
        """)

        rows = connection.execute(query).fetchall()

        if rows:
            for row in rows:
                print(row)
        else:
            print("No direct table grants found.")

        print("\nSchema privileges:")

        schema_query = text("""
            SELECT
                n.nspname,
                has_schema_privilege(
                    'datapilot_app',
                    n.oid,
                    'USAGE'
                ) AS can_use,
                has_schema_privilege(
                    'datapilot_app',
                    n.oid,
                    'CREATE'
                ) AS can_create
            FROM pg_namespace n
            WHERE n.nspname NOT LIKE 'pg_%'
              AND n.nspname <> 'information_schema'
            ORDER BY n.nspname;
        """)

        for row in connection.execute(schema_query):
            print(row)

finally:
    engine.dispose()
