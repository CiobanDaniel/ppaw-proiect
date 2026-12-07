"""Idempotency pentru comenzile simulate de puncte.

Revision ID: e5b02a7c913f
Revises: d4a91f0b7e26
"""
from alembic import op
import sqlalchemy as sa

revision = 'e5b02a7c913f'
down_revision = 'd4a91f0b7e26'
branch_labels = None
depends_on = None


def upgrade():
    op.create_table('comenzi_simulate',
        sa.Column('cheie', sa.String(36), nullable=False),
        sa.Column('id_utilizator', sa.Integer(), nullable=False),
        sa.Column('id_plata', sa.Integer(), nullable=False),
        sa.Column('puncte', sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(['id_utilizator'], ['utilizatori.id'], ondelete='RESTRICT', name='comenzi_simulate_utilizator_fkey'),
        sa.ForeignKeyConstraint(['id_plata'], ['plati.id'], ondelete='RESTRICT', name='comenzi_simulate_plata_fkey'),
        sa.PrimaryKeyConstraint('cheie', name='comenzi_simulate_pkey'),
        sa.CheckConstraint('puncte > 0', name='comenzi_simulate_puncte_check'))


def downgrade():
    op.drop_table('comenzi_simulate')
