"""Stage 2: Enable pgvector extension, vector(768) embedding column, and HNSW index.

Apply ONLY after the pgvector extension is installed on PostgreSQL.
Do not run on native PostgreSQL instances without pgvector.

Revision ID: 0002_enable_pgvector
Revises: 0001_core_schema
Create Date: 2026-12-22
"""

from collections.abc import Sequence

import sqlalchemy as sa
from pgvector.sqlalchemy import Vector

from alembic import op

revision: str = "0002_enable_pgvector"
down_revision: str | None = "0001_core_schema"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.execute("CREATE EXTENSION IF NOT EXISTS vector")
    op.add_column(
        "research_document_chunks",
        sa.Column("embedding", Vector(768), nullable=True),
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
    op.drop_column("research_document_chunks", "embedding")
    op.execute("DROP EXTENSION IF EXISTS vector")
