# TripWise AI — Implementation Tracker

> Living checklist tracking what has been implemented, verified, and what remains. Updated at the end of every approved phase.

**Authoritative Roadmap:** `docs/architecture/DEVELOPMENT_ROADMAP.md` (10 phases)  
**Latest Review:** Phase 01.2 — Final Architecture Decisions locked (documentation only; no migrations, installs, or app code run)  
**Frontend Foundation Note:** Phase 03 foundation scaffold (`frontend/`) exists and previously passed `tsc`, `eslint`, and `next build`.

---

## Feature & Phase Tracker

| Phase | Feature / Deliverable | Status | Verification | Known Issues / Gates |
| :-: | :--- | :--- | :--- | :--- |
| **01** | Architecture & Technical Blueprint | ✅ Completed | Cross-doc review | — |
| **01.1** | Architecture Review & Corrections (6 items) | ✅ Completed | Consistency grep clean | — |
| **01.2** | Final Architecture Decisions (LLM/Embed/Currency/Scope) | ✅ Completed | All 8 docs synced | No open architecture decisions remaining |
| **02** | Visual Identity & Design System (`DESIGN_SYSTEM.md`) | ✅ Completed | Phase 02.2 WebP & a11y verified | All 4 `.webp` refs resolve on disk; `:focus-visible`, `prefers-reduced-motion`, 44px touch targets & 390px overflow fixed; logo B preferred (unfinalized) |
| **03** | Frontend Foundation (`frontend/` shell, route groups & UI primitives) | ✅ Completed (03.1 Verified) | `tsc=0`, `lint=0`, offline `build=0`, HTTP 200/404 routes | Pinned `eslint@9.39.5`; self-hosted `@fontsource/*`; Chrome screenshots pending remote debugging |
| **04 (Frontend Public)** | Public Website & Premium Landing Page (`/`, `/plan`, `/login` placeholders) | ✅ Completed (04.1 Fixed & Verified) | `tsc=0`, `lint=0`, offline `build=0`, Chrome screenshots + SSR check (`opacity:0` = 0) | Fixed `SectionReveal` & `AnimatePresence` blank hash render; evidence saved in `docs/phase-04-evidence/` |
| **05** | Backend Core & Database (`PostgreSQL + pgvector`) Foundation | ✅ Completed (Docker Offline) | `compile=0`, `ruff=0`, `pytest=11/11`, `alembic --sql=0`, `compose config=0`, live Uvicorn probe | FastAPI `/api/v1/health` & `/health/ready`, 13 SQLAlchemy 2.0 models, `Vector(768)` + HNSW migration; live PG migration pending Docker Desktop start |
| **06** | Multi-Agent System (LangGraph + `fetch` SSE) | ⏳ Pending | — | Not started |
| **07** | Research, RAG & External Adapters | ⏳ Pending | — | Not started |
| **08** | Full-Stack Integration | ⏳ Pending | — | Not started |
| **09** | Testing, Hardening & Academic Polish | ⏳ Pending | — | Not started |
| **10** | Containerization & Deployment | ⏳ Pending | — | Not started |

---

## Phase 01.1 Review Corrections Completed
- [x] Single primary destination scoped for MVP (extensible via future `trip_destinations`)
- [x] Authenticated SSE standardized on `fetch()` + `ReadableStream` + `Authorization: Bearer` (not native `EventSource`), with `event_seq` replay, 15s heartbeats, cooperative cancellation
- [x] Single design system source of truth (`DESIGN_SYSTEM.md`: `#F5F2EB`, `#203C34`, `#D98C58`, `#252A28`) enforced across all docs
- [x] Configurable embedding provider comparison matrix added; **migration gate** enforced pending approval
- [x] FastAPI background execution + PostgreSQL persistence + startup stale-run recovery documented (no Redis/Celery)
- [x] 10-phase `DEVELOPMENT_ROADMAP.md` declared authoritative

## Phase 01 Deliverables Completed
- [x] `docs/architecture/PROJECT_BLUEPRINT.md`
- [x] `docs/architecture/SYSTEM_ARCHITECTURE.md`
- [x] `docs/architecture/AGENT_WORKFLOW.md`
- [x] `docs/architecture/DATABASE_DESIGN.md`
- [x] `docs/architecture/API_SPECIFICATION.md`
- [x] `docs/architecture/DEVELOPMENT_ROADMAP.md`
- [x] `docs/IMPLEMENTATION_TRACKER.md`
- [x] `docs/RECREATION_GUIDE.md`

---

## Phase 02 Deliverables Completed
- [x] `docs/design/DESIGN_SYSTEM.md` (15 foundational specs + 3 logo directions + reference analysis)
- [x] `docs/design/PAGE_SPECIFICATIONS.md` (10 detailed page visual specs)
- [x] `docs/design/COMPONENT_CATALOG.md` (interactive state matrix + domain component inventory)
- [x] `docs/design/MOTION_GUIDELINES.md` (Motion/GSAP/React Bits/21st.dev purposeful interaction spec)
- [x] `docs/design/RESPONSIVE_GUIDELINES.md` (desktop/tablet/mobile adaptation & touch rules)
- [x] `docs/design/mockups/index.html` (Phase 02.1: 3 refined SVG logos at 16/24/48px + light/dark lockups, all 10 desktop screens, 6 mobile `390px` previews, realistic cartographic SVG maps)
- [x] `docs/design/mockups/assets/` (`hero-udaipur.webp`, `dest-jaipur.webp`, `dest-rishikesh.webp`, `dest-kyoto.webp` — converted & verified on disk)

- [x] Root `.gitignore` created + `frontend/.gitignore` updated (`!.env.example`)
- [x] Root `README.md` & `backend/README.md` updated for GitHub teammate setup with **local PostgreSQL + `pgvector`** (Docker dropped)

## Phase 05 (Backend Core & Database Foundation) Deliverables Completed
- [x] `docker-compose.yml` (`pgvector/pgvector:pg16` with healthcheck + persistent volume + backend service)
- [x] `backend/app/core/{config,logging,exceptions}.py` (Pydantic Settings, locked defaults: `INR`, `5%`, `groq→gemini→openrouter→nvidia_nim`, `ollama/nomic-embed-text/768`)
- [x] `backend/app/db/{base,session,init_db}.py` (synchronous SQLAlchemy 2.0 + `psycopg[binary]`)
- [x] `backend/app/models/{user,trip,operations,__init__}.py` (all 13 normalized tables, `Numeric(12,2)`, `Vector(768)`, HNSW index, `uq_agent_records_run_seq`)
- [x] Staged Alembic migrations: `0001_core_schema.py` (all 13 relational tables, no `pgvector`) + `0002_enable_pgvector.py` (`vector` extension, `vector(768)`, HNSW index — **not applied yet**)
- [x] `GET /api/v1/health/ready` now distinguishes PostgreSQL readiness (`200 ready` / `database: ok`) from optional `pgvector` capability (`pgvector: "ok" | "unavailable"`)
- [x] `backend/.env` created from template for native PostgreSQL (`localhost:5432`, `tripwise`) — awaiting user's local password before live `0001_core_schema` upgrade/downgrade test
- [x] `backend/app/api/v1/endpoints/health.py` (`GET /api/v1/health` & `GET /api/v1/health/ready`) + `backend/app/main.py`
- [x] `backend/tests/test_foundation.py` (`11 passed`) + `backend/README.md` + `backend/.env.example` + `backend/Dockerfile`

## Phase 04 (Public Landing Page) Deliverables Completed
- [x] Copied approved `.webp` photography into `frontend/public/images/` (`hero-udaipur.webp`, `dest-jaipur.webp`, `dest-rishikesh.webp`, `dest-kyoto.webp`)
- [x] Modular server-first sections in `frontend/src/components/landing/`: `hero-section.tsx`, `promise-strip.tsx`, `destination-showcase.tsx`, `workflow-section.tsx`, `differentiation-section.tsx`, `closing-cta.tsx`, `section-reveal.tsx`
- [x] Data isolation: `frontend/src/lib/landing-data.ts` (clearly labeled illustrative estimates & architecture walkthrough)
- [x] Updated `navbar.tsx` (Direction B Meridian Arc, anchor links, `/login`, `/plan`) and `footer.tsx` (academic attribution, out-of-scope notice)
- [x] Phase 04.1 Fix: Replaced `initial={{ opacity: 0 }}` in `section-reveal.tsx` with `initial={{ opacity: 1, y: 14 }}` + `viewport={{ once: true, amount: "some" }}` and added `initial={false}` on `AnimatePresence` in `workflow-section.tsx`. Eliminated blank `/#destinations` render (SSR `opacity:0` count dropped from 24 → 0). Evidence saved in `docs/phase-04-evidence/`.

## Phase 03 Deliverables Completed
- [x] Next.js 16.5.3 App Router + React 19 + TypeScript + Tailwind v4 (`frontend/`)
- [x] Global design tokens (`#F5F2EB`, `#FBF9F5`, `#203C34`, `#D98C58`, `#252A28`, sage, warm gray) in `src/app/globals.css`
- [x] Google Fonts configured: `DM Serif Display`, `Manrope`, `Inter` in `src/app/layout.tsx`
- [x] Accessible UI primitives (`button`, `typography`, `input`, `label`, `form-field`, `card`, `badge` + `ProvenanceBadge`, `dialog`, `dropdown-menu`, `tabs`, `skeleton`, `empty-state`, `error-state`)
- [x] Responsive navigation (`navbar.tsx`), brand logo (`logo.tsx`), editorial footer (`footer.tsx`), `PageContainer`
- [x] Sonner toast notifications & `MotionConfig` (`reducedMotion="user"`)
- [x] Clean folder skeleton (`components/{ui,layout,landing,dashboard,trip,itinerary,map,budget}`, `hooks`, `lib`, `services`, `types`, `config`)
- [x] Route groups: `(public)/layout.tsx` + `page.tsx`, `(auth)/layout.tsx`, `(workspace)/layout.tsx`, `loading.tsx`, `not-found.tsx`
- [x] Feature folders: `src/features/{auth,trips,itinerary,budget,agents,destinations}` + `public/{images,icons}`
- [x] `react-hook-form`, `zod`, `@hookform/resolvers` installed; `src/lib/env.ts`, `src/lib/errors.ts`, `src/schemas/{auth,trip}.ts`, `.env.example`
- [x] Configurable `BrandLogo` (`A` / `B` / `C`) driven by `NEXT_PUBLIC_LOGO_VARIANT`
- [x] Phase 03.1: Pinned `eslint@^9.39.5` (eliminates `ERESOLVE` warnings with `eslint-config-next@16.5.3`), switched fonts to offline-safe `@fontsource/*`, verified `/`, `/does-not-exist`, `(auth)`, and `(workspace)` routes live via HTTP (`200`/`404`), removed temp test routes, verified offline `next build` (`exit 0`).

## Real vs. Demo Integration Matrix (Target State)

| Capability | Planned Mode | Fallback Mode | Status |
| :--- | :--- | :--- | :--- |
| Authentication & Users | Live (FastAPI + PostgreSQL) | None (always real) | Not built |
| Trip & Itinerary CRUD | Live (FastAPI + PostgreSQL) | None (always real) | Not built |
| Budget Calculation | Live (Deterministic Python `Decimal`) | None (always real) | Not built |
| Multi-Agent Orchestration | Live (LangGraph + configured LLM) | Clearly labeled mock/offline LLM | Not built |
| RAG Knowledge Retrieval | Live (PostgreSQL + `pgvector`) | Seeded local travel corpus | Not built |
| Web Research | Live (Tavily API + DB cache) | `rag_seeded` fallback with badge | Not built |
| Maps & Routes | Live (MapLibre + OpenFreeMap tiles) | Graceful error state + attribution | Not built |
| Geocoding | Live (Photon / Nominatim + DB cache) | Stored destination coordinates | Not built |
| Imagery | Live (Pexels API + DB cache) | Curated verified travel photos | Not built |
| Payments / Live Bookings | **Out of Scope** (per synopsis) | N/A | Excluded |
| Live Physical GPS Tracking | **Out of Scope** (per synopsis) | N/A | Excluded |
