
import pytest

from ai.sql_assistant import validate_sql


# ==================================================
# VALID SELECT TESTS
# ==================================================

def test_valid_select_query():

    query = """
        SELECT *
        FROM public."Assignment"
        LIMIT 10;
    """

    assert validate_sql(query) is not None


def test_valid_aggregate_query():

    query = """
        SELECT COUNT(*)
        FROM public."Assignment";
    """

    assert validate_sql(query) is not None


def test_valid_cte_query():

    query = """
        WITH sales AS (
            SELECT *
            FROM public."Assignment"
        )
        SELECT *
        FROM sales;
    """

    assert validate_sql(query) is not None


def test_valid_recursive_cte_query():

    query = """
        WITH RECURSIVE numbers(n) AS (
            SELECT 1

            UNION ALL

            SELECT n + 1
            FROM numbers
            WHERE n < 10
        )
        SELECT *
        FROM numbers
        WHERE EXISTS (
            SELECT 1
            FROM public."Assignment"
        );
    """

    assert validate_sql(query) is not None


def test_accept_quoted_allowed_table():

    query = """
        SELECT *
        FROM "public"."Assignment";
    """

    assert validate_sql(query) is not None


def test_accept_sql_comments_in_allowed_query():

    query = """
        SELECT /* harmless comment */
            *
        FROM public /* schema comment */ .
            "Assignment";
    """

    assert validate_sql(query) is not None


# ==================================================
# REJECT DATA MODIFICATION
# ==================================================

def test_reject_insert_query():

    query = """
        INSERT INTO public."Assignment"
        DEFAULT VALUES;
    """

    with pytest.raises(ValueError):
        validate_sql(query)


def test_reject_update_query():

    query = """
        UPDATE public."Assignment"
        SET "Quantity" = 1;
    """

    with pytest.raises(ValueError):
        validate_sql(query)


def test_reject_delete_query():

    query = """
        DELETE FROM public."Assignment";
    """

    with pytest.raises(ValueError):
        validate_sql(query)


def test_reject_drop_query():

    query = """
        DROP TABLE public."Assignment";
    """

    with pytest.raises(ValueError):
        validate_sql(query)


def test_reject_truncate_query():

    query = """
        TRUNCATE TABLE public."Assignment";
    """

    with pytest.raises(ValueError):
        validate_sql(query)


def test_reject_alter_query():

    query = """
        ALTER TABLE public."Assignment"
        ADD COLUMN test_column INTEGER;
    """

    with pytest.raises(ValueError):
        validate_sql(query)


# ==================================================
# TABLE ACCESS SECURITY
# ==================================================

def test_reject_other_table():

    query = """
        SELECT *
        FROM public."ChatHistory";
    """

    with pytest.raises(ValueError):
        validate_sql(query)


def test_reject_multiple_statements():

    query = """
        SELECT * FROM public."Assignment";
        SELECT * FROM public."ChatHistory";
    """

    with pytest.raises(ValueError):
        validate_sql(query)


def test_reject_union_with_other_table():

    query = """
        SELECT * FROM public."Assignment"
        UNION
        SELECT * FROM public."ChatHistory";
    """

    with pytest.raises(ValueError):
        validate_sql(query)


def test_reject_system_table():

    query = """
        SELECT *
        FROM pg_catalog.pg_tables;
    """

    with pytest.raises(ValueError):
        validate_sql(query)


def test_reject_nested_unauthorized_table():

    query = """
        SELECT *
        FROM (
            SELECT *
            FROM public."ChatHistory"
        ) AS data;
    """

    with pytest.raises(ValueError):
        validate_sql(query)


def test_reject_unauthorized_join():

    query = """
        SELECT *
        FROM public."Assignment" a
        JOIN public."ChatHistory" h
        ON TRUE;
    """

    with pytest.raises(ValueError):
        validate_sql(query)


def test_reject_deeply_nested_unauthorized_table():

    query = """
        SELECT *
        FROM (
            SELECT *
            FROM (
                SELECT *
                FROM public."ChatHistory"
            ) AS nested
        ) AS data;
    """

    with pytest.raises(ValueError):
        validate_sql(query)


def test_reject_unqualified_table():

    query = """
        SELECT *
        FROM "Assignment";
    """

    with pytest.raises(ValueError):
        validate_sql(query)


def test_reject_pg_catalog_access():

    query = """
        SELECT *
        FROM pg_catalog.pg_class;
    """

    with pytest.raises(ValueError):
        validate_sql(query)


# ==================================================
# DANGEROUS FUNCTION SECURITY
# ==================================================

@pytest.mark.parametrize(
    "function_name",
    [
        "pg_sleep",
        "pg_backend_pid",
        "current_setting",
        "pg_read_file",
        "pg_read_binary_file",
        "pg_ls_dir",
        "pg_stat_file",
        "lo_import",
        "lo_export",
        "dblink",
        "dblink_exec",
        "pg_terminate_backend",
        "pg_cancel_backend",
        "set_config",
        "nextval",
        "setval",
    ]
)
def test_reject_dangerous_functions(function_name):

    query = f"""
        SELECT {function_name}()
        FROM public."Assignment";
    """

    with pytest.raises(ValueError):
        validate_sql(query)


def test_reject_schema_qualified_pg_sleep():

    query = """
        SELECT pg_catalog.pg_sleep(10)
        FROM public."Assignment";
    """

    with pytest.raises(ValueError):
        validate_sql(query)


def test_reject_schema_qualified_set_config():

    query = """
        SELECT pg_catalog.set_config(
            'search_path',
            'public',
            false
        )
        FROM public."Assignment";
    """

    with pytest.raises(ValueError):
        validate_sql(query)


# ==================================================
# CTE SECURITY
# ==================================================

def test_reject_insert_inside_cte():

    query = """
        WITH inserted AS (
            INSERT INTO public."Assignment"
            DEFAULT VALUES
            RETURNING *
        )
        SELECT * FROM inserted;
    """

    with pytest.raises(ValueError):
        validate_sql(query)


def test_reject_update_inside_cte():

    query = """
        WITH changed AS (
            UPDATE public."Assignment"
            SET "Quantity" = 1
            RETURNING *
        )
        SELECT * FROM changed;
    """

    with pytest.raises(ValueError):
        validate_sql(query)


def test_reject_delete_inside_cte():

    query = """
        WITH removed AS (
            DELETE FROM public."Assignment"
            RETURNING *
        )
        SELECT * FROM removed;
    """

    with pytest.raises(ValueError):
        validate_sql(query)


def test_reject_unauthorized_table_inside_cte():

    query = """
        WITH data AS (
            SELECT *
            FROM public."ChatHistory"
        )
        SELECT * FROM data;
    """

    with pytest.raises(ValueError):
        validate_sql(query)


def test_reject_unauthorized_table_in_nested_cte():

    query = """
        WITH first_cte AS (
            SELECT *
            FROM public."Assignment"
        ),
        second_cte AS (
            SELECT *
            FROM public."ChatHistory"
        )
        SELECT * FROM first_cte;
    """

    with pytest.raises(ValueError):
        validate_sql(query)


def test_reject_unauthorized_table_inside_recursive_cte():

    query = """
        WITH RECURSIVE numbers(n) AS (
            SELECT 1

            UNION ALL

            SELECT n + 1
            FROM numbers
            JOIN public."ChatHistory"
            ON TRUE
            WHERE n < 10
        )
        SELECT * FROM numbers;
    """

    with pytest.raises(ValueError):
        validate_sql(query)


# ==================================================
# QUOTED IDENTIFIER SECURITY
# ==================================================

def test_reject_quoted_unauthorized_table():

    query = """
        SELECT *
        FROM "public"."ChatHistory";
    """

    with pytest.raises(ValueError):
        validate_sql(query)


def test_reject_quoted_unauthorized_schema():

    query = """
        SELECT *
        FROM "information_schema"."tables";
    """

    with pytest.raises(ValueError):
        validate_sql(query)


def test_reject_mixed_case_quoted_table():

    query = """
        SELECT *
        FROM public."assignment";
    """

    with pytest.raises(ValueError):
        validate_sql(query)


def test_reject_unauthorized_table_with_comments():

    query = """
        SELECT *
        FROM public /* comment */ .
        "ChatHistory";
    """

    with pytest.raises(ValueError):
        validate_sql(query)


# ==================================================
# POSTGRESQL INFORMATION DISCLOSURE
# ==================================================

def test_reject_current_database():

    query = """
        SELECT CURRENT_DATABASE()
        FROM public."Assignment";
    """

    with pytest.raises(ValueError):
        validate_sql(query)


def test_reject_current_user():

    query = """
        SELECT CURRENT_USER
        FROM public."Assignment";
    """

    with pytest.raises(ValueError):
        validate_sql(query)


def test_reject_version_function():

    query = """
        SELECT VERSION()
        FROM public."Assignment";
    """

    with pytest.raises(ValueError):
        validate_sql(query)


def test_reject_pg_backend_pid():

    query = """
        SELECT PG_BACKEND_PID()
        FROM public."Assignment";
    """

    with pytest.raises(ValueError):
        validate_sql(query)


def test_reject_pg_sleep():

    query = """
        SELECT PG_SLEEP(10)
        FROM public."Assignment";
    """

    with pytest.raises(ValueError):
        validate_sql(query)


# ==================================================
# INPUT VALIDATION
# ==================================================

def test_reject_empty_query():

    with pytest.raises(ValueError):
        validate_sql("")


def test_reject_whitespace_query():

    with pytest.raises(ValueError):
        validate_sql("   ")


def test_reject_non_string_query():

    with pytest.raises(ValueError):
        validate_sql(None)
        # ==================================================
# ADDITIONAL FUNCTION SECURITY TESTS
# ==================================================

@pytest.mark.parametrize(
    "query",
    [
        """
        SELECT VERSION()
        FROM public."Assignment";
        """,
        """
        SELECT pg_catalog.pg_sleep(1)
        FROM public."Assignment";
        """,
        """
        SELECT pg_catalog.current_setting('search_path')
        FROM public."Assignment";
        """,
        """
        SELECT pg_catalog.set_config(
            'search_path', 'public', false
        )
        FROM public."Assignment";
        """,
    ]
)
def test_reject_schema_qualified_dangerous_functions(query):

    with pytest.raises(ValueError):
        validate_sql(query)


def test_reject_union_with_unauthorized_table():

    query = """
        SELECT "Country"
        FROM public."Assignment"

        UNION ALL

        SELECT tablename
        FROM pg_catalog.pg_tables;
    """

    with pytest.raises(ValueError):
        validate_sql(query)


def test_reject_select_into():

    query = """
        SELECT *
        INTO public.test_table
        FROM public."Assignment";
    """

    with pytest.raises(ValueError):
        validate_sql(query)


def test_reject_function_without_table():

    query = """
        SELECT pg_sleep(1);
    """

    with pytest.raises(ValueError):
        validate_sql(query)
