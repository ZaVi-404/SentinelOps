"""Add security identities, audit hashes, and workflow observability."""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "20260720_0003"
down_revision: str | None = "20260720_0002"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("workflow_runs", sa.Column("correlation_id", sa.String(64), nullable=True))
    op.add_column("workflow_runs", sa.Column("llm_input_tokens", sa.Integer(), nullable=True))
    op.add_column("workflow_runs", sa.Column("llm_output_tokens", sa.Integer(), nullable=True))
    op.add_column("workflow_runs", sa.Column("estimated_cost", sa.Float(), nullable=True))
    op.add_column("workflow_runs", sa.Column("degradation", sa.String(120), nullable=True))
    op.execute("UPDATE workflow_runs SET correlation_id = id WHERE correlation_id IS NULL")
    op.execute("UPDATE workflow_runs SET llm_input_tokens = 0 WHERE llm_input_tokens IS NULL")
    op.execute("UPDATE workflow_runs SET llm_output_tokens = 0 WHERE llm_output_tokens IS NULL")
    op.execute("UPDATE workflow_runs SET estimated_cost = 0 WHERE estimated_cost IS NULL")
    op.create_index("ix_workflow_runs_correlation_id", "workflow_runs", ["correlation_id"])
    op.add_column("audit_events", sa.Column("prev_hash", sa.String(64), nullable=True))
    op.add_column("audit_events", sa.Column("event_hash", sa.String(64), nullable=True))
    op.create_table(
        "users",
        sa.Column("id", sa.String(36), nullable=False),
        sa.Column("username", sa.String(120), nullable=False),
        sa.Column("password_hash", sa.String(255), nullable=False),
        sa.Column("role", sa.String(32), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_users")),
        sa.UniqueConstraint("username", name="uq_users_username"),
    )
    op.create_index(op.f("ix_users_username"), "users", ["username"])
    op.create_index(op.f("ix_users_role"), "users", ["role"])


def downgrade() -> None:
    op.drop_index(op.f("ix_users_role"), table_name="users")
    op.drop_index(op.f("ix_users_username"), table_name="users")
    op.drop_table("users")
    op.drop_column("audit_events", "event_hash")
    op.drop_column("audit_events", "prev_hash")
    op.drop_index("ix_workflow_runs_correlation_id", table_name="workflow_runs")
    op.drop_column("workflow_runs", "degradation")
    op.drop_column("workflow_runs", "estimated_cost")
    op.drop_column("workflow_runs", "llm_output_tokens")
    op.drop_column("workflow_runs", "llm_input_tokens")
    op.drop_column("workflow_runs", "correlation_id")
