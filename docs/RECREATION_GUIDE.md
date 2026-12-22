# TripWise AI — Phase-Wise Recreation Guide

> Living blueprint containing all architectural decisions, folder structures, commands, schemas, and configurations needed to recreate **TripWise AI** cleanly from scratch, phase by phase.

---

## Phase 01 — Architecture & Blueprint (Completed)

### Project Metadata
- **Name:** TripWise AI
- **Academic Title:** *AI Powered Trip Planner: A Multi-Agentic AI Based Intelligent Travel Planning Web Application*
- **Institution:** MPDREC Gonda, U.P. (Dr. A.P.J. Abdul Kalam Technical University, Lucknow)
- **Guide:** Dr. C.L.P. Gupta
- **Team:** Aman Kumar Dubey, Ankit Gupta, Rishabh Singh Rathore, Nitish Kumar

### Approved Technology Stack
- **Frontend:** Next.js (App Router), React, TypeScript, Tailwind CSS, shadcn/ui, Motion for React, GSAP (selective), MapLibre GL JS (OpenFreeMap tiles), Lucide icons.
- **Backend:** Python 3.11+, FastAPI, Pydantic v2, SQLAlchemy 2.0, Alembic, Pytest.
- **Database:** PostgreSQL 16 + `pgvector` extension (Docker image: `pgvector/pgvector:pg16`).
- **AI Orchestration:** LangChain, LangGraph (Supervisor + 8 specialized agents), provider-agnostic LLM factory (`Gemini` / `Groq` / `OpenAI` / `Ollama`).

### Core Architecture Rules (Updated Phase 01.1)
1. **Zero LLM Math:** All budget totals, per-person splits, contingency buffers, and variance checks live strictly in pure Python using `decimal.Decimal`.
2. **Single Primary Destination (MVP):** `trips` stores one primary destination (`destination_id` / `destination_name`); multi-city legs remain future-extensible via a `trip_destinations` table.
3. **Authenticated SSE via `fetch()`:** Never use native `EventSource` for authenticated streams. Use `fetch()` + `Authorization: Bearer`, `\n\n` framing, `event_seq` / `Last-Event-ID` replay, 15s `: keep-alive` heartbeats, and `AbortController` + `/cancel`.
4. **Authoritative Design System:** `docs/design/DESIGN_SYSTEM.md` (`#F5F2EB`, `#203C34`, `#D98C58`, `#252A28`; `DM Serif Display`, `Manrope`, `Inter`).
5. **Embedding Migration Gate:** Do **not** generate Alembic migrations for `research_document_chunks.embedding` until the model & vector dimension (`384`, `768`, or `1536`) are explicitly approved.
6. **Bounded Agent Loops:** `Itinerary Optimizer` loops at most `3` times before returning the best achievable plan with an honest shortfall warning.
7. **Execution Reliability (No Redis/Celery):** FastAPI background tasks + PostgreSQL `agent_runs` / `agent_execution_records` + startup stale-run cleanup.
8. **Strict Provenance & Server-Side Secrets:** Every venue/estimate records `provenance` (`web_researched`, `rag_seeded`, `estimated`, `user_added`); zero third-party API keys in `NEXT_PUBLIC_*`.

### Planned Environment Variables (`.env.example` — to be created in Phase 04/05)
```env
# Database
DATABASE_URL=postgresql+psycopg://tripwise:tripwise@localhost:5432/tripwise

# Auth
JWT_SECRET_KEY=replace-with-secure-random-secret
JWT_ACCESS_TOKEN_EXPIRE_MINUTES=30
JWT_REFRESH_TOKEN_EXPIRE_DAYS=7

# Defaults
DEFAULT_CURRENCY=INR
DEFAULT_CONTINGENCY_PERCENT=5

# LLM Provider Chain (strict fallback priority, zero hardcoded keys)
LLM_PROVIDER_ORDER=groq,gemini,openrouter,nvidia_nim
GROQ_API_KEY=
GROQ_MODEL=llama-3.3-70b-versatile
GEMINI_API_KEY=
GEMINI_MODEL=gemini-2.0-flash
OPENROUTER_API_KEY=
OPENROUTER_MODEL=meta-llama/llama-3.3-70b-instruct:free
NVIDIA_NIM_API_KEY=
NVIDIA_NIM_MODEL=meta/llama-3.1-70b-instruct

# Embeddings (Approved Phase 01.2 — configurable)
EMBEDDING_PROVIDER=ollama
OLLAMA_BASE_URL=http://localhost:11434
EMBEDDING_MODEL=nomic-embed-text
EMBEDDING_DIM=768

# Optional External APIs (graceful fallbacks if blank)
TAVILY_API_KEY=
PEXELS_API_KEY=

# Frontend
NEXT_PUBLIC_API_URL=http://localhost:8000/api/v1
```

### Recovery & Recreation Procedure
1. Read `docs/architecture/DEVELOPMENT_ROADMAP.md` (authoritative 10-phase sequence).
2. Read `docs/design/DESIGN_SYSTEM.md` (authoritative colors, typography, spacing).
3. Follow each completed phase section below in order, confirming tests/lint/build pass at every gate.
4. Phase 05 DB migrations will use `vector(768)` (`Ollama / nomic-embed-text`). If changing embedding models later, follow the re-embedding procedure in `docs/architecture/DATABASE_DESIGN.md` §5.4.

### Documentation Structure Created in Phase 01
```text
docs/
├── IMPLEMENTATION_TRACKER.md
├── RECREATION_GUIDE.md
└── architecture/
    ├── PROJECT_BLUEPRINT.md
    ├── SYSTEM_ARCHITECTURE.md
    ├── AGENT_WORKFLOW.md
    ├── DATABASE_DESIGN.md
    ├── API_SPECIFICATION.md
    └── DEVELOPMENT_ROADMAP.md
```

---

## Phase 02 — Visual Identity & Design System (Completed)
- **Palette:** Warm Ivory `#F5F2EB`, Elevated Ivory `#FBF9F5`, Forest Green `#203C34`, Terracotta `#D98C58` (AA-safe text variant `#B86A36` / `#8F4B1E`), Charcoal `#252A28`, Muted Sage `#7A8F86`, Warm Gray `#DED8CB` / `#5B5F5C`.
- **Typography:** `DM Serif Display` (editorial display), `Manrope` (UI headings/nav/buttons), `Inter` (body text), `tabular-nums` for all numerical/budget figures.
- **Icons & Motion:** Lucide icons exclusively (no emoji icons). Motion for React (`[0.22, 1, 0.36, 1]` easing) for UI/state transitions; selective GSAP (`ScrollTrigger`) for landing hero choreography.
- **Specs Saved:** `docs/design/DESIGN_SYSTEM.md`, `docs/design/PAGE_SPECIFICATIONS.md`, `docs/design/COMPONENT_CATALOG.md`, `docs/design/MOTION_GUIDELINES.md`, `docs/design/RESPONSIVE_GUIDELINES.md`.
- **Browser Preview Artifact (Phase 02.2):** `docs/design/mockups/index.html` (all 10 desktop screens + 6 mobile `390px` previews, relative `.webp` assets verified on disk, `:focus-visible`, `prefers-reduced-motion`, 44px mobile targets, Direction B noted as preferred but unfinalized).

## Phase 03 — Frontend Foundation (Completed)
### Commands to Recreate
```bash
npx create-next-app@latest frontend --typescript --tailwind --eslint --app --src-dir --import-alias "@/*" --use-npm --no-turbopack --yes
npm --prefix frontend install lucide-react motion sonner class-variance-authority clsx tailwind-merge @radix-ui/react-dialog @radix-ui/react-dropdown-menu @radix-ui/react-tabs @radix-ui/react-slot @radix-ui/react-label react-hook-form zod @hookform/resolvers
```
### Phase 03.1 Compatibility & Reliability Fixes
- Pinned `eslint@^9.39.5` so `eslint-config-next@16.5.3` plugins have zero peer-dependency mismatches.
- Replaced `next/font/google` with self-hosted `@fontsource/dm-serif-display`, `@fontsource/manrope`, and `@fontsource/inter` so `next build` succeeds 100% offline.
- Verified live HTTP routes (`/`, `/does-not-exist`, temp `(auth)` and `(workspace)` checks → all removed cleanly).
- Route groups: `(public)/`, `(auth)/`, `(workspace)/`, `loading.tsx`, `not-found.tsx`.
- Config & validation: `frontend/.env.example`, `src/lib/env.ts`, `src/lib/errors.ts`, `src/schemas/{auth,trip}.ts`, `src/constants/site.ts`.
- Docs: `frontend/README.md`, `docs/architecture/FRONTEND_ARCHITECTURE.md`, `docs/architecture/FRONTEND_SETUP.md`.
### Key Architectural Decisions
- **Theme Policy:** Light-only Warm Ivory (`#F5F2EB`) editorial canvas with Forest Green (`#203C34`) contrast bands — dark mode omitted intentionally to preserve cohesive travel-magazine identity.
- **Fonts:** `DM Serif Display` (400 normal/italic), `Manrope` (400–700), `Inter` (400–600) loaded via `next/font/google`.
- **Verification:** `frontend/node_modules/.bin/tsc -p frontend/tsconfig.json --noEmit`, `npm --prefix frontend run lint`, `npm --prefix frontend run build`.
- **Mock Isolation:** Placeholder destination cards live strictly in `frontend/src/lib/mock-data.ts`.

## Phase 04 — Public Website & Premium Landing Page (Completed)
- **Assets Copied:** `docs/design/mockups/assets/*.webp` → `frontend/public/images/*.webp` (`hero-udaipur`, `dest-jaipur`, `dest-rishikesh`, `dest-kyoto`).
- **Landing Sections (`frontend/src/components/landing/`):** `hero-section.tsx`, `promise-strip.tsx`, `destination-showcase.tsx`, `workflow-section.tsx` (Motion `layoutId` tabs, illustrative only), `differentiation-section.tsx`, `closing-cta.tsx`, `section-reveal.tsx`.
- **Content Module:** `frontend/src/lib/landing-data.ts`.
- **Placeholder Routes:** `/login` (`src/app/(auth)/login/page.tsx`) and `/plan` (`src/app/(public)/plan/page.tsx`).
- **Phase 04.1 Fix:** `section-reveal.tsx` uses `initial={{ opacity: 1, y: 14 }}` + `viewport={{ once: true, amount: "some" }}` (never hides content at `opacity: 0` on direct hash loads) and `workflow-section.tsx` uses `<AnimatePresence mode="wait" initial={false}>`. Evidence screenshots saved in `docs/phase-04-evidence/`.
- **Verified:** `tsc=0`, `eslint=0`, offline `next build=0`, HTTP 200 on `/`, `/plan`, `/login`.

## Phase 05 — Backend Core & Database Foundation (Completed)
### Setup Commands (Windows PowerShell)
```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
# Database: Local PostgreSQL 16+ with pgvector extension enabled (Docker dropped)
# CREATE USER tripwise WITH PASSWORD 'your_local_password';
# CREATE DATABASE tripwise OWNER tripwise;
# \c tripwise
# CREATE EXTENSION IF NOT EXISTS vector;
# Stage 1 migration (all 13 relational tables, safe without pgvector):
alembic upgrade 0001_core_schema
# Stage 2 migration (apply ONLY after pgvector is installed on PostgreSQL):
# alembic upgrade 0002_enable_pgvector
# Start FastAPI:
uvicorn app.main:app --reload --port 8000
# Quality checks:
pytest -v
ruff check app tests alembic
```
- **SQLAlchemy Mode:** Synchronous SQLAlchemy 2.0 + `psycopg[binary]` (v3).
- **Schema:** 13 normalized tables in `0001_initial_schema.py`, `Numeric(12,2)` money columns, `Vector(768)` + HNSW `vector_cosine_ops` index.
- **Health Endpoints:** `GET /api/v1/health` (`200`) and `GET /api/v1/health/ready` (`200` when PG+`pgvector` ready, `503` otherwise).

## Upcoming Phases (To Be Appended As Implemented)
- **Next Backend Core:** FastAPI core, Pydantic v2 schemas, pure Python `Decimal` budget engine (`INR`, `5%` contingency), Pytest tests.
- **Phase 05:** `docker-compose.yml` (`pgvector/pgvector:pg16`), `.env.example`, Alembic migrations.
- **Phase 06:** LangGraph `StateGraph` wiring, node implementations, SSE endpoint.
- **Phase 07:** RAG ingestion script, seed corpus format, external service adapters.
- **Phase 08–10:** Integration wiring, test commands, Docker build & runbook.
