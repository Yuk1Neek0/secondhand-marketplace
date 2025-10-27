"""add_user_profile_fields

Revision ID: c8be81703f52
Revises: 2a86b79a8718
Create Date: 2025-10-25 22:45:52.817046

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'c8be81703f52'
down_revision = '2a86b79a8718'
branch_labels = None
depends_on = None


def upgrade():
    # Add new profile fields to users table
    op.add_column('users', sa.Column('name', sa.String(length=100), nullable=True))
    op.add_column('users', sa.Column('username', sa.String(length=50), nullable=True))
    op.add_column('users', sa.Column('home_address', sa.String(length=200), nullable=True))
    op.add_column('users', sa.Column('description', sa.Text(), nullable=True))
    op.add_column('users', sa.Column('birthday', sa.Date(), nullable=True))
    op.add_column('users', sa.Column('gender', sa.String(length=20), nullable=True))
    op.add_column('users', sa.Column('email', sa.String(length=120), nullable=True))
    op.add_column('users', sa.Column('is_registered', sa.Boolean(), nullable=False, server_default='false'))

    # Create unique constraint on username
    op.create_unique_constraint('uq_users_username', 'users', ['username'])


def downgrade():
    # Drop unique constraint
    op.drop_constraint('uq_users_username', 'users', type_='unique')

    # Drop columns in reverse order
    op.drop_column('users', 'is_registered')
    op.drop_column('users', 'email')
    op.drop_column('users', 'gender')
    op.drop_column('users', 'birthday')
    op.drop_column('users', 'description')
    op.drop_column('users', 'home_address')
    op.drop_column('users', 'username')
    op.drop_column('users', 'name')
