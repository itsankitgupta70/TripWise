# TripWise AI — Development Roadmap

> **Scope:** Covers **Part 8 (Development Roadmap)** — 10 independently testable phases sequenced from architecture to deployment. Each phase requires review and approval before moving forward.

---

## Phase Sequence

```mermaid
flowchart LR
    P1["01. Architecture\n(Current)"] --> P2["02. Visual Identity\n& Design Tokens"]
    P2 --> P3["03. Frontend\nScaffold & Shell"]
    P3 --> P4["04. Backend\nFastAPI Core"]
    P4 --> P5["05. Database\nPostgreSQL + pgvector"]
    P5 --> P6["06. Multi-Agent\nLangGraph + Budget"]
    P6 --> P7["07. Research\n& RAG Pipeline"]
    P7 --> P8["08. Full-Stack\nIntegration & SSE"]
    P8 --> P9["09. Testing\nQA & Polish"]
    P9 --> P10["10. Docker\n& Deployment"]
```

---

## Detailed Phase Breakdown

| Phase | Name | Primary Deliverables | Verification / Exit Criteria |
| :-: | :--- | :--- | :--- |
| **01** | **Architecture & Blueprint** *(Current)* | 6 docs in `docs/architecture/`, plus `IMPLEMENTATION_TRACKER.md` & `RECREATION_GUIDE.md`. | Owner approves blueprint, stack, and open decisions. Zero app code written yet. |
| **02** | **Visual Identity & Design System** | Palette tokens (Warm Ivory, Forest Green, Terracotta, Charcoal), serif/sans font pairing, typography scale, spacing, card/badge/button patterns, shadcn/ui theme config, sample hero/editorial style guide. | Design tokens approved visually; contrast ratios verified (WCAG AA). |
| **03** | **Frontend Foundation & Core Pages** | Next.js + React + TypeScript + Tailwind + shadcn/ui + Motion setup; landing page, auth pages, dashboard, saved trips, destination discovery, settings, and Trip Creation Wizard UI with clean typed mock adapters (clearly marked). | `npm run lint`, `tsc --noEmit`, `npm run build` pass; responsive check at `1440px`, `768px`, `390px`. |
| **04** | **Backend Core & Deterministic Budget Engine** | FastAPI app structure, Pydantic v2 schemas, settings (`pydantic-settings`), JWT/Argon2 auth utilities, standardized error handler, pure Python `budget_engine.py` (`Decimal` math), `/health` endpoint. | Pytest passes 100% on budget math edge cases, schema validation, and auth utilities. |
| **05** | **Database (`PostgreSQL + pgvector`) & Auth API** | `docker-compose.yml` for `pgvector/pgvector:pg16`, SQLAlchemy 2.0 models, Alembic initial migration, HNSW vector index, real `/auth/*`, `/users/me/*`, and `/trips` CRUD endpoints. | Container healthy; migrations up/down cleanly; Pytest API integration tests pass against live DB. |
| **06** | **Multi-Agent System (LangGraph)** | `llm_factory.py` (provider-agnostic), `TripPlannerState`, Supervisor + all 8 specialized agents, parallel fan-out/fan-in, bounded optimization loop (`max 3`), execution record logging, `POST /trips/{id}/plan` + SSE streaming endpoint. | Unit/graph tests pass with deterministic mock LLM AND verified end-to-end with a real configured LLM key. |
| **07** | **Research, RAG & External Adapters** | Seeded destination knowledge corpus (India + global examples), embedding pipeline, `pgvector` similarity search (`/destinations/search`), Tavily adapter with DB caching & graceful fallback, cached Photon/Nominatim geocoding, Pexels imagery adapter. | Vector search returns relevant ranked chunks; fallback works cleanly when `TAVILY_API_KEY` is unset. |
| **08** | **Full-Stack Integration** | Replace temporary frontend adapters with real FastAPI client; wire Auth, Wizard → LangGraph SSE planning screen, Itinerary Workspace CRUD + live budget recalculation, MapLibre map explorer, and Budget Explorer audit log. | Full user journey works end-to-end: register → create trip → stream agents → inspect/edit itinerary → recalculate budget → view map. |
| **09** | **Testing, Hardening & Academic Polish** | Comprehensive Pytest suite, frontend lint/build/typecheck, empty/loading/error state audit, accessibility pass, removal of dead code/unused mocks, viva walkthrough & demo script. | All automated checks green; zero fabricated data without explicit provenance badges. |
| **10** | **Containerization & Deployment** | Multi-stage Dockerfiles for `frontend/` and `backend/`, unified `docker-compose.yml`, `.env.example`, `README.md` runbook, final updates to `IMPLEMENTATION_TRACKER.md` and `RECREATION_GUIDE.md`. | Clean clone starts via documented commands and passes smoke tests. |

---

## Self-Review of Phase 01 Architecture

Before handing over for approval, I reviewed all 6 documents for gaps, contradictions, and unnecessary complexity:

### 1. Gaps Found & Resolved
- **Refresh-token persistence:** Added `REFRESH_TOKENS` table to `DATABASE_DESIGN.md` so `/auth/logout` and token revocation actually work in `API_SPECIFICATION.md`.
- **Itinerary item edits recalculating budgets:** Explicitly specified in `API_SPECIFICATION.md` that `POST`/`PATCH`/`DELETE` on itinerary items return the newly recalculated `BudgetEstimate` from `budget_engine.py`.
- **Locked items during optimization:** Added `is_locked` column on `itinerary_items` and `respect_locked_items` on `POST /trips/{id}/optimize` so user-pinned items aren't overwritten by the Optimizer.
- **MapLibre & geocoding compliance:** Explicitly noted Nominatim's strict 1 req/s & no-autocomplete rule and chose Photon + DB caching as primary with mandatory attribution.

### 2. Phase 01.1 Architecture Corrections Applied (Authoritative)
- **Single Primary Destination (MVP):** `trips` models one primary destination (`destination_id` / `destination_name`), keeping future multi-city extension (`trip_destinations`) clean without M:N complexity now.
- **Authenticated SSE Transport:** Standardized on **`fetch()` + `ReadableStream` + `Authorization: Bearer`** (no native `EventSource`), with `event_seq` / `Last-Event-ID` replay, 15s `: keep-alive` heartbeats, cooperative cancellation, and terminal event shutdown.
- **Single Design System Source of Truth:** [DESIGN_SYSTEM.md](../design/DESIGN_SYSTEM.md) is authoritative (`#F5F2EB`, `#203C34`, `#D98C58`, `#252A28`; `DM Serif Display`, `Manrope`, `Inter`). All stale hex tokens removed across `docs/architecture/`.
- **Embedding Migration Gate:** No Alembic migration for `research_document_chunks.embedding` will be generated until the project owner explicitly approves the embedding model and vector dimension (`384` / `768` / `1536`).
- **Execution Reliability (No Redis/Celery):** FastAPI background execution + PostgreSQL `agent_runs`/`agent_execution_records` persistence + startup stale-run recovery.
- **Authoritative 10-Phase Roadmap:** This `DEVELOPMENT_ROADMAP.md` (Phases 01–10) is the single authoritative phase numbering across all project docs.

### 3. Finalized Architecture Decisions (Phase 01.2 — All Approved)
- **Primary LLM Provider:** `Groq`
- **LLM Fallback Priority:** `Gemini` → `OpenRouter` → `NVIDIA NIM` (env-configurable, zero hardcoded keys)
- **Initial Embedding Provider:** `Ollama`
- **Embedding Model & Dimension:** `nomic-embed-text` (`vector(768)`, runtime dimension validation enabled)
- **Default Currency:** `INR`
- **Default Contingency Buffer:** `5%`
- **MVP Scope:** Single primary destination per trip (future-extensible via `trip_destinations`)
- **Migration Gate Lifted for Planning:** Exact `vector(768)` DDL is now approved for Phase 05 when implementation is authorized. *(No migrations have been run yet.)*
