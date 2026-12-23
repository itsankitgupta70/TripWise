"""Add guest_sessions table and update trips for guest ownership.

Revision ID: 0003_guest_sessions_and_trip_ownership
Revises: 0002_enable_pgvector
Create Date: 2025-01-09

This migration:
1. Creates guest_sessions table for unauthenticated users
2. Adds guest_session_id column to trips
3. Makes user_id nullable in trips
4. Adds constraint ensuring every trip has exactly one owner
5. Creates a demo user for existing trips if needed
"""

from collections.abc import Sequence

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql
from sqlalchemy import text

from alembic import op

revision: str = "0003_guest_and_ownership"
down_revision: str | None = "0001_core_schema"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    # Create guest_sessions table
    op.create_table(
        "guest_sessions",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("token_hash", sa.String(length=255), nullable=False, unique=True),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("last_active_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_guest_sessions_token_hash", "guest_sessions", ["token_hash"])
    op.create_index("ix_guest_sessions_expires_at", "guest_sessions", ["expires_at"])

    # Get database connection
    conn = op.get_bind()

    # Check if there's an existing demo user, create if not
    demo_user_exists = conn.execute(
        text("SELECT id FROM users WHERE email = 'demo@tripwise.local' LIMIT 1")
    ).fetchone()

    if not demo_user_exists:
        # Create demo user for existing trips
        conn.execute(
            text("""
                INSERT INTO users (id, email, password_hash, full_name, role, is_active, created_at, updated_at)
                SELECT 
                    gen_random_uuid(),
                    'demo@tripwise.local',
                    'demo_placeholder_not_a_real_hash',
                    'Demo User',
                    'demo',
                    true,
                    NOW(),
                    NOW()
                WHERE NOT EXISTS (SELECT 1 FROM users WHERE email = 'demo@tripwise.local')
            """)
        )

    # Check if there are trips without owners
    orphan_trips = conn.execute(
        text("SELECT COUNT(*) FROM trips WHERE user_id IS NULL")
    ).scalar()

    if orphan_trips and orphan_trips > 0:
        # Get demo user id
        demo_user_id = conn.execute(
            text("SELECT id FROM users WHERE email = 'demo@tripwise.local' LIMIT 1")
        ).scalar()

        if demo_user_id:
            # Assign orphan trips to demo user
            conn.execute(
                text(f"""
                    UPDATE trips 
                    SET user_id = '{demo_user_id}'::uuid 
                    WHERE user_id IS NULL
                """)
            )

    # Drop the existing check constraint and make user_id nullable
    # First, drop the index that depends on user_id
    op.drop_index("ix_trips_user_status_updated", table_name="trips")

    # Now we can alter the column - make user_id nullable
    op.alter_column("trips", "user_id", nullable=True)

    # Add guest_session_id column
    op.add_column(
        "trips",
        sa.Column(
            "guest_session_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("guest_sessions.id", ondelete="CASCADE"),
            nullable=True,
        ),
    )
    op.create_index("ix_trips_guest_session_id", "trips", ["guest_session_id"])

    # Recreate the index with nullable user_id
    op.create_index("ix_trips_user_status_updated", "trips", ["user_id", "status", "updated_at"])

    # Add the exclusive owner constraint
    # This ensures every trip has exactly one owner (user_id XOR guest_session_id)
    op.create_check_constraint(
        "ck_trips_exclusive_owner",
        "trips",
        "(user_id IS NOT NULL AND guest_session_id IS NULL) OR (user_id IS NULL AND guest_session_id IS NOT NULL)",
    )


def downgrade() -> None:
    # Remove the exclusive owner constraint
    op.drop_constraint("ck_trips_exclusive_owner", "trips", type_="check")

    # Drop guest_session_id index and column
    op.drop_index("ix_trips_guest_session_id", table_name="trips")
    op.drop_column("trips", "guest_session_id")

    # Drop the trips index
    op.drop_index("ix_trips_user_status_updated", table_name="trips")

    # Make user_id non-nullable again
    # First, ensure all trips have a user_id
    conn = op.get_bind()
    demo_user_id = conn.execute(
        text("SELECT id FROM users WHERE email = 'demo@tripwise.local' LIMIT 1")
    ).scalar()

    if demo_user_id:
        conn.execute(
            text(f"""
                UPDATE trips 
                SET user_id = '{demo_user_id}'::uuid 
                WHERE user_id IS NULL
            """)
        )

    op.alter_column("trips", "user_id", nullable=False)

    # Recreate the index
    op.create_index("ix_trips_user_status_updated", "trips", ["user_id", "status", "updated_at"])

    # Drop guest_sessions table
    op.drop_index("ix_guest_sessions_expires_at", table_name="guest_sessions")
    op.drop_index("ix_guest_sessions_token_hash", table_name="guest_sessions")
    op.drop_table("guest_sessions")
