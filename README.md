<div align="center">

# TestScriptGenerator (GraphRAG QA Workbench)

**Hybrid Vector RAG + Knowledge Graph test case synthesizer turning Jira tickets, Confluence pages, and product specs into Styled Excel, Cucumber Gherkin, Playwright TypeScript, and TestRail CSV suites.**

![CI](https://github.com/SolomonJesurathinam/TestScriptGenerator/actions/workflows/ci.yml/badge.svg)
![GraphRAG](https://img.shields.io/badge/Architecture-ChromaDB_+_NetworkX-00B4D8?style=flat-square)
![Playwright](https://img.shields.io/badge/Export-Playwright_TS-2EAD33?style=flat-square)
![Gherkin](https://img.shields.io/badge/Export-Cucumber_BDD-23D96C?style=flat-square)
![Streamlit](https://img.shields.io/badge/UI-Streamlit-FF4B4B?style=flat-square)

</div>

---

## Architecture

```mermaid
flowchart LR
    Src["Jira Tickets · Confluence · Local DOCX/PDF/MD"] --> Idx["Chunker + Indexer"]
    Idx --> VDB["ChromaDB Vector Store"]
    Idx --> GDB["NetworkX Knowledge Graph"]
    VDB --> Rank["Hybrid Reranker + Metadata Filters"]
    GDB --> Rank
    Rank --> LLM["LLM Test Synthesizer"]
    LLM --> Score["QA Coverage Scorer (0-100)"]
    LLM --> Exp["Multi-Format Exporters<br/>Excel · Gherkin · Playwright .spec.ts · CSV · JSON"]
```

---

## What's New in v3.0

- **Playwright `.spec.ts` Skeleton Generator (`export_to_playwright_ts`):** Turn manual test tables directly into typed Playwright tests with `test.step(...)` blocks
- **Cucumber Gherkin (`.feature`), TestRail CSV & JSON Exporters (`backend/exporters.py`):** Wired into both the Streamlit UI and headless CLI
- **Automated QA Coverage Quality Scorer (`0–100`):** Audits generated suites for Happy Path, Edge/Negative, Security/Boundary coverage, and step completeness
- **Headless CI CLI (`cli.py`):** Export & score suites in pipelines without launching Streamlit

## Setup

```bash
cp .env.example .env
pip install -r requirements.txt
```

## Usage

```bash
# Launch Streamlit GraphRAG Workbench
streamlit run app.py

# Headless CLI Exporters & Quality Scorer
python cli.py --input scratch/generated_test_cases_KAN-4.md --format playwright --out checkout.spec.ts
python cli.py --input scratch/generated_test_cases_KAN-4.md --format gherkin --out suite.feature
python cli.py --input scratch/generated_test_cases_KAN-4.md --score

# Run unit tests
pytest tests/test_exporters.py -v
```
