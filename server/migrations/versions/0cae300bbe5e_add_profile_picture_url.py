"""add_profile_picture_url

Revision ID: 0cae300bbe5e
Revises: c8be81703f52
Create Date: 2025-10-25 23:12:25.389948

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '0cae300bbe5e'
down_revision = 'c8be81703f52'
branch_labels = None
depends_on = None


def upgrade():
    op.add_column('users', sa.Column('profile_picture_url', sa.String(length=500), nullable=True))


def downgrade():
    op.drop_column('users', 'profile_picture_url')
