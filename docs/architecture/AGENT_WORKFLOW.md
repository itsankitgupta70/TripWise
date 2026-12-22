# TripWise AI — Multi-Agent Architecture & LangGraph Workflow

> **Scope:** Covers **Part 4 (Multi-Agent Architecture)**, directly aligned with Synopsis **Section 4**, **Figure 1**, and **Figure 2**.

---

## 4.1 Orchestration Pattern
TripWise AI uses a **Supervisor-coordinated cyclic `StateGraph`** in **LangGraph**. Instead of chaining free-form chat messages, agents read and write strongly typed slices of a shared state object (`TripPlannerState`).

- **Parallel Fan-Out:** Independent planning agents (`Transportation`, `Accommodation`, `Food`, `Activity`) execute concurrently after `Destination Research` provides grounded context, cutting wall-clock latency by ~50–65%.
- **Deterministic Gate:** The `Budget Agent` is **primarily deterministic Python** (`decimal.Decimal` arithmetic). No LLM is permitted to compute totals, taxes, per-person splits, or budget variance.
- **Bounded Conditional Loop:** If `budget_status == "over_budget"` and `optimization_iteration < max_optimization_iterations` (default `3`), the Supervisor routes to the `Itinerary Optimizer`, which swaps high-cost optional items and loops back to the `Budget Agent`.

---

## 4.2 Detailed Agent Workflow Diagram

```mermaid
flowchart TD
    START([User Submits Trip Requirements]) --> SUP_IN["Supervisor Agent\n(Initialize State & Emit run_started)"]
    SUP_IN --> REQ["1. Trip Requirement Agent\n(Normalize constraints, dietary rules,\ntravelers, budget caps & feasibility)"]

    REQ -->|"Invalid / Impossible"| FAIL([Emit validation_error & Return])
    REQ -->|"Valid"| RES["2. Destination Research Agent\n(pgvector RAG + Optional Tavily Search\n+ Cache & Provenance Tagging)"]

    RES --> FAN{{"Parallel Fan-Out"}}
    FAN --> TRN["3. Transportation Agent\n(Intercity + Local Transit Options)"]
    FAN --> ACC["4. Accommodation Agent\n(Stays by Tier, Area & Group Size)"]
    FAN --> FOOD["5. Food Agent\n(Dining Matching Dietary Rules)"]
    FAN --> ACT["6. Activity Agent\n(Attractions & Pacing Fit)"]

    TRN & ACC & FOOD & ACT --> JOIN{{"State Reducer / Join"}}
    JOIN --> BUD["7. Budget Agent\n(Deterministic Python Decimal Engine:\nSubtotals, Contingency, Per-Person, Variance)"]

    BUD --> CHECK{"Exceeds Total\nBudget Cap?"}
    CHECK -->|"Yes AND iter < max (3)"| OPT["8. Itinerary Optimizer Agent\n(Swap Highest-Cost Optional Items,\nRecord Swap Log, iter += 1)"]
    OPT --> BUD

    CHECK -->|"No OR iter == max"| COMPILE["Supervisor: Final Itinerary Compiler\n(Assign Day Slots, Order Geospatially,\nAttach Provenance & Warnings)"]
    COMPILE --> PERSIST[("Persist to PostgreSQL\nitinerary_days, items, budget_estimates,\nagent_execution_records")]
    PERSIST --> DONE([Emit run_completed via SSE\nReturn Final Itinerary])

    classDef deterministic fill:#203C34,color:#F5F2EB,stroke:#182E28,stroke-width:2px;
    classDef gate fill:#D98C58,color:#252A28,stroke:#B86A36,stroke-width:2px;
    class BUD deterministic;
    class CHECK gate;
```

---

## 4.3 Agent Specifications

| # | Agent Name | Core Responsibility | Key Inputs (from State) | Key Outputs (Written to State) | Dependencies | Execution Mode |
| :- | :--- | :--- | :--- | :--- | :--- | :--- |
| **0** | **Supervisor Agent** *(Orchestrator)* | Coordinates lifecycle, tracks retries/iterations, emits SSE progress events, handles graceful degradation, and compiles final day-wise schedule. | `trip_id`, `run_id`, all node statuses, `budget_report`, `optimization_iteration` | `current_stage`, `errors`, `warnings`, `final_itinerary`, `run_status` | All agents | Sequential (Entry, Routing, Exit) |
| **1** | **Trip Requirement Agent** | Validates and normalizes user constraints, derives daily budget target, number of nights, traveler multipliers, and explicit hard constraints (e.g., vegetarian/halal/wheelchair-friendly). | `raw_requirements` | `normalized_requirements` (nights, daily target, hard/soft constraints) | None | Sequential |
| **2** | **Destination Research Agent** | Queries `pgvector` RAG corpus first; if `TAVILY_API_KEY` is configured and cache is stale/missing, executes live web search, caches chunks in DB, embeds them, and tags provenance. | `normalized_requirements` | `research_context` (highlights, seasonal notes, local tips, source URLs, `provenance` tags) | Agent 1 | Sequential (provides grounding for fan-out) |
| **3** | **Transportation Agent** | Proposes realistic intercity arrival/departure options (flight/train/bus tiers) and estimated local transit budget/passes matched to traveler count. | `normalized_requirements`, `research_context` | `transport_options` (primary + lower-cost fallback alternatives, unit cost, provenance) | Agents 1, 2 | **Parallel** |
| **4** | **Accommodation Agent** | Proposes hotel/hostel/homestay candidates across budget tiers (`economy`, `mid_range`, `boutique`) in safe, well-connected neighborhoods with per-night cost and room count calculation. | `normalized_requirements`, `research_context` | `accommodation_options` (primary + budget-friendly alternatives, coordinates, provenance) | Agents 1, 2 | **Parallel** |
| **5** | **Food Agent** | Curates breakfast/lunch/dinner suggestions strictly honoring dietary rules (`veg`, `vegan`, `halal`, `gluten_free`, etc.) and pacing. | `normalized_requirements`, `research_context` | `food_options` (per-day dining slots, cuisine, cost tier, dietary tags, alternatives) | Agents 1, 2 | **Parallel** |
| **6** | **Activity Agent** | Selects sights, cultural venues, and experiences grouped loosely by neighborhood/day to avoid zig-zag travel and respect trip pace (`relaxed`, `balanced`, `packed`). | `normalized_requirements`, `research_context` | `activity_options` (duration, indoor/outdoor, cost, coordinates, lower-cost alternatives) | Agents 1, 2 | **Parallel** |
| **7** | **Budget Agent** *(Deterministic Python)* | Pure Python engine (`decimal.Decimal`, **zero LLM dependency**) computing category totals, traveler multipliers, room-night totals, default **`5%` contingency buffer**, **`INR` default currency**, daily averages, per-person split, and exact variance. | `normalized_requirements`, selected `transport`, `accommodation`, `food`, `activity` options | `budget_report` (`total_estimated`, `variance`, `status`, category breakdown, `over_budget_items` ranked by savings) | Agents 3, 4, 5, 6 (or Agent 8) | Deterministic Gate |
| **8** | **Itinerary Optimizer Agent** | Triggered only when `budget_report.status == "over_budget"`. Ranks replaceable high-cost items, swaps selected options with lower-cost alternatives that still satisfy hard constraints, logs every swap (`reason`, `saved_amount`), and avoids sacrificing required items. | `budget_report`, current selections, alternative pools, `swap_history` | Updated selections, appended `swap_history`, incremented `optimization_iteration` | Agent 7 | Conditional Loop (`max 3x`) |

---

## 4.4 Shared State Schema (`TripPlannerState`)

Implemented as a Python `TypedDict` (with Pydantic sub-models for strict validation and reducer annotations for parallel writes):

```python
class TripPlannerState(TypedDict):
    # Identifiers
    run_id: str
    trip_id: str
    user_id: str

    # Constraints
    raw_requirements: dict
    normalized_requirements: NormalizedRequirements | None

    # Grounding Context
    research_context: list[ResearchSnippet]
    provenance_summary: dict[str, int]  # web_researched / rag_seeded / estimated

    # Parallel Agent Candidate Pools (each agent writes to its own key)
    transport_options: list[TransportCandidate]
    accommodation_options: list[AccommodationCandidate]
    food_options: list[FoodCandidate]
    activity_options: list[ActivityCandidate]

    # Active Selection (mutated safely by Budget/Optimizer loop)
    selected_plan: SelectedPlan | None

    # Deterministic Budget & Optimization State
    budget_report: BudgetReport | None
    optimization_iteration: int
    max_optimization_iterations: int  # default: 3
    swap_history: list[OptimizationSwap]

    # Compiled Output
    final_itinerary: CompiledItinerary | None

    # Execution Metadata & Safety
    current_stage: str
    node_statuses: Annotated[dict[str, str], merge_dicts]
    warnings: Annotated[list[str], operator.add]
    errors: Annotated[list[AgentError], operator.add]
```

> **Conflict-free parallel updates:** Each parallel agent (`Transport`, `Accommodation`, `Food`, `Activity`) writes to its own disjoint key (`transport_options`, `accommodation_options`, etc.), while `node_statuses`, `warnings`, and `errors` use explicit LangGraph reducer functions. This eliminates race conditions during fan-out/fan-in.

---

## 4.5 Execution Model, Reliability & Recovery (MVP — No Redis/Celery)

The MVP runs agent graphs inside **FastAPI background execution (`asyncio.create_task` / `BackgroundTasks`) backed by PostgreSQL persistence** (`agent_runs` + `agent_execution_records`). Redis/Celery are intentionally omitted until multi-worker horizontal scaling is actually required.

- **Agent Run Lifecycle:** `queued` → `running` → terminal (`completed` | `failed` | `cancelled`). Every transition updates `agent_runs` immediately in PostgreSQL.
- **Persistent Execution Records & SSE Replay:** Each node event writes a row to `agent_execution_records` with a monotonically increasing `event_seq` (`BIGINT` / integer per run). If a client refreshes or reconnects mid-run, the SSE endpoint replays rows with `event_seq > last_event_id` before streaming new events.
- **Cancellation Limitations (Cooperative):** Calling `POST /api/v1/agent-runs/{run_id}/cancel` sets `agent_runs.status = 'cancelled'` (or a `cancel_requested` flag) in PostgreSQL. The Supervisor checks this flag **before each node transition** and aborts cleanly. *Limitation:* An in-flight third-party LLM HTTP request cannot be forcefully killed mid-stream on the remote server; it finishes or hits its request timeout and its output is discarded.
- **Recovery After Backend Restart:** Because tasks run in-process, a process crash leaves in-flight runs stuck in `running`. On FastAPI lifespan startup, a cleanup routine marks any `agent_runs` still in `queued`/`running` from a previous boot as `failed` with `error_message = "Server restarted during execution. Please retry."`.

### Failure Handling & Retry Matrix

| Failure Scenario | Handling Strategy | Retry Policy | User-Facing Behavior |
| :--- | :--- | :--- | :--- |
| **LLM Rate Limit (`429`), Timeout, or Provider Unavailable** | Execute configured fallback chain in strict order: **`Groq → Gemini → OpenRouter → NVIDIA NIM`** (skipping unconfigured providers). Apply exponential backoff with jitter (`1s → 2s → 4s`) for transient errors before advancing. | Max 1 retry per transient error, then advance to next provider. | SSE emits `node_retrying` naming the fallback provider used; persists `provider_used` in `agent_execution_records`. If all providers fail, emit `run_failed` honestly. |
| **Malformed LLM JSON Output** | Structured-output validation via Pydantic. If parsing fails, re-prompt once with exact validation error message. | Max 1 repair attempt. | If still invalid, fall back to deterministic template from RAG records and attach warning. |
| **Tavily Web Search Failure / Quota Exhausted** | Catch HTTP error/quota; skip live search cleanly. | 1 retry for transient 5xx only (no retry on 401/402/429 quota). | Fall back to `pgvector` seeded knowledge; tag items `rag_seeded` and emit warning. |
| **Single Parallel Agent Fails** | Isolate failure so other 3 domain agents still complete. | Standard node retry above. | Populate minimal fallback placeholder flagged for user edit + clear warning banner. |
| **Budget Still Exceeded After 3 Iterations** | Exit conditional loop cleanly instead of hanging. | Stop at `max_optimization_iterations = 3`. | Return *best achievable plan* with exact shortfall banner (e.g., *"Lowest feasible estimate exceeds budget by ₹4,200"*). |
| **Server Restart / Orphaned Run** | Startup lifespan marks stale `running` jobs as `failed`. | Manual retry button creates a new `agent_run_id`. | User sees restart reason and retries without losing trip inputs. |

---

## 4.6 Final Itinerary Compilation Rules
Before persisting to PostgreSQL and returning to the UI, the Supervisor executes these deterministic post-processing steps:
1. **Day Assignment:** Distributes activities across `day_1 .. day_N` respecting arrival/departure windows (lighter Day 1 and final day).
2. **Time-Slot Ordering:** Assigns realistic non-overlapping slots (`morning`, `lunch`, `afternoon`, `evening`, `dinner`) with default buffer gaps.
3. **Dietary Verification:** Double-checks food items against `normalized_requirements.dietary_preferences`; drops/flags mismatches.
4. **Geocoding Attachment:** Looks up cached coordinates in PostgreSQL; skips external calls if already cached (respects Photon/Nominatim limits).
5. **Final Budget Reconciliation:** Calls `budget_engine.py` one final time so the persisted `budget_estimates` table **exact-matches** the sum of `itinerary_items`.
