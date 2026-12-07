"""Păstrează auditul verificării necesare retragerilor autorilor.

Revision ID: d6f2a8c5b9e4
Revises: a91e2b7c4d8f
Create Date: 2026-11-23
"""

from alembic import op
import sqlalchemy as sa


revision = 'd6f2a8c5b9e4'
down_revision = 'a91e2b7c4d8f'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column('profiluri_autori', sa.Column('data_solicitarii_verificarii', sa.DateTime(timezone=True), nullable=True))
    op.add_column('profiluri_autori', sa.Column('id_admin_verificare', sa.Integer(), nullable=True))
    op.add_column('profiluri_autori', sa.Column('observatii_verificare', sa.Text(), nullable=True))
    op.create_foreign_key(
        'profiluri_autori_id_admin_verificare_fkey', 'profiluri_autori', 'utilizatori',
        ['id_admin_verificare'], ['id'], ondelete='SET NULL',
    )


def downgrade() -> None:
    op.drop_constraint('profiluri_autori_id_admin_verificare_fkey', 'profiluri_autori', type_='foreignkey')
    op.drop_column('profiluri_autori', 'observatii_verificare')
    op.drop_column('profiluri_autori', 'id_admin_verificare')
    op.drop_column('profiluri_autori', 'data_solicitarii_verificarii')
