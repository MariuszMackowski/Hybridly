"""exercise default warm-up and drop sets

Revision ID: 0013
Revises: 0012
Create Date: 2026-12-07 13:00:00
"""
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = '0013'
down_revision: str | None = '0012'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Warm-up and drop-set counts used when an exercise is added outside a template."""
    for column in ('default_warmup_sets', 'default_drop_sets'):
        op.add_column(
            'exercise', sa.Column(column, sa.Integer(), nullable=False, server_default='0')
        )


def downgrade() -> None:
    """Drop the default warm-up and drop-set columns."""
    op.drop_column('exercise', 'default_drop_sets')
    op.drop_column('exercise', 'default_warmup_sets')
