"""Identificator idempotent pentru abonamente simulate.

Revision ID: a7d24c9e135b
Revises: f6c13b8d024a
"""
from alembic import op
import sqlalchemy as sa

revision = 'a7d24c9e135b'
down_revision = 'f6c13b8d024a'
branch_labels = None
depends_on = None


def upgrade():
    op.add_column('istoric_abonamente', sa.Column('cheie_comanda', sa.String(36), nullable=True))
    op.create_unique_constraint('uq_istoric_abonamente_cheie_comanda', 'istoric_abonamente', ['cheie_comanda'])


def downgrade():
    op.drop_constraint('uq_istoric_abonamente_cheie_comanda', 'istoric_abonamente', type_='unique')
    op.drop_column('istoric_abonamente', 'cheie_comanda')
