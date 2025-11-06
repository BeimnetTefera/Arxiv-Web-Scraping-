import os
from pathlib import Path
from dotenv import load_dotenv

# Load .env from project root
env_path = Path(__file__).resolve().parents[1] / ".env"
load_dotenv(dotenv_path=env_path)

POSTGRES_USER = os.getenv("POSTGRES_USER")
POSTGRES_PASSWORD = os.getenv("POSTGRES_PASSWORD")
POSTGRES_DB = os.getenv("POSTGRES_DB")
POSTGRES_HOST = os.getenv("POSTGRES_HOST", "localhost")
POSTGRES_PORT = int(os.getenv("POSTGRES_PORT") or 5432)

USER_AGENT = os.getenv("USER_AGENT") or "arXiv-scraper/1.0 (+your-email@example.com)"
REQUESTS_TIMEOUT = int(os.getenv("REQUESTS_TIMEOUT") or 10)
SCRAPE_DELAY_MIN = int(os.getenv("SCRAPE_DELAY_MIN") or 1)
SCRAPE_DELAY_MAX = int(os.getenv("SCRAPE_DELAY_MAX") or 5)
ARXIV_BATCH_SIZE = int(os.getenv("ARXIV_BATCH_SIZE") or 100)

DB_CONNECT_RETRIES = 5
DB_CONNECT_RETRIES = int(os.getenv("DB_CONNECT_RETRIES") or 5)
DB_CONNECT_RETRY_DELAY = int(os.getenv("DB_CONNECT_RETRY_DELAY") or 5)

ARXIV_API_URL = os.getenv("ARXIV_API_URL") or "https://export.arxiv.org/api/query"
HTTP_TIMEOUT = int(os.getenv("HTTP_TIMEOUT") or 10)
