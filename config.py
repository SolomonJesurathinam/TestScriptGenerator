import os
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# Project Paths
BASE_DIR = Path(__file__).resolve().parent
CHROMA_DB_DIR = BASE_DIR / "chroma_db"
DOCS_DIR = BASE_DIR / "docs"
GRAPH_DB_DIR = BASE_DIR / "graph_db"
GRAPH_JSON_PATH = GRAPH_DB_DIR / "graph.json"
SYNC_STATE_PATH = GRAPH_DB_DIR / "sync_state.json"
RETRIEVAL_FILTERS_PATH = GRAPH_DB_DIR / "retrieval_filters.json"

# Ensure directories exist
CHROMA_DB_DIR.mkdir(exist_ok=True)
DOCS_DIR.mkdir(exist_ok=True)
GRAPH_DB_DIR.mkdir(exist_ok=True)

# API Configuration
OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY")
OPENROUTER_BASE_URL = "https://openrouter.ai/api/v1"

JIRA_URL = os.getenv("JIRA_URL")
JIRA_EMAIL = os.getenv("JIRA_EMAIL")
JIRA_API_TOKEN = os.getenv("JIRA_API_TOKEN")

# Embedding Configuration
EMBEDDING_PROVIDER = os.getenv("EMBEDDING_PROVIDER", "local").lower()  # "local" or "openai"
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
OPENAI_EMBEDDING_MODEL = os.getenv("OPENAI_EMBEDDING_MODEL", "text-embedding-ada-002")
EMBEDDING_MODEL_NAME = os.getenv("EMBEDDING_MODEL_NAME", "nomic-ai/nomic-embed-text-v1.5")

# Models
DEFAULT_LLM_MODEL = "google/gemini-2.5-flash"

# Validation
if not OPENROUTER_API_KEY:
    print("Warning: OPENROUTER_API_KEY is not set in the environment or .env file.")
else:
    masked_key = OPENROUTER_API_KEY[:6] + "..." + OPENROUTER_API_KEY[-4:] if len(OPENROUTER_API_KEY) > 10 else "invalid"
    print(f"Loaded OPENROUTER_API_KEY: {masked_key}")

if JIRA_URL and JIRA_EMAIL and JIRA_API_TOKEN:
    print(f"Loaded Jira URL: {JIRA_URL} (Email: {JIRA_EMAIL})")
else:
    print("Warning: Jira configuration is incomplete in .env.")
