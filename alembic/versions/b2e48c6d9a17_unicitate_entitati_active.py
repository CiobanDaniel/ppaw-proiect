"""Aplicare unicitate numai pentru entitatile active.

Revision ID: b2e48c6d9a17
Revises: f19a4c27d8b2
Create Date: 2026-11-23
"""

from alembic import op
import sqlalchemy as sa


revision = 'b2e48c6d9a17'
down_revision = 'f19a4c27d8b2'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.drop_constraint('utilizatori_email_key', 'utilizatori', type_='unique')
    op.drop_constraint('utilizatori_nume_utilizator_key', 'utilizatori', type_='unique')
    op.drop_constraint('unique_book_chapter', 'capitole', type_='unique')

    op.create_index('uq_utilizatori_email_activ', 'utilizatori', [sa.text('lower(email)')], unique=True, postgresql_where=sa.text('NOT este_sters'))
    op.create_index('uq_utilizatori_nume_activ', 'utilizatori', [sa.text('lower(nume_utilizator)')], unique=True, postgresql_where=sa.text('NOT este_sters'))
    op.create_index('uq_carti_autor_titlu_activ', 'carti', ['id_autor', sa.text('lower(titlu)')], unique=True, postgresql_where=sa.text('NOT este_sters'))
    op.create_index('uq_capitole_carte_numar_activ', 'capitole', ['id_carte', 'numar_capitol'], unique=True, postgresql_where=sa.text('NOT este_sters'))
    op.create_index('uq_capitole_carte_titlu_activ', 'capitole', ['id_carte', sa.text('lower(titlu)')], unique=True, postgresql_where=sa.text('NOT este_sters'))


def downgrade() -> None:
    op.drop_index('uq_capitole_carte_titlu_activ', table_name='capitole')
    op.drop_index('uq_capitole_carte_numar_activ', table_name='capitole')
    op.drop_index('uq_carti_autor_titlu_activ', table_name='carti')
    op.drop_index('uq_utilizatori_nume_activ', table_name='utilizatori')
    op.drop_index('uq_utilizatori_email_activ', table_name='utilizatori')

    op.create_unique_constraint('unique_book_chapter', 'capitole', ['id_carte', 'numar_capitol'])
    op.create_unique_constraint('utilizatori_nume_utilizator_key', 'utilizatori', ['nume_utilizator'])
    op.create_unique_constraint('utilizatori_email_key', 'utilizatori', ['email'])
