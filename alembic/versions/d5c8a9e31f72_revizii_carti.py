"""Schițe private pentru editarea cărților publicate.

Revision ID: d5c8a9e31f72
Revises: c7f3b2a19d54
"""

from alembic import op
import sqlalchemy as sa

revision = 'd5c8a9e31f72'
down_revision = 'c7f3b2a19d54'
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        'revizii_carti',
        sa.Column('id_carte', sa.Integer(), nullable=False),
        sa.Column('versiune_baza', sa.JSON(), nullable=False),
        sa.Column('continut_schita', sa.JSON(), nullable=False),
        sa.Column('data_actualizarii', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('CURRENT_TIMESTAMP')),
        sa.ForeignKeyConstraint(['id_carte'], ['carti.id'], name='revizii_carti_id_carte_fkey', ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id_carte', name='revizii_carti_pkey'),
    )


def downgrade():
    op.drop_table('revizii_carti')
