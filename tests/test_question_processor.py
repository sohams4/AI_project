
from unittest.mock import patch

import pytest

from ai.question_processor import process_question


VALID_SQL = """
SELECT SUM("Quantity" * "UnitPrice")
FROM public."Assignment"
WHERE "cancelled_invoice" = FALSE
  AND "invalid_price" = FALSE
  AND "Quantity" > 0
"""


@patch("ai.question_processor.generate_response")
@patch("ai.question_processor.execute_sql")
@patch("ai.question_processor.validate_sql_semantics")
@patch("ai.question_processor.validate_sql")
@patch("ai.question_processor.generate_sql")
def test_process_question_success(
    mock_generate_sql,
    mock_validate_sql,
    mock_semantic,
    mock_execute,
    mock_generate_response
):

    mock_generate_sql.return_value = VALID_SQL
    mock_validate_sql.return_value = VALID_SQL
    mock_semantic.return_value = VALID_SQL

    mock_execute.return_value = (
        ["revenue"],
        [(15000.50,)]
    )

    mock_generate_response.return_value = (
        "The valid sales revenue is £15,000.50."
    )

    result = process_question(
        "What is the valid sales revenue?"
    )

    assert result["question"] == (
        "What is the valid sales revenue?"
    )

    assert result["sql"] == VALID_SQL

    assert result["columns"] == ["revenue"]

    assert result["results"] == [(15000.50,)]

    assert "£15,000.50" in result["answer"]

    mock_validate_sql.assert_called_once_with(VALID_SQL)

    mock_semantic.assert_called_once_with(
        "What is the valid sales revenue?",
        VALID_SQL
    )

    mock_execute.assert_called_once_with(VALID_SQL)


@patch("ai.question_processor.generate_response")
@patch("ai.question_processor.execute_sql")
@patch("ai.question_processor.validate_sql_semantics")
@patch("ai.question_processor.validate_sql")
@patch("ai.question_processor.generate_sql")
def test_semantic_validation_failure_prevents_execution(
    mock_generate_sql,
    mock_validate_sql,
    mock_semantic,
    mock_execute,
    mock_generate_response
):

    mock_generate_sql.return_value = VALID_SQL
    mock_validate_sql.return_value = VALID_SQL

    mock_semantic.side_effect = ValueError(
        "Invalid business calculation."
    )

    with pytest.raises(
        ValueError,
        match="Invalid business calculation"
    ):

        process_question(
            "What is the valid sales revenue?"
        )

    mock_execute.assert_not_called()

    mock_generate_response.assert_not_called()


@patch("ai.question_processor.generate_response")
@patch("ai.question_processor.execute_sql")
@patch("ai.question_processor.validate_sql_semantics")
@patch("ai.question_processor.validate_sql")
@patch("ai.question_processor.generate_sql")
def test_security_validation_failure_prevents_execution(
    mock_generate_sql,
    mock_validate_sql,
    mock_semantic,
    mock_execute,
    mock_generate_response
):

    mock_generate_sql.return_value = VALID_SQL

    mock_validate_sql.side_effect = ValueError(
        "Unsafe SQL query."
    )

    with pytest.raises(ValueError, match="Unsafe SQL"):

        process_question(
            "What is the valid sales revenue?"
        )

    mock_semantic.assert_not_called()

    mock_execute.assert_not_called()

    mock_generate_response.assert_not_called()


@patch("ai.question_processor.generate_sql")
def test_empty_question_is_rejected(mock_generate_sql):

    with pytest.raises(ValueError, match="Question"):

        process_question("")

    mock_generate_sql.assert_not_called()


@patch("ai.question_processor.generate_response")
@patch("ai.question_processor.execute_sql")
@patch("ai.question_processor.validate_sql_semantics")
@patch("ai.question_processor.validate_sql")
@patch("ai.question_processor.generate_sql")
def test_empty_final_answer_is_rejected(
    mock_generate_sql,
    mock_validate_sql,
    mock_semantic,
    mock_execute,
    mock_generate_response
):

    mock_generate_sql.return_value = VALID_SQL
    mock_validate_sql.return_value = VALID_SQL
    mock_semantic.return_value = VALID_SQL

    mock_execute.return_value = (
        ["revenue"],
        [(1000,)]
    )

    mock_generate_response.return_value = ""

    with pytest.raises(ValueError, match="empty answer"):

        process_question(
            "What is the valid sales revenue?"
        )
