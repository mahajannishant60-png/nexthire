"""STEP 1 - EXTRACT
Pull analyst job postings from the Adzuna Jobs API and save the raw JSON untouched.

Why save the raw file? If a cleaning rule changes later, we can re-run transform + load
from the saved file without calling the API again (re-runnable pipeline).
"""
import json
import os
import time
from datetime import datetime, timezone
from pathlib import Path

import requests
from dotenv import load_dotenv

from src.config import RAW_DIR, load_json

BASE_URL = "https://api.adzuna.com/v1/api/jobs/{country}/search/{page}"
RETRYABLE_STATUS = {429, 500, 502, 503, 504}  # 429 = "too many requests"


def get_credentials() -> tuple[str, str]:
    """Read the API keys from the .env file (never hard-code secrets)."""
    load_dotenv()
    app_id = os.getenv("ADZUNA_APP_ID")
    app_key = os.getenv("ADZUNA_APP_KEY")
    if not app_id or not app_key:
        raise RuntimeError(
            "Missing ADZUNA_APP_ID / ADZUNA_APP_KEY. "
            "Copy .env.example to .env and paste in your keys from developer.adzuna.com."
        )
    return app_id, app_key


def fetch_page(session, term, page, cfg, app_id, app_key, sleep=time.sleep, retries=3) -> dict:
    """Call the API for one page of results. Retries with a growing wait if rate-limited."""
    url = BASE_URL.format(country=cfg["country"], page=page)
    params = {
        "app_id": app_id,
        "app_key": app_key,
        "what": term,
        "results_per_page": cfg["results_per_page"],
        "max_days_old": cfg["max_days_old"],
        "content-type": "application/json",
    }
    for attempt in range(1, retries + 1):
        response = session.get(url, params=params, timeout=30)
        if response.status_code == 200:
            return response.json()
        if response.status_code in RETRYABLE_STATUS and attempt < retries:
            wait = cfg["pause_seconds"] * (2 ** attempt)  # exponential backoff: 6s, 12s, ...
            print(f"    HTTP {response.status_code} - waiting {wait}s then retrying")
            sleep(wait)
            continue
        response.raise_for_status()
    raise RuntimeError(f"Failed to fetch page {page} for '{term}' after {retries} attempts")


def fetch_term(session, term, cfg, app_id, app_key, sleep=time.sleep) -> list[dict]:
    """Loop through pages (pagination) for one search term until results run out."""
    postings = []
    for page in range(1, cfg["max_pages_per_term"] + 1):
        data = fetch_page(session, term, page, cfg, app_id, app_key, sleep=sleep)
        results = data.get("results", [])
        if not results:
            break
        for posting in results:
            posting["_search_term"] = term  # remember which search found it
        postings.extend(results)
        print(f"  '{term}' page {page}: {len(results)} postings")
        if len(results) < cfg["results_per_page"]:
            break  # last page reached
        sleep(cfg["pause_seconds"])  # be polite to the API
    return postings


def extract(session=None, cfg=None, sleep=time.sleep) -> list[dict]:
    """Fetch postings for every search term in config/search_config.json."""
    cfg = cfg or load_json("search_config.json")
    session = session or requests.Session()
    app_id, app_key = get_credentials()
    all_postings = []
    for term in cfg["search_terms"]:
        all_postings.extend(fetch_term(session, term, cfg, app_id, app_key, sleep=sleep))
        sleep(cfg["pause_seconds"])
    print(f"Extracted {len(all_postings)} postings in total")
    return all_postings


def save_raw(postings: list[dict], raw_dir: Path = RAW_DIR) -> tuple[Path, str]:
    """Save the untouched API response with a timestamp, e.g. data/raw/adzuna_20261214_0930.json."""
    raw_dir.mkdir(parents=True, exist_ok=True)
    extracted_at = datetime.now(timezone.utc).isoformat(timespec="seconds")
    path = raw_dir / f"adzuna_{datetime.now():%Y%m%d_%H%M%S}.json"
    payload = {"source": "Adzuna Jobs API", "extracted_at": extracted_at, "postings": postings}
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Saved raw data to {path}")
    return path, extracted_at


def read_raw(path: Path) -> tuple[list[dict], str]:
    """Read a previously saved raw file (lets us re-run without calling the API)."""
    payload = json.loads(Path(path).read_text(encoding="utf-8"))
    return payload["postings"], payload["extracted_at"]
