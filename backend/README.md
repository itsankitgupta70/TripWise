# TripWise AI — Backend (`backend/`)

FastAPI + SQLAlchemy 2.0 + Alembic + **local PostgreSQL (`pgvector`)** foundation for **TripWise AI** (Phase 05).

> **Note:** Docker is no longer used for local development. Connect directly to your locally installed PostgreSQL 16+ server with the `pgvector` extension enabled.

## Windows Local Setup

### 1. Create & activate virtual environment
```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

### 2. Install dependencies
```powershell
pip install --upgrade pip
pip install -r requirements.txt
```

### 3. Configure local PostgreSQL + `pgvector`
In `psql` or pgAdmin Query Tool (as superuser):
```sql
CREATE USER tripwise WITH PASSWORD 'your_local_password';
CREATE DATABASE tripwise OWNER tripwise;
\c tripwise
CREATE EXTENSION IF NOT EXISTS vector;
```

### 4. Configure environment
```powershell
Copy-Item .env.example .env
```
Edit `backend/.env` and set `DATABASE_URL` and `POSTGRES_PASSWORD` to match your local PostgreSQL user/password. Never commit `.env`.

### 5. Run Alembic migrations (Staged)
From `backend/`:
```powershell
# Stage 1 — all 13 relational tables (works without pgvector):
alembic upgrade 0001_core_schema

# Optional rollback + re-apply verification on a fresh DB:
alembic downgrade base
alembic upgrade 0001_core_schema

# Stage 2 — run ONLY after pgvector is installed on PostgreSQL:
# alembic upgrade 0002_enable_pgvector
```

### 6. Start FastAPI server
```powershell
uvicorn app.main:app --reload --port 8000
```
- Liveness: `http://localhost:8000/api/v1/health`
- Readiness (PostgreSQL + `pgvector`): `http://localhost:8000/api/v1/health/ready`
- Swagger UI (dev only): `http://localhost:8000/docs`

### 7. Run Pytest & Ruff
```powershell
pytest -v
ruff check app tests alembic
```

## Troubleshooting
- **`extension "vector" is not available`:** Install the `pgvector` extension matching your local PostgreSQL major version (e.g. PG 16) and run `CREATE EXTENSION IF NOT EXISTS vector;` inside the `tripwise` database.
- **`connection refused` on port `5432`:** Make sure the Windows PostgreSQL service (`postgresql-x64-16` or similar) is running in `services.msc`, or update `POSTGRES_PORT` and `DATABASE_URL` in `backend/.env`.
- **PowerShell script execution blocked for `.venv`:** Run `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` once in PowerShell.
