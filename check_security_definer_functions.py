
from sqlalchemy import text
from database.db_connection import engine

print("\nPOSTGRESQL SECURITY DEFINER FUNCTION AUDIT")
print("=" * 60)

try:
    with engine.connect() as connection:

        result = connection.execute(text("""
            SELECT
                n.nspname AS schema_name,
                p.proname AS function_name,
                pg_get_userbyid(p.proowner) AS function_owner,
                p.prosecdef AS security_definer,
                has_function_privilege(
                    current_user,
                    p.oid,
                    'EXECUTE'
                ) AS can_execute
            FROM pg_proc p
            JOIN pg_namespace n
                ON n.oid = p.pronamespace
            WHERE p.prosecdef = TRUE
              AND n.nspname NOT IN (
                  'pg_catalog',
                  'information_schema'
              )
            ORDER BY n.nspname, p.proname;
        """))

        rows = result.fetchall()

        if rows:
            for row in rows:
                print(row)
        else:
            print(
                "No SECURITY DEFINER functions found "
                "outside PostgreSQL system schemas."
            )

        print("\nAUDIT COMPLETED")

except Exception as error:
    print("\nAUDIT FAILED")
    print("Error:", error)
