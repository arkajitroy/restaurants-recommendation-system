# DineScout — AI Restaurant Recommender (Hybrid RAG)

A location-aware, Retrieval-Augmented Generation (RAG) restaurant recommendation system. It searches cached restaurant snippets in Pinecone first, falls back to live Tavily web search on cache misses, extracts structured metadata and synthesizes grounded recommendations with Groq, and links directly to Zomato or Swiggy.

## Features

- **Natural-Language Search:** Search by craving, cuisine, vibe, or occasion (e.g., *"quiet cafe with good coffee and wifi"*).
- **Location-Aware Retrieval:** Manual `Area, City` input, suggested areas, optional browser geolocation coordinates, and `localStorage` persistence.
- **Hybrid RAG & Grounding:** Vector-cache-first retrieval (`Pinecone` + `all-MiniLM-L6-v2`); live `Tavily` ingestion on cache misses with strict URL and restaurant-name grounding.
- **Modern SaaS Frontend:** Quick filter chips (`Budget`, `Date night`, `Late night`, `Quiet / Work-friendly`), `All` / `Zomato` / `Swiggy` platform filter, copyable restaurant links, recent searches, and shareable URL query parameters (`?q=...&area=...`).

## Tech Stack

- **Backend (`server-api-python/`):** Python 3.12+, FastAPI, Uvicorn, `httpx`, `pydantic-settings`, `structlog`, `uv`
- **LLM & Retrieval:** Groq (`openai/gpt-oss-20b` for parsing/extraction, `openai/gpt-oss-120b` for synthesis; configurable via env), `fastembed` (`sentence-transformers/all-MiniLM-L6-v2`, 384 dims), Pinecone Serverless, Tavily Search API
- **Frontend (`client-web-react/`):** React 19, TypeScript, Vite, Tailwind CSS v4, `@tanstack/react-query`, `zod`, `lucide-react`, `bun`

---

## Prerequisites

- [uv](https://docs.astral.sh/uv/) (Python 3.12+)
- [Bun](https://bun.sh/)
- API keys for **Groq**, **Tavily**, and **Pinecone**

---

## Quick Start

### 1. Configure Environment Variables

Copy `.env.example` to `server-api-python/.env` and fill in your API keys:

```bash
cp .env.example server-api-python/.env
```

Required keys in `server-api-python/.env`:
- `GROQ_API_KEY`
- `TAVILY_API_KEY`
- `PINECONE_API_KEY`

*(Optional)* Configure the frontend API URL if your backend runs on a non-default host/port:

```bash
cp client-web-react/.env.example client-web-react/.env
```

### 2. Start the Backend Server

Create the Pinecone index (first time only, idempotent):

```bash
make create-index
```

Start the FastAPI backend on `http://localhost:8000`:

```bash
make dev
```

Or run directly from `server-api-python/`:

```bash
cd server-api-python && uv run uvicorn app.main:app --reload --port 8000
```

- Interactive API docs: `http://localhost:8000/docs`
- Health check: `GET http://localhost:8000/api/v1/health`
- Readiness check: `GET http://localhost:8000/api/v1/ready`

### 3. Start the Frontend Client

Install dependencies and start the Vite dev server on `http://localhost:5173`:

```bash
make frontend-install
make frontend-dev
```

Or run directly from `client-web-react/`:

```bash
cd client-web-react
bun install
bun run dev
```

Open `http://localhost:5173` in your browser.

---

## Development & Verification Commands

From the repository root:

```bash
# Backend
make test           # pytest (unit + mocked integration tests)
make lint           # ruff check
make format         # ruff format
make typecheck      # mypy app

# Frontend
make frontend-build # tsc -b && vite build
```

From `client-web-react/`:

```bash
bun run lint        # oxlint
bun run test        # vitest run
bun run build       # tsc -b && vite build
```
