# TripWise AI — API Specification (`/api/v1`)

> **Scope:** Covers **Part 6 (API Contracts)**. All request/response bodies use JSON (`application/json`) unless noted as SSE (`text/event-stream`). Every monetary field is serialized as a decimal string (e.g., `"12450.00"`) or validated `Decimal` to prevent floating-point drift.

### Common Conventions
- **Base URL:** `/api/v1`
- **Auth Header:** `Authorization: Bearer <access_token>` (where Auth = `Required`). Refresh tokens travel in an `HttpOnly`, `SameSite=Lax` cookie.
- **Error Envelope:**
```json
{
  "error": {
    "code": "VALIDATION_ERROR",
    "message": "end_date must be on or after start_date",
    "details": []
  }
}
```
- **Standard Status Codes:** `200 OK`, `201 Created`, `204 No Content`, `400 Bad Request`, `401 Unauthorized`, `403 Forbidden`, `404 Not Found`, `409 Conflict`, `422 Unprocessable Entity`, `429 Too Many Requests`, `500 Internal Server Error`.

---

## 6.1 Health & System

| Method | URL | Auth | Request | Response (`200`) |
| :--- | :--- | :--- | :--- | :--- |
| `GET` | `/health` | Public | — | `{ "status": "ok", "database": "ok", "pgvector": "ok", "llm_primary": "groq", "llm_fallbacks_configured": ["gemini","openrouter"], "embedding_model": "nomic-embed-text", "embedding_dim": 768, "web_search_enabled": true }` |

---

## 6.2 Authentication

| Method | URL | Auth | Request Body | Response |
| :--- | :--- | :--- | :--- | :--- |
| `POST` | `/auth/register` | Public | `{ "email": str, "password": str (min 8), "full_name": str }` | `201`: `{ "user": UserSummary, "access_token": str, "token_type": "bearer" }` (+ sets refresh cookie) |
| `POST` | `/auth/login` | Public | `{ "email": str, "password": str }` | `200`: `{ "user": UserSummary, "access_token": str, "token_type": "bearer" }` (+ sets refresh cookie) |
| `POST` | `/auth/refresh` | Cookie | — (`refresh_token` HttpOnly cookie) | `200`: `{ "access_token": str, "token_type": "bearer" }` |
| `POST` | `/auth/logout` | Required | — | `204 No Content` (revokes refresh token & clears cookie) |

---

## 6.3 User Management

| Method | URL | Auth | Request Body | Response |
| :--- | :--- | :--- | :--- | :--- |
| `GET` | `/users/me` | Required | — | `200`: `{ "id": uuid, "email": str, "full_name": str, "role": str, "created_at": datetime }` |
| `PATCH` | `/users/me` | Required | `{ "full_name"?: str }` | `200`: Updated `UserSummary` |
| `GET` | `/users/me/preferences` | Required | — | `200`: `{ "home_city": str\|null, "default_currency": "INR", "default_pace": "balanced", "dietary_preferences": str[], "interests": str[] }` |
| `PUT` | `/users/me/preferences` | Required | `{ "home_city"?: str, "default_currency": char3, "default_pace": enum, "dietary_preferences": str[], "interests": str[] }` | `200`: Updated preferences object |
| `DELETE` | `/users/me` | Required | `{ "confirm_password": str }` | `204 No Content` |

---

## 6.4 Trip Management

| Method | URL | Auth | Request Body / Query | Response |
| :--- | :--- | :--- | :--- | :--- |
| `GET` | `/trips` | Required | Query: `status?`, `search?`, `limit=20`, `offset=0` | `200`: `{ "items": TripSummary[], "total": int }` |
| `POST` | `/trips` | Required | `{ "title"?: str, "origin_city": str, "destination_id"?: uuid, "destination_name": str, "start_date": date, "end_date": date, "traveler_count": int (>=1), "travelers"?: TravelerInput[], "total_budget": decimal (>0), "currency": char3, "pace": "relaxed"\|"balanced"\|"packed", "dietary_preferences": str[], "interests": str[] }` *(MVP: one primary destination per trip)* | `201`: `TripDetail` (`status: "draft"`) |
| `GET` | `/trips/{trip_id}` | Required (Owner) | — | `200`: `TripDetail` (includes `travelers`, `days[].items[]`, `latest_budget`, `latest_agent_run`) |
| `PATCH` | `/trips/{trip_id}` | Required (Owner) | Partial update of `title`, `start_date`, `end_date`, `total_budget`, `pace`, `status`, `dietary_preferences`, `interests` | `200`: Updated `TripSummary` |
| `POST` | `/trips/{trip_id}/duplicate` | Required (Owner) | — | `201`: Cloned `TripDetail` (`status: "draft"`) |
| `DELETE` | `/trips/{trip_id}` | Required (Owner) | — | `204 No Content` |

---

## 6.5 Destination Research & RAG

| Method | URL | Auth | Request Body / Query | Response |
| :--- | :--- | :--- | :--- | :--- |
| `GET` | `/destinations` | Public | Query: `featured?`, `country?`, `search?`, `limit=20` | `200`: `{ "items": DestinationCard[], "total": int }` |
| `GET` | `/destinations/{slug}` | Public | — | `200`: `DestinationDetail` (includes highlights, budget range, seeded guide snippets, image attribution) |
| `POST` | `/destinations/search` | Public | `{ "query": str, "destination_id"?: uuid, "top_k": int (1..12, default 5) }` | `200`: `{ "query": str, "results": [{ "chunk_id": uuid, "destination_slug": str, "title": str, "snippet": str, "source_type": "rag_seeded"\|"web_researched", "source_url": str\|null, "similarity_score": float }] }` |
| `GET` | `/geocode/search` | Required | Query: `q` (min 3 chars), `limit=5` | `200`: `{ "results": [{ "display_name": str, "latitude": float, "longitude": float, "cached": bool }] }` *(server-throttled Photon/Nominatim adapter with DB cache)* |

---

## 6.6 Multi-Agent Execution (LangGraph + SSE)

| Method | URL | Auth | Request Body | Response |
| :--- | :--- | :--- | :--- | :--- |
| `POST` | `/trips/{trip_id}/plan` | Required (Owner) | `{ "force_web_refresh"?: bool (default false), "max_optimization_iterations"?: int (1..3, default 3) }` | `202 Accepted`: `{ "agent_run_id": uuid, "trip_id": uuid, "status": "queued", "stream_url": "/api/v1/agent-runs/{id}/stream" }` |
| `GET` | `/agent-runs/{run_id}` | Required (Owner) | — | `200`: `{ "id": uuid, "trip_id": uuid, "status": str, "optimization_iterations": int, "swap_history": OptimizationSwap[], "warnings": str[], "error_message": str\|null, "records": ExecutionRecord[], "started_at": datetime, "completed_at": datetime\|null }` |
| `GET` | `/agent-runs/{run_id}/stream` | Required (Owner) | — *(supports `Last-Event-ID` header or `?after_seq=<int>` for replay)* | `200 text/event-stream`: Authenticated `fetch()` stream (see rules below) |
| `POST` | `/agent-runs/{run_id}/cancel` | Required (Owner) | — | `200`: `{ "id": uuid, "status": "cancelled" }` *(cooperative flag checked between nodes)* |

### SSE Protocol, Auth & Reconnection Rules
- **Transport:** Client uses **`fetch()` with `Authorization: Bearer <access_token>`** + `ReadableStream`/`TextDecoder` (not native `EventSource`, which cannot set custom `Authorization` headers).
- **Framing & Heartbeat:** Each frame includes `id: <event_seq>`, `event: <type>`, and `data: <json>`. Server emits `: keep-alive\n\n` every **15 seconds**.
- **Reconnection:** On drop, client retries up to 3 times with backoff sending `Last-Event-ID: <last_seq>`. Server replays persisted `agent_execution_records` with `event_seq > last_seq` before streaming live events.
- **Termination:** Stream closes cleanly immediately after emitting `run_completed`, `run_failed`, or `run_cancelled`.
- **Auth Refresh:** On `401`, client invokes `POST /api/v1/auth/refresh` once and reopens the stream with the new access token.

### SSE Event Examples
```text
id: 1
event: node_started
data: {"agent": "destination_research", "attempt": 1, "timestamp": "2026-12-21T10:00:02Z"}

id: 2
event: node_completed
data: {"agent": "accommodation", "duration_ms": 1420, "provenance": "rag_seeded", "summary": "3 stay candidates selected"}

id: 3
event: budget_evaluated
data: {"iteration": 0, "target": "35000.00", "grand_total": "41200.00", "variance": "-6200.00", "status": "over_budget"}

id: 4
event: optimization_started
data: {"iteration": 1, "max_iterations": 3, "reason": "Exceeds budget by 6200.00"}

id: 5
event: run_completed
data: {"agent_run_id": "...", "trip_id": "...", "budget_status": "within_budget", "warnings": []}
```

---

## 6.7 Itinerary Management

| Method | URL | Auth | Request Body | Response |
| :--- | :--- | :--- | :--- | :--- |
| `POST` | `/trips/{trip_id}/days/{day_id}/items` | Required (Owner) | `{ "category": enum, "title": str, "description"?: str, "start_time"?: time, "duration_minutes"?: int, "location_name"?: str, "latitude"?: float, "longitude"?: float, "unit_cost": decimal, "quantity": int (>=1), "cost_tier"?: enum }` | `201`: `{ "item": ItineraryItem, "budget": BudgetEstimate }` *(recalculates budget deterministically)* |
| `PATCH` | `/trips/{trip_id}/items/{item_id}` | Required (Owner) | Partial update (including `day_id`, `sort_order`, `is_locked`, `unit_cost`, `quantity`, `start_time`, `title`, `description`) | `200`: `{ "item": ItineraryItem, "budget": BudgetEstimate }` |
| `DELETE` | `/trips/{trip_id}/items/{item_id}` | Required (Owner) | — | `200`: `{ "deleted_id": uuid, "budget": BudgetEstimate }` |
| `POST` | `/trips/{trip_id}/days/{day_id}/reorder` | Required (Owner) | `{ "ordered_item_ids": uuid[] }` | `200`: `{ "day_id": uuid, "items": ItineraryItem[] }` |

---

## 6.8 Budget Calculations & Re-Optimization

| Method | URL | Auth | Request Body | Response |
| :--- | :--- | :--- | :--- | :--- |
| `GET` | `/trips/{trip_id}/budget` | Required (Owner) | Query: `include_history=false` | `200`: `{ "latest": BudgetEstimate, "by_day": DayBudgetBreakdown[], "by_category": CategoryBreakdown[], "history"?: BudgetEstimate[] }` |
| `POST` | `/trips/{trip_id}/budget/recalculate` | Required (Owner) | `{ "target_budget"?: decimal, "contingency_percent"?: decimal (0..25, default 5) }` | `200`: New versioned `BudgetEstimate` computed by pure Python `Decimal` engine |
| `POST` | `/trips/{trip_id}/optimize` | Required (Owner) | `{ "target_budget": decimal (>0), "respect_locked_items": bool (default true), "max_iterations": int (1..3, default 3) }` | `202 Accepted`: `{ "agent_run_id": uuid, "status": "queued", "stream_url": "/api/v1/agent-runs/{id}/stream" }` |

### Consistency Check
- Every endpoint aligns with tables defined in [DATABASE_DESIGN.md](file:///c:/Users/ankit/Desktop/college%20projects/miniproject%20new/docs/architecture/DATABASE_DESIGN.md).
- Every agent name matches [AGENT_WORKFLOW.md](file:///c:/Users/ankit/Desktop/college%20projects/miniproject%20new/docs/architecture/AGENT_WORKFLOW.md).
- Every frontend page dependency in [PROJECT_BLUEPRINT.md](file:///c:/Users/ankit/Desktop/college%20projects/miniproject%20new/docs/architecture/PROJECT_BLUEPRINT.md) maps to an explicit endpoint above.
