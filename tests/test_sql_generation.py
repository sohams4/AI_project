
from unittest.mock import patch

import pytest

from ai.question_processor import generate_sql


def test_generate_sql_returns_select():

    mock_sql = """
    SELECT COUNT(*)
    FROM public."Assignment";
    """

    with patch(
        "ai.question_processor.generate_response",
        return_value=mock_sql
    ):

        sql = generate_sql("How many records exist?")

    assert sql.strip().upper().startswith("SELECT")


def test_generate_sql_rejects_empty_question():

    with pytest.raises(ValueError):
        generate_sql("")


def test_generate_sql_rejects_empty_response():

    with patch(
        "ai.question_processor.generate_response",
        return_value=""
    ):

        with pytest.raises(ValueError):
            generate_sql("Show total revenue")


def test_generate_sql_rejects_invalid_response_type():

    with patch(
        "ai.question_processor.generate_response",
        return_value=None
    ):

        with pytest.raises(ValueError):
            generate_sql("Show total revenue")
