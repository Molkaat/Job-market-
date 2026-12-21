"""Settings shared by all scripts."""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DB_PATH = ROOT / "data" / "jobs.db"
SITE_DATA = ROOT / "site" / "data.json"

# Adzuna country code -> display name
COUNTRIES = {
    "fr": "France",
    "de": "Germany",
    "ch": "Switzerland",
    "gb": "United Kingdom",
    "us": "United States",
}

# Search term sent to the API -> role name shown in the dashboard
ROLES = {
    "machine learning engineer": "Machine Learning Engineer",
    "data scientist": "Data Scientist",
    "AI research scientist": "AI Research Scientist",
    "LLM engineer": "LLM Engineer",
    "NLP engineer": "NLP Engineer",
    "computer vision engineer": "Computer Vision Engineer",
    "MLOps engineer": "MLOps Engineer",
    "data engineer": "Data Engineer",
    "wireless communication engineer": "Wireless Engineer",
    "telecom AI engineer": "Telecom AI Engineer",
}
