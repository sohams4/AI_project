
from sqlalchemy import text
from database.db_connection import engine

try:
    with engine.connect() as connection:

        print("\nPOSTGRESQL DEFAULT PRIVILEGES AUDIT")

        defaults = connection.execute(text("""
            SELECT
                pg_get_userbyid(d.defaclrole) AS owner_role,
                n.nspname AS schema_name,
                d.defaclobjtype AS object_type,
                d.defaclacl AS default_acl
            FROM pg_default_acl d
            LEFT JOIN pg_namespace n
                ON n.oid = d.defaclnamespace
            ORDER BY
                owner_role,
                schema_name,
                object_type;
        """))

        rows = defaults.fetchall()

        if rows:
            for row in rows:
                print(row)
        else:
            print("No custom default privileges configured.")

        print("\nDATABASE PUBLIC SCHEMA DEFAULT ACL")

        schema_defaults = connection.execute(text("""
            SELECT
                n.nspname,
                n.nspacl
            FROM pg_namespace n
            WHERE n.nspname = 'public';
        """))

        for row in schema_defaults:
            print(row)

finally:
    engine.dispose()
