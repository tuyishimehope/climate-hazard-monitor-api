"""create rain archive

Revision ID: v6
Revises: v5
Create Date: 2026-11-28 22:00:00.000000

"""
from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision: str = 'v6'
down_revision: str | Sequence[str] | None = 'v5'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table('rain_archive',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('district', sa.String(length=32), nullable=False),
    sa.Column('day', sa.Date(), nullable=False),
    sa.Column('precipitation_mm', sa.Float(), nullable=True),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('district', 'day')
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_table('rain_archive')
