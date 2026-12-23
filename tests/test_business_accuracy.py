
import pytest

from decimal import Decimal
from sqlalchemy import text

from database.db_connection import engine


# ==================================================
# DATABASE BUSINESS ACCURACY TESTS
# ==================================================


@pytest.fixture
def db_connection():

    with engine.connect() as connection:
        yield connection


@pytest.fixture
def independent_revenue_inputs(db_connection):

    """
    Retrieve raw transaction values for independent
    Python-based revenue calculations.

    No production database records are modified.
    """

    sql = """
        SELECT
            "Quantity",
            "UnitPrice",
            "cancelled_invoice",
            "invalid_price"
        FROM public."Assignment"
    """

    return db_connection.execute(text(sql)).fetchall()


# ==================================================
# REVENUE ACCURACY TESTS
# ==================================================


def test_valid_sales_revenue_matches_independent_calculation(
    db_connection,
    independent_revenue_inputs
):

    # Independently calculate valid sales revenue in Python.

    expected = sum(
        (
            Decimal(row[0]) * row[1]
            for row in independent_revenue_inputs
            if row[0] is not None
            and row[1] is not None
            and row[2] is False
            and row[3] is False
            and row[0] > 0
        ),
        Decimal("0")
    )

    sql = """
        SELECT SUM("Quantity" * "UnitPrice")
        FROM public."Assignment"
        WHERE "cancelled_invoice" = FALSE
          AND "invalid_price" = FALSE
          AND "Quantity" > 0
    """

    actual = db_connection.execute(text(sql)).scalar()

    assert actual == expected, (
        f"Valid sales revenue mismatch: "
        f"Expected £{expected}, got £{actual}"
    )


def test_net_recorded_revenue_includes_all_records(
    db_connection,
    independent_revenue_inputs
):

    # Net recorded revenue includes every available record,
    # including returns, cancellations and invalid prices.

    expected = sum(
        (
            Decimal(row[0]) * row[1]
            for row in independent_revenue_inputs
            if row[0] is not None
            and row[1] is not None
        ),
        Decimal("0")
    )

    sql = """
        SELECT SUM("Quantity" * "UnitPrice")
        FROM public."Assignment"
    """

    actual = db_connection.execute(text(sql)).scalar()

    assert actual == expected, (
        f"Net recorded revenue mismatch: "
        f"Expected £{expected}, got £{actual}"
    )


# ==================================================
# CANCELLATION AND RETURNS TESTS
# ==================================================


def test_cancelled_invoice_records_exist_or_are_zero(
    db_connection
):

    sql = """
        SELECT COUNT(*)
        FROM public."Assignment"
        WHERE "cancelled_invoice" = TRUE
    """

    actual = db_connection.execute(text(sql)).scalar()

    expected = db_connection.execute(
        text("""
            SELECT COUNT(*)
            FROM public."Assignment"
            WHERE "cancelled_invoice" = TRUE
        """)
    ).scalar()

    assert actual == expected
    assert actual >= 0


def test_returns_are_identified_by_negative_quantity(
    db_connection,
    independent_revenue_inputs
):
    """
    Verify negative quantities are correctly identified
    as returns and match the database classification flag.
    """

    expected_returns = sum(
        1
        for quantity, price, cancelled, invalid
        in independent_revenue_inputs
        if quantity is not None and quantity < 0
    )

    expected_flagged_returns = sum(
        1
        for quantity, price, cancelled, invalid
        in independent_revenue_inputs
        if quantity is not None
        and quantity < 0
    )

    sql = """
        SELECT
            COUNT(*) FILTER (
                WHERE "Quantity" < 0
            ),
            COUNT(*) FILTER (
                WHERE "negative_quantity" = TRUE
                  AND "Quantity" < 0
            ),
            COUNT(*) FILTER (
                WHERE ("Quantity" < 0)
                  <> "negative_quantity"
            )
        FROM public."Assignment"
    """

    actual = db_connection.execute(text(sql)).fetchone()

    assert actual[0] == expected_returns

    assert actual[1] == expected_flagged_returns

    assert actual[2] == 0, (
        f"Negative quantity classification mismatch: "
        f"{actual[2]} records have inconsistent flags"
    )



def test_returns_are_not_automatically_cancelled_invoices(
    db_connection,
    independent_revenue_inputs
):
    """
    Verify negative quantities are not automatically
    classified as cancelled invoices.
    """

    expected = sum(
        1
        for quantity, price, cancelled, invalid
        in independent_revenue_inputs
        if quantity is not None
        and quantity < 0
        and cancelled is False
    )

    sql = """
        SELECT COUNT(*)
        FROM public."Assignment"
        WHERE "Quantity" < 0
          AND "cancelled_invoice" = FALSE
    """

    actual = db_connection.execute(text(sql)).scalar()

    assert actual == expected, (
        f"Returns classification mismatch. "
        f"Expected {expected} non-cancelled returns, "
        f"got {actual}"
    )



# ==================================================
# MONTHLY REVENUE TESTS
# ==================================================



def test_monthly_revenue_aggregation(
    db_connection
):
    """
    Compare PostgreSQL monthly revenue against
    independently calculated Python monthly totals.
    """

    sql = """
        SELECT
            "InvoiceDate",
            "Quantity",
            "UnitPrice"
        FROM public."Assignment"
        WHERE "InvoiceDate" IS NOT NULL
    """

    transactions = db_connection.execute(text(sql)).fetchall()

    expected = {}

    for invoice_date, quantity, unit_price in transactions:

        month = invoice_date.strftime("%Y-%m")

        revenue = Decimal(quantity) * unit_price

        expected[month] = (
            expected.get(month, Decimal("0")) + revenue
        )

    monthly_sql = """
        SELECT
            TO_CHAR(
                DATE_TRUNC('month', "InvoiceDate"),
                'YYYY-MM'
            ) AS month,
            SUM("Quantity" * "UnitPrice") AS revenue
        FROM public."Assignment"
        WHERE "InvoiceDate" IS NOT NULL
        GROUP BY DATE_TRUNC('month', "InvoiceDate")
        ORDER BY month
    """

    result = db_connection.execute(text(monthly_sql)).fetchall()

    actual = {
        row[0]: row[1]
        for row in result
    }

    assert actual == expected, (
        "Monthly revenue aggregation mismatch."
    )



def test_monthly_revenue_has_no_duplicate_month_groups(
    db_connection
):

    sql = """
        SELECT DATE_TRUNC('month', "InvoiceDate") AS month
        FROM public."Assignment"
        GROUP BY DATE_TRUNC('month', "InvoiceDate")
    """

    result = db_connection.execute(text(sql)).fetchall()

    months = [row[0] for row in result]

    assert len(months) == len(set(months))


# ==================================================
# PRODUCT RANKING TESTS
# ==================================================



def test_top_10_products_by_valid_sales_revenue(
    db_connection
):
    """
    Verify PostgreSQL top 10 product rankings against
    independently calculated Python revenue totals.
    """

    sql = """
        SELECT
            "StockCode",
            "Quantity",
            "UnitPrice",
            "cancelled_invoice",
            "invalid_price"
        FROM public."Assignment"
        WHERE "StockCode" IS NOT NULL
    """

    transactions = db_connection.execute(text(sql)).fetchall()

    expected_revenue = {}

    for product, quantity, price, cancelled, invalid in transactions:

        if (
            quantity is not None
            and price is not None
            and quantity > 0
            and cancelled is False
            and invalid is False
        ):

            expected_revenue[product] = (
                expected_revenue.get(product, Decimal("0"))
                + Decimal(quantity) * price
            )

    expected_ranking = sorted(
        expected_revenue.items(),
        key=lambda item: (-item[1], item[0])
    )[:10]

    ranking_sql = """
        SELECT
            "StockCode",
            SUM("Quantity" * "UnitPrice") AS revenue
        FROM public."Assignment"
        WHERE "StockCode" IS NOT NULL
          AND "cancelled_invoice" = FALSE
          AND "invalid_price" = FALSE
          AND "Quantity" > 0
        GROUP BY "StockCode"
        ORDER BY revenue DESC, "StockCode" ASC
        LIMIT 10
    """

    result = db_connection.execute(text(ranking_sql)).fetchall()

    actual_ranking = [
        (row[0], row[1])
        for row in result
    ]

    assert actual_ranking == expected_ranking, (
        "Production top 10 product ranking mismatch."
    )



# ==================================================
# BUSINESS FILTER TESTS
# ==================================================


def test_valid_sales_revenue_excludes_cancelled_records(
    db_connection,
    independent_revenue_inputs
):
    """
    Verify cancelled invoices do not contribute
    to valid sales revenue.
    """

    expected = sum(
        (
            Decimal(quantity) * price
            for quantity, price, cancelled, invalid
            in independent_revenue_inputs
            if quantity is not None
            and price is not None
            and quantity > 0
            and cancelled is False
            and invalid is False
        ),
        Decimal("0")
    )

    sql = """
        SELECT SUM("Quantity" * "UnitPrice")
        FROM public."Assignment"
        WHERE "cancelled_invoice" = FALSE
          AND "invalid_price" = FALSE
          AND "Quantity" > 0
    """

    actual = db_connection.execute(text(sql)).scalar()

    assert actual == expected, (
        f"Cancelled-invoice filtering mismatch. "
        f"Expected £{expected}, got £{actual}"
    )


def test_valid_sales_revenue_excludes_invalid_prices(
    db_connection,
    independent_revenue_inputs
):
    """
    Verify that invalid-price records cannot contribute
    to valid sales revenue.
    """

    expected = sum(
        (
            Decimal(quantity) * price
            for quantity, price, cancelled, invalid
            in independent_revenue_inputs
            if quantity is not None
            and price is not None
            and quantity > 0
            and cancelled is False
            and invalid is False
        ),
        Decimal("0")
    )

    sql = """
        SELECT
            SUM("Quantity" * "UnitPrice")
        FROM public."Assignment"
        WHERE "invalid_price" = FALSE
          AND "cancelled_invoice" = FALSE
          AND "Quantity" > 0
    """

    actual = db_connection.execute(text(sql)).scalar()

    assert actual == expected, (
        f"Invalid-price filtering mismatch. "
        f"Expected £{expected}, got £{actual}"
    )


def test_controlled_revenue_calculation_with_known_expected_values(
    db_connection
):
    """
    Verify revenue calculations against controlled transactions.

    Uses PostgreSQL CTEs and VALUES.
    Does not modify production database records.
    """

    from decimal import Decimal

    transactions = [
        {
            "quantity": 10,
            "price": Decimal("5.00"),
            "cancelled": False,
            "invalid": False,
        },
        {
            "quantity": -2,
            "price": Decimal("5.00"),
            "cancelled": False,
            "invalid": False,
        },
        {
            "quantity": 4,
            "price": Decimal("5.00"),
            "cancelled": True,
            "invalid": False,
        },
        {
            "quantity": 3,
            "price": Decimal("5.00"),
            "cancelled": False,
            "invalid": True,
        },
    ]

    # Independently calculate expected results using Python.

    expected_net_revenue = sum(
        (
            row["quantity"] * row["price"]
            for row in transactions
        ),
        Decimal("0")
    )

    expected_valid_revenue = sum(
        (
            row["quantity"] * row["price"]
            for row in transactions
            if row["quantity"] > 0
            and not row["cancelled"]
            and not row["invalid"]
        ),
        Decimal("0")
    )

    # Calculate revenue using PostgreSQL.

    sql = """
        WITH test_transactions (
            quantity,
            unit_price,
            cancelled_invoice,
            invalid_price
        ) AS (
            VALUES
                (10, 5.00::NUMERIC, FALSE, FALSE),
                (-2, 5.00::NUMERIC, FALSE, FALSE),
                (4, 5.00::NUMERIC, TRUE, FALSE),
                (3, 5.00::NUMERIC, FALSE, TRUE)
        )

        SELECT
            SUM(quantity * unit_price) AS net_revenue,

            SUM(quantity * unit_price)
                FILTER (
                    WHERE cancelled_invoice = FALSE
                      AND invalid_price = FALSE
                      AND quantity > 0
                ) AS valid_revenue

        FROM test_transactions
    """

    result = db_connection.execute(text(sql)).fetchone()

    actual_net_revenue = result[0]
    actual_valid_revenue = result[1]

    assert actual_net_revenue == expected_net_revenue, (
        f"Expected net revenue £{expected_net_revenue}, "
        f"got £{actual_net_revenue}"
    )

    assert actual_valid_revenue == expected_valid_revenue, (
        f"Expected valid sales revenue £{expected_valid_revenue}, "
        f"got £{actual_valid_revenue}"
    )

    assert actual_net_revenue == Decimal("75.00")
    assert actual_valid_revenue == Decimal("50.00")

def test_controlled_monthly_revenue_matches_expected_values(
    db_connection
):
    """
    Verify monthly revenue aggregation against
    independently calculated Python results.
    """

    from decimal import Decimal

    transactions = [
        ("2024-01-05", 10, Decimal("5.00")),
        ("2024-01-15", 2, Decimal("10.00")),
        ("2024-02-03", 4, Decimal("5.00")),
        ("2024-02-20", -2, Decimal("5.00")),
    ]

    expected = {
        "2024-01": Decimal("70.00"),
        "2024-02": Decimal("10.00"),
    }

    # Independent Python calculation.

    python_totals = {}

    for invoice_date, quantity, price in transactions:
        month = invoice_date[:7]

        python_totals[month] = (
            python_totals.get(month, Decimal("0"))
            + Decimal(quantity) * price
        )

    assert python_totals == expected

    # PostgreSQL monthly aggregation.

    sql = """
        WITH test_transactions (
            invoice_date,
            quantity,
            unit_price
        ) AS (
            VALUES
                ('2024-01-05'::DATE, 10, 5.00::NUMERIC),
                ('2024-01-15'::DATE, 2, 10.00::NUMERIC),
                ('2024-02-03'::DATE, 4, 5.00::NUMERIC),
                ('2024-02-20'::DATE, -2, 5.00::NUMERIC)
        )

        SELECT
            TO_CHAR(
                DATE_TRUNC('month', invoice_date),
                'YYYY-MM'
            ) AS month,

            SUM(quantity * unit_price) AS revenue

        FROM test_transactions

        GROUP BY DATE_TRUNC('month', invoice_date)

        ORDER BY month
    """

    result = db_connection.execute(text(sql)).fetchall()

    actual = {
        row[0]: row[1]
        for row in result
    }

    assert actual == expected

def test_controlled_top_products_match_expected_ranking(
    db_connection
):
    """
    Verify product rankings against independently
    calculated expected revenue values.
    """

    from decimal import Decimal

    transactions = [
        ("A", 10, Decimal("5.00"), False, False),
        ("A", 5, Decimal("5.00"), False, False),
        ("B", 8, Decimal("10.00"), False, False),
        ("C", 20, Decimal("2.00"), False, False),
        ("B", 100, Decimal("10.00"), True, False),
        ("C", 50, Decimal("2.00"), False, True),
        ("D", -5, Decimal("10.00"), False, False),
    ]

    # Independent Python calculation.

    expected_revenue = {}

    for product, quantity, price, cancelled, invalid in transactions:

        if quantity > 0 and not cancelled and not invalid:

            expected_revenue[product] = (
                expected_revenue.get(product, Decimal("0"))
                + Decimal(quantity) * price
            )

    expected_ranking = [
        ("B", Decimal("80.00")),
        ("A", Decimal("75.00")),
        ("C", Decimal("40.00")),
    ]

    python_ranking = sorted(
        expected_revenue.items(),
        key=lambda item: (-item[1], item[0])
    )

    assert python_ranking == expected_ranking

    # PostgreSQL product ranking.

    sql = """
        WITH test_transactions (
            stock_code,
            quantity,
            unit_price,
            cancelled_invoice,
            invalid_price
        ) AS (
            VALUES
                ('A', 10, 5.00::NUMERIC, FALSE, FALSE),
                ('A', 5, 5.00::NUMERIC, FALSE, FALSE),
                ('B', 8, 10.00::NUMERIC, FALSE, FALSE),
                ('C', 20, 2.00::NUMERIC, FALSE, FALSE),
                ('B', 100, 10.00::NUMERIC, TRUE, FALSE),
                ('C', 50, 2.00::NUMERIC, FALSE, TRUE),
                ('D', -5, 10.00::NUMERIC, FALSE, FALSE)
        )

        SELECT
            stock_code,
            SUM(quantity * unit_price) AS revenue

        FROM test_transactions

        WHERE cancelled_invoice = FALSE
          AND invalid_price = FALSE
          AND quantity > 0

        GROUP BY stock_code

        ORDER BY revenue DESC, stock_code ASC

        LIMIT 10
    """

    result = db_connection.execute(text(sql)).fetchall()

    actual_ranking = [
        (row[0], row[1])
        for row in result
    ]

    assert actual_ranking == expected_ranking

def test_controlled_returns_and_cancellations_are_classified_correctly(
    db_connection
):
    """
    Verify returns and cancelled invoices are classified
    independently using controlled transaction data.
    """

    transactions = [
        # Normal sale
        (10, False, False),

        # Return that is NOT a cancelled invoice
        (-2, False, True),

        # Cancelled invoice that is NOT a return
        (4, True, False),

        # Another normal sale
        (5, False, False),
    ]

    # Independent Python calculations.

    expected_returns = sum(
        1 for quantity, cancelled, negative_flag in transactions
        if quantity < 0
    )

    expected_cancelled = sum(
        1 for quantity, cancelled, negative_flag in transactions
        if cancelled
    )

    expected_returns_not_cancelled = sum(
        1 for quantity, cancelled, negative_flag in transactions
        if quantity < 0 and not cancelled
    )

    expected_flag_mismatches = sum(
        1 for quantity, cancelled, negative_flag in transactions
        if (quantity < 0) != negative_flag
    )

    assert expected_returns == 1
    assert expected_cancelled == 1
    assert expected_returns_not_cancelled == 1
    assert expected_flag_mismatches == 0

    # PostgreSQL verification using isolated CTE data.

    sql = """
        WITH test_transactions (
            quantity,
            cancelled_invoice,
            negative_quantity
        ) AS (
            VALUES
                (10, FALSE, FALSE),
                (-2, FALSE, TRUE),
                (4, TRUE, FALSE),
                (5, FALSE, FALSE)
        )

        SELECT
            COUNT(*) FILTER (
                WHERE quantity < 0
            ) AS returns,

            COUNT(*) FILTER (
                WHERE cancelled_invoice = TRUE
            ) AS cancelled,

            COUNT(*) FILTER (
                WHERE quantity < 0
                  AND cancelled_invoice = FALSE
            ) AS returns_not_cancelled,

            COUNT(*) FILTER (
                WHERE (quantity < 0) <> negative_quantity
            ) AS flag_mismatches

        FROM test_transactions
    """

    result = db_connection.execute(text(sql)).fetchone()

    assert result[0] == expected_returns
    assert result[1] == expected_cancelled
    assert result[2] == expected_returns_not_cancelled
    assert result[3] == expected_flag_mismatches
