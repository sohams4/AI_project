
from sqlalchemy import text
from database.db_connection import engine

try:
    with engine.connect() as connection:

        print("\nPOSTGRESQL DATABASE SECURITY AUDIT")

        database = connection.execute(text("""
            SELECT
                d.datname,
                pg_get_userbyid(d.datdba) AS database_owner,
                d.datacl,
                has_database_privilege(
                    current_user,
                    d.oid,
                    'CONNECT'
                ) AS can_connect,
                has_database_privilege(
                    current_user,
                    d.oid,
                    'CREATE'
                ) AS can_create,
                has_database_privilege(
                    current_user,
                    d.oid,
                    'TEMP'
                ) AS can_create_temp
            FROM pg_database d
            WHERE d.datname = current_database();
        """))

        for row in database:
            print(row)

        print("\nPOSTGRESQL SCHEMA SECURITY AUDIT")

        schemas = connection.execute(text("""
            SELECT
                n.nspname AS schema_name,
                pg_get_userbyid(n.nspowner) AS schema_owner,
                n.nspacl,
                has_schema_privilege(
                    current_user,
                    n.oid,
                    'USAGE'
                ) AS can_use,
                has_schema_privilege(
                    current_user,
                    n.oid,
                    'CREATE'
                ) AS can_create
            FROM pg_namespace n
            WHERE n.nspname NOT IN (
                'information_schema',
                'pg_catalog'
            )
            AND n.nspname NOT LIKE 'pg_toast%'
            ORDER BY n.nspname;
        """))

        schema_rows = schemas.fetchall()

        for row in schema_rows:
            print(row)

finally:
    engine.dispose()
