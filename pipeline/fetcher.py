# pipeline/fetcher.py
# Responsible for fetching stock data from Yahoo Finance.
# Handles retries, timeouts, and partial/empty responses.

import time
import logging
import yfinance as yf
from config import TICKERS, MAX_RETRIES, RETRY_DELAY, REQUEST_TIMEOUT, BATCH_SIZE

# Set up logging — this prints informative messages while the pipeline runs
# Instead of plain print(), logging gives us timestamps and severity levels
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s"
)
logger = logging.getLogger(__name__)


def fetch_single_ticker(ticker: str) -> dict | None:
    """
    Fetch data for a single stock ticker from Yahoo Finance.
    Retries up to MAX_RETRIES times on failure.

    Args:
        ticker: Stock symbol e.g. "AAPL"

    Returns:
        A dictionary with stock data, or None if all retries failed
    """
    for attempt in range(1, MAX_RETRIES + 1):
        try:
            logger.info(f"Fetching {ticker} (attempt {attempt}/{MAX_RETRIES})")

            # yf.Ticker() creates an object representing that stock
            stock = yf.Ticker(ticker)

            # .info gives us a dictionary of all available data about the stock
            info = stock.info

            # If Yahoo returns an empty dict, treat it as a failure
            if not info:
                raise ValueError(f"Empty response for {ticker}")

            # Extract only the fields we care about
            # .get() safely returns None if the field doesn't exist
            record = {
                "ticker": ticker,
                "name": info.get("longName"),
                "sector": info.get("sector"),
                "market_cap": info.get("marketCap"),
            }

            logger.info(f"Successfully fetched {ticker}: {record['name']}")
            return record

        except Exception as e:
            logger.warning(f"Attempt {attempt} failed for {ticker}: {e}")

            # If we still have retries left, wait before trying again
            # This is called "exponential backoff" — we wait longer each time
            # so we don't hammer Yahoo Finance with rapid requests
            if attempt < MAX_RETRIES:
                wait_time = RETRY_DELAY * attempt  # 2s, 4s, 6s...
                logger.info(f"Waiting {wait_time}s before retry...")
                time.sleep(wait_time)

    # If we get here, all retries failed
    logger.error(f"All {MAX_RETRIES} attempts failed for {ticker}. Skipping.")
    return None


def fetch_all_tickers() -> list[dict]:
    """
    Fetch data for all tickers in batches.
    Batching prevents us from hitting Yahoo Finance's rate limit.

    Returns:
        A list of raw (unvalidated) stock records
    """
    all_records = []
    total = len(TICKERS)

    logger.info(f"Starting fetch for {total} tickers in batches of {BATCH_SIZE}")

    # Process tickers in batches
    # e.g. if BATCH_SIZE=10 and we have 55 tickers:
    # batch 1: tickers 0-9, batch 2: tickers 10-19, etc.
    for batch_start in range(0, total, BATCH_SIZE):
        batch = TICKERS[batch_start: batch_start + BATCH_SIZE]
        batch_num = (batch_start // BATCH_SIZE) + 1
        logger.info(f"Processing batch {batch_num}: {batch}")

        for ticker in batch:
            result = fetch_single_ticker(ticker)
            if result is not None:
                all_records.append(result)

        # Pause between batches to avoid rate limiting
        # Rate limiting = Yahoo Finance saying "slow down!"
        if batch_start + BATCH_SIZE < total:
            logger.info("Pausing 3s between batches to avoid rate limiting...")
            time.sleep(3)

    logger.info(f"Fetch complete. Got {len(all_records)}/{total} records.")
    return all_records