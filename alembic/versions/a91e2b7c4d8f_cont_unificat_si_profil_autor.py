"""Separă drepturile de admin de statutul de creator al unui cont unic.

Revision ID: a91e2b7c4d8f
Revises: c4d8e1f6a9b3
Create Date: 2026-11-23
"""

from alembic import op
import sqlalchemy as sa


revision = 'a91e2b7c4d8f'
down_revision = 'c4d8e1f6a9b3'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        'roluri',
        sa.Column('cod', sa.String(length=50), nullable=False),
        sa.Column('descriere', sa.String(length=255), nullable=True),
        sa.PrimaryKeyConstraint('cod'),
    )
    op.create_table(
        'utilizator_roluri',
        sa.Column('id_utilizator', sa.Integer(), nullable=False),
        sa.Column('cod_rol', sa.String(length=50), nullable=False),
        sa.Column('data_acordarii', sa.DateTime(timezone=True), server_default=sa.text('CURRENT_TIMESTAMP'), nullable=False),
        sa.ForeignKeyConstraint(['cod_rol'], ['roluri.cod'], name='utilizator_roluri_cod_rol_fkey', ondelete='RESTRICT'),
        sa.ForeignKeyConstraint(['id_utilizator'], ['utilizatori.id'], name='utilizator_roluri_id_utilizator_fkey', ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id_utilizator', 'cod_rol', name='utilizator_roluri_pkey'),
    )
    op.create_table(
        'profiluri_autori',
        sa.Column('id_utilizator', sa.Integer(), nullable=False),
        sa.Column('stare_creator', sa.String(length=20), server_default=sa.text("'neactiv'"), nullable=False),
        sa.Column('stare_verificare_retragere', sa.String(length=20), server_default=sa.text("'neinceputa'"), nullable=False),
        sa.Column('data_activarii', sa.DateTime(timezone=True), nullable=True),
        sa.Column('ultima_publicare_la', sa.DateTime(timezone=True), nullable=True),
        sa.Column('verificat_la', sa.DateTime(timezone=True), nullable=True),
        sa.Column('suspendat_la', sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint("stare_creator IN ('neactiv', 'nevalidat', 'activ', 'suspendat')", name='profiluri_autori_stare_creator_check'),
        sa.CheckConstraint("stare_verificare_retragere IN ('neinceputa', 'in_verificare', 'verificat', 'respins', 'suspendat')", name='profiluri_autori_verificare_retragere_check'),
        sa.ForeignKeyConstraint(['id_utilizator'], ['utilizatori.id'], name='profiluri_autori_id_utilizator_fkey', ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id_utilizator', name='profiluri_autori_pkey'),
    )
    op.execute("INSERT INTO roluri (cod, descriere) VALUES ('admin', 'Administrarea platformei')")
    op.execute("""
        INSERT INTO utilizator_roluri (id_utilizator, cod_rol)
        SELECT id, 'admin' FROM utilizatori
        WHERE rol = 'admin' AND NOT este_sters
    """)
    op.execute("""
        INSERT INTO profiluri_autori (id_utilizator, stare_creator, data_activarii)
        SELECT id, 'activ', CURRENT_TIMESTAMP FROM utilizatori
        WHERE rol = 'autor' AND NOT este_sters
    """)


def downgrade() -> None:
    op.drop_table('profiluri_autori')
    op.drop_table('utilizator_roluri')
    op.drop_table('roluri')
