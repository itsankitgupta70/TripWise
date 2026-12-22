# TripWise AI

**AI Powered Trip Planner: A Multi-Agentic AI Based Intelligent Travel Planning Web Application**

B.Tech CSE 4th Year Major Project (2026–2027) — Department of Computer Science & Engineering, Maa Pateshwari Devi, Rajkiya Engineering College, Gonda, U.P. (Dr. A.P.J. Abdul Kalam Technical University, Lucknow).

- **Project Guide:** Dr. C.L.P. Gupta (Associate Professor & Head)
- **Team:** Aman Kumar Dubey (`231214010007`), Ankit Gupta (`231214010012`), Rishabh Singh Rathore (`231214010052`), Nitish Kumar (`231214010040`)

---

## Architecture Overview

| Layer | Stack |
| :--- | :--- |
| **Frontend (`frontend/`)** | Next.js (App Router), React 19, TypeScript, Tailwind CSS v4, shadcn/ui, Motion, React Hook Form, Zod, Lucide icons, self-hosted `@fontsource` fonts |
| **Backend (`backend/`)** | Python 3.11+, FastAPI, Pydantic v2, SQLAlchemy 2.0 (sync), Alembic, `psycopg` v3, Pytest, Ruff |
| **Database** | **Local PostgreSQL 16+** with **`pgvector`** extension (`vector(768)`) |
| **AI & RAG *(Upcoming Phases)*** | LangGraph multi-agent orchestration (`Groq → Gemini → OpenRouter → NVIDIA NIM`), Ollama `nomic-embed-text` (`768` dims), optional Tavily web search |

**Defaults locked:** Currency `INR` · Contingency buffer `5%` · Single primary destination per trip (MVP).  
**Out of Scope (per synopsis):** Direct merchant ticket/hotel payments and live physical GPS tracking.

---

## Prerequisites (Local Setup — No Docker Required)

Install these on your machine before cloning:
1. **Git**
2. **Node.js 20+** (includes `npm`)
3. **Python 3.11+** (with `pip` and `venv`)
4. **PostgreSQL 16+** installed locally with the **`pgvector`** extension enabled
5. *(Optional for upcoming AI/RAG phases)* **Ollama** with `nomic-embed-text` pulled (`ollama pull nomic-embed-text`)

---

## Quick Setup for Teammates

### 1. Clone the repository
```powershell
git clone <your-repo-url>
cd "miniproject new"
```

### 2. Set up local PostgreSQL + `pgvector`
Open `psql` (or pgAdmin Query Tool) as a PostgreSQL superuser and create the database, user, and extension:

```sql
CREATE USER tripwise WITH PASSWORD 'your_local_password';
CREATE DATABASE tripwise OWNER tripwise;
\c tripwise
CREATE EXTENSION IF NOT EXISTS vector;
```

> **Tip:** Verify `pgvector` is installed:
> ```sql
> SELECT extname, extversion FROM pg_extension WHERE extname = 'vector';
> ```
> If `vector` is not available yet, install `pgvector` for your PostgreSQL version on Windows (via EDB Stack Builder / prebuilt `pgvector` release matching your PG major version) or on Linux (`sudo apt install postgresql-16-pgvector`).

### 3. Set up the Backend (`backend/`)
```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install --upgrade pip
pip install -r requirements.txt
Copy-Item .env.example .env
```

Open `backend/.env` and update **`DATABASE_URL`** and **`POSTGRES_PASSWORD`** with the local password you chose above:
```env
DATABASE_URL=postgresql+psycopg://tripwise:your_local_password@localhost:5432/tripwise
```
> **Never commit `backend/.env` or real API keys.**

Run database migrations and verify:
```powershell
alembic upgrade head
pytest -v
ruff check app tests alembic
uvicorn app.main:app --reload --port 8000
```
Check in your browser:
- Liveness: `http://localhost:8000/api/v1/health`
- Readiness (PostgreSQL + `pgvector`): `http://localhost:8000/api/v1/health/ready`
- Swagger API Docs (dev): `http://localhost:8000/docs`

### 4. Set up the Frontend (`frontend/`)
Open a **second terminal**:
```powershell
cd frontend
npm install
Copy-Item .env.example .env.local
npm run dev
```
Open `http://localhost:3000`.

Quality checks:
```powershell
npx tsc --noEmit
npm run lint
npm run build
```

---

## Repository Structure

```text
miniproject new/
├── frontend/                  # Next.js App Router frontend (Phase 03–04 complete)
├── backend/                   # FastAPI + SQLAlchemy 2.0 + Alembic backend (Phase 05 complete)
├── docs/
│   ├── architecture/          # Blueprint, System, Agents, DB, API, Roadmap, Frontend docs
│   ├── design/                # DESIGN_SYSTEM.md, specs, and HTML mockup gallery
│   ├── phase-04-evidence/     # Landing page verification screenshots
│   ├── IMPLEMENTATION_TRACKER.md
│   └── RECREATION_GUIDE.md
├── .gitignore
└── README.md
```

---

## Current Project Status
- **Phase 01 / 01.1 / 01.2:** Architecture, corrections & locked decisions ✅
- **Phase 02 / 02.1 / 02.2:** Visual Identity, Design System & WebP mockup gallery ✅
- **Phase 03 / 03.1:** Frontend foundation, offline `@fontsource` fonts & ESLint 9 fix ✅
- **Phase 04 / 04.1:** Public landing page & `SectionReveal` hash-navigation fix ✅
- **Phase 05:** Backend core, SQLAlchemy 2.0 models (13 tables), `Vector(768)` migration & health endpoints ✅ *(now using local PostgreSQL + `pgvector` instead of Docker)*

See [docs/IMPLEMENTATION_TRACKER.md](docs/IMPLEMENTATION_TRACKER.md) for the live checklist and [docs/RECREATION_GUIDE.md](docs/RECREATION_GUIDE.md) for phase-wise recreation notes.

---

## Team Collaboration Rules
- Never commit `.env`, `.env.local`, API keys, `.venv/`, `node_modules/`, or `.next/`.
- Create a feature branch for your work (`git checkout -b feat/your-feature`) and open a Pull Request before merging to `main`.
- Always run `alembic upgrade head` after pulling changes that add migrations.
- Run `pytest -v` (backend) and `npm run lint` + `npx tsc --noEmit` (frontend) before pushing.
