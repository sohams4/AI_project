
from sqlalchemy import text
from database.db_connection import engine

try:
    with engine.connect() as connection:

        print("\nDatabase:", connection.execute(
            text("SELECT current_database()")
        ).scalar())

        print("User:", connection.execute(
            text("SELECT current_user")
        ).scalar())

        query = text("""
            SELECT
                table_schema,
                table_name,
                has_table_privilege(
                    current_user,
                    quote_ident(table_schema) || '.' ||
                    quote_ident(table_name),
                    'SELECT'
                ) AS can_read
            FROM information_schema.tables
            WHERE table_schema NOT IN (
                'pg_catalog',
                'information_schema'
            )
            ORDER BY table_schema, table_name;
        """)

        print("\nDatabase table permissions:")

        for row in connection.execute(query):
            print(row)

finally:
    engine.dispose()
