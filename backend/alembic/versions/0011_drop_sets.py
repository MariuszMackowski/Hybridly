"""drop sets

Revision ID: 0011
Revises: 0010
Create Date: 2026-12-04 12:00:00
"""
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = '0011'
down_revision: str | None = '0010'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Drop-set flag on logged sets and a drop-set count on template slots."""
    op.add_column(
        'workout_set', sa.Column('is_drop', sa.Boolean(), nullable=False, server_default=sa.false())
    )
    op.add_column(
        'template_slot', sa.Column('drop_sets', sa.Integer(), nullable=False, server_default='0')
    )


def downgrade() -> None:
    """Drop the drop-set columns."""
    op.drop_column('template_slot', 'drop_sets')
    op.drop_column('workout_set', 'is_drop')
