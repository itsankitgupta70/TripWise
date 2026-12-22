"""Database connectivity and pgvector readiness helpers."""

from sqlalchemy import text
from sqlalchemy.engine import Engine


def check_database_ready(target_engine: Engine) -> dict[str, bool]:
    """Verify PostgreSQL connectivity and pgvector extension availability."""
    result = {"database": False, "pgvector": False}
    with target_engine.connect() as conn:
        conn.execute(text("SELECT 1"))
        result["database"] = True
        ext = conn.execute(
            text("SELECT 1 FROM pg_extension WHERE extname = 'vector'")
        ).scalar()
        result["pgvector"] = bool(ext)
    return result
