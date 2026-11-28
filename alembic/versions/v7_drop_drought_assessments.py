"""drop drought assessments

drought_assessments was a cache of the old fixed-threshold drought rule.
Drought is now computed from rain_archive, so the cache is dropped.

Revision ID: v7
Revises: v6
Create Date: 2026-11-28 22:30:00.000000

"""
from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision: str = 'v7'
down_revision: str | Sequence[str] | None = 'v6'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Upgrade schema."""
    op.drop_index(op.f('ix_drought_assessments_district'), table_name='drought_assessments')
    op.drop_table('drought_assessments')


def downgrade() -> None:
    """Downgrade schema."""
    op.create_table('drought_assessments',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('district', sa.String(), nullable=False),
    sa.Column('window_start', sa.Date(), nullable=False),
    sa.Column('window_end', sa.Date(), nullable=False),
    sa.Column('rain_total_mm', sa.Float(), nullable=True),
    sa.Column('level', sa.String(length=16), nullable=False),
    sa.Column('assessed_at', sa.DateTime(timezone=True), nullable=False),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('district', 'window_end')
    )
    op.create_index(op.f('ix_drought_assessments_district'), 'drought_assessments', ['district'], unique=False)
