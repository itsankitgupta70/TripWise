# TripWise AI — Project Blueprint

> **Academic Synopsis Title:** *AI Powered Trip Planner: A Multi-Agentic AI Based Intelligent Travel Planning Web Application*  
> **Product Name:** TripWise AI  
> **Institution:** Dept. of CSE, Maa Pateshwari Devi, Rajkiya Engineering College, Gonda, U.P. (AKTU, Lucknow)  
> **Session:** B.Tech CSE 4th Year (August 2026–2027)  
> **Project Guide:** Dr. C.L.P. Gupta (Associate Professor & Head)  
> **Team:** Aman Kumar Dubey (`231214010007`, Lead/Dev), Ankit Gupta (`231214010012`, Backend/Tester), Rishabh Singh Rathore (`231214010052`, Frontend/Designer), Nitish Kumar (`231214010040`, Documentation/QA)  
> **Document Status:** Phase 01.2 — Finalized Architecture Decisions (No database migrations or new app code run in this phase)  
> **Locked Defaults:** Currency `INR` · Contingency Buffer `5%` · LLM `Groq` (`Gemini → OpenRouter → NVIDIA NIM` fallback) · Embeddings `Ollama / nomic-embed-text (768)` · MVP `Single Primary Destination`

---

## Part 1 — Product Understanding

### 1.1 The Problem We Solve
Travel planning today is fragmented across airline portals, hotel aggregators, map apps, restaurant blogs, and spreadsheets. Travelers spend hours manually reconciling dates, neighborhoods, dietary restrictions, transit times, and hard budget caps.

Single-prompt conversational AI chatbots fail at this problem for three concrete reasons:
1. **Arithmetic errors:** LLMs predict text tokens rather than executing exact math, causing budgets, per-person splits, taxes, and daily subtotals to silently drift.
2. **Hallucinated logistics:** Unchecked models invent closed venues, unrealistic transit times, or fabricated prices.
3. **No constraint optimization loop:** Standard chatbots generate a one-shot draft; when it exceeds the budget or conflicts with dietary/pacing needs, they rarely revise it systematically.

**TripWise AI** solves this by orchestrating specialized autonomous agents through **LangGraph**, grounding venue context in **PostgreSQL + `pgvector` RAG** and optional live web research, and delegating **100% of financial calculations and overrun checks to a deterministic Python engine**.

### 1.2 Target Users
| Persona | Primary Need | Key Value Delivered |
| :--- | :--- | :--- |
| **Individual / Budget Travelers** | Stretch a fixed budget without sacrificing trip quality. | Exact `Decimal`-based cost breakdown and automatic swap optimization when over budget. |
| **Families & Small Groups** | Balance dietary rules, pacing, and traveler counts. | Structured constraint validation, shared itinerary views, and clear per-person cost splits. |
| **Student / Academic Evaluators & Demo Viewers** | Verify real multi-agent orchestration vs. a black-box prompt. | Live, inspectable LangGraph agent execution timeline, source citations, and real-vs-estimated data labels. |
| **Tour Planners / Research Analysts** | Quickly compare multi-day routes and cost allocations. | Exportable/reusable trips, destination discovery, and transparent budget category ratios. |

### 1.3 What Makes TripWise AI Different
- **True Multi-Agent Collaboration:** A central Supervisor coordinates 8 specialized agents (`Trip Requirement`, `Destination Research`, `Transportation`, `Accommodation`, `Food`, `Activity`, `Budget`, and `Itinerary Optimizer`) in a cyclic LangGraph state machine.
- **Zero LLM Math:** Every total, tax/contingency buffer, per-day average, and per-person split is computed by deterministic Python (`decimal.Decimal`).
- **Closed-Loop Budget Optimization:** If the compiled plan exceeds the user's hard budget, a conditional LangGraph edge invokes the `Itinerary Optimizer` to replace high-cost optional items and re-evaluates through the Python budget engine (bounded to prevent infinite loops).
- **Grounded RAG + Honest Provenance:** Venue and guide data is retrieved from `pgvector` and optional web search APIs. Every item is tagged with its provenance (`web_researched`, `rag_seeded`, or `estimated`) so the app never passes off demo/estimated figures as live booking prices.
- **Editorial Travel SaaS Aesthetic:** Warm ivory canvas, deep forest green primary, terracotta secondary, rich charcoal ink, high-contrast serif/sans typography, interactive MapLibre maps, and restrained motion—never a generic dark purple AI template.

### 1.4 Core User Journeys
1. **First-Time Discovery → Plan Creation:** Visitor lands on the editorial homepage, explores curated destinations, clicks *Plan a Trip*, signs in (or registers), and completes the multi-step Trip Creation Wizard.
2. **Real-Time Multi-Agent Generation:** User submits constraints → FastAPI validates via Pydantic → LangGraph executes parallel research/planning agents → UI streams real progress updates via Server-Sent Events (SSE) → deterministic budget check runs (with optimization loop if over budget) → final day-wise itinerary is saved to PostgreSQL.
3. **Interactive Review & Modification:** User opens the Trip Workspace to browse day-by-day schedules, inspect pins/routes on the MapLibre map, swap or remove an activity/meal, and trigger an instant backend budget recalculation.
4. **Budget Audit & Iteration:** User opens the Budget Explorer to inspect category allocations (`transport`, `accommodation`, `food`, `activities`, `contingency`), compare against their cap, and trigger a targeted re-optimization if desired.
5. **Library & Reuse:** User saves trips, duplicates/archives itineraries, reviews past agent execution traces, and manages travel/dietary preferences in Settings.

### 1.5 Functional Requirements (Mandatory vs. Optional)

#### Mandatory (In-Scope — Aligned with Synopsis)
- **FR-01:** User registration, login, logout, and profile/preference management (dietary rules, pacing, default currency, home city).
- **FR-02:** Multi-step trip requirement capture and strict FastAPI/Pydantic validation (origin, **single primary destination** for MVP, date range, total budget, currency, traveler count & breakdown, pace, dietary preferences, interests).
  - *MVP Limitation (Correction 1):* Although the synopsis mentions multi-destination travel as an advantage, the MVP supports **one primary destination per trip** (`destination_id` / `destination_name`). The architecture stays extensible for multi-city legs via a future `trip_destinations` table without introducing many-to-many complexity in MVP.
- **FR-03:** LangGraph Supervisor + 8 specialized domain agents with parallel fan-out and bounded conditional budget-optimization loop.
- **FR-04:** PostgreSQL + `pgvector` RAG ingestion and semantic similarity retrieval for destination guides and venue context.
- **FR-05:** Optional external web research tool integration with graceful fallback to seeded RAG data when API keys are absent or rate-limited.
- **FR-06:** Deterministic Python budget engine (`Decimal` arithmetic, completely independent of LLM providers) computing category subtotals, default **`5%` contingency buffer**, **`INR` default currency**, per-person/per-day costs, and variance against budget cap.
- **FR-07:** Live streaming (SSE) of agent execution states into the AI planning interface.
- **FR-08:** Interactive day-wise itinerary viewer with add/edit/delete/reorder item operations and automatic backend budget recalculation.
- **FR-09:** Interactive MapLibre map plotting destination center, accommodation, and daily activity coordinates with day filtering.
- **FR-10:** Saved trips dashboard (list, open, duplicate, archive/delete) and destination discovery catalogue.
- **FR-11:** Transparent provenance badges distinguishing live web research, seeded RAG knowledge, and estimated pricing.

#### Optional Enhancements (Post-Core / Future Scope)
- **OPT-01:** Printable / PDF itinerary export.
- **OPT-02:** Multi-currency live exchange-rate lookup (default is static documented conversion table or single-currency planning).
- **OPT-03:** Collaborative group trip voting (explicitly listed as Future Scope in Synopsis Section 8).
- **OPT-04:** Live airline/hotel aggregator API booking integration (e.g., Amadeus/Skyscanner — explicitly Future Scope).
- **OPT-05:** Offline mobile app via React Native (explicitly Future Scope).
- **OPT-06:** Shareable read-only public trip link.

#### Explicitly Out-of-Scope (Per Synopsis Section 4.1)
- Direct ticket/hotel payment processing or merchant checkout gateways.
- Live physical GPS turn-by-turn tracking during an active trip.

### 1.6 Non-Functional Requirements
- **NFR-01 Reliability & Determinism:** All financial totals MUST match exact `Decimal` math to 2 decimal places (`ROUND_HALF_UP`). Agent failures must retry with backoff and degrade gracefully without crashing the whole run.
- **NFR-02 Security:** API keys kept strictly server-side; passwords hashed with `argon2` or `bcrypt`; JWT access tokens + HTTP-only refresh cookies (or short-lived bearer token); strict CORS; Pydantic input validation; ownership checks on every user resource.
- **NFR-03 Performance:** Standard CRUD API latency < 300ms (local/LAN); vector similarity search < 150ms for seeded corpus; SSE heartbeat every 15s during agent execution; frontend lazy-loads MapLibre only on map views.
- **NFR-04 Usability & Visual Polish:** Responsive across desktop (`1440px`), tablet (`768px`), and mobile (`390px`); accessible contrast (WCAG AA); dedicated loading skeletons, empty states, error banners, and success feedback.
- **NFR-05 Maintainability & Testability:** Strict TypeScript types mirroring Pydantic v2 schemas; modular backend service layers; Pytest unit/integration test suite; Docker Compose reproducibility for PostgreSQL + `pgvector`.
- **NFR-06 Transparency:** Never fabricate live prices, booking IDs, or external API results. All errors and fallbacks must be surfaced honestly.

---

## Part 2 — Complete Application Structure (Page Hierarchy)

```text
/                         Landing Page (Editorial showcase, public)
/destinations             Destination Discovery (Public curated + RAG search)
/destinations/[slug]      Destination Detail Guide (Public)
/login                    Sign In (Public)
/register                 Create Account (Public)
/dashboard                User Dashboard (Auth)
/trips/new                Trip Creation Wizard (Auth)
/trips/[id]/planning      AI Multi-Agent Planning Stream (Auth)
/trips/[id]               Generated Itinerary Workspace (Auth — Itinerary + Inline Map + Quick Budget)
/trips/[id]/map           Full Interactive Map Explorer (Auth)
/trips/[id]/budget        Budget Explorer & Optimizer Audit (Auth)
/trips                    Saved Trips Library (Auth)
/settings                 Profile & Travel Preferences (Auth)
```

### Detailed Page Specifications

| Route | Purpose | Main Components | User Interactions | Data Requirements | Backend Dependencies |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **`/`** Landing Page | Establish editorial brand identity and convert visitors to start planning. | Full-bleed hero with travel photography & serif display headline, editorial feature story strip, sample multi-agent workflow preview (clearly labeled *Example Walkthrough*), curated destination highlights, transparent architecture note, footer. | Explore destinations, preview workflow tabs, click *Start Planning* or *Sign In*. | Featured destinations list (public, seeded). | `GET /api/v1/destinations?featured=true` |
| **`/login` & `/register`** Authentication | Secure account creation and sign-in. | Split editorial layout (travel photo left, clean ivory form right), inline validation, password visibility toggle, error states. | Register, log in, redirect to `/dashboard` or return URL. | Email, password, full name. | `POST /api/v1/auth/register`, `POST /api/v1/auth/login`, `POST /api/v1/auth/logout` |
| **`/dashboard`** User Dashboard | Central hub summarizing user trips, saved preferences, and quick actions. | Greeting header, *Plan New Trip* CTA, active/draft/completed trip cards, quick destination picks, recent planning runs summary. | Resume draft, open trip workspace, jump to wizard, filter recent trips. | User profile, trip summaries, aggregate stats from DB. | `GET /api/v1/users/me`, `GET /api/v1/trips?limit=6` |
| **`/trips/new`** Trip Creation Wizard | Collect structured, multi-constraint trip requirements cleanly. | 4-step wizard (`1. Destination & Dates`, `2. Travelers & Budget`, `3. Style, Pace & Dietary`, `4. Review & Launch`), sticky summary rail, inline validation. | Search/select destination, pick date range, set budget & currency, add traveler count/ages, toggle dietary & interest tags, submit. | Draft trip state, destination autocomplete, user default preferences. | `GET /api/v1/destinations`, `GET /api/v1/users/me/preferences`, `POST /api/v1/trips` |
| **`/trips/[id]/planning`** AI Planning Interface | Show live, transparent LangGraph multi-agent execution. | Supervisor + 8-agent visual state pipeline, live SSE event log with timestamps & provenance tags, elapsed timer, budget-loop indicator (`Iteration 1/3`), error/retry controls. | Watch live progress, cancel/retry run, click *View Itinerary* when complete. | Active `agent_run_id`, node status events, optimization iteration history. | `POST /api/v1/trips/{id}/plan`, `GET /api/v1/agent-runs/{run_id}/stream` (SSE), `GET /api/v1/agent-runs/{run_id}` |
| **`/trips/[id]`** Generated Itinerary Workspace | Primary product screen combining day-wise schedule, side map, and live budget bar. | Trip hero banner (destination image + meta), day selector tabs, timeline cards (transit, stay, meal, activity) with provenance badges, compact MapLibre side panel, sticky budget status pill, *Re-optimize* trigger. | Switch days, add/edit/remove/reorder activities, view item rationale, jump to full map or budget explorer, trigger budget optimization. | Full trip, `itinerary_days`, `itinerary_items`, `budget_summary`, coordinates. | `GET /api/v1/trips/{id}`, `PATCH /api/v1/trips/{id}/items/{item_id}`, `POST /api/v1/trips/{id}/days/{day_id}/items`, `DELETE /api/v1/trips/{id}/items/{item_id}`, `POST /api/v1/trips/{id}/optimize` |
| **`/trips/[id]/map`** Interactive Map Explorer | Dedicated geospatial view of the entire itinerary. | Full-screen MapLibre GL map (OpenFreeMap vector tiles), day-filter chips, numbered pin markers color-coded by category, route polyline per day, slide-over item detail card. | Filter by day/category, click pin to inspect timing/cost/address, recenter map bounds. | Geocoded items (`lat`, `lng`, `day_number`, `category`), destination bbox. | `GET /api/v1/trips/{id}` (cached coordinates stored in DB) |
| **`/trips/[id]/budget`** Budget Explorer | Deterministic financial audit and optimization history. | Budget vs. target hero strip (`tabular-nums`), category breakdown bar/chart, day-by-day spend table, per-person split card, contingency/tax row, optimization swap log showing *before vs. after*. | Toggle per-person vs. total view, adjust target budget & re-run deterministic check/optimization, inspect swapped items. | `budget_estimates`, `itinerary_items` costs, `agent_execution_records` swap logs. | `GET /api/v1/trips/{id}/budget`, `POST /api/v1/trips/{id}/budget/recalculate`, `POST /api/v1/trips/{id}/optimize` |
| **`/trips`** Saved Trips Library | Manage all past, draft, and completed trips. | Status tabs (`All`, `Planned`, `Draft`, `Archived`), search input, sort dropdown, editorial trip cards with cover photo/dates/budget status. | Search, filter, open, duplicate, archive, or delete trip (with confirmation). | User's trip summaries. | `GET /api/v1/trips`, `POST /api/v1/trips/{id}/duplicate`, `PATCH /api/v1/trips/{id}`, `DELETE /api/v1/trips/{id}` |
| **`/destinations`** & **`/destinations/[slug]`** Destination Discovery | Browse curated guides and run semantic RAG queries over the knowledge base. | Search bar supporting natural-language semantic queries (*"quiet hill station with vegetarian food"*), region/budget filters, editorial cards, detail page with best season, typical daily spend range, RAG snippets & *Plan Trip Here* CTA. | Semantic search, filter, inspect destination guide, launch wizard prefilled with destination. | Destination records, RAG research document chunks, similarity scores. | `GET /api/v1/destinations`, `POST /api/v1/destinations/search`, `GET /api/v1/destinations/{slug}` |
| **`/settings`** Profile & Settings | Manage account details and default planning constraints. | Profile form, default travel preferences (dietary, pace, currency, home city, budget comfort), password change, account deletion. | Update defaults (auto-prefills future wizards), update profile. | Authenticated user & `user_preferences`. | `GET/PATCH /api/v1/users/me`, `GET/PUT /api/v1/users/me/preferences` |

---

## Design Direction Guardrails
- **Authoritative Source of Truth:** [DESIGN_SYSTEM.md](../design/DESIGN_SYSTEM.md) is the single source of truth for all visual tokens, typography, spacing, and components.
- **Core Palette:** Warm Ivory (`#F5F2EB`), Forest Green (`#203C34`), Terracotta (`#D98C58` — AA-safe text variants `#B86A36` / `#8F4B1E`), Charcoal (`#252A28`), supported by muted sage and warm gray.
- **Typography:** `DM Serif Display` (selected editorial headings), `Manrope` (headings & UI), `Inter` (body text), `tabular-nums` for all monetary figures.
- **Icons & Motion:** Lucide icons exclusively (no emoji icons). Motion for React for state/panel transitions; GSAP reserved for subtle editorial hero/scroll choreography.
- **No Anti-Patterns:** No purple/neon gradients, no excessive glassmorphism, no glowing borders, no fake metrics or placeholder booking buttons.
