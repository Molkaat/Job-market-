"""SQLite storage."""
import sqlite3

from config import DB_PATH
from skills import extract_skills

SCHEMA = """
CREATE TABLE IF NOT EXISTS jobs (
    source TEXT NOT NULL,
    job_id TEXT NOT NULL,
    country TEXT NOT NULL,
    role TEXT NOT NULL,
    title TEXT,
    company TEXT,
    location TEXT,
    created TEXT,
    description TEXT,
    collected_at TEXT,
    PRIMARY KEY (source, job_id)
);
CREATE TABLE IF NOT EXISTS job_skills (
    source TEXT NOT NULL,
    job_id TEXT NOT NULL,
    skill TEXT NOT NULL,
    PRIMARY KEY (source, job_id, skill)
);
CREATE INDEX IF NOT EXISTS idx_jobs_country ON jobs(country);
"""


def connect(path=DB_PATH):
    path.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(path)
    con.executescript(SCHEMA)
    return con


def add_job(con, job):
    """Insert one job and its skills. Returns True if it was new."""
    cur = con.execute(
        "INSERT OR IGNORE INTO jobs VALUES (?,?,?,?,?,?,?,?,?,?)",
        (job["source"], job["job_id"], job["country"], job["role"], job.get("title"),
         job.get("company"), job.get("location"), job.get("created"),
         job.get("description"), job.get("collected_at")),
    )
    if cur.rowcount == 0:
        return False
    text = f"{job.get('title') or ''}. {job.get('description') or ''}"
    con.executemany(
        "INSERT OR IGNORE INTO job_skills VALUES (?,?,?)",
        [(job["source"], job["job_id"], s) for s in extract_skills(text)],
    )
    return True


def reextract_skills(con):
    """Recompute skills for all stored jobs (use after improving the skill rules)."""
    con.execute("DELETE FROM job_skills")
    rows = con.execute("SELECT source, job_id, title, description FROM jobs").fetchall()
    for source, job_id, title, desc in rows:
        text = f"{title or ''}. {desc or ''}"
        con.executemany(
            "INSERT OR IGNORE INTO job_skills VALUES (?,?,?)",
            [(source, job_id, s) for s in extract_skills(text)],
        )
    con.commit()
    return len(rows)
