# Enterprise IT Support & Security Operations Knowledge Assistant (SentinelDesk RAG)

A production-grade, end-to-end **Retrieval-Augmented Generation (RAG)** system built with **LangChain**, **FastAPI**, **ChromaDB**, **BM25 + Reciprocal Rank Fusion (RRF)**, and **React + Vite**.
## Check Real Project At GitHub
[Visit Git Hub](https://github.com/mohsinali629/SentinelDesk-AI---Enterprise-IT-Security-RAG-Assistant)
## Problem & Intended Users

Modern IT Support and Security Operations (SOC) teams rely on dozens of scattered runbooks, access policies, network SOPs, and compliance documents across PDF, DOCX, Markdown, and CSV formats. Searching them manually slows down incident resolution and risks exposing restricted security procedures or citing outdated policies.

**SentinelDesk RAG** solves this by providing:
- **Hybrid Retrieval (Dense + BM25 + RRF)** with configurable `top_k`, metadata filtering, and minimum relevance thresholds.
- **Chunk-Level Traceable Citations (`[C1]`, `[C2]`)** with source filenames, chunk IDs, versions, and supporting snippets.
- **Strict Abstention & Citation Validation** to prevent hallucinations and reject invented or missing citation labels.
- **Role-Based Access Control (RBAC)** enforced *before* retrieval and context generation (`employee`, `it_staff`, `security_admin`).
- **Prompt Injection & Input Guardrails** against instruction overrides, system prompt extraction, and invalid inputs.
- **Multi-Provider LLM Support**: Defaults to **Azure OpenAI** (`.env`), while allowing users in the web UI to configure and save their own API keys for **Groq**, **OpenAI**, **Google Gemini**, **Anthropic**, or **Azure OpenAI**.

## Project Structure

```
.
├── backend/
│   ├── app/
│   │   ├── main.py              # FastAPI app & endpoints (/health, /ask, /sources, /upload, /metrics)
│   │   ├── config.py            # Environment & system configuration
│   │   ├── models.py            # Pydantic request/response schemas
│   │   ├── ingestion.py         # LangChain loaders, cleaning, chunking (A/B/C), manifest
│   │   ├── vector_store.py      # Persistent ChromaDB + hash-based incremental indexing
│   │   ├── retrieval.py         # Dense, BM25, Hybrid RRF, RBAC filtering, threshold
│   │   ├── rag_pipeline.py      # LangChain RAG, multi-provider LLM, citation validator
│   │   └── security.py          # Prompt injection detection, RBAC, input validation
│   └── scripts/
│       ├── generate_dataset.py  # Generates 28 domain docs (PDF, DOCX, MD, CSV) + metadata.json
│       ├── run_chunking_exp.py  # Runs Config A (300/50), B (600/100), C (1000/150) comparison
│       └── run_evaluation.py    # Runs 60-question eval across Dense, BM25, Hybrid
├── frontend/                    # React + Vite interactive web application
|    ├──public
|      ├── favicon.png
|      ├── Home page.png
|      ├── Knowledge Assistant.png
|      ├── Evaluation.png
|      ├── About & Tech.png
├── data/
│   ├── documents/               # 28 domain-specific IT & Security documents
│   └── metadata.json            # Document metadata (source, category, version, date, access_level, status)
├── eval/
│   ├── eval_dataset.json        # 60 independent evaluation questions
│   ├── eval_dataset.csv         # CSV export of evaluation questions
│   └── eval_results.json        # Computed metrics, comparisons & failure analysis
├── notebooks/
│   └── 01_chunking_and_eval_experiments.ipynb
├── docs/
│   └── EVALUATION_REPORT.md
├── requirements.txt
├── .env.example
└── README.md
```

## Setup & Execution

### 1. Environment Configuration
Copy `.env.example` to `.env` and add your Azure OpenAI credentials:
```powershell
Copy-Item .env.example .env
```

### 2. Python Backend Setup
Activate your virtual environment and install dependencies:
```powershell
pip install -r requirements.txt
```

Generate the dataset and build the persistent vector index (if not already generated):
```powershell
python backend/scripts/generate_dataset.py
python backend/scripts/run_chunking_exp.py
python backend/scripts/run_evaluation.py
```

Start the FastAPI backend:
```powershell
uvicorn backend.app.main:app --host 0.0.0.0 --port 8000 --reload
```
API docs will be available at `http://localhost:8000/docs`.

### 3. React + Vite Frontend Setup
In a separate terminal:
```powershell
cd frontend
npm install
npm run dev
```
Open `http://localhost:5173` in your browser.

## API Endpoints

| Method | Endpoint | Purpose |
| :--- | :--- | :--- |
| `GET` | `/health` | Application status, index stats, and default provider |
| `POST` | `/ask` | Submit a question with retrieval mode, top-k, filters, role, and optional custom LLM config |
| `GET` | `/sources` | List authorized documents for the specified user role |
| `POST` | `/upload` | Upload and index new documents (requires `it_staff` or `security_admin` role) |
| `GET` | `/metrics` | View chunking experiments, retrieval comparisons, and 60-question evaluation metrics |

## Model Provider & Limitations

- **Default Provider**: Azure OpenAI (`gpt-4.1-mini` for generation, `text-embedding-3-small` for embeddings).
- **Custom Providers (UI)**: Users can supply their own API keys for Groq, OpenAI, Google Gemini, Anthropic, or custom Azure OpenAI endpoints in the frontend settings modal (stored locally in `localStorage`).
- **Known Limitations**:
  - Embeddings remain anchored to the configured embedding model (`text-embedding-3-small`) so switching chat LLM providers does not require re-indexing the vector store.
  - Heuristic prompt-injection detection catches common override patterns, while complex adversarial obfuscation relies on system-prompt hardening and strict citation validation.
  - Document-level vs chunk-level evaluation: keyword/answer matching is automated and may under-score valid paraphrases compared to human review.

# Web Application Visuals
  ## Home Page
  ![Home Page](frontend/public/Home%20Page.png)
  ## AI Knowledge Assistant
  ![AI Knowledge Assistant](frontend/public/Knowledge%20Assistant.png)
  ## Evaluation Results
  ![Evaluation Results](frontend/public/Evaluation.png)
  ## About & Tech
  ![About & Tech](frontend/public/About%20&%20Tech.png)
