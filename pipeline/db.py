# pipeline/db.py
# Responsible for all database operations:
# - Creating the table
# - Saving (upserting) clean records
# - Handling duplicates and stale data

import logging
import psycopg2
from psycopg2.extras import execute_values
from config import DB_CONFIG

logger = logging.getLogger(__name__)


def get_connection():
    """
    Create and return a connection to PostgreSQL.
    Think of this like opening the warehouse door.
    """
    try:
        conn = psycopg2.connect(**DB_CONFIG)
        return conn
    except Exception as e:
        logger.error(f"Failed to connect to database: {e}")
        raise


def create_table():
    """
    Create the stocks table if it doesn't already exist.
    This is safe to run multiple times — it won't destroy existing data.

    Table design:
    - ticker is the PRIMARY KEY (unique identifier, like a person's ID card)
    - updated_at tracks when the record was last refreshed
    """
    sql = """
        CREATE TABLE IF NOT EXISTS stocks (
            ticker      VARCHAR(10)     PRIMARY KEY,
            name        VARCHAR(255)    NOT NULL,
            sector      VARCHAR(100)    NOT NULL,
            market_cap  BIGINT          NOT NULL,
            updated_at  TIMESTAMP       NOT NULL DEFAULT NOW()
        );
    """
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(sql)
        conn.commit()
        logger.info("Table 'stocks' is ready.")
    except Exception as e:
        conn.rollback()
        logger.error(f"Failed to create table: {e}")
        raise
    finally:
        conn.close()


def upsert_stocks(records: list[dict]) -> int:
    """
    Save a list of clean stock records to the database.

    Uses an UPSERT strategy:
    - If the ticker doesn't exist → INSERT (add new row)
    - If the ticker already exists → UPDATE (refresh existing row)

    This keeps the database clean across repeated pipeline runs.

    Args:
        records: List of validated stock dictionaries

    Returns:
        Number of records successfully saved
    """
    if not records:
        logger.warning("No records to save.")
        return 0

    # Remove updated_at from INSERT columns — PostgreSQL fills it automatically
    # ON CONFLICT handles duplicates by updating existing rows
    sql = """
        INSERT INTO stocks (ticker, name, sector, market_cap)
        VALUES %s
        ON CONFLICT (ticker)
        DO UPDATE SET
            name       = EXCLUDED.name,
            sector     = EXCLUDED.sector,
            market_cap = EXCLUDED.market_cap,
            updated_at = NOW();
    """

    # Convert list of dicts into list of tuples for PostgreSQL
    # e.g. {"ticker": "AAPL", ...} → ("AAPL", "Apple Inc.", ...)
    values = [
        (
            r["ticker"],
            r["name"],
            r["sector"],
            int(r["market_cap"]),
        )
        for r in records
    ]

    conn = get_connection()
    try:
        with conn.cursor() as cur:
            execute_values(cur, sql, values)
        conn.commit()
        logger.info(f"Successfully upserted {len(records)} records.")
        return len(records)
    except Exception as e:
        conn.rollback()
        logger.error(f"Failed to upsert records: {e}")
        raise
    finally:
        conn.close()


def export_to_csv(filepath: str = "sample_output.csv"):
    """
    Export all stocks from the database to a CSV file.
    This gives us the sample output the assignment requires.
    """
    import csv

    sql = "SELECT ticker, name, sector, market_cap, updated_at FROM stocks ORDER BY ticker;"

    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(sql)
            rows = cur.fetchall()
            columns = [desc[0] for desc in cur.description]

        with open(filepath, "w", newline="") as f:
            writer = csv.writer(f)
            writer.writerow(columns)   # Header row
            writer.writerows(rows)     # Data rows

        logger.info(f"Exported {len(rows)} records to {filepath}")
        return len(rows)
    except Exception as e:
        logger.error(f"Failed to export CSV: {e}")
        raise
    finally:
        conn.close()