# main.py
# The entry point of the pipeline.
# Orchestrates fetching, validation, and persistence in order.
# Run this file to execute the full pipeline.

import logging
import time
from pipeline.fetcher import fetch_all_tickers
from pipeline.validator import validate_all
from pipeline.db import create_table, upsert_stocks, export_to_csv

# Set up logging so we see nicely formatted messages while pipeline runs
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s"
)
logger = logging.getLogger(__name__)


def run_pipeline():
    """
    Main pipeline function. Runs all three stages in order:
    1. Fetch  — get raw data from Yahoo Finance
    2. Validate — clean and filter the raw data
    3. Persist  — save clean data to PostgreSQL
    """
    logger.info("=" * 50)
    logger.info("MARKET DATA PIPELINE STARTING")
    logger.info("=" * 50)

    start_time = time.time()  # Track how long the pipeline takes

    # -------------------------
    # STAGE 1: FETCH
    # -------------------------
    logger.info("STAGE 1: Fetching stock data from Yahoo Finance...")
    raw_records = fetch_all_tickers()

    if not raw_records:
        logger.error("No data fetched. Exiting pipeline.")
        return

    logger.info(f"Fetched {len(raw_records)} raw records.")

    # -------------------------
    # STAGE 2: VALIDATE
    # -------------------------
    logger.info("STAGE 2: Validating records...")
    clean_records, rejected_records = validate_all(raw_records)

    if rejected_records:
        logger.warning(
            f"{len(rejected_records)} records were rejected:"
        )
        for r in rejected_records:
            ticker = r.get("ticker", "UNKNOWN") if r else "UNKNOWN"
            logger.warning(f"  - Rejected: {ticker}")

    if not clean_records:
        logger.error("No clean records to save. Exiting pipeline.")
        return

    # -------------------------
    # STAGE 3: PERSIST
    # -------------------------
    logger.info("STAGE 3: Setting up database and saving records...")

    # Create the table if it doesn't exist yet
    create_table()

    # Save all clean records (upsert = insert or update)
    saved_count = upsert_stocks(clean_records)

    # -------------------------
    # EXPORT SAMPLE OUTPUT
    # -------------------------
    logger.info("Exporting sample output to CSV...")
    export_to_csv("sample_output.csv")

    # -------------------------
    # SUMMARY
    # -------------------------
    elapsed = round(time.time() - start_time, 2)

    logger.info("=" * 50)
    logger.info("PIPELINE COMPLETE!")
    logger.info(f"  Total fetched  : {len(raw_records)}")
    logger.info(f"  Clean records  : {len(clean_records)}")
    logger.info(f"  Rejected       : {len(rejected_records)}")
    logger.info(f"  Saved to DB    : {saved_count}")
    logger.info(f"  Time taken     : {elapsed}s")
    logger.info("=" * 50)


if __name__ == "__main__":
    # This means: only run if we execute this file directly
    # e.g. "python main.py" → runs
    # e.g. imported by another file → doesn't run automatically
    run_pipeline()