"""treadmill

Revision ID: 0010
Revises: 0009
Create Date: 2026-12-02 12:00:00
"""
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = '0010'
down_revision: str | None = '0009'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Treadmill flag and the distance the treadmill showed."""
    op.add_column(
        'activity', sa.Column('treadmill', sa.Boolean(), nullable=False, server_default=sa.false())
    )
    op.add_column('activity', sa.Column('treadmill_distance_m', sa.Float(), nullable=True))


def downgrade() -> None:
    """Drop the treadmill columns."""
    op.drop_column('activity', 'treadmill_distance_m')
    op.drop_column('activity', 'treadmill')
