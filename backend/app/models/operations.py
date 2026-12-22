"""BudgetEstimate, AgentRun, AgentExecutionRecord, and RAG Research ORM models."""

from datetime import datetime
from decimal import Decimal
from uuid import UUID

from pgvector.sqlalchemy import Vector
from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, JSONBType, UUIDPrimaryKeyMixin, utcnow


class BudgetEstimate(Base, UUIDPrimaryKeyMixin):
    __tablename__ = "budget_estimates"
    __table_args__ = (
        UniqueConstraint("trip_id", "version", name="uq_budget_estimates_trip_version"),
        CheckConstraint("version >= 1", name="ck_budget_version_positive"),
        CheckConstraint(
            "status IN ('within_budget', 'over_budget')",
            name="ck_budget_status",
        ),
        Index("ix_budget_estimates_trip_version_desc", "trip_id", "version"),
    )

    trip_id: Mapped[UUID] = mapped_column(
        ForeignKey("trips.id", ondelete="CASCADE"), nullable=False
    )
    agent_run_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("agent_runs.id", ondelete="SET NULL"), nullable=True
    )
    currency: Mapped[str] = mapped_column(String(3), default="INR", nullable=False)
    target_budget: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    transport_total: Mapped[Decimal] = mapped_column(Numeric(12, 2), default=Decimal("0.00"), nullable=False)
    accommodation_total: Mapped[Decimal] = mapped_column(Numeric(12, 2), default=Decimal("0.00"), nullable=False)
    food_total: Mapped[Decimal] = mapped_column(Numeric(12, 2), default=Decimal("0.00"), nullable=False)
    activities_total: Mapped[Decimal] = mapped_column(Numeric(12, 2), default=Decimal("0.00"), nullable=False)
    contingency_total: Mapped[Decimal] = mapped_column(Numeric(12, 2), default=Decimal("0.00"), nullable=False)
    grand_total: Mapped[Decimal] = mapped_column(Numeric(12, 2), default=Decimal("0.00"), nullable=False)
    variance: Mapped[Decimal] = mapped_column(Numeric(12, 2), default=Decimal("0.00"), nullable=False)
    per_person_total: Mapped[Decimal] = mapped_column(Numeric(12, 2), default=Decimal("0.00"), nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False)
    version: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    calculated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, nullable=False
    )

    trip: Mapped["Trip"] = relationship(back_populates="budget_estimates")  # type: ignore[name-defined]  # noqa: F821


class AgentRun(Base, UUIDPrimaryKeyMixin):
    __tablename__ = "agent_runs"
    __table_args__ = (
        CheckConstraint(
            "status IN ('queued', 'running', 'completed', 'failed', 'cancelled')",
            name="ck_agent_runs_status",
        ),
        Index("ix_agent_runs_trip_started", "trip_id", "started_at"),
    )

    trip_id: Mapped[UUID] = mapped_column(
        ForeignKey("trips.id", ondelete="CASCADE"), nullable=False
    )
    status: Mapped[str] = mapped_column(String(20), default="queued", nullable=False)
    optimization_iterations: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    swap_history: Mapped[list[dict]] = mapped_column(JSONBType, default=list, nullable=False)
    warnings: Mapped[list[str]] = mapped_column(JSONBType, default=list, nullable=False)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    started_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, nullable=False
    )
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    trip: Mapped["Trip"] = relationship(back_populates="agent_runs")  # type: ignore[name-defined]  # noqa: F821
    records: Mapped[list["AgentExecutionRecord"]] = relationship(
        back_populates="agent_run", cascade="all, delete-orphan"
    )


class AgentExecutionRecord(Base, UUIDPrimaryKeyMixin):
    __tablename__ = "agent_execution_records"
    __table_args__ = (
        UniqueConstraint("agent_run_id", "event_seq", name="uq_agent_records_run_seq"),
        CheckConstraint(
            "status IN ('started', 'retrying', 'completed', 'failed', 'skipped')",
            name="ck_agent_records_status",
        ),
    )

    agent_run_id: Mapped[UUID] = mapped_column(
        ForeignKey("agent_runs.id", ondelete="CASCADE"), nullable=False
    )
    event_seq: Mapped[int] = mapped_column(Integer, nullable=False)
    agent_name: Mapped[str] = mapped_column(String(64), nullable=False)
    attempt_number: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False)
    duration_ms: Mapped[int | None] = mapped_column(Integer, nullable=True)
    input_summary: Mapped[dict | None] = mapped_column(JSONBType, nullable=True)
    output_summary: Mapped[dict | None] = mapped_column(JSONBType, nullable=True)
    error_detail: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, nullable=False
    )

    agent_run: Mapped[AgentRun] = relationship(back_populates="records")


class ResearchDocument(Base, UUIDPrimaryKeyMixin):
    __tablename__ = "research_documents"
    __table_args__ = (
        CheckConstraint(
            "source_type IN ('rag_seeded', 'web_researched')",
            name="ck_research_docs_source_type",
        ),
        Index("ix_research_docs_dest_type", "destination_id", "source_type"),
    )

    destination_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("destinations.id", ondelete="SET NULL"), nullable=True
    )
    title: Mapped[str] = mapped_column(String(220), nullable=False)
    source_type: Mapped[str] = mapped_column(String(24), nullable=False)
    source_url: Mapped[str | None] = mapped_column(Text, nullable=True)
    content_hash: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    fetched_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, nullable=False
    )
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    destination: Mapped["Destination | None"] = relationship(  # type: ignore[name-defined]  # noqa: F821
        back_populates="research_documents"
    )
    chunks: Mapped[list["ResearchDocumentChunk"]] = relationship(
        back_populates="document", cascade="all, delete-orphan"
    )


class ResearchDocumentChunk(Base, UUIDPrimaryKeyMixin):
    """Stores 768-dim pgvector embeddings (approved Ollama nomic-embed-text)."""

    __tablename__ = "research_document_chunks"
    __table_args__ = (
        UniqueConstraint("document_id", "chunk_index", name="uq_doc_chunks_doc_idx"),
        CheckConstraint("embedding_dim = 768", name="ck_chunk_embedding_dim_768"),
        Index(
            "ix_research_chunks_embedding_hnsw",
            "embedding",
            postgresql_using="hnsw",
            postgresql_with={"m": 16, "ef_construction": 64},
            postgresql_ops={"embedding": "vector_cosine_ops"},
        ),
    )

    document_id: Mapped[UUID] = mapped_column(
        ForeignKey("research_documents.id", ondelete="CASCADE"), nullable=False
    )
    chunk_index: Mapped[int] = mapped_column(Integer, nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    metadata_json: Mapped[dict] = mapped_column("metadata", JSONBType, default=dict, nullable=False)
    embedding: Mapped[list[float]] = mapped_column(Vector(768), nullable=False)
    embedding_model: Mapped[str] = mapped_column(
        String(120), default="nomic-embed-text", nullable=False
    )
    embedding_dim: Mapped[int] = mapped_column(Integer, default=768, nullable=False)

    document: Mapped[ResearchDocument] = relationship(back_populates="chunks")
