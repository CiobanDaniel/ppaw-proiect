"""Adaugă format explicit pentru conținutul capitolelor.

Revision ID: f8b4e1d3c729
Revises: d6f2a8c5b9e4
"""

from alembic import op
import sqlalchemy as sa

revision = 'f8b4e1d3c729'
down_revision = 'd6f2a8c5b9e4'
branch_labels = None
depends_on = None


def upgrade():
    op.add_column('capitole', sa.Column('format_continut', sa.String(20), nullable=False, server_default='text'))
    op.create_check_constraint('capitole_format_continut_check', 'capitole', "format_continut IN ('text', 'markdown')")


def downgrade():
    op.drop_constraint('capitole_format_continut_check', 'capitole', type_='check')
    op.drop_column('capitole', 'format_continut')
