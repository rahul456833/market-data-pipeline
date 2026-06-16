# tests/test_validator.py
# Unit tests for the validator module.
# We test each validation rule independently to make sure it works correctly.

import pytest
from pipeline.validator import validate_record, validate_all


# ------------------------------------
# HELPER — a valid record we can reuse
# ------------------------------------
def good_record():
    """Returns a perfectly valid stock record for testing."""
    return {
        "ticker": "AAPL",
        "name": "Apple Inc.",
        "sector": "Technology",
        "market_cap": 2800000000000
    }


# ------------------------------------
# TESTS FOR validate_record()
# ------------------------------------

def test_valid_record_passes():
    """A complete, correct record should pass validation."""
    assert validate_record(good_record()) is True


def test_none_record_rejected():
    """None input should be rejected."""
    assert validate_record(None) is False


def test_missing_name_rejected():
    """A record with no name should be rejected."""
    record = good_record()
    record["name"] = None
    assert validate_record(record) is False


def test_missing_sector_rejected():
    """A record with no sector should be rejected."""
    record = good_record()
    record["sector"] = None
    assert validate_record(record) is False


def test_missing_ticker_rejected():
    """A record with no ticker should be rejected."""
    record = good_record()
    record["ticker"] = None
    assert validate_record(record) is False


def test_missing_market_cap_rejected():
    """A record with no market cap should be rejected."""
    record = good_record()
    record["market_cap"] = None
    assert validate_record(record) is False


def test_zero_market_cap_rejected():
    """A market cap of zero is invalid — reject it."""
    record = good_record()
    record["market_cap"] = 0
    assert validate_record(record) is False


def test_negative_market_cap_rejected():
    """A negative market cap makes no sense — reject it."""
    record = good_record()
    record["market_cap"] = -500
    assert validate_record(record) is False


def test_string_market_cap_rejected():
    """market_cap must be a number, not a string like 'N/A'."""
    record = good_record()
    record["market_cap"] = "N/A"
    assert validate_record(record) is False


def test_empty_name_rejected():
    """An empty string name should be rejected."""
    record = good_record()
    record["name"] = "   "  # just spaces
    assert validate_record(record) is False


# ------------------------------------
# TESTS FOR validate_all()
# ------------------------------------

def test_validate_all_splits_correctly():
    """
    validate_all() should correctly split a mixed list
    into clean and rejected records.
    """
    records = [
        good_record(),                              # should pass
        {**good_record(), "ticker": "MSFT",
         "name": "Microsoft Corporation"},          # should pass
        {**good_record(), "name": None},            # should fail
        {**good_record(), "market_cap": 0},         # should fail
    ]

    clean, rejected = validate_all(records)

    assert len(clean) == 2
    assert len(rejected) == 2


def test_validate_all_empty_input():
    """An empty list should return two empty lists."""
    clean, rejected = validate_all([])
    assert clean == []
    assert rejected == []


def test_validate_all_all_valid():
    """If all records are valid, rejected should be empty."""
    records = [
        good_record(),
        {**good_record(), "ticker": "MSFT", "name": "Microsoft"}
    ]
    clean, rejected = validate_all(records)
    assert len(clean) == 2
    assert len(rejected) == 0


def test_validate_all_all_invalid():
    """If all records are invalid, clean should be empty."""
    records = [
        {**good_record(), "name": None},
        {**good_record(), "market_cap": -1},
    ]
    clean, rejected = validate_all(records)
    assert len(clean) == 0
    assert len(rejected) == 2