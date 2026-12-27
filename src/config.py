"""Settings shared by all scripts."""
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
# JOBS_DB lets tests use a temporary database instead of the real one
DB_PATH = Path(os.getenv("JOBS_DB") or ROOT / "data" / "jobs.db")
SITE_DATA = Path(os.getenv("SITE_DATA") or ROOT / "site" / "data.json")

# Adzuna country code -> display name
COUNTRIES = {
    "fr": "France",
    "de": "Germany",
    "ch": "Switzerland",
    "gb": "United Kingdom",
    "us": "United States",
}

# Search term sent to the API -> fallback role if the posting title matches no rule in roles.py
ROLES = {
    "machine learning engineer": "Machine Learning Engineer",
    "AI engineer": "AI Engineer",
    "data scientist": "Data Scientist",
    "AI research scientist": "AI Research Scientist",
    "LLM engineer": "LLM / GenAI Engineer",
    "AI agent developer": "AI Agent Engineer",
    "NLP engineer": "NLP Engineer",
    "computer vision engineer": "Computer Vision Engineer",
    "MLOps engineer": "MLOps Engineer",
    "data engineer": "Data Engineer",
    "wireless communication engineer": "Wireless Engineer",
    "telecom AI engineer": "Telecom AI Engineer",
}
