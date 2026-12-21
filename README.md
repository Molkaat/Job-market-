# Job Market Skill Tracker

Which AI and telecom roles are trending, and the top skills each role asks for, by country
(France, Germany, Switzerland, UK, US). See [PLAN.md](PLAN.md) for the full plan.

Adzuna API → SQLite → skill extraction → static dashboard (`site/`)

## Try it now (demo data)

The dashboard ships with synthetic demo data so you can see it before collecting anything.

```bash
python -m http.server 8000 --directory site
# open http://localhost:8000
```

## Use real data

1. Get a free key at https://developer.adzuna.com/
2. Collect and build:

```bash
pip install -r requirements.txt
export ADZUNA_APP_ID=your_id
export ADZUNA_APP_KEY=your_key
python src/collect.py --max-calls 5 --countries fr   # small test first (5 API calls)
python src/build_site.py
python -m http.server 8000 --directory site
```

Each call returns up to 50 postings. Real postings replace the demo numbers automatically. To remove any demo rows
from a local database: `python src/demo_data.py --clear`.

## Publish for free with GitHub Pages (daily update)

1. Repo Settings → Secrets and variables → Actions: add `ADZUNA_APP_ID` and `ADZUNA_APP_KEY`.
2. Repo Settings → Pages: set Source to "GitHub Actions".
3. Actions tab → "Daily update" → Run workflow.

It then runs every day, adds new postings to `data/jobs.db`, rebuilds the data
and publishes the site.

## Files

| File | Job |
|---|---|
| `src/collect.py` | Pull postings from Adzuna |
| `src/skills.py` | Skill list and keyword rules (edit this to add skills) |
| `src/roles.py` | Groups raw job titles into roles (edit this to add roles) |
| `src/db.py` | SQLite storage |
| `src/build_site.py` | Database → `site/data.json` |
| `src/demo_data.py` | Synthetic demo postings |
| `site/` | Dashboard (plain HTML, CSS and JS, no libraries) |

## Limits

- Adzuna gives a short text snippet, not the whole posting, so skill counts are a lower bound.
- Searches are in English only.
- Growth badges need about 6 weeks of data. Until then roles are ranked by number of postings.
- API calls are limited. The collector uses at most 30 calls per run (`--max-calls`) and
  starts at a different search each day, so all countries and roles are covered over a few days.

## Tests

```bash
python -m unittest discover -s tests
```
