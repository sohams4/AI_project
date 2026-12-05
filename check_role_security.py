
from sqlalchemy import text
from database.db_connection import engine

try:
    with engine.connect() as connection:

        print("\nPOSTGRESQL ROLE SECURITY AUDIT")

        query = text("""
            SELECT
                rolname,
                rolsuper,
                rolinherit,
                rolcreaterole,
                rolcreatedb,
                rolcanlogin,
                rolreplication,
                rolbypassrls
            FROM pg_roles
            WHERE rolname = current_user;
        """)

        for row in connection.execute(query):
            print("\nApplication role:")
            print(row)

        membership_query = text("""
            SELECT
                parent.rolname AS granted_role,
                member.rolname AS member_role,
                am.admin_option
            FROM pg_auth_members am
            JOIN pg_roles parent
                ON parent.oid = am.roleid
            JOIN pg_roles member
                ON member.oid = am.member
            WHERE member.rolname = current_user;
        """)

        print("\nDirect role memberships:")

        memberships = connection.execute(
            membership_query
        ).fetchall()

        if memberships:
            for membership in memberships:
                print(membership)
        else:
            print("No direct role memberships found.")

finally:
    engine.dispose()
