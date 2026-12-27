"""Group raw job titles into a small set of roles (first matching rule wins)."""
import re

# (role, regex). Order matters: more specific rules first.
_RULES = [
    ("Telecom AI Engineer", r"(telecom|wireless|5g|6g|ran\b|radio|network).*(\bai\b|\bml\b|machine learning|data scien)|(\bai\b|\bml\b|machine learning).*(telecom|wireless|5g|6g|\bran\b|radio)"),
    ("Wireless Engineer", r"wireless|\brf\b|radio|baseband|5g|6g|telecom|antenna|signal processing|modem|physical layer|\bphy\b"),
    ("AI Agent Engineer", r"agent"),
    ("LLM / GenAI Engineer", r"\bllm|large language|generative|gen ?ai|prompt|foundation model|rag\b"),
    ("MLOps Engineer", r"mlops|ml ops|ml platform|machine learning platform|ai platform|ml infrastructure|model deployment"),
    ("Computer Vision Engineer", r"computer vision|perception|image|video|\bvision\b"),
    ("NLP Engineer", r"\bnlp\b|natural language|speech|conversational|language model"),
    ("AI Research Scientist", r"research scientist|research engineer|applied scientist|researcher|\bphd\b|postdoc|scientist.*(ai|ml|machine|deep)"),
    ("Machine Learning Engineer", r"machine learning|\bml\b|deep learning"),
    ("AI Engineer", r"\bai\b|artificial intelligence|\bia\b|\bki\b|k\u00fcnstliche intelligenz|intelligence artificielle"),
    ("Data Scientist", r"data scien|datenwissenschaft|statistician"),
    ("Data Engineer", r"data engineer|etl|analytics engineer|big data|data platform|data architect"),
    ("Data Analyst", r"data analyst|business intelligence|\bbi\b|analytics"),
]
_COMPILED = [(role, re.compile(rx, re.IGNORECASE)) for role, rx in _RULES]


def match_role(title):
    """Return the role for a posting title, or None if the title looks unrelated to our roles."""
    text = title or ""
    for role, rx in _COMPILED:
        if rx.search(text):
            return role
    return None


def normalize_title(title, fallback):
    """Return the role for a posting title. Use fallback (the search term's role) if nothing matches."""
    return match_role(title) or fallback
