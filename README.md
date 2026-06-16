# Market Data Ingestion Pipeline

A production-minded service that fetches US stock market data from Yahoo Finance,
validates it, and persists it to a PostgreSQL database with strong data quality guarantees.


## Project Structure
market_pipeline/

├── pipeline/

│   ├── fetcher.py      # Fetches data from Yahoo Finance with retries

│   ├── validator.py    # Validates and cleans raw records

│   └── db.py           # PostgreSQL schema, upsert, and CSV export

├── tests/

│   ├── test_validator.py   # 14 unit tests for validation logic

│   └── test_db.py          # 4 unit tests for database logic

├── main.py             # Pipeline entry point — orchestrates all stages

├── config.py           # Central config: DB credentials, ticker list, settings

├── requirements.txt    # Pinned dependencies

└── sample_output.csv   # Sample of ingested data

---

## Setup Instructions

### 1. Prerequisites
- Python 3.10+
- PostgreSQL 14+

### 2. Clone and enter the project
```bash
git clone <your-repo-url>
cd market_pipeline
```

### 3. Create and activate virtual environment
```bash
python3 -m venv venv
source venv/bin/activate
```

### 4. Install dependencies
```bash
pip install -r requirements.txt
```

### 5. Set up PostgreSQL
```bash
sudo -u postgres psql
```
```sql
CREATE DATABASE market_pipeline;
CREATE USER pipeline_user WITH PASSWORD 'pipeline123';
GRANT ALL PRIVILEGES ON DATABASE market_pipeline TO pipeline_user;
GRANT ALL ON SCHEMA public TO pipeline_user;
\q
```

### 6. Run the pipeline
```bash
python main.py
```

### 7. Run the tests
```bash
pytest -v
```

---

## How It Works

The pipeline runs in 3 clearly separated stages:

**Stage 1 — Fetch**
Fetches Ticker, Name, Sector, and Market Cap for 55 US stocks from Yahoo Finance
using the `yfinance` library. Stocks are processed in batches of 10 to avoid
rate limiting. Each request has retry logic with exponential backoff (retries
up to 3 times, waiting 2s, 4s, 6s between attempts).

**Stage 2 — Validate**
Every record passes through a validator before touching the database. Records
are rejected if they have missing fields, empty strings, non-numeric market
caps, zero or negative market caps, or wrong data types. Rejected records are
logged but never saved.

**Stage 3 — Persist**
Clean records are saved to PostgreSQL using an upsert strategy. If a ticker
already exists, its data is updated and `updated_at` is refreshed. This makes
the pipeline fully idempotent — safe to run multiple times without creating
duplicates.

---

## Database Schema

```sql
CREATE TABLE IF NOT EXISTS stocks (
    ticker      VARCHAR(10)     PRIMARY KEY,
    name        VARCHAR(255)    NOT NULL,
    sector      VARCHAR(100)    NOT NULL,
    market_cap  BIGINT          NOT NULL,
    updated_at  TIMESTAMP       NOT NULL DEFAULT NOW()
);
```

**Design decisions:**
- `ticker` is the PRIMARY KEY — it is globally unique per stock and never changes
- `market_cap` is stored as BIGINT — market caps are whole numbers in the billions/trillions
- `updated_at` is stamped automatically by the database on every upsert, making
  it easy to detect stale data
- `NOT NULL` constraints on all columns enforce data quality at the database level
  as a second line of defence after the validator

---

## Key Design Decisions & Trade-offs

**Modularity**
Fetching, validation, and persistence are fully separated into independent modules.
Each can be tested, replaced, or scaled independently without touching the others.

**Error handling**
The fetcher uses exponential backoff (2s → 4s → 6s) to handle rate limiting and
network fluctuations gracefully. Failed tickers are logged and skipped rather than
crashing the whole pipeline.

**Idempotency**
The upsert strategy (`ON CONFLICT DO UPDATE`) means the pipeline can be run
repeatedly without duplicating data. Each run simply refreshes existing records
and adds any new ones.

**Data integrity**
Validation happens before any database write. Only records that pass all checks
reach the database. The database schema adds a second layer of protection with
`NOT NULL` constraints.

**Trade-offs**
- We use `yfinance` which is an unofficial API — it can break if Yahoo changes
  their internals. A paid data provider (e.g. Polygon.io) would be more stable
  in a real production system.
- Fetching 55 stocks sequentially takes ~54 seconds. Concurrent fetching with
  `asyncio` or `ThreadPoolExecutor` would speed this up significantly.

---

## Sample Output

See `sample_output.csv` for a sample of 54 ingested records.

Example rows:

| ticker | name | sector | market_cap | updated_at |
|--------|------|--------|-----------|------------|
| AAPL | Apple Inc. | Technology | 2800000000000 | 2026-06-14 |
| MSFT | Microsoft Corporation | Technology | 2500000000000 | 2026-06-14 |
| TSLA | Tesla, Inc. | Consumer Cyclical | 800000000000 | 2026-06-14 |

---

## Running Again (Idempotency Test)

Run the pipeline a second time:
```bash
python main.py
```
You will see the same 54 records upserted — no duplicates created. The
`updated_at` timestamp will be refreshed to the current time.