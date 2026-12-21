"""Collect job postings from the Adzuna API (free key) into SQLite.

Usage:
    export ADZUNA_APP_ID=...  ADZUNA_APP_KEY=...
    python src/collect.py                 # all countries, 2 pages per role
    python src/collect.py --pages 5 --countries fr de
"""
import argparse
import os
import sys
import time
from datetime import datetime, timezone

import requests

from config import COUNTRIES, ROLES
from db import connect, add_job

API = "https://api.adzuna.com/v1/api/jobs/{country}/search/{page}"


def fetch_page(country, page, query, app_id, app_key):
    params = {
        "app_id": app_id,
        "app_key": app_key,
        "results_per_page": 50,
        "what": query,
        "sort_by": "date",
        "max_days_old": 30,
        "content-type": "application/json",
    }
    r = requests.get(API.format(country=country, page=page), params=params, timeout=30)
    if r.status_code == 429:
        raise RuntimeError("Rate limit reached. Try again later or use fewer pages.")
    r.raise_for_status()
    return r.json().get("results", [])


def to_job(item, country, role):
    return {
        "source": "adzuna",
        "job_id": str(item["id"]),
        "country": country,
        "role": role,
        "title": item.get("title"),
        "company": (item.get("company") or {}).get("display_name"),
        "location": (item.get("location") or {}).get("display_name"),
        "created": (item.get("created") or "")[:10],
        "description": item.get("description"),
        "collected_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pages", type=int, default=2, help="pages per role and country")
    ap.add_argument("--countries", nargs="*", default=list(COUNTRIES))
    args = ap.parse_args()

    app_id, app_key = os.getenv("ADZUNA_APP_ID"), os.getenv("ADZUNA_APP_KEY")
    if not app_id or not app_key:
        sys.exit("Set ADZUNA_APP_ID and ADZUNA_APP_KEY (free key: developer.adzuna.com)")

    con = connect()
    new_total = 0
    try:
        for country in args.countries:
            for query, role in ROLES.items():
                new = 0
                for page in range(1, args.pages + 1):
                    results = fetch_page(country, page, query, app_id, app_key)
                    if not results:
                        break
                    for item in results:
                        new += add_job(con, to_job(item, country, role))
                    time.sleep(1)  # be polite to the free API
                con.commit()
                new_total += new
                print(f"{country} | {role}: {new} new")
    except RuntimeError as e:
        con.commit()
        print(f"Stopped early: {e}")
    print(f"Done. {new_total} new postings.")


if __name__ == "__main__":
    main()
