"""PDF-uri private ale reviziilor.

Revision ID: a6b2e9c14d03
Revises: e71c0a42d9f3
"""

from alembic import op
import sqlalchemy as sa

revision = 'a6b2e9c14d03'
down_revision = 'e71c0a42d9f3'
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        'ebookuri_revizii',
        sa.Column('id_carte', sa.Integer(), nullable=False),
        sa.Column('capitol_cheie', sa.String(50), nullable=False),
        sa.Column('dimensiune', sa.Integer(), nullable=False),
        sa.Column('date', sa.LargeBinary(), nullable=False),
        sa.ForeignKeyConstraint(['id_carte'], ['revizii_carti.id_carte'], ondelete='CASCADE', name='ebookuri_revizii_id_carte_fkey'),
        sa.PrimaryKeyConstraint('id_carte', 'capitol_cheie', name='ebookuri_revizii_pkey'),
        sa.CheckConstraint('dimensiune > 0 AND dimensiune <= 20971520', name='ebookuri_revizii_dimensiune_check'),
    )


def downgrade():
    op.drop_table('ebookuri_revizii')
