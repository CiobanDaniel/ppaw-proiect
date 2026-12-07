"""Imagini ordonate pentru capitole.

Revision ID: c7f3b2a19d54
Revises: f8b4e1d3c729
"""

from alembic import op
import sqlalchemy as sa

revision = 'c7f3b2a19d54'
down_revision = 'f8b4e1d3c729'
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        'imagini_capitol',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('id_capitol', sa.Integer(), nullable=False),
        sa.Column('pozitie', sa.Integer(), nullable=False),
        sa.Column('tip_mime', sa.String(20), nullable=False),
        sa.Column('date', sa.LargeBinary(), nullable=False),
        sa.Column('text_alternativ', sa.String(250), nullable=False, server_default=''),
        sa.ForeignKeyConstraint(['id_capitol'], ['capitole.id'], ondelete='CASCADE', name='imagini_capitol_id_capitol_fkey'),
        sa.PrimaryKeyConstraint('id', name='imagini_capitol_pkey'),
        sa.UniqueConstraint('id_capitol', 'pozitie', name='imagini_capitol_pozitie_key'),
        sa.CheckConstraint('pozitie > 0', name='imagini_capitol_pozitie_check'),
        sa.CheckConstraint("tip_mime IN ('image/png', 'image/jpeg', 'image/webp')", name='imagini_capitol_mime_check'),
    )


def downgrade():
    op.drop_table('imagini_capitol')
