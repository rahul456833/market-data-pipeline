# config.py
# Central configuration for the entire pipeline.
# Change database credentials and stock list here.

# --- Database Configuration ---
DB_CONFIG = {
    "host": "localhost",
    "database": "market_pipeline",
    "user": "pipeline_user",
    "password": "pipeline123",
    "port": 5432
}

# --- List of 50+ US Stocks to Fetch ---
TICKERS = [
    # Technology
    "AAPL", "MSFT", "GOOGL", "AMZN", "NVDA", "META", "TSLA", "AMD", "INTC", "CRM",
    # Finance
    "JPM", "BAC", "WFC", "GS", "MS", "BLK", "AXP", "V", "MA", "PYPL",
    # Healthcare
    "JNJ", "PFE", "UNH", "MRK", "ABBV", "TMO", "ABT", "CVS", "MDT", "BMY",
    # Energy
    "XOM", "CVX", "COP", "SLB", "EOG", "PXD", "MPC", "VLO", "PSX", "OXY",
    # Consumer
    "WMT", "HD", "MCD", "NKE", "SBUX", "TGT", "COST", "LOW", "TJX", "CMG",
    # Other
    "DIS", "NFLX", "BA", "CAT", "GE"
]

# --- Fetcher Settings ---
MAX_RETRIES = 3          # How many times to retry a failed request
RETRY_DELAY = 2          # Seconds to wait between retries
REQUEST_TIMEOUT = 10     # Seconds before giving up on a request
BATCH_SIZE = 10          # How many stocks to fetch at once