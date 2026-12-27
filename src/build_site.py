"""Turn the SQLite database into site/data.json for the dashboard."""
import json
from collections import Counter, defaultdict
from datetime import date, datetime, timedelta, timezone

from config import COUNTRIES, SITE_DATA
from db import connect
from roles import match_role
from skills import SKILL_GROUP

SKILLS_WITH_TREND = 40  # keep weekly counts for the most requested skills


def week_start(created):
    """Monday of the week of a YYYY-MM-DD date, as text. None if the date is missing."""
    try:
        d = date.fromisoformat((created or "")[:10])
    except ValueError:
        return None
    return (d - timedelta(days=d.weekday())).isoformat()


def build():
    con = connect()
    # Demo postings are only used while there is no real data
    has_real = con.execute("SELECT 1 FROM jobs WHERE source != 'demo' LIMIT 1").fetchone()
    where = "WHERE source != 'demo'" if has_real else ""
    rows = []
    skipped = 0
    for source, job_id, country, _stored_role, created, title in con.execute(
        f"SELECT source, job_id, country, role, created, title FROM jobs {where}"
    ).fetchall():
        role = match_role(title)  # decided here, so better rules apply to old postings too
        if role is None:
            skipped += 1  # title is unrelated to our roles (the search returned it by accident)
            continue
        rows.append((source, job_id, country, role, created))
    skill_rows = con.execute(f"SELECT source, job_id, skill FROM job_skills {where}").fetchall()

    skills_of = defaultdict(list)
    for source, job_id, skill in skill_rows:
        skills_of[(source, job_id)].append(skill)

    totals = Counter()
    role_counts = defaultdict(Counter)
    skills = defaultdict(Counter)
    skills_by_role = defaultdict(lambda: defaultdict(Counter))
    week_totals = defaultdict(Counter)                        # country -> week -> postings
    role_weeks = defaultdict(lambda: defaultdict(Counter))    # country -> role -> week -> postings
    skill_weeks = defaultdict(lambda: defaultdict(Counter))   # country -> skill -> week -> postings
    sources = set()

    for source, job_id, country, role, created in rows:
        sources.add(source)
        totals[country] += 1
        role_counts[country][role] += 1
        wk = week_start(created)
        if wk:
            week_totals[country][wk] += 1
            role_weeks[country][role][wk] += 1
        for s in skills_of[(source, job_id)]:
            skills[country][s] += 1
            skills_by_role[country][role][s] += 1
            if wk:
                skill_weeks[country][s][wk] += 1

    overall = Counter()
    for c in skills.values():
        overall.update(c)
    keep = {s for s, _ in overall.most_common(SKILLS_WITH_TREND)}

    role_total = Counter()
    for c in role_counts.values():
        role_total.update(c)

    weeks = sorted({w for c in week_totals.values() for w in c})

    data = {
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="minutes"),
        "demo": sources == {"demo"},
        "countries": {c: COUNTRIES[c] for c in COUNTRIES if totals[c]},
        "roles": [r for r, _ in role_total.most_common()],
        "totals": dict(totals),
        "role_counts": {c: dict(v) for c, v in role_counts.items()},
        "skill_group": {s: SKILL_GROUP[s] for s in overall},
        "skills": {c: dict(v) for c, v in skills.items()},
        "skills_by_role": {
            c: {r: dict(v) for r, v in roles.items()} for c, roles in skills_by_role.items()
        },
        "weeks": weeks,
        "week_totals": {c: dict(v) for c, v in week_totals.items()},
        "role_weeks": {c: {r: dict(v) for r, v in roles.items()} for c, roles in role_weeks.items()},
        "skill_weeks": {
            c: {s: dict(v) for s, v in sk.items() if s in keep} for c, sk in skill_weeks.items()
        },
    }
    SITE_DATA.parent.mkdir(parents=True, exist_ok=True)
    SITE_DATA.write_text(json.dumps(data, separators=(",", ":")), encoding="utf-8")
    print(f"Wrote {SITE_DATA} ({sum(totals.values())} postings, {len(data['roles'])} roles, "
          f"{skipped} unrelated postings left out, demo={data['demo']})")


if __name__ == "__main__":
    build()
