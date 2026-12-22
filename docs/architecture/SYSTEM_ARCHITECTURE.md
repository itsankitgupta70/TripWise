# TripWise AI — System Architecture, External Services & Risk Analysis

> **Scope:** Covers **Part 3 (Technical Architecture)**, **Part 7 (External Services Comparison)**, and **Part 9 (Risk Analysis & Mitigations)**.

---

## Part 3 — Technical Architecture

### 3.1 High-Level System Architecture Diagram

```mermaid
flowchart TB
    subgraph Client["Frontend Layer (Next.js App Router + React + TypeScript)"]
        UI["Editorial UI\nTailwind CSS + shadcn/ui + Motion"]
        WIZ["Trip Creation Wizard\n& Itinerary Workspace"]
        MAP["MapLibre GL JS\n(OpenFreeMap Vector Tiles)"]
        SSE_C["SSE Event Consumer\n(Live Agent Timeline)"]
    end

    subgraph API["Backend Layer (Python + FastAPI + Pydantic v2)"]
        AUTH["Auth & RBAC Middleware\n(JWT + Argon2/Bcrypt)"]
        ROUTES["REST + SSE Routers\n(/api/v1/*)"]
        VALID["Input Validation\n(Pydantic Schemas)"]
        BUDGET["Deterministic Budget Engine\n(Pure Python Decimal Math)"]
        RAG_SVC["RAG Retrieval & Ingestion\nService"]
        EXT_SVC["External Research &\nGeocoding Adapters"]
    end

    subgraph AI["Multi-Agent Orchestration (LangChain + LangGraph)"]
        SUP["Supervisor / Orchestrator\n(StateGraph)"]
        AGENTS["8 Specialized Domain Agents\n(Req, Research, Transport, Stay,\nFood, Activity, Budget, Optimizer)"]
        LLM_F["LLM & Embedding Factory\n(Provider-Agnostic Env Config)"]
    end

    subgraph Data["Data Layer (PostgreSQL 16 + pgvector)"]
        REL[("Relational Tables\nusers, trips, days, items,\nbudgets, agent_runs")]
        VEC[("pgvector Embeddings\nresearch_document_chunks")]
    end

    subgraph External["External APIs (Optional / Graceful Fallback)"]
        LLM_API["LLM Provider\n(Gemini / Groq / OpenAI / Ollama)"]
        WEB_API["Web Research\n(Tavily Search API)"]
        GEO_API["Geocoding\n(Photon / Nominatim)"]
        IMG_API["Imagery\n(Unsplash / Pexels)"]
    end

    UI --> WIZ & MAP & SSE_C
    WIZ & SSE_C -->|HTTPS JSON / SSE| ROUTES
    ROUTES --> AUTH --> VALID
    VALID --> SUP
    VALID --> BUDGET
    VALID --> RAG_SVC
    SUP --> AGENTS
    AGENTS --> LLM_F --> LLM_API
    AGENTS --> RAG_SVC --> VEC
    AGENTS --> EXT_SVC --> WEB_API
    EXT_SVC --> GEO_API & IMG_API
    AGENTS --> BUDGET
    ROUTES --> REL
    SUP --> REL
```

### 3.2 Frontend Architecture
- **Framework:** Next.js (App Router), React, TypeScript (strict mode).
- **Styling & Components:** Tailwind CSS with CSS custom properties for the Warm Ivory / Forest Green / Terracotta / Charcoal palette, paired with **shadcn/ui** primitives (dialogs, tabs, sheets, forms, badges, tooltips, skeletons).
- **Authoritative Design System:** All colors (`#F5F2EB`, `#203C34`, `#D98C58`, `#252A28`) and typography (`DM Serif Display`, `Manrope`, `Inter`) derive strictly from [DESIGN_SYSTEM.md](../design/DESIGN_SYSTEM.md).
- **State Management:**
  - Server data via **TanStack Query** (caching, optimistic updates for itinerary edits, invalidation on budget recalculation).
  - Local wizard draft state via React Context or lightweight **Zustand** store persisted in `sessionStorage` so reloads don't lose wizard inputs.
  - Real-time planning progress via **`fetch()` streaming (`ReadableStream` + `TextDecoder`)** sending `Authorization: Bearer <access_token>` (with `AbortController` cancellation). **Native browser `EventSource` is intentionally NOT used** because it cannot send arbitrary `Authorization` headers.
- **Mapping:** `maplibre-gl` loaded dynamically (`ssr: false`) on `/trips/[id]` (side panel) and `/trips/[id]/map` (full explorer), rendering **OpenFreeMap** vector tiles (`Liberty` or `Positron` style) with automatic OpenStreetMap attribution.
- **Motion:** **Motion for React** for route/tab/drawer transitions and live agent step states; **GSAP** used selectively for landing-page hero editorial reveal and scroll parallax.
- **Type Safety:** Shared contract convention — frontend TypeScript interfaces in `src/lib/types/` strictly mirror backend Pydantic schemas in `app/schemas/`.

### 3.3 Backend Architecture
- **Framework:** Python 3.11+ with **FastAPI** (async endpoints for I/O-bound HTTP/DB/LLM calls).
- **Layer Separation:**
  - `app/api/` — HTTP & SSE routers (thin controllers: parse, authorize, call service, return Pydantic schema).
  - `app/schemas/` — Pydantic v2 request/response models and strict domain constraints.
  - `app/models/` — SQLAlchemy 2.0 ORM models + `pgvector` column definitions.
  - `app/services/` — Pure business logic: `budget_engine.py`, `rag_service.py`, `search_service.py`, `geocoding_service.py`, `imagery_service.py`, `llm_factory.py`, `auth_service.py`.
  - `app/agents/` — LangGraph `StateGraph`, typed `TripPlannerState`, individual agent nodes, conditional routing, retry wrappers, and event emitter.
  - `app/core/` — Settings (`pydantic-settings`), database session lifecycle, logging, security helpers, exception handlers.

### 3.4 API Communication & Authenticated SSE Contract
- **REST (`application/json`)** under `/api/v1/` for all CRUD, auth, search, and deterministic recalculation endpoints.
- **Authenticated SSE (`text/event-stream`)** on `GET /api/v1/agent-runs/{run_id}/stream`:
  - **Authentication:** Client uses `fetch()` with `Authorization: Bearer <access_token>` (not native `EventSource`). On `401`, client refreshes token via `POST /api/v1/auth/refresh` and reconnects once.
  - **Event Parsing:** Frontend reads chunks via `response.body.getReader()` + `TextDecoder`, splits on `\n\n` frame boundaries, extracts `id:`, `event:`, and `data:` JSON fields, and ignores comment heartbeat lines (`: keep-alive`).
  - **Reconnection & Replay:** Every persisted `agent_execution_records` row carries a monotonically increasing `event_seq` (`id:` field). On reconnect, the client sends `Last-Event-ID: <seq>` (or `?after_seq=<seq>`); FastAPI replays missed persisted events before tailing live progress.
  - **Heartbeats:** Server emits `: keep-alive\n\n` every **15 seconds** so reverse proxies and browsers do not close idle connections during long LLM calls.
  - **Cancellation:** Clicking *Cancel* aborts the client `AbortController` **and** calls `POST /api/v1/agent-runs/{run_id}/cancel` to set the persistent cancellation flag in PostgreSQL.
  - **Stream Termination:** Stream cleanly closes after sending one of the terminal events: `run_completed`, `run_failed`, or `run_cancelled`.
  - **Error Handling:** Network drops trigger bounded exponential reconnect (`1s → 2s → 4s`, max 3 attempts) falling back to `GET /api/v1/agent-runs/{run_id}` polling if streaming repeatedly fails.
- **Standardized Error Envelope:** Every error returns `{ "error": { "code": "...", "message": "...", "details": [...] } }` with appropriate HTTP status codes (`400`, `401`, `403`, `404`, `409`, `422`, `429`, `500`, `502`).

### 3.5 Authentication & Authorization
- **Password Hashing:** `argon2-cffi` (or `bcrypt` fallback). Never store plaintext passwords.
- **Token Strategy:** Short-lived JWT **Access Token** (e.g., 30 min) signed with HS256 (secret from env) + **Refresh Token** (e.g., 7 days) stored in an `HttpOnly`, `SameSite=Lax`, `Secure` (in prod) cookie.
- **Authorization:** Every trip, itinerary item, budget record, and agent run is scoped by `user_id` ownership check in the FastAPI dependency layer. Returning `404` or `403` prevents horizontal privilege escalation.

### 3.6 Database Integration
- **Engine:** PostgreSQL 16 with the `pgvector` extension enabled (`CREATE EXTENSION IF NOT EXISTS vector;`).
- **ORM & Migrations:** SQLAlchemy 2.0 (async via `asyncpg` or sync `psycopg[binary]` — recommended: `psycopg` v3 async or `asyncpg` for FastAPI compatibility) + **Alembic** for versioned schema migrations.
- **Containerization:** Local `docker-compose.yml` running the official `pgvector/pgvector:pg16` image with a named volume for persistence and healthcheck.

### 3.7 AI Orchestration, Provider Fallback Chain & External Research Integration
- **Approved LLM Provider Chain (Configurable via Env):**
  - **Primary:** `Groq` (fast LPU inference; configurable model & `GROQ_API_KEY`).
  - **Fallback Priority:** `Gemini` (`GEMINI_API_KEY`) → `OpenRouter` (`OPENROUTER_API_KEY`) → `NVIDIA NIM` (`NVIDIA_NIM_API_KEY`).
  - **Automatic Fallback Rules:** `llm_factory.py` tries only providers with a configured API key in strict priority order (`LLM_PROVIDER_ORDER=groq,gemini,openrouter,nvidia_nim`). On HTTP `429` (rate limit), `5xx`, timeout, or missing/unavailable provider, it applies one short jittered backoff on retryable errors and advances immediately to the next healthy provider. Every fallback is logged and surfaced honestly in `agent_execution_records` and SSE events.
  - **Zero Hardcoded Secrets:** All API keys live strictly in server-side environment variables; zero secrets ever appear in code or `NEXT_PUBLIC_*`.
  - **Financial Independence:** All budget math runs inside pure Python (`budget_engine.py`, `decimal.Decimal`, default `INR` + `5%` contingency buffer) with **zero dependency on which LLM provider answered**.
- **Approved Initial Embedding Provider (Configurable via Env):**
  - **Provider:** `Ollama` (`OLLAMA_BASE_URL`, local runtime).
  - **Model:** `nomic-embed-text` (**`768` dimensions**).
  - **Runtime Dimension Guard:** Before insert or similarity query, code asserts `len(vector) == EMBEDDING_DIM` (`768`). If Ollama is unreachable, semantic search degrades gracefully with a clear error/warning banner rather than failing silently.
- **Research Adapter:** `search_service.py` calls **Tavily Search API** when `TAVILY_API_KEY` is configured, caches responses in `research_documents` (TTL-aware to conserve free-tier credits), embeds chunks into `pgvector`, and gracefully falls back to seeded `pgvector` knowledge when unconfigured or quota-limited.
- **Server-Side Keys Only:** Zero third-party API keys are ever prefixed with `NEXT_PUBLIC_` or sent to the browser.

---

## Part 7 — External Services Comparison (Verified Free-Tier & Limits)

*Note: Pricing and rate limits change frequently; figures below reflect publicly documented policies verified during Phase 01 planning.*

| Category | Service / Option | Verified Free-Tier & Limits | Restrictions & Caveats | Integration Ease | Reliability & Academic Suitability |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Web Research** | **Tavily API** *(Recommended)* | **1,000 free credits/month** (Researcher plan), no credit card; 100 RPM. Basic search = 1 credit, Advanced = 2 credits. | Halts when monthly credits run out until reset; requires caching so repeated tests don't burn quota. | Very high (official LangChain tool & clean JSON output). | **Excellent** for academic demos when paired with DB caching. |
| **Web Research** | DuckDuckGo HTML/unoff. scrapers | Free, no key. | Unofficial, brittle, frequent CAPTCHAs / IP blocks. | Medium. | **Poor** — avoid as primary production path. |
| **Maps (Vector Tiles)** | **MapLibre GL + OpenFreeMap** *(Recommended)* | **Completely free**, no API key, no registration, no request cap on public instance. | **No SLA** on public instance; mandatory OSM/OpenMapTiles attribution; offline downloads capped (3,000 tiles / 50 MB). | Very high (drop-in style JSON URLs: `Liberty`, `Positron`). | **Excellent** for academic & SaaS demos. |
| **Maps (Alt)** | MapTiler / Mapbox | Generous free starter tiers, require account & API key. | Billing/key management overhead; strict monthly load caps. | High. | Good backup if OpenFreeMap has downtime. |
| **Geocoding** | **Photon (`photon.komoot.io`)** *(Recommended for autocomplete)* | Free public instance, no key, built on OSM + Elasticsearch. | "Please be fair" policy — heavy use throttled (~1 req/s safe default); **no SLA**. | High (GeoJSON response). | Good for low-volume demos; **cache all geocodes in DB**. |
| **Geocoding** | **Nominatim (`nominatim.openstreetmap.org`)** *(Backup / server-side)* | Free public instance, no key. | **Hard 1 req/s limit**, custom `User-Agent` required, **autocomplete & bulk geocoding strictly forbidden**. | High. | Only safe for cached, single-point server lookups. |
| **Destination Imagery** | **Pexels API** *(Recommended)* | **200 req/hr, 20,000 req/month** instantly on free account. | Limit increase requests currently paused; attribution required. | Very high. | **Excellent** default for dynamic destination imagery. |
| **Destination Imagery** | **Unsplash API** *(Alternative)* | **50 req/hr** (Demo tier); 5,000 req/hr after production review. | Demo tier is tight for heavy testing; must hotlink & attribute photographers. | Very high. | Great visual quality; store selected URLs + attribution in DB. |
| **LLM Provider** | **Google Gemini API (AI Studio)** *(Recommended primary free)* | Free tier for Flash / Flash-Lite models (no credit card), RPM/TPM/RPD enforced per project. | **Free-tier prompts/outputs may be used by Google to improve models.** Flagship Pro models usually require paid billing. | Very high (`langchain-google-genai`). | **Strong** for student/academic prototyping with non-sensitive data. |
| **LLM Provider** | **Groq API** *(Recommended fast open-model option)* | Free tier (no credit card) with ultra-fast LPU inference; tight per-org limits (roughly 10–30 RPM, ~8k TPM, ~200k TPD depending on model). | Active catalog and quotas shift often; tight TPM requires concise prompts. | Very high (`langchain-groq` / OpenAI-compatible). | **Very good** for snappy multi-agent demos if prompts are compact. |
| **LLM Provider** | **OpenAI API** *(Optional paid)* | No permanent free tier (pay-as-you-go). | Requires billing card; best structured-output consistency. | Very high (`langchain-openai`). | **Excellent** if budget permits. |
| **LLM Provider** | **Ollama (Local Open-Source)** *(Offline backup)* | Free, local hardware only. | Requires 8–16GB+ RAM/VRAM; slower on CPU-only laptops. | High (`langchain-ollama`). | Great zero-network fallback for viva/defense day. |
| **Embeddings** | **OpenAI `text-embedding-3-small`** | Pay-as-you-go: **$0.02 / 1M tokens** (very low cost for academic corpus); 1536 dims (supports reduction). | Requires paid API key. | Very high. | Best quality-to-cost if using OpenAI. |
| **Embeddings** | **Local `sentence-transformers` / `nomic-embed-text`** *(Zero-cost default)* | Completely free, runs locally, no API quota. | Initial model download (~100–300MB) and CPU memory footprint; lower dim (`384` or `768`) must match `pgvector` column. | High. | **Best zero-cost academic choice** for seeded RAG. |

**Approved Default Stack (Phase 01.2):**
- **Primary LLM:** `Groq` → **Fallback chain:** `Gemini` → `OpenRouter` → `NVIDIA NIM` (all env-configurable, server-side keys only).
- **Embeddings:** `Ollama` / `nomic-embed-text` (`768` dimensions, zero API cost).
- **Web Research:** `Tavily` (1,000 free credits/month with PostgreSQL caching + `rag_seeded` fallback).
- **Maps / Geocoding / Imagery:** `MapLibre + OpenFreeMap` / DB-cached `Photon` (`Nominatim` server backup) / `Pexels` (curated fallback).
- **Defaults:** Currency `INR` · Contingency buffer `5%` · Single primary destination per trip (MVP).

---

## Part 9 — Risk Analysis & Mitigations

| Risk Category | Specific Risk | Severity | Concrete Mitigation |
| :--- | :--- | :--- | :--- |
| **LLM Hallucination** | Agents invent fake restaurants, closed attractions, or impossible travel times. | High | Require structured Pydantic JSON outputs; ground options in `pgvector` RAG + Tavily results; attach source URLs and `provenance` badges (`web_researched`, `rag_seeded`, `estimated`); never claim live availability. |
| **Budget Calculation** | LLM produces wrong totals, ignores traveler count, or drops taxes. | Critical | **Zero LLM math.** Strip all totals from LLM outputs; compute every subtotal, multiplier, tax/buffer, and variance strictly in `budget_engine.py` using `decimal.Decimal`. Verify with exhaustive Pytest unit tests. |
| **API Dependency & Quota Exhaustion** | Tavily (1,000/mo), Groq (~8k TPM), Pexels (200/hr), or OpenFreeMap experience throttling or downtime during live viva demo. | High | Cache research, geocode, and image results in PostgreSQL; implement exponential backoff + bounded retries; provide a clearly labeled seeded RAG fallback mode and offline local LLM option (`Ollama`). |
| **Database / `pgvector` Complexity** | Embedding dimension mismatch (`384` vs `768` vs `1536`) breaks similarity queries or migrations. | Medium | Lock a single canonical dimension per deployment in config + Alembic migration; store `embedding_model` and `embedding_dim` metadata on each chunk row; validate dimension before insert/query. |
| **Multi-Agent Latency & Loops** | 8 sequential agents take too long or the Optimizer loops infinitely on an impossible budget. | High | Run independent domain agents in **parallel** inside LangGraph (`Research`, `Transport`, `Accommodation`, `Food`, `Activity`); stream node progress via SSE; cap Optimizer loop at `max_iterations = 3` and return an honest *"Best achievable plan exceeds budget by X"* warning if still over. |
| **Security & Secrets** | Leaking API keys in Next.js client bundles or allowing users to view another user's trips. | High | Strict env separation (no secret in `NEXT_PUBLIC_*`); FastAPI dependency enforces `trip.user_id == current_user.id`; validate all payloads with Pydantic v2; rate-limit auth and planning endpoints. |
| **UI / Performance Risks** | Heavy MapLibre bundles, layout shift from photography, or sluggish SSE re-renders. | Medium | Dynamic-import MapLibre (`ssr: false`); reserve aspect-ratio boxes for images; throttle/memoize SSE event list rendering; test responsive breakpoints (`1440px`, `768px`, `390px`). |
