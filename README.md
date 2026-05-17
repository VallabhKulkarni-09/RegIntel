<h1 align="center">RegIntel</h1>

<p align="center">
  <strong>Pharmaceutical Regulatory Document Intelligence</strong><br/>
  Upload a drug submission PDF. Ask complex regulatory questions. Get cited, multi-hop answers.
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.11%2B-blue?logo=python" />
  <img src="https://img.shields.io/badge/Next.js-15-black?logo=next.js" />
  <img src="https://img.shields.io/badge/FastAPI-0.104%2B-009688?logo=fastapi" />
  <img src="https://img.shields.io/badge/LiteLLM-universal%20LLM-orange" />
  <img src="https://img.shields.io/badge/License-MIT-green" />
</p>

---

## Overview

RegIntel is a precision-engineered document intelligence system designed for pharmaceutical and regulatory affairs professionals. It uses the **PageIndex** framework to build a hierarchical, reasoning-based document tree from any CTD, NDA, IND, or BLA submission, then answers complex regulatory questions with exact section citations — without vector databases or naive text chunking.

## Key Features

- **Intelligent Document Indexing** — Automatically detects Table of Contents structure and builds a hierarchical node tree with LLM-powered page-boundary verification
- **Multi-hop Regulatory Q&A** — Answers questions that require navigating across multiple sections and synthesising cross-references
- **Exact Citations** — Every answer cites the specific sections and page ranges used for reasoning
- **Universal LLM Support** — Plug in any provider via a single env variable: OpenAI, Anthropic Claude, Google Gemini, Groq, Ollama, and more (powered by [LiteLLM](https://docs.litellm.ai))
- **Real-time Indexing Progress** — Live progress bar with phase-level detail while documents are processed
- **Premium UI** — Cinematic, Apple-inspired dark interface with spatial rhythm and editorial typography

## Architecture

```
┌──────────────────────────────────────────────────────────────┐
│                        Frontend (Next.js 15)                 │
│   Document Library → Document Detail View → Q&A Workspace   │
└─────────────────────────────┬────────────────────────────────┘
                              │  REST API
┌─────────────────────────────▼────────────────────────────────┐
│                     Backend (FastAPI)                        │
│  /documents  ·  /indexing  ·  /qa                           │
└──────┬──────────────────────────────────────┬────────────────┘
       │                                      │
┌──────▼──────────────┐          ┌────────────▼───────────────┐
│   PageIndex Engine  │          │      LiteLLM Router        │
│  TOC detection      │          │  openai / anthropic /      │
│  Structure parsing  │          │  gemini / groq / ollama    │
│  Node summaries     │          │  ... 100+ providers        │
│  Doc description    │          └────────────────────────────┘
└─────────────────────┘
       │
┌──────▼──────────────┐
│  Local Filesystem   │
│  data/documents/    │
│  data/indexes/      │
└─────────────────────┘
```

**No vector database. No chunking. No embeddings.** PageIndex uses LLM reasoning to understand document structure hierarchically — the same way a domain expert reads a submission.

---

## Tech Stack

| Layer     | Technology                                  |
|-----------|---------------------------------------------|
| Frontend  | Next.js 15 (App Router), TypeScript, Tailwind CSS, Framer Motion |
| Backend   | FastAPI, Python 3.11+, Pydantic v2          |
| AI Router | LiteLLM (100+ LLM providers)               |
| PDF       | PyMuPDF, PyPDF2                             |
| Data      | Local filesystem (no database required)     |

---

## Prerequisites

- **Python 3.11+**
- **Node.js 18+** and **pnpm** (`npm i -g pnpm`)
- An API key for at least one supported LLM provider (see [Provider Setup](#provider-setup))

---

## Quick Start

### 1. Clone

```bash
git clone https://github.com/your-username/regintel.git
cd regintel
```

### 2. Backend

```bash
cd backend
python -m venv venv
source venv/bin/activate       # Windows: venv\Scripts\activate
pip install -r requirements.txt

cp .env.example .env
# Open .env and set your LLM_MODEL and API key (see Provider Setup below)
```

### 3. Frontend

```bash
cd frontend
pnpm install
cp .env.local.example .env.local
# .env.local.example is pre-configured for local dev — no changes needed
```

### 4. Run

From the project root:

```bash
./start.sh
```

Or start each service manually:

```bash
# Terminal 1 — Backend
cd backend && source venv/bin/activate
uvicorn backend.main:app --reload --port 8000

# Terminal 2 — Frontend
cd frontend && pnpm dev
```

Open **http://localhost:3000**

---

## Provider Setup

RegIntel uses **LiteLLM** to route requests to any LLM provider. Configure your choice in `backend/.env`:

### OpenAI (recommended for best accuracy)
```env
LLM_MODEL=openai/gpt-4o-mini
OPENAI_API_KEY=sk-...
```

### Anthropic Claude
```env
LLM_MODEL=anthropic/claude-3-5-sonnet-20241022
ANTHROPIC_API_KEY=sk-ant-...
```

### Google Gemini
```env
LLM_MODEL=gemini/gemini-1.5-pro
GEMINI_API_KEY=AIza...
```

### Groq (fast, free tier available)
```env
LLM_MODEL=groq/llama-3.1-70b-versatile
GROQ_API_KEY=gsk_...
```

### Ollama (fully offline, no API key)
```env
LLM_MODEL=ollama/llama3
LLM_API_BASE=http://localhost:11434
```

See the full list of supported providers at [docs.litellm.ai/docs/providers](https://docs.litellm.ai/docs/providers).

---

## Usage

### 1. Upload a Document
Drag and drop any pharmaceutical PDF (CTD, NDA, IND, BLA, clinical study report) onto the document library. Files up to 200 MB are supported.

### 2. Wait for Indexing
RegIntel will parse the document structure using LLM-powered analysis. The real-time progress bar shows exactly which phase is running. Indexing typically takes **2–5 minutes** depending on document size and your LLM provider's throughput.

### 3. Ask Regulatory Questions
Once indexed, open the document and use the Q&A workspace. Example questions:

- *"What are the primary and secondary efficacy endpoints and what did the Phase 3 trials demonstrate?"*
- *"Summarise the pharmacokinetic profile and explain how it supports the proposed dosing regimen."*
- *"What are the main safety signals identified, and how does the benefit-risk assessment address them?"*
- *"Which sections discuss drug-drug interaction studies?"*

Every answer cites the exact section titles and page ranges.

### 4. Test with Public FDA Documents
Download public NDA submissions from the [FDA Drugs@FDA database](https://www.accessdata.fda.gov/scripts/cder/daf/) and upload them directly.

---

## Project Structure

```
regintel/
├── backend/
│   ├── main.py                  # FastAPI application entry point
│   ├── dependencies.py          # Dependency injection
│   ├── requirements.txt
│   ├── .env.example             # ← Copy to .env and configure
│   ├── models/
│   │   └── schemas.py           # Pydantic schemas
│   ├── routers/
│   │   ├── documents.py         # Upload / list / delete endpoints
│   │   ├── indexing.py          # Index trigger / status endpoints
│   │   └── qa.py                # Question-answering endpoint
│   ├── services/
│   │   ├── filesystem_service.py
│   │   ├── pageindex_service.py  # Orchestrates PageIndex pipeline
│   │   └── openai_service.py     # Multi-hop Q&A via LiteLLM
│   └── pageindex/               # PageIndex document intelligence engine
│       ├── page_index.py        # Core pipeline orchestrator
│       ├── toc_detection.py
│       ├── toc_generation.py
│       ├── processing.py
│       ├── verification.py
│       ├── fixing.py
│       └── utils.py             # LiteLLM integration + shared utilities
├── frontend/
│   ├── app/                     # Next.js App Router pages
│   ├── components/
│   │   ├── documents/           # DocumentCard, DropZone, DocumentList
│   │   ├── layout/              # Navbar
│   │   ├── qa/                  # QAPanel, QAMessage, CitationChip
│   │   └── tree/                # TreeVisualizer, TreeNode
│   └── lib/
│       ├── api.ts               # API client
│       └── types.ts             # Shared TypeScript types
├── data/
│   ├── documents/               # Uploaded PDFs (git-ignored)
│   └── indexes/                 # Generated document trees (git-ignored)
├── logs/                        # Runtime indexing logs (git-ignored)
└── start.sh                     # One-command dev launcher
```

---

## Configuration Reference

| Variable        | Description                                              | Default                              |
|-----------------|----------------------------------------------------------|--------------------------------------|
| `LLM_MODEL`     | LiteLLM model string (provider/model-name)               | `openai/gpt-4o-mini`                 |
| `LLM_API_KEY`   | API key override (use provider-specific vars instead)    | —                                    |
| `LLM_API_BASE`  | Custom API base URL (for Ollama or proxies)              | —                                    |
| `OPENAI_API_KEY`| OpenAI key (auto-picked by LiteLLM when using `openai/`)| —                                    |
| `DATA_DIR`      | Path where uploaded PDFs and indexes are stored          | `./data`                             |
| `CORS_ORIGINS`  | Allowed CORS origins for the backend                     | `http://localhost:3000`              |

---

## Contributing

Contributions are welcome. Please open an issue first to discuss any significant changes.

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/your-feature`)
3. Commit your changes (`git commit -m 'feat: add your feature'`)
4. Push to the branch (`git push origin feature/your-feature`)
5. Open a Pull Request

---

## License

MIT © 2025 Vallabh Kulakarni
