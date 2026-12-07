"""Fișiere PDF atașate capitolelor.

Revision ID: e71c0a42d9f3
Revises: f48c2a8b7e91
"""

from alembic import op
import sqlalchemy as sa

revision = 'e71c0a42d9f3'
down_revision = 'f48c2a8b7e91'
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        'ebookuri_capitole',
        sa.Column('id_capitol', sa.Integer(), nullable=False),
        sa.Column('dimensiune', sa.Integer(), nullable=False),
        sa.Column('date', sa.LargeBinary(), nullable=False),
        sa.ForeignKeyConstraint(['id_capitol'], ['capitole.id'], ondelete='CASCADE', name='ebookuri_capitole_id_capitol_fkey'),
        sa.PrimaryKeyConstraint('id_capitol', name='ebookuri_capitole_pkey'),
        sa.CheckConstraint('dimensiune > 0 AND dimensiune <= 20971520', name='ebookuri_capitole_dimensiune_check'),
    )


def downgrade():
    op.drop_table('ebookuri_capitole')
