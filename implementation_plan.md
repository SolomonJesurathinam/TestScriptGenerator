# GraphRAG Manual Test Script Generator (Modular Backend)

This project builds a localized **GraphRAG** (Graph Retrieval-Augmented Generation) pipeline that takes a user story, retrieves context from a dual-flow local knowledge base, and generates comprehensive manual test scripts (covering happy path workflows and detailed edge cases) via **OpenRouter**.

We will build a highly modular backend, **one file at a time**. Once each component is verified, we will assemble them and build a Streamlit UI dashboard.

## User Review Required

Please review the revised modular file structure. We will wait for your explicit **yes** before writing the code for the next file (`text_chunker.py`).

> [!IMPORTANT]
> - **Modular Architecture**: Instead of a single RAG engine file, we split document parsing, text chunking, vector operations, graph operations, ranking algorithms, and API clients into separate, dedicated files inside the **`backend`** package.
> - **Current Task**: Build **`text_chunker.py`** next.

---

## Modular File Structure & Build Order

We will build the files in the following order:

```mermaid
graph TD
    Parser[1. backend/document_parser.py] -->|Extracts text from files| Chunker[2. backend/text_chunker.py]
    Chunker -->|Splits text into clean overlap segments| VDB[3. backend/vector_db.py]
    VDB -->|Manages local ChromaDB and Nomic embeddings| GDB[4. backend/graph_db.py]
    GDB -->|Manages local NetworkX graph and relationships| Client[5. backend/atlassian_client.py]
    Client -->|Fetches Jira tickets and Confluence pages| Ranker[6. backend/ranking.py]
    Ranker -->|Pure Python BM25 and RRF rank merging| Gen[7. backend/generator.py]
    Gen -->|Orchestrates prompt building and OpenRouter API| UI[8. app.py]
    UI -->|Streamlit user interface| Done[Done]
```

### 1. [document_parser.py](file:///c:/Users/solom/AG Projects/TestScriptGenerator/backend/document_parser.py) (Completed)
Extracts raw text content from local files.
* Supports **TXT** and **MD** (direct file read).
* Supports **PDF** (using `pypdf`).
* Supports **Word (`.docx`)** (using `python-docx` to read paragraphs and cell tables).
* Supports **AOM JSON** (extracts accessibility role/label structures and formats them as a clean text page map).

### 2. [text_chunker.py](file:///c:/Users/solom/AG Projects/TestScriptGenerator/backend/text_chunker.py) (Next Step)
Splits raw text strings into smaller chunks (e.g. 500 characters, with 100 character overlap) while attempting to respect paragraph and sentence boundaries.

### 3. [vector_db.py](file:///c:/Users/solom/AG Projects/TestScriptGenerator/backend/vector_db.py)
* Connects to local persistent ChromaDB collection.
* Generates vector embeddings using the local `nomic-ai/nomic-embed-text-v1.5` model via `sentence-transformers`.
* Handles chunk upsert, document delete, and Top-K vector queries.

### 4. [graph_db.py](file:///c:/Users/solom/AG Projects/TestScriptGenerator/backend/graph_db.py)
* Initializes, loads, and saves the NetworkX graph in `graph.json`.
* Adds nodes (Documents, Chunks, Entities) and edges (relations).
* Communicates with OpenRouter to perform entity/relation extraction on text chunks.
* Executes Personalized PageRank.

### 5. [atlassian_client.py](file:///c:/Users/solom/AG Projects/TestScriptGenerator/backend/atlassian_client.py)
* Connects to Jira API (fetches tickets and comments).
* Connects to Confluence API (fetches pages and cleans XML to raw text).

### 6. [ranking.py](file:///c:/Users/solom/AG Projects/TestScriptGenerator/backend/ranking.py)
* Implements a pure Python BM25 score calculation.
* Implements Reciprocal Rank Fusion (RRF) to merge vector, PageRank, and BM25 list rankings.

### 7. [generator.py](file:///c:/Users/solom/AG Projects/TestScriptGenerator/backend/generator.py)
* Assembles prompts with retrieved context and user story.
* Sends queries to OpenRouter to write formatted manual test cases.

### 8. [app.py](file:///c:/Users/solom/AG Projects/TestScriptGenerator/app.py)
* Streamlit dashboard to manage the folder sync, ingest links, and run generation.

---

## Verification Plan for Step 2 (`text_chunker.py`)
* Create a script to run the parser on `docs/user_auth_workflow.docx` and feed the text into `text_chunker.py`.
* Print the generated chunks and verify they do not cut words, respect paragraph boundaries, and maintain the correct overlap size.
