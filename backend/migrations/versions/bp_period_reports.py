"""Persist weekly and monthly source-date editions."""
from alembic import op
import sqlalchemy as sa

revision = "bp_period_reports"
down_revision = "bp_collection"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table("period_issues",
        sa.Column("kind", sa.String(8), primary_key=True),
        sa.Column("key", sa.String(8), primary_key=True),
        sa.Column("generated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("content", sa.JSON(), nullable=False))


def downgrade():
    op.drop_table("period_issues")
