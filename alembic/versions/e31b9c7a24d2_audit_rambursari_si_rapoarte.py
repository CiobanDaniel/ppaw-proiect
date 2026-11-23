"""Păstrează auditul anulărilor de venit și al soluționării rapoartelor.

Revision ID: e31b9c7a24d2
Revises: b2e48c6d9a17
Create Date: 2026-11-23
"""

from alembic import op
import sqlalchemy as sa


revision = 'e31b9c7a24d2'
down_revision = 'b2e48c6d9a17'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column('venituri_autori', sa.Column('este_anulat', sa.Boolean(), nullable=False, server_default=sa.text('false')))
    op.add_column('venituri_autori', sa.Column('data_anularii', sa.DateTime(timezone=True), nullable=True))
    op.add_column('rapoarte_continut', sa.Column('data_rezolvarii', sa.DateTime(timezone=True), nullable=True))


def downgrade() -> None:
    op.drop_column('rapoarte_continut', 'data_rezolvarii')
    op.drop_column('venituri_autori', 'data_anularii')
    op.drop_column('venituri_autori', 'este_anulat')
