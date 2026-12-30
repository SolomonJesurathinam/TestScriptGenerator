# TestScriptGenerator

AI-assisted QA test script generator that combines **RAG (`ChromaDB` + `sentence-transformers`)**, **knowledge graph retrieval (`NetworkX`)**, PDF/document ingestion, and optional **Jira** ticket context to synthesize structured test cases and scripts.

## Key Capabilities

- **Document & Spec Ingestion:** Parses PDF and text requirement docs (`pypdf`) into vector + graph stores
- **Hybrid Retrieval:** Combines local embeddings (`nomic-ai/nomic-embed-text-v1.5`) via `ChromaDB` with entity/relationship lookups in `graph_db`
- **LLM Generation:** OpenAI-compatible / OpenRouter integration configured via environment variables
- **Optional Jira Sync:** Supports pulling requirements via JQL (`jira_jql.txt`)

## Tech Stack

- Python, `openai`, `chromadb`, `sentence-transformers`, `pypdf`, `networkx`, `python-dotenv`

## Setup

```bash
pip install -r requirements.txt
```

Create a local `.env` file (do not commit secrets):

```env
OPENROUTER_API_KEY=your_key_here
EMBEDDING_PROVIDER=local
# Optional Jira settings:
# JIRA_URL=https://your-domain.atlassian.net
# JIRA_EMAIL=you@example.com
# JIRA_API_TOKEN=your_token
```

Run the application:

```bash
python app.py
```
