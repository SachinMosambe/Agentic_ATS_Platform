"""add multi-agent candidate fields

Revision ID: 002_candidate_multi_agent_fields
Revises: 001_initial
Create Date: 2026-04-01
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


revision = "002_candidate_multi_agent_fields"
down_revision = "001_initial"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("candidates", sa.Column("session_id", postgresql.UUID(as_uuid=True), nullable=True))
    op.add_column("candidates", sa.Column("rank", sa.Integer(), nullable=True))
    op.add_column("candidates", sa.Column("linkedin_score", sa.Float(), nullable=True))
    op.add_column("candidates", sa.Column("linkedin_available", sa.Boolean(), nullable=False, server_default=sa.text("true")))
    op.add_column("candidates", sa.Column("summary", sa.Text(), nullable=True))
    op.add_column("candidates", sa.Column("skills_missing", postgresql.JSONB(), nullable=True))
    op.add_column("candidates", sa.Column("mismatches", postgresql.JSONB(), nullable=True))
    op.add_column("candidates", sa.Column("eval_log", postgresql.JSONB(), nullable=True))
    op.add_column("candidates", sa.Column("eval_status", sa.String(length=20), nullable=True, server_default="pending"))

    op.create_index("ix_candidates_session_id", "candidates", ["session_id"])
    op.create_index("ix_candidates_session_eval_status", "candidates", ["session_id", "eval_status"])


def downgrade() -> None:
    op.drop_index("ix_candidates_session_eval_status", table_name="candidates")
    op.drop_index("ix_candidates_session_id", table_name="candidates")
    op.drop_column("candidates", "eval_status")
    op.drop_column("candidates", "eval_log")
    op.drop_column("candidates", "mismatches")
    op.drop_column("candidates", "skills_missing")
    op.drop_column("candidates", "summary")
    op.drop_column("candidates", "linkedin_available")
    op.drop_column("candidates", "linkedin_score")
    op.drop_column("candidates", "rank")
    op.drop_column("candidates", "session_id")

