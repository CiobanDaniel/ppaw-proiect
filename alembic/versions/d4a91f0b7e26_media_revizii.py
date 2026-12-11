"""EPUB și video private pentru revizii.

Revision ID: d4a91f0b7e26
Revises: c3f8d29a501e
"""
from alembic import op
import sqlalchemy as sa

revision = 'd4a91f0b7e26'
down_revision = 'c3f8d29a501e'
branch_labels = None
depends_on = None


def upgrade():
    op.create_table('media_revizii',
        sa.Column('id_carte', sa.Integer(), nullable=False),
        sa.Column('capitol_cheie', sa.String(50), nullable=False),
        sa.Column('tip', sa.String(10), nullable=False),
        sa.Column('dimensiune', sa.Integer(), nullable=False),
        sa.Column('date', sa.LargeBinary(), nullable=False),
        sa.ForeignKeyConstraint(['id_carte'], ['revizii_carti.id_carte'], ondelete='CASCADE', name='media_revizii_id_carte_fkey'),
        sa.PrimaryKeyConstraint('id_carte', 'capitol_cheie', 'tip', name='media_revizii_pkey'),
        sa.CheckConstraint("tip IN ('epub', 'video')", name='media_revizii_tip_check'),
        sa.CheckConstraint("dimensiune > 0 AND ((tip = 'epub' AND dimensiune <= 20971520) OR (tip = 'video' AND dimensiune <= 52428800))", name='media_revizii_dimensiune_check'))


def downgrade():
    op.drop_table('media_revizii')
