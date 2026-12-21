"""Turn the SQLite database into site/data.json for the dashboard."""
import json
from collections import Counter, defaultdict
from datetime import datetime, timezone

from config import COUNTRIES, ROLES, SITE_DATA
from db import connect
from skills import SKILL_GROUP

TREND_SKILLS = 8
MIN_POSTINGS_PER_MONTH = 20  # skip months with too few postings to be meaningful


def build():
    con = connect()
    # Demo postings are only used while there is no real data
    has_real = con.execute("SELECT 1 FROM jobs WHERE source != 'demo' LIMIT 1").fetchone()
    where = "WHERE source != 'demo'" if has_real else ""
    rows = con.execute(f"SELECT source, job_id, country, role, created FROM jobs {where}").fetchall()
    skill_rows = con.execute(f"SELECT source, job_id, skill FROM job_skills {where}").fetchall()

    skills_of = defaultdict(list)
    for source, job_id, skill in skill_rows:
        skills_of[(source, job_id)].append(skill)

    totals = Counter()
    role_counts = defaultdict(Counter)
    skills = defaultdict(Counter)
    skills_by_role = defaultdict(lambda: defaultdict(Counter))
    month_totals = Counter()
    month_skills = defaultdict(Counter)
    sources = set()

    for source, job_id, country, role, created in rows:
        sources.add(source)
        totals[country] += 1
        role_counts[country][role] += 1
        month = (created or "")[:7]
        if month:
            month_totals[month] += 1
        for s in skills_of[(source, job_id)]:
            skills[country][s] += 1
            skills_by_role[country][role][s] += 1
            if month:
                month_skills[month][s] += 1

    # Trend: share of postings per month for the most requested skills overall
    overall = Counter()
    for c in skills.values():
        overall.update(c)
    top = [s for s, _ in overall.most_common(40)]
    months = sorted(m for m, n in month_totals.items() if n >= MIN_POSTINGS_PER_MONTH)
    # Show the skills that rose most (average of last 2 months minus first 2 months)
    def share(skill, ms):
        return sum(month_skills[m][skill] / month_totals[m] for m in ms) / len(ms)

    def rise(skill):
        if len(months) < 4:
            return 0
        return share(skill, months[-2:]) - share(skill, months[:2])
    trend_skills = sorted(top, key=rise, reverse=True)[:TREND_SKILLS]
    trend = {
        "months": months,
        "series": {
            s: [round(100 * month_skills[m][s] / month_totals[m], 1) for m in months]
            for s in trend_skills
        },
    }

    data = {
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="minutes"),
        "demo": sources == {"demo"},
        "countries": {c: COUNTRIES[c] for c in COUNTRIES if totals[c]},
        "roles": list(ROLES.values()),
        "totals": dict(totals),
        "role_counts": {c: dict(v) for c, v in role_counts.items()},
        "skill_group": {s: SKILL_GROUP[s] for s in overall},
        "skills": {c: dict(v) for c, v in skills.items()},
        "skills_by_role": {
            c: {r: dict(v) for r, v in roles.items()} for c, roles in skills_by_role.items()
        },
        "trend": trend,
    }
    SITE_DATA.parent.mkdir(parents=True, exist_ok=True)
    SITE_DATA.write_text(json.dumps(data, separators=(",", ":")), encoding="utf-8")
    print(f"Wrote {SITE_DATA} ({sum(totals.values())} postings, demo={data['demo']})")


if __name__ == "__main__":
    build()
