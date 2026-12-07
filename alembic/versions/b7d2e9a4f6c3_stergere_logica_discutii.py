"""Păstrează dovezile de moderare prin ștergere logică.

Revision ID: b7d2e9a4f6c3
Revises: f3a7e8d2c4b1
Create Date: 2026-11-23
"""

from alembic import op
import sqlalchemy as sa


revision = 'b7d2e9a4f6c3'
down_revision = 'f3a7e8d2c4b1'
branch_labels = None
depends_on = None


def upgrade() -> None:
    for table_name in ('recenzii', 'comentarii'):
        op.add_column(table_name, sa.Column('este_sters', sa.Boolean(), nullable=False, server_default=sa.text('false')))


def downgrade() -> None:
    for table_name in ('comentarii', 'recenzii'):
        op.drop_column(table_name, 'este_sters')
