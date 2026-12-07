"""Fișiere imagine private ale reviziilor.

Revision ID: f48c2a8b7e91
Revises: d5c8a9e31f72
"""

from alembic import op
import sqlalchemy as sa

revision = 'f48c2a8b7e91'
down_revision = 'd5c8a9e31f72'
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        'imagini_revizii',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('id_carte', sa.Integer(), nullable=False),
        sa.Column('capitol_cheie', sa.String(50), nullable=False),
        sa.Column('tip_mime', sa.String(20), nullable=False),
        sa.Column('date', sa.LargeBinary(), nullable=False),
        sa.Column('text_alternativ', sa.String(250), nullable=False, server_default=''),
        sa.ForeignKeyConstraint(['id_carte'], ['revizii_carti.id_carte'], ondelete='CASCADE', name='imagini_revizii_id_carte_fkey'),
        sa.PrimaryKeyConstraint('id', name='imagini_revizii_pkey'),
        sa.CheckConstraint("tip_mime IN ('image/png', 'image/jpeg', 'image/webp')", name='imagini_revizii_mime_check'),
    )


def downgrade():
    op.drop_table('imagini_revizii')
