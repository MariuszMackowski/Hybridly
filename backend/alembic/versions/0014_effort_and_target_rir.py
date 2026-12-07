"""set effort and slot target RIR

Revision ID: 0014
Revises: 0013
Create Date: 2026-12-07 15:00:00
"""
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = '0014'
down_revision: str | None = '0013'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """How a set felt (easy / ok / hard) and a reps-in-reserve target per template slot."""
    op.add_column('workout_set', sa.Column('effort', sa.String(4), nullable=True))
    op.add_column('template_slot', sa.Column('target_rir', sa.Integer(), nullable=True))


def downgrade() -> None:
    """Drop the effort and target RIR columns."""
    op.drop_column('template_slot', 'target_rir')
    op.drop_column('workout_set', 'effort')
