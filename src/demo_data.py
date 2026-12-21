"""Make SYNTHETIC demo postings so the dashboard can be tried before real data exists.

The numbers are invented. They are marked source='demo', and the dashboard shows
a warning banner while only demo data is present.

Usage:
    python src/demo_data.py            # adds demo postings
    python src/demo_data.py --clear    # removes them
"""
import argparse
import random
from datetime import date, timedelta

from config import COUNTRIES, ROLES
from db import connect, add_job

SEED = 7
JOBS_PER_COUNTRY_ROLE = 40

# Phrases per skill, so the real extractor finds them in the generated text.
PHRASES = {
    "Python": "strong Python skills", "C++": "C++ for performance code", "SQL": "SQL for data access",
    "Java": "Java services", "MATLAB": "MATLAB prototyping", "Rust": "Rust",
    "PyTorch": "PyTorch", "TensorFlow": "TensorFlow", "scikit-learn": "scikit-learn",
    "Deep Learning": "deep learning", "Machine Learning": "machine learning", "Computer Vision": "computer vision",
    "NLP": "NLP", "Reinforcement Learning": "reinforcement learning", "Time Series": "time series forecasting",
    "Statistics": "statistics", "Federated Learning": "federated learning", "CUDA": "CUDA",
    "LLM": "LLMs", "Generative AI": "generative AI", "Transformers": "Transformers", "RAG": "RAG",
    "Fine-tuning": "fine-tuning", "Prompt Engineering": "prompt engineering", "AI Agents": "AI agents",
    "LangChain": "LangChain", "Hugging Face": "Hugging Face", "Vector Databases": "vector databases",
    "LLM APIs": "OpenAI APIs", "AWS": "AWS", "Azure": "Azure", "GCP": "Google Cloud", "Docker": "Docker",
    "Kubernetes": "Kubernetes", "MLOps": "MLOps", "CI/CD": "CI/CD", "Git": "Git", "Linux": "Linux",
    "Model Deployment": "model deployment", "Spark": "Spark", "Airflow": "Airflow", "Kafka": "Kafka",
    "Snowflake": "Snowflake", "Databricks": "Databricks", "Pandas": "Pandas", "ETL": "ETL pipelines",
    "Power BI": "Power BI", "REST APIs": "REST APIs", "5G": "5G", "6G": "6G", "Wireless": "wireless systems",
    "O-RAN": "O-RAN", "OFDM": "OFDM", "MIMO": "MIMO", "Signal Processing": "signal processing",
    "Channel Coding": "channel coding", "Network Optimization": "network optimization",
    "Edge AI": "edge AI", "Semantic Communication": "semantic communication", "Embedded": "embedded software",
    "Research": "research and publications", "A/B Testing": "A/B testing", "Agile": "Agile teams",
    "Responsible AI": "responsible AI",
}

# Base chance that a posting mentions the skill, by role family.
CORE = {"Python": .85, "Machine Learning": .6, "Git": .35, "Linux": .3, "Docker": .3, "SQL": .35, "AWS": .3}
FAMILIES = {
    "Machine Learning Engineer": {"PyTorch": .55, "TensorFlow": .3, "MLOps": .3, "Model Deployment": .3, "Deep Learning": .45, "Kubernetes": .25, "CI/CD": .25},
    "Data Scientist": {"SQL": .6, "scikit-learn": .45, "Statistics": .5, "Pandas": .5, "A/B Testing": .25, "Power BI": .2, "Time Series": .2},
    "AI Research Scientist": {"PyTorch": .7, "Deep Learning": .65, "Research": .75, "Transformers": .4, "Reinforcement Learning": .25, "CUDA": .2},
    "LLM / GenAI Engineer": {"LLM": .9, "RAG": .55, "Fine-tuning": .45, "Prompt Engineering": .4, "Transformers": .5, "LangChain": .35, "Vector Databases": .35, "Hugging Face": .35, "AI Agents": .3, "Generative AI": .5, "LLM APIs": .3},
    "AI Engineer": {"LLM": .5, "Generative AI": .4, "PyTorch": .35, "Docker": .35, "REST APIs": .3, "Hugging Face": .25, "LLM APIs": .25, "RAG": .3, "Deep Learning": .3},
    "AI Agent Engineer": {"AI Agents": .9, "LLM": .8, "LangChain": .5, "RAG": .45, "Prompt Engineering": .45, "LLM APIs": .4, "REST APIs": .35, "Vector Databases": .3},
    "NLP Engineer": {"NLP": .85, "Transformers": .5, "Hugging Face": .4, "PyTorch": .5, "LLM": .45, "Deep Learning": .4},
    "Computer Vision Engineer": {"Computer Vision": .9, "PyTorch": .6, "C++": .4, "CUDA": .3, "Deep Learning": .6, "Edge AI": .15},
    "MLOps Engineer": {"MLOps": .8, "Kubernetes": .6, "CI/CD": .55, "Docker": .6, "Model Deployment": .5, "Airflow": .3, "GCP": .25, "Azure": .25},
    "Data Engineer": {"Spark": .55, "Airflow": .45, "Kafka": .3, "ETL": .6, "SQL": .8, "Snowflake": .25, "Databricks": .3, "Azure": .3},
    "Wireless Engineer": {"Wireless": .8, "5G": .6, "MATLAB": .45, "Signal Processing": .55, "OFDM": .3, "MIMO": .3, "C++": .35, "Channel Coding": .2, "Research": .3},
    "Telecom AI Engineer": {"5G": .6, "6G": .2, "O-RAN": .3, "Network Optimization": .4, "Machine Learning": .5, "Wireless": .5, "Edge AI": .2, "Federated Learning": .1, "Semantic Communication": .05, "Reinforcement Learning": .15},
}
# Country tilt: multiply the chance for some skills.
TILT = {
    "fr": {"Research": 1.2, "5G": 1.2, "MATLAB": 1.3},
    "de": {"C++": 1.4, "Embedded": 2.0, "Java": 1.5, "Azure": 1.3},
    "ch": {"Research": 1.3, "C++": 1.2, "Kubernetes": 1.1},
    "gb": {"Agile": 1.5, "Databricks": 1.3, "Responsible AI": 1.6},
    "us": {"LLM": 1.4, "RAG": 1.5, "AI Agents": 1.6, "AWS": 1.3, "Generative AI": 1.5, "LLM APIs": 1.5},
}
# How many postings each role gets (relative), and whether it grows (>1) or shrinks (<1) over time.
ROLE_WEIGHT = {"Machine Learning Engineer": 1.6, "AI Engineer": 1.5, "Data Scientist": 1.4, "Data Engineer": 1.3,
               "LLM / GenAI Engineer": 1.0, "AI Agent Engineer": 0.5, "MLOps Engineer": 0.7, "NLP Engineer": 0.5,
               "Computer Vision Engineer": 0.6, "AI Research Scientist": 0.5, "Wireless Engineer": 0.5,
               "Telecom AI Engineer": 0.25}
ROLE_GROWTH = {"Machine Learning Engineer": 1.5, "AI Engineer": 1.9, "Data Scientist": 0.8, "Data Engineer": 1.2,
               "LLM / GenAI Engineer": 2.3, "AI Agent Engineer": 3.2, "MLOps Engineer": 1.7, "NLP Engineer": 1.0,
               "Computer Vision Engineer": 1.2, "AI Research Scientist": 1.5, "Wireless Engineer": 1.3,
               "Telecom AI Engineer": 1.8}
# Skills that grow over time in the demo (a trend to look at).
GROWTH = {"LLM": 2.2, "RAG": 3.0, "AI Agents": 4.0, "Generative AI": 1.8, "LangChain": 2.5}


def make_text(rng, role, country, months_ago):
    chances = dict(CORE)
    chances.update(FAMILIES[role])
    chosen = []
    for skill, p in chances.items():
        p *= TILT.get(country, {}).get(skill, 1.0)
        if skill in GROWTH:
            p *= 1 + (GROWTH[skill] - 1) * (1 - months_ago / 6)
        if rng.random() < min(p, 0.97):
            chosen.append(PHRASES[skill])
    rng.shuffle(chosen)
    return f"We are hiring a {role}. You will work with " + ", ".join(chosen) + "."


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--clear", action="store_true")
    args = ap.parse_args()
    con = connect()
    if args.clear:
        con.execute("DELETE FROM job_skills WHERE source='demo'")
        con.execute("DELETE FROM jobs WHERE source='demo'")
        con.commit()
        print("Demo data removed.")
        return
    rng = random.Random(SEED)
    today = date.today()
    n = 0
    for country in COUNTRIES:
        # US has more postings than the others
        size = JOBS_PER_COUNTRY_ROLE * {"us": 3, "gb": 2, "de": 1.5}.get(country, 1)
        for role in ROLES.values():
            k = ROLE_GROWTH.get(role, 1.0)  # k > 1 puts more postings in recent months
            for i in range(int(size * ROLE_WEIGHT.get(role, 1.0))):
                months_ago = 6 * rng.random() ** k
                created = today - timedelta(days=int(months_ago * 30.4))
                job = {
                    "source": "demo", "job_id": f"{country}-{role}-{i}", "country": country, "role": role,
                    "title": role, "company": "Demo Company", "location": COUNTRIES[country],
                    "created": created.isoformat(), "description": make_text(rng, role, country, months_ago),
                    "collected_at": today.isoformat(),
                }
                n += add_job(con, job)
    con.commit()
    print(f"Added {n} synthetic demo postings.")


if __name__ == "__main__":
    main()
