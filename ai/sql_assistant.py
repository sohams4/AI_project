
import logging

import pytest

from sqlalchemy import text
from sqlglot import exp, parse
from sqlglot.optimizer.scope import traverse_scope

from database.db_connection import engine


# ==================================================
# CONFIGURATION
# ==================================================

ALLOWED_SCHEMA = "public"
ALLOWED_TABLE = "Assignment"

QUERY_TIMEOUT_MS = 10000
LOCK_TIMEOUT_MS = 2000
MAX_RESULT_ROWS = 10000

logger = logging.getLogger(__name__)


# ==================================================
# FORBIDDEN SQL FUNCTIONS
# ==================================================

FORBIDDEN_FUNCTIONS = {
    "pg_sleep",
    "pg_backend_pid",
    "current_setting",
    "pg_sleep_for",
    "pg_sleep_until",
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
}


# ==================================================
# FORBIDDEN POSTGRESQL EXPRESSIONS
# ==================================================

FORBIDDEN_EXPRESSIONS = (
    exp.CurrentVersion,
    exp.CurrentDatabase,
    exp.CurrentSchema,
    exp.CurrentUser,
    exp.SessionUser,
)


# ==================================================
# TABLE VALIDATION HELPER
# ==================================================

def validate_table_reference(table):

    if not isinstance(table.this, exp.Identifier):
        raise ValueError("Unsupported table reference.")

    table_name = table.name
    schema_name = table.db
    catalog_name = table.catalog

    # The actual PostgreSQL table is case-sensitive:
    # public."Assignment"
    #
    # Unquoted Assignment becomes assignment in PostgreSQL.
    # Therefore, only quoted "Assignment" is accepted.

    if (
        table_name != ALLOWED_TABLE
        or schema_name != ALLOWED_SCHEMA
        or catalog_name
        or not table.this.args.get("quoted", False)
    ):
        raise ValueError(
            'Access denied. Only public."Assignment" is allowed.'
        )


# ==================================================
# SQL VALIDATION
# ==================================================

def validate_sql(query):

    if not isinstance(query, str) or not query.strip():
        raise ValueError("SQL query cannot be empty.")

    # Parse SQL.

    try:
        statements = parse(query, read="postgres")

    except Exception as error:
        raise ValueError("Invalid SQL syntax.") from error

    # Single statement only.

    if len(statements) != 1 or statements[0] is None:
        raise ValueError(
            "Exactly one SQL statement is allowed."
        )

    tree = statements[0]

    # Only SELECT queries.

    if not isinstance(tree, exp.Select):
        raise ValueError("Only SELECT queries are allowed.")

    # Reject modifying statements.

    forbidden_statement_types = (
        exp.Insert,
        exp.Update,
        exp.Delete,
        exp.Merge,
    )

    for statement_type in forbidden_statement_types:
        if tree.find(statement_type):
            raise ValueError(
                "Data-modifying statements are not allowed."
            )

    # Reject SELECT INTO.

    if tree.find(exp.Into):
        raise ValueError("SELECT INTO is not allowed.")

    # Reject dangerous functions.

    for function in tree.find_all(exp.Anonymous):

        function_name = function.name.lower()

        if function_name in FORBIDDEN_FUNCTIONS:
            raise ValueError(
                f"Forbidden SQL function: {function_name}"
            )

    # Reject dangerous PostgreSQL expressions.

    for expression_type in FORBIDDEN_EXPRESSIONS:

        if tree.find(expression_type):
            raise ValueError(
                "Forbidden PostgreSQL expression: "
                f"{expression_type.__name__}"
            )

    # ==================================================
    # VALIDATE ALL PHYSICAL TABLE REFERENCES
    # ==================================================

    physical_tables = []

    try:

        for scope in traverse_scope(tree):

            for _, (_, source) in scope.selected_sources.items():

                # Physical tables only.
                # CTE references are not physical tables.

                if isinstance(source, exp.Table):
                    physical_tables.append(source)

    except Exception as error:

        raise ValueError(
            "Unable to safely validate SQL query structure."
        ) from error

    # Require at least one physical table.

    if not physical_tables:
        raise ValueError(
            'Query must reference public."Assignment".'
        )

    # Validate every physical table.

    for table in physical_tables:
        validate_table_reference(table)

    # Return normalized SQL.

    return tree.sql(dialect="postgres")


# ==================================================
# INTERNAL SQL EXECUTION ENGINE
# ==================================================

def _execute_sql(query, include_diagnostics=False):

    safe_query = validate_sql(query)

    try:

        with engine.connect() as connection:

            with connection.begin():

                # READ ONLY TRANSACTION

                connection.execute(
                    text("SET TRANSACTION READ ONLY")
                )

                # SEARCH PATH

                connection.execute(
                    text(
                        "SET LOCAL search_path = pg_catalog, public"
                    )
                )

                # STATEMENT TIMEOUT

                connection.execute(
                    text(
                        f"SET LOCAL statement_timeout = "
                        f"'{QUERY_TIMEOUT_MS}ms'"
                    )
                )

                # LOCK TIMEOUT

                connection.execute(
                    text(
                        f"SET LOCAL lock_timeout = "
                        f"'{LOCK_TIMEOUT_MS}ms'"
                    )
                )

                diagnostics = None

                # TRANSACTION DIAGNOSTICS

                if include_diagnostics:

                    diagnostic_result = connection.execute(
                        text("""
                            SELECT

                                current_setting(
                                    'transaction_read_only'
                                ) AS transaction_read_only,

                                (
                                    SELECT setting
                                    FROM pg_settings
                                    WHERE name = 'statement_timeout'
                                ) AS statement_timeout_ms,

                                (
                                    SELECT unit
                                    FROM pg_settings
                                    WHERE name = 'statement_timeout'
                                ) AS statement_timeout_unit,

                                (
                                    SELECT setting
                                    FROM pg_settings
                                    WHERE name = 'lock_timeout'
                                ) AS lock_timeout_ms,

                                (
                                    SELECT unit
                                    FROM pg_settings
                                    WHERE name = 'lock_timeout'
                                ) AS lock_timeout_unit,

                                current_setting(
                                    'search_path'
                                ) AS search_path
                        """)
                    )

                    diagnostics = dict(
                        diagnostic_result.mappings().one()
                    )

                # EXECUTE QUERY

                result = connection.execute(
                    text(safe_query)
                )

                columns = list(result.keys())

                # LIMIT RESULT ROWS

                rows = result.fetchmany(
                    MAX_RESULT_ROWS + 1
                )

                if len(rows) > MAX_RESULT_ROWS:
                    raise ValueError(
                        f"Query returned more than "
                        f"{MAX_RESULT_ROWS} rows."
                    )

        if include_diagnostics:
            return columns, rows, diagnostics

        return columns, rows

    except ValueError:
        raise

    except Exception:

        logger.exception(
            "SQL query execution failed."
        )

        raise


# ==================================================
# PUBLIC EXECUTION FUNCTIONS
# ==================================================

def execute_sql(query):

    return _execute_sql(
        query,
        include_diagnostics=False
    )


def execute_sql_with_diagnostics(query):

    return _execute_sql(
        query,
        include_diagnostics=True
    )


# ==================================================
# MANUAL TEST
# ==================================================

if __name__ == "__main__":

    test_query = """
        SELECT
            "Country",
            ROUND(
                SUM("Quantity" * "UnitPrice")::numeric,
                2
            ) AS revenue
        FROM public."Assignment"
        WHERE "cancelled_invoice" = FALSE
          AND "invalid_price" = FALSE
          AND "Quantity" > 0
        GROUP BY "Country"
        ORDER BY revenue DESC
        LIMIT 10;
    """

    try:

        columns, rows = execute_sql(test_query)

        print("\nDATAPILOT AI - SQL ASSISTANT TEST")

        print("\nTOP 10 COUNTRIES BY REVENUE")

        print(columns)

        for row in rows:
            print(row)

        print("\nSQL execution successful!")

    except Exception as error:

        print("\nSQL execution failed:")
        print(error)
