# TripWise AI — Database Design (PostgreSQL 16 + pgvector)

> **Scope:** Covers **Part 5 (Database Design)** — normalized relational schema, `pgvector` embedding strategy, indexes, constraints, and ER diagram.

---

## 5.1 Entity-Relationship Diagram

```mermaid
erDiagram
    USERS ||--o| USER_PREFERENCES : "has default"
    USERS ||--o{ TRIPS : "owns"
    USERS ||--o{ REFRESH_TOKENS : "holds"

    DESTINATIONS ||--o{ TRIPS : "primary target"
    DESTINATIONS ||--o{ RESEARCH_DOCUMENTS : "has guides"

    TRIPS ||--o{ TRAVELERS : "includes"
    TRIPS ||--o{ ITINERARY_DAYS : "scheduled into"
    TRIPS ||--o{ BUDGET_ESTIMATES : "tracked by"
    TRIPS ||--o{ AGENT_RUNS : "planned via"

    ITINERARY_DAYS ||--o{ ITINERARY_ITEMS : "contains"
    AGENT_RUNS ||--o{ AGENT_EXECUTION_RECORDS : "logs steps"
    RESEARCH_DOCUMENTS ||--o{ RESEARCH_DOCUMENT_CHUNKS : "split into"

    USERS {
        uuid id PK
        varchar email UK
        varchar password_hash
        varchar full_name
        varchar role
        boolean is_active
        timestamptz created_at
        timestamptz updated_at
    }

    USER_PREFERENCES {
        uuid id PK
        uuid user_id FK,UK
        varchar home_city
        char3 default_currency
        varchar default_pace
        jsonb dietary_preferences
        jsonb interests
        timestamptz updated_at
    }

    REFRESH_TOKENS {
        uuid id PK
        uuid user_id FK
        varchar token_hash UK
        timestamptz expires_at
        timestamptz revoked_at
        timestamptz created_at
    }

    DESTINATIONS {
        uuid id PK
        varchar slug UK
        varchar name
        varchar state_or_region
        varchar country
        text summary
        double latitude
        double longitude
        varchar best_season
        numeric avg_daily_budget_min
        numeric avg_daily_budget_max
        char3 currency
        text image_url
        varchar image_attribution
        boolean is_featured
        timestamptz created_at
    }

    TRIPS {
        uuid id PK
        uuid user_id FK
        uuid destination_id FK "nullable for custom"
        varchar title
        varchar origin_city
        varchar destination_name
        date start_date
        date end_date
        int traveler_count
        numeric total_budget
        char3 currency
        varchar pace
        jsonb dietary_preferences
        jsonb interests
        varchar status "draft|planning|planned|archived"
        timestamptz created_at
        timestamptz updated_at
    }

    TRAVELERS {
        uuid id PK
        uuid trip_id FK
        varchar label
        varchar age_group "adult|child|senior|infant"
        jsonb dietary_notes
        boolean is_primary
    }

    ITINERARY_DAYS {
        uuid id PK
        uuid trip_id FK
        int day_number
        date calendar_date
        varchar theme_title
        text notes
    }

    ITINERARY_ITEMS {
        uuid id PK
        uuid day_id FK
        int sort_order
        varchar category "transport|accommodation|food|activity"
        varchar title
        text description
        time start_time
        int duration_minutes
        varchar location_name
        double latitude
        double longitude
        numeric unit_cost
        int quantity
        numeric total_cost "computed deterministically"
        varchar cost_tier "economy|mid_range|premium"
        varchar provenance "web_researched|rag_seeded|estimated|user_added"
        text source_url
        boolean is_locked
        jsonb metadata
        timestamptz created_at
    }

    BUDGET_ESTIMATES {
        uuid id PK
        uuid trip_id FK
        uuid agent_run_id FK "nullable"
        char3 currency
        numeric target_budget
        numeric transport_total
        numeric accommodation_total
        numeric food_total
        numeric activities_total
        numeric contingency_total
        numeric grand_total
        numeric variance
        numeric per_person_total
        varchar status "within_budget|over_budget"
        int version
        timestamptz calculated_at
    }

    RESEARCH_DOCUMENTS {
        uuid id PK
        uuid destination_id FK "nullable"
        varchar title
        varchar source_type "rag_seeded|web_researched"
        text source_url
        varchar content_hash UK
        timestamptz fetched_at
        timestamptz expires_at "nullable"
    }

    RESEARCH_DOCUMENT_CHUNKS {
        uuid id PK
        uuid document_id FK
        int chunk_index
        text content
        jsonb metadata
        vector embedding "vector(768) — nomic-embed-text"
        varchar embedding_model
        int embedding_dim
    }

    AGENT_RUNS {
        uuid id PK
        uuid trip_id FK
        varchar status "queued|running|completed|failed|cancelled"
        int optimization_iterations
        jsonb swap_history
        jsonb warnings
        text error_message
        timestamptz started_at
        timestamptz completed_at
    }

    AGENT_EXECUTION_RECORDS {
        uuid id PK
        uuid agent_run_id FK
        int event_seq "monotonic per run for SSE replay"
        varchar agent_name
        int attempt_number
        varchar status "started|retrying|completed|failed|skipped"
        int duration_ms
        jsonb input_summary
        jsonb output_summary
        text error_detail
        timestamptz created_at
    }
```

---

## 5.2 Table Design Notes & Constraints

- **Primary Keys:** UUIDv4 (`gen_random_uuid()` via `pgcrypto` or Python `uuid.uuid4`) across all tables so IDs are safe to expose in URLs and never leak record counts.
- **Monetary Precision:** All currency amounts use `NUMERIC(12, 2)` (never `FLOAT`/`DOUBLE`) to preserve exact deterministic `Decimal` arithmetic end-to-end.
- **Timestamps:** All timestamps use `TIMESTAMPTZ` (UTC).
- **Check Constraints:**
  - `trips`: `end_date >= start_date`, `traveler_count >= 1`, `total_budget > 0`.
  - `itinerary_days`: `UNIQUE (trip_id, day_number)` and `day_number >= 1`.
  - `itinerary_items`: `unit_cost >= 0`, `quantity >= 1`, `total_cost >= 0`, valid `category` and `provenance` enums/checks.
  - `budget_estimates`: `version >= 1`, `UNIQUE (trip_id, version)` to preserve full audit history across edits and optimization passes.
- **MVP Single-Destination Scope (Correction 1):** `trips` stores one primary destination (`destination_id` nullable FK + `destination_name` string for custom places). To extend to true multi-city itineraries later without altering existing trips, introduce a `trip_destinations (id, trip_id, destination_id, leg_order, start_date, end_date)` table in a future phase.
- **Cascading Deletes:**
  - Deleting a `trip` cascades to `travelers`, `itinerary_days` (→ `itinerary_items`), `budget_estimates`, and `agent_runs` (→ `agent_execution_records`).
  - Deleting a `destination` uses `ON DELETE SET NULL` on `trips.destination_id` so user itineraries are never destroyed.

---

## 5.3 Indexing Strategy

| Table | Index | Type | Purpose |
| :--- | :--- | :--- | :--- |
| `users` | `email` | UNIQUE B-tree | Fast login lookup & uniqueness enforcement. |
| `refresh_tokens` | `token_hash`, `(user_id, expires_at)` | UNIQUE / B-tree | Fast token validation & cleanup. |
| `destinations` | `slug`, `(is_featured, country)` | UNIQUE / B-tree | Public listing and detail route lookup. |
| `trips` | `(user_id, status, updated_at DESC)` | Composite B-tree | Dashboard & Saved Trips pagination. |
| `itinerary_days` | `(trip_id, day_number)` | UNIQUE B-tree | Fast ordered itinerary loading. |
| `itinerary_items` | `(day_id, sort_order)`, `(category)` | B-tree | Ordered timeline rendering & category rollups. |
| `budget_estimates` | `(trip_id, version DESC)` | Composite B-tree | Instant retrieval of latest budget snapshot. |
| `research_documents` | `content_hash`, `(destination_id, source_type)` | UNIQUE / B-tree | Deduplication of web/RAG docs and cache checks. |
| `research_document_chunks` | `embedding` | **HNSW** (`vector_cosine_ops`) | Fast approximate cosine similarity search (`pgvector`). |
| `agent_runs` | `(trip_id, started_at DESC)` | Composite B-tree | Inspecting latest/historical runs per trip. |
| `agent_execution_records` | `(agent_run_id, event_seq ASC)` | UNIQUE B-tree | Ordered SSE replay via `Last-Event-ID`. |

---

## 5.4 `pgvector` Embedding Strategy (Approved in Phase 01.2)

- **Approved Initial Configuration:**
  - **Provider:** `Ollama` (configurable via `EMBEDDING_PROVIDER` + `OLLAMA_BASE_URL`)
  - **Model:** `nomic-embed-text` (configurable via `EMBEDDING_MODEL`)
  - **Canonical Vector Column:** `embedding vector(768)` (`EMBEDDING_DIM=768`)
- **Validation Rule:** Every row stores `embedding_model` and `embedding_dim`. Application code **must** assert `len(query_vector) == settings.EMBEDDING_DIM` before inserting or executing `<=>` cosine distance queries, preventing silent dimension/model mismatch.

### Alternative Embedding Models Reference
| Embedding Model | Vector Dim | Cost | Local Hardware Needs | Semantic Quality |
| :--- | :-: | :--- | :--- | :--- |
| **`Ollama / nomic-embed-text` *(Approved)*** | **`768`** | Free (local) | ~274 MB model; local Ollama daemon | Very good long-context guide chunk retrieval |
| `sentence-transformers/all-MiniLM-L6-v2` | `384` | Free (local) | ~90 MB download; CPU / 8GB RAM | Good for concise English guides |
| `BAAI/bge-small-en-v1.5` | `384` | Free (local) | ~130 MB download; CPU / 8GB RAM | Strong English retrieval |
| OpenAI `text-embedding-3-small` | `1536` | ~$0.02 / 1M tokens | None (cloud API) | High multilingual & travel nuance |

### Re-Embedding Procedure (When Changing Embedding Models)
1. **Back up** PostgreSQL database (`pg_dump`).
2. Update `.env` (`EMBEDDING_PROVIDER`, `EMBEDDING_MODEL`, `EMBEDDING_DIM`).
3. If the vector dimension changes, create a **new Alembic migration** to: drop the existing HNSW index, `ALTER COLUMN embedding TYPE vector(<new_dim>)` (clearing old vectors), and recreate the HNSW index (`vector_cosine_ops`).
4. Run the idempotent re-embedding CLI script (`python -m app.scripts.reembed_chunks`) to recompute all `research_document_chunks.embedding` values and update `embedding_model` / `embedding_dim` atomically.
5. Run similarity-search smoke tests to verify `len(vector) == EMBEDDING_DIM` and ranked results.

### `pgvector` Operational Rules
- **Extension:** `CREATE EXTENSION IF NOT EXISTS vector;`
- **Query Pattern:** Filter by `destination_id` (when known) and optionally `source_type` before ordering by cosine distance `embedding <=> :query_vector LIMIT :k`.
- **Cache Hygiene:** Web-researched documents set `expires_at = fetched_at + INTERVAL '7 days'` so stale pricing/venue notes are refreshed without burning Tavily credits on every request.
