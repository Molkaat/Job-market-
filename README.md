# Job Market Skill Tracker

Which skills and roles are most requested for AI and telecom jobs, by country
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
python src/collect.py --pages 2       # add --countries fr de to limit
python src/build_site.py
python -m http.server 8000 --directory site
```

Real postings replace the demo numbers automatically. To remove any demo rows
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
| `src/db.py` | SQLite storage |
| `src/build_site.py` | Database → `site/data.json` |
| `src/demo_data.py` | Synthetic demo postings |
| `site/` | Dashboard (HTML, CSS, JS, Chart.js in `vendor/`) |

## Limits

- Adzuna gives a short text snippet, not the whole posting, so skill counts are a lower bound.
- Searches are in English only.
- Free API tiers have request limits. The collector pulls a few pages per run.

## Tests

```bash
python -m unittest discover -s tests
```
