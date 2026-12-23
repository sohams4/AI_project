
import pytest

from ai.question_processor import generate_sql


TEST_CASES = [
    {
        "question": "What is the total valid sales revenue?",
        "required": [
            '"cancelled_invoice"',
            '"invalid_price"',
            '"Quantity" > 0',
        ],
    },
    {
        "question": "What is the net recorded revenue?",
        "required": [
            '"Quantity"',
            '"UnitPrice"',
        ],
    },
    {
        "question": "Show the top 10 products by revenue.",
        "required": [
            "GROUP BY",
            "ORDER BY",
            "LIMIT 10",
        ],
    },
    {
        "question": "How many records have negative quantities?",
        "required": [
            '"Quantity" < 0',
            "COUNT",
        ],
    },
    {
        "question": "Show monthly sales revenue.",
        "required": [
            "GROUP BY",
            '"InvoiceDate"',
        ],
    },
]


@pytest.mark.parametrize("case", TEST_CASES)
def test_natural_language_sql_generation(case):

    sql = generate_sql(case["question"])

    assert isinstance(sql, str)
    assert sql.strip()

    normalized_sql = sql.upper()

    assert "SELECT" in normalized_sql

    for keyword in case["required"]:

        assert keyword.upper() in normalized_sql, (
            f"Missing expected SQL condition: {keyword}\n"
            f"Generated SQL:\n{sql}"
        )
