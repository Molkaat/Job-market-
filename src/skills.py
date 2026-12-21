"""Find skills in a job text with simple keyword rules (free, no model)."""
import re

# (skill, group, regex, case_sensitive)
_RULES = [
    # Languages
    ("Python", "Languages", r"python", False),
    ("C++", "Languages", r"c\+\+", False),
    ("Java", "Languages", r"java", False),
    ("Rust", "Languages", r"rust", True),
    ("SQL", "Languages", r"sql|postgres(?:ql)?|mysql", False),
    ("MATLAB", "Languages", r"matlab", False),
    ("Scala", "Languages", r"scala", True),
    ("TypeScript", "Languages", r"typescript", False),
    # ML and deep learning
    ("PyTorch", "ML and Deep Learning", r"pytorch", False),
    ("TensorFlow", "ML and Deep Learning", r"tensorflow", False),
    ("Keras", "ML and Deep Learning", r"keras", False),
    ("JAX", "ML and Deep Learning", r"jax", True),
    ("scikit-learn", "ML and Deep Learning", r"scikit[- ]learn|sklearn", False),
    ("XGBoost", "ML and Deep Learning", r"xgboost|lightgbm", False),
    ("Deep Learning", "ML and Deep Learning", r"deep learning|neural networks?", False),
    ("Machine Learning", "ML and Deep Learning", r"machine learning|\bML\b", False),
    ("Computer Vision", "ML and Deep Learning", r"computer vision|image recognition|object detection", False),
    ("NLP", "ML and Deep Learning", r"nlp|natural language processing", False),
    ("Reinforcement Learning", "ML and Deep Learning", r"reinforcement learning|\bRL\b", False),
    ("Time Series", "ML and Deep Learning", r"time[- ]series|forecasting", False),
    ("Statistics", "ML and Deep Learning", r"statistic(?:s|al)", False),
    ("Federated Learning", "ML and Deep Learning", r"federated learning", False),
    ("CUDA", "ML and Deep Learning", r"cuda|gpu programming", False),
    # Generative AI and agents
    ("LLM", "Generative AI", r"llms?|large language models?", False),
    ("Generative AI", "Generative AI", r"generative ai|gen ?ai|genai", False),
    ("Transformers", "Generative AI", r"transformers?\b|bert\b|attention mechanism", False),
    ("RAG", "Generative AI", r"RAG|[Rr]etrieval[- ][Aa]ugmented", True),
    ("Fine-tuning", "Generative AI", r"fine[- ]?tun(?:e|ing)|lora\b|rlhf", False),
    ("Prompt Engineering", "Generative AI", r"prompt(?:ing)? engineering|prompt design", False),
    ("AI Agents", "Generative AI", r"ai agents?|agentic|multi[- ]agents?|autonomous agents?", False),
    ("LangChain", "Generative AI", r"langchain|llamaindex|langgraph", False),
    ("Hugging Face", "Generative AI", r"hugging ?face", False),
    ("Vector Databases", "Generative AI", r"vector (?:database|db|store)s?|pinecone|faiss|milvus|weaviate|qdrant|chroma", False),
    ("Diffusion Models", "Generative AI", r"diffusion models?|stable diffusion|\bGANs?\b", False),
    ("LLM APIs", "Generative AI", r"openai|gpt-?[34]|chatgpt|claude|gemini", False),
    # MLOps and cloud
    ("AWS", "MLOps and Cloud", r"aws|amazon web services|sagemaker", False),
    ("Azure", "MLOps and Cloud", r"azure", False),
    ("GCP", "MLOps and Cloud", r"gcp|google cloud|vertex ai", False),
    ("Docker", "MLOps and Cloud", r"docker", False),
    ("Kubernetes", "MLOps and Cloud", r"kubernetes|k8s", False),
    ("MLOps", "MLOps and Cloud", r"mlops|ml ops|mlflow|kubeflow", False),
    ("CI/CD", "MLOps and Cloud", r"ci/cd|cicd|github actions|gitlab ci|jenkins", False),
    ("Git", "MLOps and Cloud", r"git|github|gitlab", False),
    ("Linux", "MLOps and Cloud", r"linux|unix", False),
    ("Terraform", "MLOps and Cloud", r"terraform|infrastructure as code", False),
    ("Model Deployment", "MLOps and Cloud", r"model (?:deployment|serving)|inference optimi[sz]ation|onnx|tensorrt", False),
    # Data engineering
    ("Spark", "Data Engineering", r"spark|pyspark", False),
    ("Airflow", "Data Engineering", r"airflow|dagster|prefect", False),
    ("Kafka", "Data Engineering", r"kafka|kinesis|pub/sub", False),
    ("dbt", "Data Engineering", r"dbt", True),
    ("Snowflake", "Data Engineering", r"snowflake", False),
    ("Databricks", "Data Engineering", r"databricks", False),
    ("BigQuery", "Data Engineering", r"bigquery|redshift", False),
    ("Pandas", "Data Engineering", r"pandas|numpy", False),
    ("ETL", "Data Engineering", r"etl|elt|data pipelines?", False),
    ("Power BI", "Data Engineering", r"power ?bi|tableau|looker", False),
    ("REST APIs", "Data Engineering", r"rest(?:ful)? apis?|fastapi|flask", False),
    # Telecom and signal processing
    ("5G", "Telecom", r"5g", False),
    ("6G", "Telecom", r"6g", False),
    ("Wireless", "Telecom", r"wireless|radio access|\bRAN\b", False),
    ("O-RAN", "Telecom", r"o-?ran|open ran", False),
    ("OFDM", "Telecom", r"ofdm", False),
    ("MIMO", "Telecom", r"mimo|beamforming", False),
    ("Signal Processing", "Telecom", r"signal processing|dsp\b", False),
    ("Channel Coding", "Telecom", r"channel (?:coding|estimation|modeling)|ldpc|polar codes?", False),
    ("Network Optimization", "Telecom", r"network (?:optimi[sz]ation|planning|automation)|self[- ]organi[sz]ing network", False),
    ("Edge AI", "Telecom", r"edge (?:ai|computing|inference)|tinyml|on-device", False),
    ("Semantic Communication", "Telecom", r"semantic communications?", False),
    ("Embedded", "Telecom", r"embedded|fpga|firmware|rtos", False),
    # Practices
    ("Research", "Practices", r"research|publications?|peer[- ]reviewed", False),
    ("A/B Testing", "Practices", r"a/b test(?:ing|s)?|experimentation|causal inference", False),
    ("Agile", "Practices", r"agile|scrum", False),
    ("Responsible AI", "Practices", r"responsible ai|ai safety|trustworthy ai|explainab(?:le|ility)|\bXAI\b|ai governance", False),
]

SKILL_GROUP = {name: group for name, group, _, _ in _RULES}


def _compile(pattern, case_sensitive):
    flags = 0 if case_sensitive else re.IGNORECASE
    # Do not match inside a longer word (so "NoSQL" is not SQL, "JavaScript" is not Java)
    return re.compile(r"(?<![\w+#])(?:" + pattern + r")(?![\w+#])", flags)


_COMPILED = [(name, _compile(p, cs)) for name, _, p, cs in _RULES]


def extract_skills(text):
    """Return the sorted list of skills mentioned at least once in the text."""
    if not text:
        return []
    return sorted(name for name, rx in _COMPILED if rx.search(text))
