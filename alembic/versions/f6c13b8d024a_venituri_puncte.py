"""Leagă venitul simulat de deblocare și înregistrează rambursările.

Revision ID: f6c13b8d024a
Revises: e5b02a7c913f
"""
from alembic import op
import sqlalchemy as sa

revision = 'f6c13b8d024a'
down_revision = 'e5b02a7c913f'
branch_labels = None
depends_on = None


def upgrade():
    op.add_column('venituri_autori', sa.Column('id_tranzactie_puncte', sa.Integer(), nullable=True))
    op.create_foreign_key('venituri_autori_tranzactie_puncte_fkey', 'venituri_autori', 'tranzactii_puncte', ['id_tranzactie_puncte'], ['id'], ondelete='RESTRICT')
    op.create_unique_constraint('uq_venituri_autori_tranzactie_puncte', 'venituri_autori', ['id_tranzactie_puncte'])
    op.create_table('rambursari_capitole',
        sa.Column('id_tranzactie', sa.Integer(), nullable=False),
        sa.Column('data_rambursarii', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('CURRENT_TIMESTAMP')),
        sa.ForeignKeyConstraint(['id_tranzactie'], ['tranzactii_puncte.id'], ondelete='RESTRICT', name='rambursari_capitole_tranzactie_fkey'),
        sa.PrimaryKeyConstraint('id_tranzactie', name='rambursari_capitole_pkey'))


def downgrade():
    op.drop_table('rambursari_capitole')
    op.drop_constraint('uq_venituri_autori_tranzactie_puncte', 'venituri_autori', type_='unique')
    op.drop_constraint('venituri_autori_tranzactie_puncte_fkey', 'venituri_autori', type_='foreignkey')
    op.drop_column('venituri_autori', 'id_tranzactie_puncte')
