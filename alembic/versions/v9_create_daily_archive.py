"""create daily archive from rain archive

One table for every daily series (rain, river discharge), keyed by
district, variable and day. Existing rain rows are copied, not re-fetched.
Downgrade copies rain back; discharge rows have no old table and are lost.

Revision ID: v9
Revises: v8
Create Date: 2026-11-29 12:00:00.000000

"""
from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision: str = 'v9'
down_revision: str | Sequence[str] | None = 'v8'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table('daily_archive',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('district', sa.String(length=32), nullable=False),
    sa.Column('variable', sa.String(length=16), nullable=False),
    sa.Column('day', sa.Date(), nullable=False),
    sa.Column('value', sa.Float(), nullable=True),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('district', 'variable', 'day')
    )
    op.execute(
        "INSERT INTO daily_archive (district, variable, day, value) "
        "SELECT district, 'rain', day, precipitation_mm FROM rain_archive"
    )
    op.drop_table('rain_archive')


def downgrade() -> None:
    """Downgrade schema."""
    op.create_table('rain_archive',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('district', sa.String(length=32), nullable=False),
    sa.Column('day', sa.Date(), nullable=False),
    sa.Column('precipitation_mm', sa.Float(), nullable=True),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('district', 'day')
    )
    op.execute(
        "INSERT INTO rain_archive (district, day, precipitation_mm) "
        "SELECT district, day, value FROM daily_archive WHERE variable = 'rain'"
    )
    op.drop_table('daily_archive')
