"""Adaugă retenție și rezervare temporară pentru retragerile autorilor.

Revision ID: c4d8e1f6a9b3
Revises: b7d2e9a4f6c3
Create Date: 2026-11-23
"""

from alembic import op
import sqlalchemy as sa


revision = 'c4d8e1f6a9b3'
down_revision = 'b7d2e9a4f6c3'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column('venituri_autori', sa.Column('devine_disponibil_la', sa.DateTime(timezone=True), nullable=True))
    op.execute("""
        UPDATE venituri_autori
        SET devine_disponibil_la = COALESCE(data_crearii, CURRENT_TIMESTAMP) + INTERVAL '30 days'
        WHERE devine_disponibil_la IS NULL
    """)
    op.alter_column(
        'venituri_autori', 'devine_disponibil_la', nullable=False,
        server_default=sa.text("CURRENT_TIMESTAMP + INTERVAL '30 days'"),
    )
    op.create_check_constraint('venituri_autori_suma_non_negativa_check', 'venituri_autori', 'suma_castigata >= 0')
    op.create_check_constraint('venituri_autori_comision_non_negativ_check', 'venituri_autori', 'comision_platforma >= 0')
    op.create_index('ix_venituri_autori_disponibilitate', 'venituri_autori', ['id_autor', 'este_anulat', 'devine_disponibil_la'])

    op.add_column('cereri_retragere', sa.Column('expira_la', sa.DateTime(timezone=True), nullable=True))
    op.execute("""
        UPDATE cereri_retragere
        SET expira_la = COALESCE(data_crearii, CURRENT_TIMESTAMP) + INTERVAL '7 days'
        WHERE expira_la IS NULL
    """)
    op.alter_column(
        'cereri_retragere', 'expira_la', nullable=False,
        server_default=sa.text("CURRENT_TIMESTAMP + INTERVAL '7 days'"),
    )
    op.drop_constraint('cereri_retragere_suma_pozitiva_check', 'cereri_retragere', type_='check')
    op.create_check_constraint('cereri_retragere_suma_pozitiva_check', 'cereri_retragere', 'suma > 0')
    op.drop_constraint('cereri_retragere_stare_check', 'cereri_retragere', type_='check')
    op.create_check_constraint(
        'cereri_retragere_stare_check', 'cereri_retragere',
        "stare IN ('in_asteptare', 'aprobata', 'respinsa', 'expirata')",
    )
    op.create_index('ix_cereri_retragere_autor_rezervare', 'cereri_retragere', ['id_autor', 'stare', 'expira_la'])


def downgrade() -> None:
    op.drop_index('ix_cereri_retragere_autor_rezervare', table_name='cereri_retragere')
    op.drop_constraint('cereri_retragere_stare_check', 'cereri_retragere', type_='check')
    op.create_check_constraint('cereri_retragere_stare_check', 'cereri_retragere', "stare IN ('in_asteptare', 'aprobata', 'respinsa')")
    op.drop_constraint('cereri_retragere_suma_pozitiva_check', 'cereri_retragere', type_='check')
    op.create_check_constraint('cereri_retragere_suma_pozitiva_check', 'cereri_retragere', 'suma >= 0')
    op.drop_column('cereri_retragere', 'expira_la')

    op.drop_index('ix_venituri_autori_disponibilitate', table_name='venituri_autori')
    op.drop_constraint('venituri_autori_comision_non_negativ_check', 'venituri_autori', type_='check')
    op.drop_constraint('venituri_autori_suma_non_negativa_check', 'venituri_autori', type_='check')
    op.drop_column('venituri_autori', 'devine_disponibil_la')
