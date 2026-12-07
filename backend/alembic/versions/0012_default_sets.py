"""exercise default sets

Revision ID: 0012
Revises: 0011
Create Date: 2026-12-07 12:00:00
"""
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = '0012'
down_revision: str | None = '0011'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Working sets used when an exercise is added outside a template."""
    op.add_column(
        'exercise', sa.Column('default_sets', sa.Integer(), nullable=False, server_default='3')
    )


def downgrade() -> None:
    """Drop the default sets column."""
    op.drop_column('exercise', 'default_sets')
