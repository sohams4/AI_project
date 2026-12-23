
import pytest

from ai.sql_semantic_validator import validate_sql_semantics


VALID_QUESTION = "What is the valid sales revenue?"
NET_QUESTION = "What is the net recorded revenue?"


def valid_sql():

    return """
        SELECT SUM("Quantity" * "UnitPrice")
        FROM public."Assignment"
        WHERE "cancelled_invoice" = FALSE
          AND "invalid_price" = FALSE
          AND "Quantity" > 0
    """


def test_valid_sales_query():

    result = validate_sql_semantics(VALID_QUESTION, valid_sql())

    assert "SUM" in result.upper()


def test_missing_cancelled_filter():

    sql = """
        SELECT SUM("Quantity" * "UnitPrice")
        FROM public."Assignment"
        WHERE "invalid_price" = FALSE
          AND "Quantity" > 0
    """

    with pytest.raises(ValueError, match="cancelled_invoice"):
        validate_sql_semantics(VALID_QUESTION, sql)


def test_missing_invalid_price_filter():

    sql = """
        SELECT SUM("Quantity" * "UnitPrice")
        FROM public."Assignment"
        WHERE "cancelled_invoice" = FALSE
          AND "Quantity" > 0
    """

    with pytest.raises(ValueError, match="invalid_price"):
        validate_sql_semantics(VALID_QUESTION, sql)


def test_missing_quantity_filter():

    sql = """
        SELECT SUM("Quantity" * "UnitPrice")
        FROM public."Assignment"
        WHERE "cancelled_invoice" = FALSE
          AND "invalid_price" = FALSE
    """

    with pytest.raises(ValueError, match="quantity"):
        validate_sql_semantics(VALID_QUESTION, sql)


def test_net_revenue_accepts_all_records():

    sql = """
        SELECT SUM("Quantity" * "UnitPrice")
        FROM public."Assignment"
    """

    validate_sql_semantics(NET_QUESTION, sql)


def test_net_revenue_rejects_cancelled_filter():

    sql = """
        SELECT SUM("Quantity" * "UnitPrice")
        FROM public."Assignment"
        WHERE "cancelled_invoice" = FALSE
    """

    with pytest.raises(ValueError, match="all records"):
        validate_sql_semantics(NET_QUESTION, sql)


def test_empty_question():

    with pytest.raises(ValueError, match="Question"):
        validate_sql_semantics("", valid_sql())


def test_empty_sql():

    with pytest.raises(ValueError, match="SQL"):
        validate_sql_semantics(VALID_QUESTION, "")


def test_or_condition_rejected():

    sql = """
        SELECT SUM("Quantity" * "UnitPrice")
        FROM public."Assignment"
        WHERE "cancelled_invoice" = FALSE
           OR "Quantity" > 0
          AND "invalid_price" = FALSE
    """

    with pytest.raises(ValueError, match="OR conditions"):
        validate_sql_semantics(VALID_QUESTION, sql)


def test_nested_filters_rejected():

    sql = """
        SELECT SUM("Quantity" * "UnitPrice")
        FROM public."Assignment"
        WHERE "InvoiceNo" IN (
            SELECT "InvoiceNo"
            FROM public."Assignment"
            WHERE "cancelled_invoice" = FALSE
              AND "invalid_price" = FALSE
              AND "Quantity" > 0
        )
    """

    with pytest.raises(ValueError, match="cancelled_invoice"):
        validate_sql_semantics(VALID_QUESTION, sql)


def test_wrong_revenue_aggregation_rejected():

    sql = """
        SELECT SUM("UnitPrice")
        FROM public."Assignment"
        WHERE "cancelled_invoice" = FALSE
          AND "invalid_price" = FALSE
          AND "Quantity" > 0
    """

    with pytest.raises(ValueError, match="SUM"):
        validate_sql_semantics(VALID_QUESTION, sql)


def test_wrong_table_rejected():

    sql = """
        SELECT SUM("Quantity" * "UnitPrice")
        FROM other."Assignment"
        WHERE "cancelled_invoice" = FALSE
          AND "invalid_price" = FALSE
          AND "Quantity" > 0
    """

    with pytest.raises(ValueError, match="public"):
        validate_sql_semantics(VALID_QUESTION, sql)
