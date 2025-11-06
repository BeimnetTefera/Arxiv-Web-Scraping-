import re
import time
import random
import logging
import requests
import xml.etree.ElementTree as ET
from datetime import datetime
from urllib.parse import urlencode
from app import config, db

logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)

# Ensure DB is ready and table exists
db.ensure_table_exists()

CATEGORY_TAXONOMY_URL = "https://arxiv.org/category_taxonomy"
CATEGORY_REGEX = re.compile(r'\b[a-z\-]{2,6}\.[A-Za-z0-9\-\_]+\b')


def fetch_all_categories():
    """Fetch arXiv taxonomy page and extract category codes."""
    try:
        logger.info("Fetching arXiv taxonomy to discover categories...")
        r = requests.get(CATEGORY_TAXONOMY_URL, timeout=config.REQUESTS_TIMEOUT)
        r.raise_for_status()
        text = r.text
        found = set(m.group(0) for m in CATEGORY_REGEX.finditer(text))
        if found:
            logger.info(f"Discovered {len(found)} categories.")
            return sorted(found)
    except Exception as e:
        logger.warning(f"Failed to fetch taxonomy: {e}")

    fallback = ["cs.AI", "cs.LG", "math.NT", "physics.optics", "stat.ML", "astro-ph.GA"]
    logger.info(f"Using fallback category list ({len(fallback)}).")
    return fallback


def parse_arxiv_feed(xml_bytes):
    """Parse Atom XML bytes from arXiv API safely."""
    try:
        ns = {"atom": "http://www.w3.org/2005/Atom", "arxiv": "http://arxiv.org/schemas/atom"}
        root = ET.fromstring(xml_bytes)
    except ET.ParseError as e:
        snippet = xml_bytes[:200].decode(errors="ignore")
        logger.warning(f"XML parse error: {e}. Snippet: {snippet}")
        return []  # skip this batch safely

    entries = []
    for entry in root.findall("atom:entry", ns):
        id_text = entry.findtext("atom:id", default="", namespaces=ns)
        arxiv_id = id_text.split("/")[-1] if id_text else None

        title = entry.findtext("atom:title", default="", namespaces=ns).strip()
        summary = entry.findtext("atom:summary", default="", namespaces=ns).strip()

        authors = ", ".join([
            a.findtext("atom:name", default="", namespaces=ns).strip()
            for a in entry.findall("atom:author", ns)
            if a.find("atom:name", ns) is not None
        ])

        pub_text = entry.findtext("atom:published", default=None, namespaces=ns)
        published_date = None
        if pub_text:
            try:
                published_date = datetime.fromisoformat(pub_text.replace("Z", "+00:00")).date()
            except Exception:
                pass

        cats = [c.attrib.get("term") for c in entry.findall("atom:category", ns) if c.attrib.get("term")]
        primary_cat = entry.find("arxiv:primary_category", ns)
        primary_cat = primary_cat.attrib.get("term") if primary_cat is not None else (cats[0] if cats else None)

        pdf_url = None
        for link in entry.findall("atom:link", ns):
            href = link.attrib.get("href", "")
            if link.attrib.get("title") == "pdf" or href.endswith(".pdf"):
                pdf_url = href
                break

        entries.append({
            "arxiv_id": arxiv_id,
            "title": title,
            "authors": authors,
            "abstract": summary,
            "url": id_text,
            "pdf_url": pdf_url,
            "published_date": published_date,
            "primary_category": primary_cat,
            "all_categories": ",".join(cats),
        })

    return entries


def fetch_category_all_time(category):
    """Scrape a single arXiv category across all time."""
    logger.info(f"Starting category {category}")
    start = 0
    batch = config.ARXIV_BATCH_SIZE
    total_fetched = 0

    while True:
        params = {
            "search_query": f"cat:{category}",
            "start": start,
            "max_results": batch,
        }
        url = f"{config.ARXIV_API_URL}?{urlencode(params)}"
        logger.info(f"Requesting {category} start={start} max_results={batch}")

        try:
            resp = requests.get(url, timeout=config.REQUESTS_TIMEOUT, headers={
                "User-Agent": config.USER_AGENT or "arXiv-scraper/1.0 (+your-email@example.com)"
            })
            resp.raise_for_status()
            entries = parse_arxiv_feed(resp.content)

            if not entries:
                logger.info(f"No entries returned for {category} start={start}. Ending category.")
                break

            for e in entries:
                db.insert_paper(**e)
                total_fetched += 1

            if len(entries) < batch:
                logger.info(f"Finished category {category} (total={total_fetched}).")
                break

            start += batch
            time.sleep(random.uniform(config.SCRAPE_DELAY_MIN, config.SCRAPE_DELAY_MAX))

        except requests.exceptions.RequestException as e:
            logger.warning(f"Network error fetching {category} start={start}: {e}")
            time.sleep(5)

        except Exception as e:
            logger.error(f"Unexpected error in {category} start={start}: {e}", exc_info=True)
            time.sleep(3)
            start += batch  # skip problematic batch to avoid infinite loop

    return total_fetched


def main():
    categories = fetch_all_categories()
    logger.info(f"Scraping {len(categories)} categories...")

    grand_total = 0
    for cat in categories:
        time.sleep(random.uniform(config.SCRAPE_DELAY_MIN, config.SCRAPE_DELAY_MAX))
        count = fetch_category_all_time(cat)
        grand_total += count

    logger.info(f"🎉 Done. Total papers fetched: {grand_total}")


if __name__ == "__main__":
    main()
