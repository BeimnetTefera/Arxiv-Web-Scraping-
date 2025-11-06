# app/db.py
import time
import logging
from psycopg2.extras import RealDictCursor
import psycopg2
from psycopg2 import OperationalError
from psycopg2 import sql
from app import config

logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)

def get_connection(retries=None, delay=None):
    retries = config.DB_CONNECT_RETRIES if retries is None else retries
    delay = config.DB_CONNECT_RETRY_DELAY if delay is None else delay

    for attempt in range(1, retries + 1):
        try:
            logger.info(f"Connecting to Postgres ({attempt}/{retries})...")
            conn = psycopg2.connect(
                dbname=config.POSTGRES_DB,
                user=config.POSTGRES_USER,
                password=config.POSTGRES_PASSWORD,
                host=config.POSTGRES_HOST,
                port=config.POSTGRES_PORT,
                cursor_factory=RealDictCursor,
                connect_timeout=5,
            )
            logger.info("Connected to Postgres.")
            return conn
        except OperationalError as exc:
            logger.warning(f"Postgres not ready (attempt {attempt}/{retries}): {exc}")
            time.sleep(delay)

    raise RuntimeError("Could not connect to Postgres after multiple attempts.")

def ensure_table_exists():
    """
    Creates the 'papers' table if it doesn't already exist.
    Note: pdf_text column removed by design.
    """
    conn = get_connection()
    try:
        with conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    CREATE TABLE IF NOT EXISTS papers (
                        id SERIAL PRIMARY KEY,
                        arxiv_id TEXT UNIQUE,
                        title TEXT,
                        authors TEXT,
                        abstract TEXT,
                        url TEXT,
                        pdf_url TEXT,
                        published_date DATE,
                        primary_category TEXT,
                        all_categories TEXT,      -- comma separated
                        created_at TIMESTAMP DEFAULT NOW()
                    );
                    """
                )
                # index for faster lookups by category or date
                cur.execute("CREATE INDEX IF NOT EXISTS idx_papers_primary_cat ON papers(primary_category);")
                cur.execute("CREATE INDEX IF NOT EXISTS idx_papers_published_date ON papers(published_date);")
                logger.info("Ensured papers table exists and indexes are created.")
    finally:
        conn.close()

def insert_paper(
    arxiv_id,
    title,
    authors,
    abstract,
    url,
    pdf_url,
    published_date,
    primary_category,
    all_categories,
):
    """
    Insert metadata only. If arxiv_id already exists -> skip (idempotent).
    Returns True if inserted, False if skipped.
    """
    conn = get_connection()
    try:
        with conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    INSERT INTO papers (
                        arxiv_id, title, authors, abstract, url, pdf_url,
                        published_date, primary_category, all_categories
                    )
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
                    ON CONFLICT (arxiv_id) DO NOTHING
                    RETURNING id;
                    """,
                    (
                        arxiv_id,
                        title,
                        authors,
                        abstract,
                        url,
                        pdf_url,
                        published_date,
                        primary_category,
                        all_categories,
                    ),
                )
                row = cur.fetchone()
                if row:
                    logger.info(f"Inserted paper {arxiv_id} (id={row['id']})")
                    return True
                else:
                    logger.debug(f"Skipped duplicate {arxiv_id}")
                    return False
    finally:
        conn.close()