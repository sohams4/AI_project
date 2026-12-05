
from sqlalchemy import text
from database.db_connection import engine

try:
    with engine.connect() as connection:

        result = connection.execute(text("""
            SELECT
                current_user,
                rolsuper,
                rolcreaterole
            FROM pg_roles
            WHERE rolname = current_user;
        """))

        print("\nDATABASE PERMISSION AUDIT")
        print("=" * 40)

        print(result.fetchone())

except Exception as error:
    print("Audit failed:", error)
