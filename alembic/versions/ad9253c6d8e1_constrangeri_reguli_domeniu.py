"""Aplică regulile de domeniu direct în baza de date.

Revision ID: ad9253c6d8e1
Revises: e31b9c7a24d2
Create Date: 2026-11-23
"""

from alembic import op
import sqlalchemy as sa


revision = 'ad9253c6d8e1'
down_revision = 'e31b9c7a24d2'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_index('uq_categorii_nume', 'categorii', [sa.text('lower(nume)')], unique=True)
    op.create_index('uq_setari_platforma_nume', 'setari_platforma', [sa.text('lower(nume_setare)')], unique=True)
    op.create_check_constraint('evenimente_interval_valid_check', 'evenimente_promotionale', 'data_sfarsit > data_inceput')
    op.create_check_constraint('utilizatori_puncte_non_negative_check', 'utilizatori', 'puncte >= 0')
    op.create_check_constraint('carti_stare_check', 'carti', "stare IN ('ciorna', 'publicat')")
    op.create_check_constraint('capitole_stare_check', 'capitole', "stare IN ('ciorna', 'publicat')")
    op.create_check_constraint('cereri_retragere_stare_check', 'cereri_retragere', "stare IN ('in_asteptare', 'aprobata', 'respinsa')")
    op.create_check_constraint('plati_stare_check', 'plati', "stare IN ('finalizat', 'rambursat')")
    op.create_check_constraint('rapoarte_continut_stare_check', 'rapoarte_continut', "stare IN ('deschis', 'rezolvat', 'respins')")
    op.create_check_constraint('istoric_abonamente_interval_valid_check', 'istoric_abonamente', 'data_sfarsit > data_inceput')
    op.create_check_constraint('istoric_abonamente_stare_check', 'istoric_abonamente', "stare IN ('activ', 'anulat', 'expirat')")
    op.create_index('uq_istoric_abonamente_utilizator_activ', 'istoric_abonamente', ['id_utilizator'], unique=True, postgresql_where=sa.text("stare = 'activ'"))


def downgrade() -> None:
    op.drop_index('uq_istoric_abonamente_utilizator_activ', table_name='istoric_abonamente')
    for table_name, constraint_name in (
        ('istoric_abonamente', 'istoric_abonamente_stare_check'),
        ('istoric_abonamente', 'istoric_abonamente_interval_valid_check'),
        ('rapoarte_continut', 'rapoarte_continut_stare_check'),
        ('plati', 'plati_stare_check'),
        ('cereri_retragere', 'cereri_retragere_stare_check'),
        ('capitole', 'capitole_stare_check'),
        ('carti', 'carti_stare_check'),
        ('utilizatori', 'utilizatori_puncte_non_negative_check'),
        ('evenimente_promotionale', 'evenimente_interval_valid_check'),
    ):
        op.drop_constraint(constraint_name, table_name, type_='check')
    op.drop_index('uq_setari_platforma_nume', table_name='setari_platforma')
    op.drop_index('uq_categorii_nume', table_name='categorii')
