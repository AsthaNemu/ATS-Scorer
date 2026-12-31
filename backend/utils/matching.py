
from typing import Dict, List
from rapidfuzz import fuzz

# --------------------------------------------------
# Skill Alias Mapping
# --------------------------------------------------
# Maps different spellings and abbreviations
# to one standard skill name.

SKILL_ALIASES: Dict[str, str] = {

    # Frontend
    "react.js": "react",
    "reactjs": "react",
    "angularjs": "angular",
    "vuejs": "vue",
    "vue.js": "vue",
    "nextjs": "next.js",
    "next js": "next.js",
    "nuxtjs": "nuxt",
    "tailwindcss": "tailwind",
    "tailwind css": "tailwind",

    # Backend
    "nodejs": "node.js",
    "node": "node.js",
    "expressjs": "express",
    "express.js": "express",
    "springboot": "spring boot",
    "spring-boot": "spring boot",
    "fastapi": "fastapi",
    "fast api": "fastapi",

    # Programming languages
    "c++": "cpp",
    "c sharp": "c#",
    "c-sharp": "c#",
    "golang": "go",
    "py": "python",

    # AI / ML
    "ml": "machine learning",
    "ai": "artificial intelligence",
    "dl": "deep learning",
    "nlp": "natural language processing",
    "cv": "computer vision",
    "gen ai": "generative ai",
    "genai": "generative ai",
    "llms": "large language models",
    "llm": "large language models",
    "huggingface": "hugging face",
    "scikit learn": "scikit-learn",
    "sklearn": "scikit-learn",

    # Cloud / DevOps
    "aws": "amazon web services",
    "amazon web services": "amazon web services",
    "google cloud": "gcp",
    "google cloud platform": "gcp",
    "k8s": "kubernetes",
    "docker compose": "docker compose",

    # Databases
    "postgres": "postgresql",
    "mongo": "mongodb",
    "mongo db": "mongodb",
    "ms sql": "sql server",
    "mssql": "sql server",

    # Data engineering
    "pyspark": "spark",
    "apache spark": "spark",
    "powerbi": "power bi",

    # Other technologies
    "dotnet": ".net",
    ".net core": ".net",
    "rest api": "rest apis",
    "restful api": "rest apis",
    "restful apis": "rest apis",
}
