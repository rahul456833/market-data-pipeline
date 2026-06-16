# pipeline/validator.py
# Responsible for validating raw stock records before they reach the database.
# Any record that fails validation is rejected and logged — never saved.

import logging

logger = logging.getLogger(__name__)

# These are the fields every record MUST have — no exceptions
REQUIRED_FIELDS = ["ticker", "name", "sector", "market_cap"]


def validate_record(record: dict) -> bool:
    """
    Validate a single stock record.
    Returns True if the record is clean, False if it should be rejected.

    Checks:
    1. Record is not None
    2. All required fields are present
    3. No required fields are empty/None
    4. market_cap is a positive number
    5. ticker and name are strings
    """

    # Check 1: Record must exist
    if record is None:
        logger.warning("Rejected: record is None")
        return False

    # Check 2 & 3: All required fields must be present and non-empty
    for field in REQUIRED_FIELDS:
        value = record.get(field)
        if value is None or str(value).strip() == "":
            logger.warning(
                f"Rejected {record.get('ticker', 'UNKNOWN')}: "
                f"missing or empty field '{field}'"
            )
            return False

    # Check 4: market_cap must be a positive number
    # Sometimes Yahoo returns 0 or negative values for delisted stocks
    try:
        market_cap = float(record["market_cap"])
        if market_cap <= 0:
            logger.warning(
                f"Rejected {record['ticker']}: "
                f"invalid market_cap value {market_cap}"
            )
            return False
    except (TypeError, ValueError):
        logger.warning(
            f"Rejected {record['ticker']}: "
            f"market_cap is not a number: {record['market_cap']}"
        )
        return False

    # Check 5: ticker and name must be strings
    if not isinstance(record["ticker"], str) or not isinstance(record["name"], str):
        logger.warning(
            f"Rejected {record.get('ticker')}: ticker or name is not a string"
        )
        return False

    # If we passed all checks, the record is clean!
    return True


def validate_all(records: list[dict]) -> tuple[list[dict], list[dict]]:
    """
    Validate a list of records.
    Splits them into clean (passed) and rejected (failed) lists.

    Args:
        records: Raw records from the fetcher

    Returns:
        A tuple of (clean_records, rejected_records)
    """
    clean = []
    rejected = []

    for record in records:
        if validate_record(record):
            clean.append(record)
        else:
            rejected.append(record)

    # Log a summary so we know how many passed/failed
    logger.info(
        f"Validation complete: "
        f"{len(clean)} passed, {len(rejected)} rejected "
        f"out of {len(records)} total"
    )

    return clean, rejected