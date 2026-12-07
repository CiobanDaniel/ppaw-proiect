"""Înlocuiește cascade-urile care ar șterge istoricul financiar.

Revision ID: f3a7e8d2c4b1
Revises: ad9253c6d8e1
Create Date: 2026-11-23
"""

from alembic import op


revision = 'f3a7e8d2c4b1'
down_revision = 'ad9253c6d8e1'
branch_labels = None
depends_on = None


_FOREIGN_KEYS = (
    ('cereri_retragere', 'cereri_retragere_id_autor_fkey', 'id_autor', 'utilizatori'),
    ('plati', 'plati_id_utilizator_fkey', 'id_utilizator', 'utilizatori'),
    ('rapoarte_continut', 'rapoarte_continut_id_raportor_fkey', 'id_raportor', 'utilizatori'),
    ('tranzactii_puncte', 'tranzactii_puncte_id_utilizator_fkey', 'id_utilizator', 'utilizatori'),
    ('istoric_abonamente', 'istoric_abonamente_id_nivel_fkey', 'id_nivel', 'nivele_abonament'),
    ('istoric_abonamente', 'istoric_abonamente_id_utilizator_fkey', 'id_utilizator', 'utilizatori'),
    ('venituri_autori', 'venituri_autori_id_autor_fkey', 'id_autor', 'utilizatori'),
)


def upgrade() -> None:
    for table, name, column, target in _FOREIGN_KEYS:
        op.drop_constraint(name, table, type_='foreignkey')
        op.create_foreign_key(name, table, target, [column], ['id'], ondelete='SET NULL')


def downgrade() -> None:
    for table, name, column, target in _FOREIGN_KEYS:
        op.drop_constraint(name, table, type_='foreignkey')
        op.create_foreign_key(name, table, target, [column], ['id'], ondelete='CASCADE')
