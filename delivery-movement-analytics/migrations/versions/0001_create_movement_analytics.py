"""Create privacy-scoped movement tracking tables."""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "0001_movement_analytics"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "movement_sessions",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("delivery_man_id", sa.Integer(), nullable=False),
        sa.Column("delivery_id", sa.Integer(), nullable=False),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("ended_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("status", sa.String(20), nullable=False, server_default="active"),
    )
    op.create_index("ix_movement_sessions_delivery_man_id", "movement_sessions", ["delivery_man_id"])
    op.create_index("ix_movement_sessions_delivery_id", "movement_sessions", ["delivery_id"])
    op.create_index("ix_movement_sessions_driver_started", "movement_sessions", ["delivery_man_id", "started_at"])
    op.create_index(
        "uq_movement_sessions_one_active_driver", "movement_sessions", ["delivery_man_id"],
        unique=True, postgresql_where=sa.text("ended_at IS NULL"),
    )

    op.create_table(
        "movement_points",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("session_id", postgresql.UUID(as_uuid=True),
                  sa.ForeignKey("movement_sessions.id", ondelete="CASCADE"), nullable=False),
        sa.Column("delivery_man_id", sa.Integer(), nullable=False),
        sa.Column("delivery_id", sa.Integer(), nullable=False),
        sa.Column("captured_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("latitude", sa.Float(), nullable=False),
        sa.Column("longitude", sa.Float(), nullable=False),
        sa.Column("accuracy_m", sa.Float(), nullable=False),
        sa.Column("speed_mps", sa.Float(), nullable=True),
        sa.Column("heading_deg", sa.Float(), nullable=True),
    )
    op.create_index("ix_movement_points_session_captured", "movement_points", ["session_id", "captured_at"])
    op.create_index("ix_movement_points_driver_captured", "movement_points", ["delivery_man_id", "captured_at"])
    op.create_index("ix_movement_points_delivery_man_id", "movement_points", ["delivery_man_id"])
    op.create_index("ix_movement_points_delivery_id", "movement_points", ["delivery_id"])

    op.create_table(
        "movement_analyses",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("delivery_man_id", sa.Integer(), nullable=False),
        sa.Column("period_start", sa.DateTime(timezone=True), nullable=False),
        sa.Column("period_end", sa.DateTime(timezone=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("metrics", postgresql.JSONB(), nullable=False),
        sa.Column("anomalies", postgresql.JSONB(), nullable=False),
        sa.Column("route", postgresql.JSONB(), nullable=True),
        sa.Column("insights", postgresql.JSONB(), nullable=False),
    )
    op.create_index("ix_movement_analyses_delivery_man_id", "movement_analyses", ["delivery_man_id"])
    op.create_index("ix_movement_analyses_driver_created", "movement_analyses", ["delivery_man_id", "created_at"])


def downgrade() -> None:
    op.drop_table("movement_analyses")
    op.drop_table("movement_points")
    op.drop_table("movement_sessions")
