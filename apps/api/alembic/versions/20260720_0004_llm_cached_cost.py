"""Track cached input tokens for model cost estimation."""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "20260720_0004"
down_revision: str | None = "20260720_0003"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "workflow_runs",
        sa.Column("llm_cached_input_tokens", sa.Integer(), nullable=True),
    )
    op.execute(
        "UPDATE workflow_runs SET llm_cached_input_tokens = 0 "
        "WHERE llm_cached_input_tokens IS NULL"
    )


def downgrade() -> None:
    op.drop_column("workflow_runs", "llm_cached_input_tokens")
