
from sqlalchemy import text
from database.db_connection import engine

try:
    with engine.connect() as connection:

        print("\nINHERITED ROLE SECURITY AUDIT")

        roles = connection.execute(text("""
            SELECT
                member.rolname AS member_role,
                granted.rolname AS inherited_role,
                membership.admin_option,
                membership.set_option,
                membership.inherit_option
            FROM pg_auth_members membership
            JOIN pg_roles granted
                ON granted.oid = membership.roleid
            JOIN pg_roles member
                ON member.oid = membership.member
            WHERE member.rolname = 'datapilot_app'
            ORDER BY granted.rolname;
        """))

        role_rows = roles.fetchall()

        if role_rows:
            for row in role_rows:
                print(row)
        else:
            print("No direct role memberships found.")

        print("\nEFFECTIVE ROLE PRIVILEGES")

        privileges = connection.execute(text("""
            SELECT
                current_user,
                current_role,
                rolsuper,
                rolcreaterole,
                rolcreatedb,
                rolreplication,
                rolbypassrls
            FROM pg_roles
            WHERE rolname = current_user;
        """))

        for row in privileges:
            print(row)

        print("\nINHERITED ROLE MEMBERSHIP CHECK")

        inherited = connection.execute(text("""
            SELECT
                rolname,
                pg_has_role(
                    current_user,
                    oid,
                    'USAGE'
                ) AS privileges_inherited
            FROM pg_roles
            WHERE rolname <> current_user
            ORDER BY rolname;
        """))

        for row in inherited:
            if row.privileges_inherited:
                print(row)

finally:
    engine.dispose()
