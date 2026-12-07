"""Video MP4 pentru capitole.

Revision ID: b2f7c18e460d
Revises: a6b2e9c14d03
"""
from alembic import op
import sqlalchemy as sa

revision = 'b2f7c18e460d'
down_revision = 'a6b2e9c14d03'
branch_labels = None
depends_on = None


def upgrade():
    op.create_table('video_capitole',
        sa.Column('id_capitol', sa.Integer(), nullable=False),
        sa.Column('dimensiune', sa.Integer(), nullable=False),
        sa.Column('date', sa.LargeBinary(), nullable=False),
        sa.ForeignKeyConstraint(['id_capitol'], ['capitole.id'], ondelete='CASCADE', name='video_capitole_id_capitol_fkey'),
        sa.PrimaryKeyConstraint('id_capitol', name='video_capitole_pkey'),
        sa.CheckConstraint('dimensiune > 0 AND dimensiune <= 52428800', name='video_capitole_dimensiune_check'))


def downgrade():
    op.drop_table('video_capitole')
