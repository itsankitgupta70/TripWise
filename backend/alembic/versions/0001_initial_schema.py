"""Initial TripWise AI schema with pgvector(768) support.

Revision ID: 0001_initial_schema
Revises:
Create Date: 2026-12-21
"""

from collections.abc import Sequence

import sqlalchemy as sa
from pgvector.sqlalchemy import Vector
from sqlalchemy.dialects import postgresql

from alembic import op

revision: str = "0001_initial_schema"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    # Enable required PostgreSQL extensions
    op.execute("CREATE EXTENSION IF NOT EXISTS vector")

    op.create_table(
        "users",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("email", sa.String(length=255), nullable=False),
        sa.Column("password_hash", sa.String(length=255), nullable=False),
        sa.Column("full_name", sa.String(length=120), nullable=False),
        sa.Column("role", sa.String(length=32), nullable=False, server_default="user"),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_users_email", "users", ["email"], unique=True)

    op.create_table(
        "user_preferences",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column(
            "user_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("home_city", sa.String(length=120), nullable=True),
        sa.Column("default_currency", sa.String(length=3), nullable=False, server_default="INR"),
        sa.Column("default_pace", sa.String(length=20), nullable=False, server_default="balanced"),
        sa.Column("dietary_preferences", postgresql.JSONB(), nullable=False, server_default="[]"),
        sa.Column("interests", postgresql.JSONB(), nullable=False, server_default="[]"),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("user_id", name="uq_user_preferences_user_id"),
    )

    op.create_table(
        "refresh_tokens",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column(
            "user_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("token_hash", sa.String(length=255), nullable=False, unique=True),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("revoked_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_refresh_tokens_user_id", "refresh_tokens", ["user_id"])

    op.create_table(
        "destinations",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("slug", sa.String(length=120), nullable=False),
        sa.Column("name", sa.String(length=120), nullable=False),
        sa.Column("state_or_region", sa.String(length=120), nullable=False),
        sa.Column("country", sa.String(length=100), nullable=False),
        sa.Column("summary", sa.Text(), nullable=False),
        sa.Column("latitude", sa.Double(), nullable=True),
        sa.Column("longitude", sa.Double(), nullable=True),
        sa.Column("best_season", sa.String(length=120), nullable=True),
        sa.Column("avg_daily_budget_min", sa.Numeric(12, 2), nullable=True),
        sa.Column("avg_daily_budget_max", sa.Numeric(12, 2), nullable=True),
        sa.Column("currency", sa.String(length=3), nullable=False, server_default="INR"),
        sa.Column("image_url", sa.Text(), nullable=True),
        sa.Column("image_attribution", sa.String(length=255), nullable=True),
        sa.Column("is_featured", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_destinations_slug", "destinations", ["slug"], unique=True)
    op.create_index("ix_destinations_featured_country", "destinations", ["is_featured", "country"])

    op.create_table(
        "trips",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column(
            "user_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "destination_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("destinations.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("title", sa.String(length=160), nullable=False),
        sa.Column("origin_city", sa.String(length=120), nullable=False),
        sa.Column("destination_name", sa.String(length=120), nullable=False),
        sa.Column("start_date", sa.Date(), nullable=False),
        sa.Column("end_date", sa.Date(), nullable=False),
        sa.Column("traveler_count", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("total_budget", sa.Numeric(12, 2), nullable=False),
        sa.Column("currency", sa.String(length=3), nullable=False, server_default="INR"),
        sa.Column("pace", sa.String(length=20), nullable=False, server_default="balanced"),
        sa.Column("dietary_preferences", postgresql.JSONB(), nullable=False, server_default="[]"),
        sa.Column("interests", postgresql.JSONB(), nullable=False, server_default="[]"),
        sa.Column("status", sa.String(length=20), nullable=False, server_default="draft"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("end_date >= start_date", name="ck_trips_date_range"),
        sa.CheckConstraint("traveler_count >= 1", name="ck_trips_traveler_count"),
        sa.CheckConstraint("total_budget > 0", name="ck_trips_total_budget_positive"),
        sa.CheckConstraint(
            "status IN ('draft', 'planning', 'planned', 'archived')",
            name="ck_trips_status",
        ),
        sa.CheckConstraint("pace IN ('relaxed', 'balanced', 'packed')", name="ck_trips_pace"),
    )
    op.create_index("ix_trips_user_status_updated", "trips", ["user_id", "status", "updated_at"])

    op.create_table(
        "travelers",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column(
            "trip_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("trips.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("label", sa.String(length=80), nullable=False),
        sa.Column("age_group", sa.String(length=20), nullable=False, server_default="adult"),
        sa.Column("dietary_notes", postgresql.JSONB(), nullable=False, server_default="[]"),
        sa.Column("is_primary", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.CheckConstraint(
            "age_group IN ('adult', 'child', 'senior', 'infant')",
            name="ck_travelers_age_group",
        ),
    )
    op.create_index("ix_travelers_trip_id", "travelers", ["trip_id"])

    op.create_table(
        "itinerary_days",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column(
            "trip_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("trips.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("day_number", sa.Integer(), nullable=False),
        sa.Column("calendar_date", sa.Date(), nullable=True),
        sa.Column("theme_title", sa.String(length=160), nullable=True),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.UniqueConstraint("trip_id", "day_number", name="uq_itinerary_days_trip_day"),
        sa.CheckConstraint("day_number >= 1", name="ck_itinerary_days_positive"),
    )

    op.create_table(
        "itinerary_items",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column(
            "day_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("itinerary_days.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("sort_order", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("category", sa.String(length=24), nullable=False),
        sa.Column("title", sa.String(length=180), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("start_time", sa.Time(), nullable=True),
        sa.Column("duration_minutes", sa.Integer(), nullable=True),
        sa.Column("location_name", sa.String(length=180), nullable=True),
        sa.Column("latitude", sa.Double(), nullable=True),
        sa.Column("longitude", sa.Double(), nullable=True),
        sa.Column("unit_cost", sa.Numeric(12, 2), nullable=False, server_default="0.00"),
        sa.Column("quantity", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("total_cost", sa.Numeric(12, 2), nullable=False, server_default="0.00"),
        sa.Column("cost_tier", sa.String(length=20), nullable=True),
        sa.Column("provenance", sa.String(length=24), nullable=False, server_default="estimated"),
        sa.Column("source_url", sa.Text(), nullable=True),
        sa.Column("is_locked", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("metadata", postgresql.JSONB(), nullable=False, server_default="{}"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("unit_cost >= 0", name="ck_items_unit_cost_nonneg"),
        sa.CheckConstraint("quantity >= 1", name="ck_items_quantity_positive"),
        sa.CheckConstraint("total_cost >= 0", name="ck_items_total_cost_nonneg"),
        sa.CheckConstraint(
            "category IN ('transport', 'accommodation', 'food', 'activity')",
            name="ck_items_category",
        ),
        sa.CheckConstraint(
            "provenance IN ('web_researched', 'rag_seeded', 'estimated', 'user_added')",
            name="ck_items_provenance",
        ),
    )
    op.create_index("ix_itinerary_items_day_order", "itinerary_items", ["day_id", "sort_order"])
    op.create_index("ix_itinerary_items_category", "itinerary_items", ["category"])

    op.create_table(
        "agent_runs",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column(
            "trip_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("trips.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("status", sa.String(length=20), nullable=False, server_default="queued"),
        sa.Column("optimization_iterations", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("swap_history", postgresql.JSONB(), nullable=False, server_default="[]"),
        sa.Column("warnings", postgresql.JSONB(), nullable=False, server_default="[]"),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint(
            "status IN ('queued', 'running', 'completed', 'failed', 'cancelled')",
            name="ck_agent_runs_status",
        ),
    )
    op.create_index("ix_agent_runs_trip_started", "agent_runs", ["trip_id", "started_at"])

    op.create_table(
        "agent_execution_records",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column(
            "agent_run_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("agent_runs.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("event_seq", sa.Integer(), nullable=False),
        sa.Column("agent_name", sa.String(length=64), nullable=False),
        sa.Column("attempt_number", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("status", sa.String(length=20), nullable=False),
        sa.Column("duration_ms", sa.Integer(), nullable=True),
        sa.Column("input_summary", postgresql.JSONB(), nullable=True),
        sa.Column("output_summary", postgresql.JSONB(), nullable=True),
        sa.Column("error_detail", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("agent_run_id", "event_seq", name="uq_agent_records_run_seq"),
        sa.CheckConstraint(
            "status IN ('started', 'retrying', 'completed', 'failed', 'skipped')",
            name="ck_agent_records_status",
        ),
    )

    op.create_table(
        "budget_estimates",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column(
            "trip_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("trips.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "agent_run_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("agent_runs.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("currency", sa.String(length=3), nullable=False, server_default="INR"),
        sa.Column("target_budget", sa.Numeric(12, 2), nullable=False),
        sa.Column("transport_total", sa.Numeric(12, 2), nullable=False, server_default="0.00"),
        sa.Column("accommodation_total", sa.Numeric(12, 2), nullable=False, server_default="0.00"),
        sa.Column("food_total", sa.Numeric(12, 2), nullable=False, server_default="0.00"),
        sa.Column("activities_total", sa.Numeric(12, 2), nullable=False, server_default="0.00"),
        sa.Column("contingency_total", sa.Numeric(12, 2), nullable=False, server_default="0.00"),
        sa.Column("grand_total", sa.Numeric(12, 2), nullable=False, server_default="0.00"),
        sa.Column("variance", sa.Numeric(12, 2), nullable=False, server_default="0.00"),
        sa.Column("per_person_total", sa.Numeric(12, 2), nullable=False, server_default="0.00"),
        sa.Column("status", sa.String(length=20), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("calculated_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("trip_id", "version", name="uq_budget_estimates_trip_version"),
        sa.CheckConstraint("version >= 1", name="ck_budget_version_positive"),
        sa.CheckConstraint(
            "status IN ('within_budget', 'over_budget')",
            name="ck_budget_status",
        ),
    )
    op.create_index("ix_budget_estimates_trip_version_desc", "budget_estimates", ["trip_id", "version"])

    op.create_table(
        "research_documents",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column(
            "destination_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("destinations.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("title", sa.String(length=220), nullable=False),
        sa.Column("source_type", sa.String(length=24), nullable=False),
        sa.Column("source_url", sa.Text(), nullable=True),
        sa.Column("content_hash", sa.String(length=64), nullable=False, unique=True),
        sa.Column("fetched_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint(
            "source_type IN ('rag_seeded', 'web_researched')",
            name="ck_research_docs_source_type",
        ),
    )
    op.create_index("ix_research_docs_dest_type", "research_documents", ["destination_id", "source_type"])

    op.create_table(
        "research_document_chunks",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column(
            "document_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("research_documents.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("chunk_index", sa.Integer(), nullable=False),
        sa.Column("content", sa.Text(), nullable=False),
        sa.Column("metadata", postgresql.JSONB(), nullable=False, server_default="{}"),
        sa.Column("embedding", Vector(768), nullable=False),
        sa.Column("embedding_model", sa.String(length=120), nullable=False, server_default="nomic-embed-text"),
        sa.Column("embedding_dim", sa.Integer(), nullable=False, server_default="768"),
        sa.UniqueConstraint("document_id", "chunk_index", name="uq_doc_chunks_doc_idx"),
        sa.CheckConstraint("embedding_dim = 768", name="ck_chunk_embedding_dim_768"),
    )
    op.create_index(
        "ix_research_chunks_embedding_hnsw",
        "research_document_chunks",
        ["embedding"],
        postgresql_using="hnsw",
        postgresql_with={"m": 16, "ef_construction": 64},
        postgresql_ops={"embedding": "vector_cosine_ops"},
    )


def downgrade() -> None:
    op.drop_index("ix_research_chunks_embedding_hnsw", table_name="research_document_chunks")
    op.drop_table("research_document_chunks")
    op.drop_index("ix_research_docs_dest_type", table_name="research_documents")
    op.drop_table("research_documents")
    op.drop_index("ix_budget_estimates_trip_version_desc", table_name="budget_estimates")
    op.drop_table("budget_estimates")
    op.drop_table("agent_execution_records")
    op.drop_index("ix_agent_runs_trip_started", table_name="agent_runs")
    op.drop_table("agent_runs")
    op.drop_index("ix_itinerary_items_category", table_name="itinerary_items")
    op.drop_index("ix_itinerary_items_day_order", table_name="itinerary_items")
    op.drop_table("itinerary_items")
    op.drop_table("itinerary_days")
    op.drop_index("ix_travelers_trip_id", table_name="travelers")
    op.drop_table("travelers")
    op.drop_index("ix_trips_user_status_updated", table_name="trips")
    op.drop_table("trips")
    op.drop_index("ix_destinations_featured_country", table_name="destinations")
    op.drop_index("ix_destinations_slug", table_name="destinations")
    op.drop_table("destinations")
    op.drop_index("ix_refresh_tokens_user_id", table_name="refresh_tokens")
    op.drop_table("refresh_tokens")
    op.drop_table("user_preferences")
    op.drop_index("ix_users_email", table_name="users")
    op.drop_table("users")
    op.execute("DROP EXTENSION IF EXISTS vector")
