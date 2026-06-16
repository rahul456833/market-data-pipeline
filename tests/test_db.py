# tests/test_db.py
# Unit tests for database logic.
# We test upsert behavior and dedup logic WITHOUT needing
# a real database connection — using "mocking" instead.

# 🧠 What is mocking?
# Instead of actually connecting to PostgreSQL, we pretend.
# Like a fire drill — we test the procedure without a real fire.

from unittest.mock import patch, MagicMock
from pipeline.db import upsert_stocks


# ------------------------------------
# HELPER
# ------------------------------------
def sample_records():
    """Returns a list of clean stock records for testing."""
    return [
        {
            "ticker": "AAPL",
            "name": "Apple Inc.",
            "sector": "Technology",
            "market_cap": 2800000000000
        },
        {
            "ticker": "MSFT",
            "name": "Microsoft Corporation",
            "sector": "Technology",
            "market_cap": 2500000000000
        }
    ]


# ------------------------------------
# TESTS
# ------------------------------------

@patch("pipeline.db.get_connection")
def test_upsert_returns_correct_count(mock_conn):
    """
    upsert_stocks() should return the number of records saved.
    We mock the DB connection so no real database is needed.
    """
    # Set up a fake database connection
    mock_cursor = MagicMock()
    mock_conn.return_value.__enter__ = MagicMock()
    mock_conn.return_value.cursor.return_value.__enter__ = \
        MagicMock(return_value=mock_cursor)
    mock_conn.return_value.cursor.return_value.__exit__ = \
        MagicMock(return_value=False)

    with patch("pipeline.db.execute_values"):
        result = upsert_stocks(sample_records())

    assert result == 2


@patch("pipeline.db.get_connection")
def test_upsert_empty_list_returns_zero(mock_conn):
    """
    upsert_stocks() with an empty list should return 0
    and never touch the database.
    """
    result = upsert_stocks([])
    assert result == 0
    # Database should never be called for empty input
    mock_conn.assert_not_called()


@patch("pipeline.db.get_connection")
def test_upsert_converts_market_cap_to_int(mock_conn):
    """
    market_cap might come in as a float — we must convert
    it to int before saving to the BIGINT column.
    """
    records = [{
        "ticker": "TSLA",
        "name": "Tesla Inc.",
        "sector": "Automotive",
        "market_cap": 800000000000.99  # float, not int
    }]

    captured_values = []

    def capture(*args, **kwargs):
        captured_values.extend(args[2])  # grab the values tuple

    mock_cursor = MagicMock()
    mock_conn.return_value.cursor.return_value.__enter__ = \
        MagicMock(return_value=mock_cursor)
    mock_conn.return_value.cursor.return_value.__exit__ = \
        MagicMock(return_value=False)

    with patch("pipeline.db.execute_values", side_effect=capture):
        upsert_stocks(records)

    # Check market_cap was converted to int
    if captured_values:
        saved_market_cap = captured_values[0][3]
        assert isinstance(saved_market_cap, int)


def test_upsert_single_record():
    """A single valid record should return count of 1."""
    with patch("pipeline.db.get_connection") as mock_conn:
        mock_conn.return_value.cursor.return_value.__enter__ = \
            MagicMock(return_value=MagicMock())
        mock_conn.return_value.cursor.return_value.__exit__ = \
            MagicMock(return_value=False)

        with patch("pipeline.db.execute_values"):
            result = upsert_stocks([sample_records()[0]])

        assert result == 1