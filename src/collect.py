"""Collect job postings from the Adzuna API (free key) into SQLite.

Each API call returns up to 50 postings. Calls are limited, so use --max-calls.
Every run starts at a different place in the list of (country, role) searches,
so repeated runs cover all of them over time.

Usage:
    export ADZUNA_APP_ID=...  ADZUNA_APP_KEY=...
    python src/collect.py --max-calls 5 --countries fr   # small test
    python src/collect.py --max-calls 30                 # daily run
"""
import argparse
import os
import sys
import time
from datetime import date, datetime, timezone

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
        raise RuntimeError("Rate limit reached. Try again later or use a lower --max-calls.")
    if r.status_code in (401, 403):
        raise RuntimeError(
            f"Adzuna refused the key (HTTP {r.status_code}). Check the id and key, "
            "and whether your free calls are used up (see your Adzuna dashboard)."
        )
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
    ap.add_argument("--pages", type=int, default=1, help="pages per search (50 postings each)")
    ap.add_argument("--max-calls", type=int, default=30, help="stop after this many API calls")
    ap.add_argument("--countries", nargs="*", default=list(COUNTRIES))
    args = ap.parse_args()

    app_id, app_key = os.getenv("ADZUNA_APP_ID"), os.getenv("ADZUNA_APP_KEY")
    if not app_id or not app_key:
        sys.exit("Set ADZUNA_APP_ID and ADZUNA_APP_KEY (free key: developer.adzuna.com)")

    searches = [(c, q, r) for c in args.countries for q, r in ROLES.items()]
    # Start somewhere different each day so all searches get covered over time
    start = (date.today().toordinal() * max(args.max_calls // args.pages, 1)) % len(searches)
    searches = searches[start:] + searches[:start]

    con = connect()
    calls = 0
    new_total = 0
    try:
        for country, query, role in searches:
            if calls + args.pages > args.max_calls:
                break
            new = 0
            for page in range(1, args.pages + 1):
                calls += 1
                results = fetch_page(country, page, query, app_id, app_key)
                if not results:
                    break
                for item in results:
                    new += add_job(con, to_job(item, country, role))
                time.sleep(1)  # be polite to the API
            con.commit()
            new_total += new
            print(f"{country} | {role}: {new} new")
    except RuntimeError as e:
        con.commit()
        print(f"Stopped early: {e}")
    print(f"Done. {calls} API calls, {new_total} new postings.")


if __name__ == "__main__":
    main()
