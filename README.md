# GitHub Helper Chatbot with RAG and FastAPI

This project is a Git/GitHub assistant built with FastAPI, Streamlit, and RAG. It uses local repository documents and a knowledge base to provide grounded answers, code review support, test generation, security scanning, and architecture insights.

## Features

- **RAG** with semantic retrieval over repository files and knowledge base JSON
- **FastAPI backend** with `/ask`, `/build-index`, `/dependency-graph`, `/sources`, and productivity routes
- **Intent-based routing** for workflow, code explain, security, and general documentation requests
- **Agent mode** for multi-step workflows and developer productivity assistance
- **Streamlit UI** with selectable modes: General QA, Code Review, Test Generation, Security Scan, Weekly Summary

## Setup

1. Create and activate a Python environment

```bash
python -m venv .venv
.\.venv\Scripts\activate
```

2. Install dependencies

```bash
pip install -r requirements.txt
```

3. Add your Gemini API key to `.env`

```text
GEMINI_API_KEY=your_api_key_here
GEMINI_MODEL=gemini-2.5-flash
```

## Build the vector index

Before using retrieval, build the semantic index for the repository and knowledge base.

```bash
uvicorn api:app --reload --host 0.0.0.0 --port 8000
```

In another terminal:

```bash
curl -X POST http://localhost:8000/build-index
```

The index will be stored under `vector_index/`.

## Run the UI

```bash
streamlit run app.py
```

Then open the UI in your browser. Choose a mode and enter your request.

## API endpoints

- `POST /ask` - general QA with NLU intent routing
- `POST /build-index` - build the semantic vector index
- `GET /dependency-graph` - dependency graph summary
- `GET /sources` - list indexed source files
- `POST /productivity/review` - AI code review
- `POST /productivity/tests` - AI test generation
- `GET /productivity/security` - static security scan
- `GET /productivity/weekly-summary` - weekly engineering summary

## Notes

- The system currently uses `sentence-transformers` + `faiss-cpu` for semantic retrieval.
- If you want code-aware search over additional file formats, add them to `TEXT_EXTENSIONS` in `doc_loader.py`.
- The security scan is a simple pattern-based check; it is not a replacement for a full security audit.
