# Restaurant Recommendation System — MVP Engineering Plan

**Stack:** FastAPI · React (Vite + TS) · Groq (LLM) · all-MiniLM-L6-v2 · Pinecone · Tavily · optional scraper
**Goal:** Free-tier-only MVP that takes a natural-language query + location and returns ranked restaurant cards with reasons and Zomato/Swiggy redirect links.

---

## 0. Reality Check (read first)

| Constraint                                                                                              | Impact                                               | Design response                                                                                                            |
| ------------------------------------------------------------------------------------------------------- | ---------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------- |
| Zomato / Swiggy have **no public API** and block scrapers                                               | Direct scraping is brittle and may violate their ToS | Use **Tavily as the primary retrieval layer**, scraping only as an optional, isolated plugin                               |
| Tavily free = **1,000 credits/month** (basic search = 1 credit, advanced = 2)                           | ~1,000 live searches/month total                     | **Cache aggressively**; retrieval only on cache miss; add a credit budget guard                                            |
| Groq free tier has per-model **RPM / RPD / TPM** caps (the 70B model has a low tokens-per-minute cap)   | Large prompts fail with HTTP 429                     | Keep context small (≤ 6 restaurants, trimmed snippets), retry with `retry-after` backoff, use the 8B model for cheap tasks |
| Pinecone Starter: **1 project, 5 serverless indexes, 2 GB storage, 100 namespaces, AWS us-east-1 only** | Plenty for MVP; namespaces are limited               | **One index, one namespace, metadata filters** for city/area                                                               |
| Free hosts sleep / have small RAM                                                                       | Cold start + model loading                           | Preload embedding model at startup; consider ONNX runtime (see §3)                                                         |

> Free-tier numbers change. They were checked at the time of writing; re-verify on each provider's console before launch. Read rate-limit headers (`x-ratelimit-*`) from Groq at runtime instead of hard-coding limits.

**Legal/ethical rules baked into the design**

1. Prefer search-API snippets over scraping full pages. Check `robots.txt` and ToS before enabling any scraper.
2. Never store reviewer names or profile data — only review text and ratings.
3. Always redirect to the original Zomato/Swiggy URL; never reproduce full pages or menus.
4. Show a "data may be outdated" note with the `fetched_at` date.

---

## 1. Architecture

```
┌──────────────┐   POST /api/v1/recommend    ┌───────────────────────────────────────────┐
│ React (Vite) │ ───────────────────────────▶│ FastAPI                                   │
│ - Location   │                             │                                           │
│ - Search     │◀─────────────────────────── │  1. Parse query (Groq 8B → filters)       │
│ - Cards      │      structured JSON        │  2. Embed query (MiniLM, local)           │
└──────────────┘                             │  3. Pinecone query (filter: city, fresh)  │
                                             │  4. Enough good hits? ── yes ─┐           │
                                             │            │ no               │           │
                                             │            ▼                  │           │
                                             │  Ingestion pipeline           │           │
                                             │  Tavily → clean → extract     │           │
                                             │  (Groq 8B) → embed → upsert   │           │
                                             │            └──────────────────┤           │
                                             │  5. Rerank + build context    ◀┘           │
                                             │  6. Groq 70B → JSON (validated)           │
                                             └───────────────────────────────────────────┘
```

**Key design decisions**

- **Hybrid RAG:** live retrieval fills a cache (Pinecone); users mostly hit the cache.
- **Provider interfaces:** `SearchProvider`, `LLMClient`, `VectorStore`, `Embedder` are abstract classes, so Tavily → scraper, Groq → another LLM, or Pinecone → pgvector swaps touch one file.
- **Two LLM roles:** the 8B model (fast, cheap) handles query parsing and snippet → structured extraction. The 70B model handles final synthesis only.
- **Grounding rule:** the LLM may only recommend restaurants present in the provided context, and `redirect_url` is copied from metadata, never generated. Validate this in code after generation.

---

## 2. Tech Stack

| Layer            | Choice                                                                           | Notes                                                                                                               |
| ---------------- | -------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------- |
| Backend          | **FastAPI** + Uvicorn, Python 3.11+                                              | Async, auto-docs, Pydantic v2                                                                                       |
| HTTP             | `httpx` (async)                                                                  | Timeouts + retries for Tavily/Groq                                                                                  |
| Config           | `pydantic-settings`                                                              | Typed env vars, fail fast                                                                                           |
| LLM              | **Groq** via the official `groq` SDK                                             | `llama-3.3-70b-versatile` (synthesis), `llama-3.1-8b-instant` (parse/extract); check the console for current models |
| Embeddings       | `sentence-transformers/all-MiniLM-L6-v2`                                         | **384 dimensions**, cosine; runs locally (no API cost)                                                              |
| Vector DB        | **Pinecone** serverless (Starter)                                                | Index: dim 384, metric cosine, AWS us-east-1                                                                        |
| Retrieval        | **Tavily** (`include_domains=["zomato.com","swiggy.com"]`)                       | Basic depth by default; advanced only when needed                                                                   |
| Optional scraper | `httpx` + `selectolax`, Playwright only if unavoidable                           | Feature-flagged, off by default                                                                                     |
| Caching          | `cachetools` TTL (in-memory) for MVP                                             | Upstash Redis free tier later if needed                                                                             |
| Rate limiting    | `slowapi`                                                                        | Protects your free quotas from abuse                                                                                |
| Validation       | Pydantic models for every boundary                                               | LLM output is _validated_, never trusted                                                                            |
| Logging          | `structlog` (JSON)                                                               | Include `request_id`, cache hit/miss, credits used                                                                  |
| Quality          | `ruff`, `mypy`, `pytest`, `pytest-asyncio`, `respx` (HTTP mocking), `pre-commit` | Enforced in CI                                                                                                      |
| Frontend         | React 18 + Vite + TypeScript + Tailwind                                          | `@tanstack/react-query` for server state, `zod` for response validation                                             |
| Deploy (free)    | Frontend: Vercel/Netlify · Backend: Render / Hugging Face Spaces (Docker)        | Verify the current free-tier sleep behavior                                                                         |
| CI               | GitHub Actions                                                                   | lint → type-check → test → build                                                                                    |

---

## 3. Folder Structure

Monorepo, layered backend (API → services → integrations), no business logic in routes.

```
restaurant-recommender/
├── README.md
├── Makefile                      # make dev | test | lint | seed
├── docker-compose.yml            # local backend + frontend
├── .env.example
├── .gitignore
├── .pre-commit-config.yaml
├── .github/workflows/ci.yml
├── docs/
│   ├── architecture.md
│   └── adr/                      # architecture decision records (e.g. 001-tavily-over-scraping.md)
│
├── server-api-python/
│   ├── pyproject.toml
│   ├── Dockerfile
│   ├── app/
│   │   ├── main.py               # app factory, lifespan (preload model), middleware
│   │   ├── core/
│   │   │   ├── config.py         # Settings (pydantic-settings)
│   │   │   ├── logging.py
│   │   │   ├── errors.py         # domain exceptions + handlers
│   │   │   └── limiter.py
│   │   ├── api/
│   │   │   ├── deps.py           # dependency injection (services, clients)
│   │   │   └── v1/
│   │   │       ├── router.py
│   │   │       ├── recommend.py  # POST /recommend
│   │   │       └── health.py     # GET /health, /ready
│   │   ├── schemas/              # API + LLM I/O contracts (Pydantic)
│   │   │   ├── recommend.py
│   │   │   └── restaurant.py
│   │   ├── domain/
│   │   │   └── models.py         # Restaurant, ReviewChunk, QueryFilters
│   │   ├── services/
│   │   │   ├── recommendation_service.py   # orchestrates the full flow
│   │   │   ├── ingestion_service.py        # fetch → clean → extract → embed → upsert
│   │   │   ├── query_parser.py             # NL → filters (Groq 8B)
│   │   │   ├── ranker.py                   # score blending + dedupe
│   │   │   └── budget_guard.py             # Tavily credit / Groq quota tracking
│   │   ├── integrations/
│   │   │   ├── base.py                     # abstract SearchProvider, LLMClient, VectorStore, Embedder
│   │   │   ├── groq_client.py
│   │   │   ├── tavily_client.py
│   │   │   ├── pinecone_store.py
│   │   │   ├── embedder.py                 # MiniLM wrapper (batching, normalize)
│   │   │   └── scrapers/                   # optional, feature-flagged
│   │   │       ├── base.py
│   │   │       └── zomato_scraper.py
│   │   ├── prompts/
│   │   │   ├── parse_query.md
│   │   │   ├── extract_restaurant.md
│   │   │   └── synthesize.md
│   │   └── utils/                          # text_cleaning.py, geo.py, hashing.py
│   ├── scripts/
│   │   ├── create_index.py                 # idempotent Pinecone index creation
│   │   └── seed_area.py                    # pre-warm popular areas
│   └── tests/
│       ├── unit/
│       ├── integration/                    # mocked Tavily/Groq via respx
│       └── fixtures/                       # sample Tavily responses, LLM outputs
│
└── client-web-react/
    ├── package.json
    ├── vite.config.ts
    ├── .env.example
    └── src/
        ├── main.tsx
        ├── app/                            # App.tsx, providers
        ├── api/                            # client.ts, recommend.ts (zod-validated)
        ├── features/
        │   ├── search/                     # SearchBar, FilterChips, useRecommend
        │   ├── location/                   # LocationPicker, useGeolocation
        │   └── results/                    # RestaurantCard, ResultsList, Skeletons
        ├── components/ui/                  # Button, Badge, ErrorState, EmptyState
        ├── hooks/
        ├── lib/                            # utils, constants
        └── types/
```

> **Embedding runtime tip:** `sentence-transformers` pulls in PyTorch (large image, high RAM). For small free hosts, either install CPU-only torch or use `fastembed` (ONNX) which supports the same MiniLM model with a much smaller footprint. Both live behind the `Embedder` interface, so this is a one-file change.

---

## 4. Data Model

**Pinecone record (one vector per restaurant "chunk")**

| Field                              | Example                            | Purpose                                |
| ---------------------------------- | ---------------------------------- | -------------------------------------- |
| `id`                               | `sha1(platform + url + chunk_idx)` | Deterministic → upserts are idempotent |
| `values`                           | 384-dim vector                     | MiniLM embedding of the chunk text     |
| `metadata.restaurant_name`         | `"Momo I Am"`                      | Display                                |
| `metadata.platform`                | `"zomato"` / `"swiggy"`            | Display and link badge                 |
| `metadata.url`                     | `https://www.zomato.com/...`       | **Redirect link (source of truth)**    |
| `metadata.city_slug` / `area_slug` | `kolkata` / `sector-v`             | Pre-filter before semantic search      |
| `metadata.lat`, `lng`              | `22.57`, `88.43`                   | Distance sort (optional)               |
| `metadata.rating`                  | `4.4`                              | Rank signal                            |
| `metadata.cuisines`                | `["tibetan","chinese"]`            | Filter / display                       |
| `metadata.price_band`              | `1–4`                              | Budget filter                          |
| `metadata.fetched_at`              | unix timestamp                     | **Freshness filter (TTL emulation)**   |
| `metadata.text`                    | snippet (≤ ~500 chars)             | Context passed to the LLM              |

> Pinecone has no built-in TTL. Treat records older than N days as stale with `fetched_at >= now - 7d` in the query filter, and run a periodic cleanup script (delete by filter) to stay under the 2 GB limit.

**API contract**

```jsonc
// POST /api/v1/recommend
{
  "query": "quiet cafe with good coffee and wifi",
  "location": { "label": "Salt Lake, Kolkata", "lat": 22.58, "lng": 88.41 },
  "limit": 5
}

// 200 OK
{
  "summary": "Top picks for quiet work-friendly cafes near Salt Lake...",
  "results": [
    {
      "name": "Cafe Example",
      "platform": "zomato",
      "rating": 4.3,
      "cuisines": ["cafe", "desserts"],
      "reason": "Reviewers mention calm seating and strong filter coffee.",
      "redirect_url": "https://www.zomato.com/...",
      "last_updated": "2026-11-20"
    }
  ],
  "meta": { "cache": "hit", "request_id": "..." }
}
```

---

## 5. Core Flow (pseudocode)

```python
async def recommend(req: RecommendRequest) -> RecommendResponse:
    filters = await query_parser.parse(req.query)                  # Groq 8B -> {cuisine, budget, vibe, ...}
    area = geo.normalize(req.location)                             # city_slug, area_slug
    qvec = embedder.embed(filters.semantic_text or req.query)

    hits = await vector_store.query(
        vector=qvec, top_k=15,
        filter={"city_slug": area.city, "fetched_at": {"$gte": fresh_cutoff()}},
    )
    good = [h for h in hits if h.score >= settings.min_similarity]

    cache_state = "hit"
    if len(good) < settings.min_good_hits and budget_guard.can_spend_search():
        await ingestion_service.ingest(area, filters)              # Tavily -> clean -> extract -> embed -> upsert
        hits = await vector_store.query(...)                       # re-query once
        good = [h for h in hits if h.score >= settings.min_similarity]
        cache_state = "miss"

    top = ranker.rank(good, filters)[: settings.context_limit]     # dedupe by restaurant, blend sim + rating + distance
    llm_out = await synthesizer.generate(req.query, top)           # Groq 70B, JSON mode
    return build_response(llm_out, top, cache_state)               # validates names/URLs against `top`
```

**Ingestion pipeline (`ingestion_service`)**

1. Build 1–2 Tavily queries, e.g. `best {cuisine} restaurants in {area} {city}` with `include_domains`.
2. Clean snippets: strip HTML, normalize whitespace, drop reviewer names, truncate.
3. Extract structured fields (name, rating, cuisines, price) with the Groq 8B model in **one batched call**; validate with Pydantic; drop invalid items.
4. Chunk (restaurant name + rating attached as metadata on every chunk), embed in batch, upsert.
5. Record credits spent in `budget_guard`.

**Prompt rules (`prompts/synthesize.md`)**

- "Use ONLY the restaurants in `<context>`. Do not invent names, ratings, or URLs."
- "Return JSON matching this schema exactly. If nothing fits, return an empty `results` array."
- Use Groq JSON mode (`response_format={"type": "json_object"}`) + Pydantic validation + **one retry** on validation failure, `temperature` ≈ 0.2.

---

## 6. Phased Roadmap

### Phase 1 — Backend Core & Data Pipeline _(≈ 3–4 days)_

**Goal:** `curl` the API and get grounded recommendations.

- [ ] Scaffold repo, `pyproject.toml`, `ruff` / `mypy` / `pre-commit`, `.env.example`, `Makefile`
- [ ] `core/config.py` (typed settings), logging, error handlers, `/health`
- [ ] Integrations behind interfaces: `embedder`, `pinecone_store`, `tavily_client`, `groq_client`
- [ ] `scripts/create_index.py` (dim 384, cosine, AWS us-east-1)
- [ ] `ingestion_service`: Tavily → clean → extract → embed → upsert
- [ ] `recommendation_service` + `ranker` + `synthesize` prompt + response validation
- [ ] `POST /api/v1/recommend`
- [ ] Unit tests (cleaning, ranker, schema validation) + integration test with mocked Tavily/Groq

**Exit criteria:** 10 sample queries across 2–3 areas return valid JSON, every URL traces back to retrieved context, and a repeat query causes **zero** Tavily calls.

### Phase 2 — Frontend & End-to-End UX _(≈ 3–4 days)_

**Goal:** usable product in the browser.

- [ ] Vite + TS + Tailwind scaffold, API client with `zod` validation, React Query
- [ ] Location picker (`navigator.geolocation` + manual area input, remembers the last choice)
- [ ] Search bar + filter chips (Budget, Date night, Late night, Quiet/Work-friendly) → appended to the query
- [ ] `RestaurantCard` (name, rating badge, platform badge, "why it matches", `target="_blank" rel="noopener noreferrer"` button)
- [ ] Loading skeletons (cache-miss requests are slower), empty state, error and rate-limit states
- [ ] CORS configured, env-based API URL, basic accessibility pass

**Exit criteria:** full flow works locally on desktop and mobile widths; failures show friendly messages, not stack traces.

### Phase 3 — Hardening, Quota Protection & Deploy _(≈ 3–4 days)_

**Goal:** safe to share publicly on free tiers.

- [ ] `budget_guard`: monthly Tavily credit cap (e.g. stop live fetch at 90%), graceful "cached results only" mode
- [ ] Groq 429 handling with `retry-after` backoff + fallback to the 8B model
- [ ] In-memory TTL cache for identical (query, area) requests; `slowapi` per-IP limits
- [ ] `seed_area.py` to pre-warm popular areas; stale-record cleanup script
- [ ] Optional feature-flagged scraper behind `SearchProvider` (only if ToS review allows; respect `robots.txt`, throttle, no PII)
- [ ] Dockerfile, GitHub Actions CI (lint, mypy, tests, build), deploy backend + frontend, secrets via host env vars
- [ ] README with architecture diagram, setup steps, and an ADR for "Tavily over scraping"

**Exit criteria:** deployed URL works end to end, CI is green, and you can state your monthly credit budget and what happens when it runs out.

---

## 7. Testing Strategy

| Level           | What                                                                            | Tools                     |
| --------------- | ------------------------------------------------------------------------------- | ------------------------- |
| Unit            | cleaning, chunking, ranker, filter building, schema validation                  | `pytest`                  |
| Integration     | full `/recommend` flow with mocked Tavily and Groq, fake in-memory vector store | `pytest-asyncio`, `respx` |
| Contract        | LLM output vs Pydantic schema; fixture files of real (sanitized) outputs        | `pytest`                  |
| Grounding check | assert every returned `redirect_url` ∈ retrieved metadata URLs                  | custom test               |
| Frontend        | card rendering, error states, API schema parsing                                | Vitest + Testing Library  |

Small **eval set** (~20 queries with expected cuisine/area) lets you compare prompt and ranking changes objectively.

---

## 8. Environment Variables (`.env.example`)

```bash
# Groq
GROQ_API_KEY=
GROQ_MODEL_SYNTH=llama-3.3-70b-versatile
GROQ_MODEL_FAST=llama-3.1-8b-instant

# Tavily
TAVILY_API_KEY=
TAVILY_MONTHLY_CREDIT_CAP=900

# Pinecone
PINECONE_API_KEY=
PINECONE_INDEX=restaurants
PINECONE_NAMESPACE=default

# App
EMBEDDING_MODEL=sentence-transformers/all-MiniLM-L6-v2
CACHE_TTL_DAYS=7
MIN_SIMILARITY=0.35
MIN_GOOD_HITS=3
CONTEXT_LIMIT=6
ENABLE_SCRAPER=false
CORS_ORIGINS=http://localhost:5173
```

> Tune `MIN_SIMILARITY` empirically on your eval set. MiniLM cosine scores are not calibrated, so 0.35 is only a starting point.

---

## 9. Risks & Mitigations

| Risk                                       | Mitigation                                                                                                        |
| ------------------------------------------ | ----------------------------------------------------------------------------------------------------------------- |
| Tavily snippets are thin (no full reviews) | Use `search_depth="advanced"` selectively; Tavily `extract` for top candidates only; accept "good enough" for MVP |
| LLM hallucinated names or links            | Constrained prompt + post-validation against retrieved metadata                                                   |
| Free quotas exhausted                      | Budget guard, cache-first design, pre-warmed areas, clear UI message                                              |
| Cold start on free hosting                 | Preload model at startup, health-check ping, lighter ONNX embedder                                                |
| Platform ToS / blocking                    | Search-API-first; scraper is optional, isolated, and off by default                                               |
| Stale data                                 | `fetched_at` filter, "last updated" shown in UI, cleanup script                                                   |

---

## 10. Post-MVP Backlog (do not build now)

- Hybrid search (sparse + dense) and a reranker
- User feedback (👍/👎) to tune ranking
- Google Places as an additional data source
- Redis-backed cache and persisted usage counters
- Auth, saved favourites, and multi-city onboarding
