"""Fișiere EPUB pentru capitole.

Revision ID: c3f8d29a501e
Revises: b2f7c18e460d
"""
from alembic import op
import sqlalchemy as sa

revision = 'c3f8d29a501e'
down_revision = 'b2f7c18e460d'
branch_labels = None
depends_on = None


def upgrade():
    op.create_table('epub_capitole',
        sa.Column('id_capitol', sa.Integer(), nullable=False),
        sa.Column('dimensiune', sa.Integer(), nullable=False),
        sa.Column('date', sa.LargeBinary(), nullable=False),
        sa.ForeignKeyConstraint(['id_capitol'], ['capitole.id'], ondelete='CASCADE', name='epub_capitole_id_capitol_fkey'),
        sa.PrimaryKeyConstraint('id_capitol', name='epub_capitole_pkey'),
        sa.CheckConstraint('dimensiune > 0 AND dimensiune <= 20971520', name='epub_capitole_dimensiune_check'))


def downgrade():
    op.drop_table('epub_capitole')
