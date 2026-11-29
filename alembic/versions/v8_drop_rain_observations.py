"""drop rain observations

The current rainfall level is computed from rain_archive, so the table
filled by the removed refresh_rainfall job is no longer used.

Revision ID: v8
Revises: v7
Create Date: 2026-11-29 10:00:00.000000

"""
from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision: str = 'v8'
down_revision: str | Sequence[str] | None = 'v7'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Upgrade schema."""
    op.drop_index(op.f('ix_rain_observations_district'), table_name='rain_observations')
    op.drop_table('rain_observations')


def downgrade() -> None:
    """Downgrade schema."""
    op.create_table('rain_observations',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('district', sa.String(), nullable=False),
    sa.Column('day', sa.Date(), nullable=False),
    sa.Column('precipitation_mm', sa.Float(), nullable=True),
    sa.Column('fetched_at', sa.DateTime(timezone=True), nullable=False),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('district', 'day')
    )
    op.create_index(op.f('ix_rain_observations_district'), 'rain_observations', ['district'], unique=False)
