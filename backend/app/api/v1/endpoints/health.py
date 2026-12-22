"""Basic health and PostgreSQL readiness (with optional pgvector status) endpoints."""

import logging

from fastapi import APIRouter, Response, status
from sqlalchemy.exc import SQLAlchemyError

from app.core.config import get_settings
from app.db.init_db import check_database_ready
from app.db.session import engine
from app.schemas.health import HealthResponse, ReadinessResponse

router = APIRouter(tags=["health"])
logger = logging.getLogger("tripwise.health")


@router.get("/health", response_model=HealthResponse, status_code=status.HTTP_200_OK)
def get_health() -> HealthResponse:
    """Basic application liveness endpoint (never exposes secrets)."""
    settings = get_settings()
    return HealthResponse(
        status="ok",
        app=settings.app_name,
        environment=settings.app_env,
        default_currency=settings.default_currency,
        default_contingency_percent=settings.default_contingency_percent,
        embedding_model=settings.embedding_model,
        embedding_dim=settings.embedding_dim,
        llm_provider_order=settings.provider_priority_list,
    )


@router.get("/health/ready", response_model=ReadinessResponse)
def get_readiness(response: Response) -> ReadinessResponse:
    """Checks PostgreSQL readiness independently from optional pgvector capability."""
    try:
        checks = check_database_ready(engine)
    except SQLAlchemyError as exc:
        logger.warning("Readiness check failed: %s", type(exc).__name__)
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
        return ReadinessResponse(
            status="not_ready",
            database="unavailable",
            pgvector="unknown",
        )

    db_ok = checks["database"]
    vec_ok = checks["pgvector"]
    if not db_ok:
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
        return ReadinessResponse(
            status="not_ready",
            database="unavailable",
            pgvector="unknown",
        )

    return ReadinessResponse(
        status="ready",
        database="ok",
        pgvector="ok" if vec_ok else "unavailable",
    )
