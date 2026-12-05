from sqlalchemy import text
from database.db_connection import engine


def main():

    print("\nDATAPILOT AI - EFFECTIVE PRIVILEGE AUDIT")
    print("=" * 55)

    query = text("""
        SELECT
            has_table_privilege(
                'datapilot_readonly',
                'public.online_retail',
                'SELECT'
            ) AS can_select,

            has_table_privilege(
                'datapilot_readonly',
                'public.online_retail',
                'INSERT'
            ) AS can_insert,

            has_table_privilege(
                'datapilot_readonly',
                'public.online_retail',
                'UPDATE'
            ) AS can_update,

            has_table_privilege(
                'datapilot_readonly',
                'public.online_retail',
                'DELETE'
            ) AS can_delete,

            has_table_privilege(
                'datapilot_readonly',
                'public.online_retail',
                'TRUNCATE'
            ) AS can_truncate
    """)

    try:

        with engine.connect() as connection:

            result = connection.execute(query).mappings().one()

            for permission, value in result.items():
                print(f"{permission}: {value}")

            secure = (
                result["can_select"]
                and not result["can_insert"]
                and not result["can_update"]
                and not result["can_delete"]
                and not result["can_truncate"]
            )

            print("\nSECURITY RESULT")

            print(
                "READONLY PRIVILEGE CHECK PASSED"
                if secure
                else "READONLY PRIVILEGE CHECK FAILED"
            )

    except Exception as error:
        print("AUDIT FAILED:", error)

    finally:
        engine.dispose()


if __name__ == "__main__":
    main()