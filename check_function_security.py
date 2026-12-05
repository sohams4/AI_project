
from sqlalchemy import text
from database.db_connection import engine

try:
    with engine.connect() as connection:

        print("\nPOSTGRESQL FUNCTION SECURITY AUDIT")

        functions = connection.execute(text("""
            SELECT
                n.nspname AS schema_name,
                p.proname AS function_name,
                has_function_privilege(
                    current_user,
                    p.oid,
                    'EXECUTE'
                ) AS can_execute
            FROM pg_proc p
            JOIN pg_namespace n
                ON n.oid = p.pronamespace
            WHERE n.nspname = 'public'
            ORDER BY p.proname;
        """))

        function_rows = functions.fetchall()

        if function_rows:
            for row in function_rows:
                print(row)
        else:
            print("No functions found in public schema.")

        print("\nPOSTGRESQL SEQUENCE SECURITY AUDIT")

        sequences = connection.execute(text("""
            SELECT
                schemaname,
                sequencename,
                has_sequence_privilege(
                    current_user,
                    quote_ident(schemaname) || '.' ||
                    quote_ident(sequencename),
                    'USAGE'
                ) AS can_use,
                has_sequence_privilege(
                    current_user,
                    quote_ident(schemaname) || '.' ||
                    quote_ident(sequencename),
                    'UPDATE'
                ) AS can_update
            FROM pg_sequences
            WHERE schemaname = 'public'
            ORDER BY sequencename;
        """))

        sequence_rows = sequences.fetchall()

        if sequence_rows:
            for row in sequence_rows:
                print(row)
        else:
            print("No sequences found in public schema.")

finally:
    engine.dispose()
