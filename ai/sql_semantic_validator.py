
from sqlglot import exp, parse


# ==================================================
# CONFIGURATION
# ==================================================

VALID_SALES_TERMS = (
    "valid sales revenue",
    "valid sales",
)

NET_REVENUE_TERMS = (
    "net recorded revenue",
    "net revenue",
)

TABLE_NAME = "Assignment"
SCHEMA_NAME = "public"

REQUIRED_FILTERS = (
    ("cancelled_invoice", exp.EQ, False),
    ("invalid_price", exp.EQ, False),
    ("quantity", exp.GT, 0),
)


# ==================================================
# SQL PARSING
# ==================================================

def _parse_sql(sql):

    try:
        statements = parse(sql, read="postgres")

    except Exception as error:
        raise ValueError(
            "Unable to parse SQL for semantic validation."
        ) from error

    if len(statements) != 1 or statements[0] is None:
        raise ValueError("Exactly one SQL statement is required.")

    tree = statements[0]

    if not isinstance(tree, exp.Select):
        raise ValueError("Only SELECT queries are supported.")

    return tree


# ==================================================
# TABLE VALIDATION
# ==================================================

def _validate_source_table(tree):

    tables = [
        table
        for table in tree.find_all(exp.Table)
        if table.find_ancestor(exp.Select) is tree
    ]

    if len(tables) != 1:
        raise ValueError(
            'Revenue query must use public."Assignment".'
        )

    table = tables[0]

    if (
        table.name != TABLE_NAME
        or table.db != SCHEMA_NAME
        or table.catalog
        or not table.this.args.get("quoted", False)
    ):
        raise ValueError(
            'Revenue query must use public."Assignment".'
        )


# ==================================================
# REVENUE AGGREGATION VALIDATION
# ==================================================

def _is_revenue_expression(expression):

    if not isinstance(expression, exp.Sum):
        return False

    argument = expression.this

    if not isinstance(argument, exp.Mul):
        return False

    left = argument.this
    right = argument.expression

    if not (
        isinstance(left, exp.Column)
        and isinstance(right, exp.Column)
    ):
        return False

    column_names = {
        left.name.lower(),
        right.name.lower()
    }

    return column_names == {
        "quantity",
        "unitprice"
    }


def _validate_revenue_aggregation(tree):

    aggregations = list(tree.find_all(exp.Sum))

    # Only aggregate functions belonging to the outer SELECT.
    outer_aggregations = [
        aggregate
        for aggregate in aggregations
        if aggregate.find_ancestor(exp.Select) is tree
    ]

    if not any(
        _is_revenue_expression(aggregate)
        for aggregate in outer_aggregations
    ):
        raise ValueError(
            'Revenue must use SUM("Quantity" * "UnitPrice").'
        )


# ==================================================
# FILTER VALIDATION
# ==================================================

def _contains_or(expression):

    return any(
        isinstance(node, exp.Or)
        for node in expression.walk()
    )


def _matches_comparison(
    expression,
    column_name,
    operator,
    expected_value
):

    if not isinstance(expression, operator):
        return False

    left = expression.this
    right = expression.expression

    if not isinstance(left, exp.Column):
        return False

    if left.name.lower() != column_name:
        return False

    if isinstance(expected_value, bool):

        return (
            isinstance(right, exp.Boolean)
            and right.this == expected_value
        )

    return (
        isinstance(right, exp.Literal)
        and str(right.this) == str(expected_value)
        and not right.is_string
    )


def _validate_required_filter(where, column, operator, value):

    if where is None:
        raise ValueError(
            f"Required business filter missing: {column}"
        )

    if _contains_or(where):
        raise ValueError(
            "OR conditions are not allowed in required "
            "revenue business filters."
        )

    conditions = []

    def collect(expression):

        if isinstance(expression, exp.And):
            collect(expression.this)
            collect(expression.expression)
        else:
            conditions.append(expression)

    collect(where.this)

    for condition in conditions:

        if _matches_comparison(
            condition,
            column,
            operator,
            value
        ):
            return

    raise ValueError(
        f"Required business filter missing: {column}"
    )


# ==================================================
# SEMANTIC VALIDATION
# ==================================================

def validate_sql_semantics(question, sql):

    if not isinstance(question, str) or not question.strip():
        raise ValueError("Question cannot be empty.")

    if not isinstance(sql, str) or not sql.strip():
        raise ValueError("SQL query cannot be empty.")

    tree = _parse_sql(sql)

    question_lower = question.lower()

    is_valid_sales = any(
        term in question_lower
        for term in VALID_SALES_TERMS
    )

    is_net_revenue = any(
        term in question_lower
        for term in NET_REVENUE_TERMS
    )

    # Only validate revenue questions in this version.
    if not is_valid_sales and not is_net_revenue:
        return tree.sql(dialect="postgres")

    # Validate the actual outer query source.
    _validate_source_table(tree)

    # Validate actual revenue calculation.
    _validate_revenue_aggregation(tree)

    where = tree.args.get("where")

    # Valid sales business rules.
    if is_valid_sales:

        for column, operator, value in REQUIRED_FILTERS:

            _validate_required_filter(
                where,
                column,
                operator,
                value
            )

    # Net revenue must include all records.
    if is_net_revenue and where is not None:

        forbidden_columns = {
            "cancelled_invoice",
            "invalid_price",
            "quantity",
        }

        referenced = {
            column.name.lower()
            for column in where.find_all(exp.Column)
        }

        if referenced & forbidden_columns:
            raise ValueError(
                "Net recorded revenue must include all records."
            )

    return tree.sql(dialect="postgres")
