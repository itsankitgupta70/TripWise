"""Pydantic v2 response schemas for health and readiness endpoints."""

from pydantic import BaseModel


class HealthResponse(BaseModel):
    status: str
    app: str
    environment: str
    default_currency: str
    default_contingency_percent: int
    embedding_model: str
    embedding_dim: int
    llm_provider_order: list[str]


class ReadinessResponse(BaseModel):
    status: str
    database: str
    pgvector: str
