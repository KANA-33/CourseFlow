"""Add password credentials, revocable account sessions and login throttling."""
from alembic import op
import sqlalchemy as sa

revision='0004_account_auth'
down_revision='0003_canvas_sync_state'
branch_labels=None
depends_on=None


def upgrade():
    op.create_table('account_credentials',
        sa.Column('user_id',sa.Integer(),sa.ForeignKey('users.id',ondelete='CASCADE'),primary_key=True),
        sa.Column('email',sa.String(254),nullable=False,unique=True),
        sa.Column('password_hash',sa.String(255),nullable=False),
        sa.Column('active',sa.Boolean(),nullable=False,server_default=sa.true()))
    op.create_table('account_sessions',
        sa.Column('token_hash',sa.String(64),primary_key=True),
        sa.Column('user_id',sa.Integer(),sa.ForeignKey('account_credentials.user_id',ondelete='CASCADE'),nullable=False),
        sa.Column('created_at',sa.DateTime(timezone=True),nullable=False),
        sa.Column('expires_at',sa.DateTime(timezone=True),nullable=False),
        sa.Column('revoked_at',sa.DateTime(timezone=True)))
    op.create_index('ix_account_sessions_user_id','account_sessions',['user_id'])
    op.create_index('ix_account_sessions_expires_at','account_sessions',['expires_at'])
    op.create_table('auth_rate_buckets',
        sa.Column('bucket_key',sa.String(64),primary_key=True),
        sa.Column('count',sa.Integer(),nullable=False),
        sa.Column('expires_at',sa.DateTime(timezone=True),nullable=False))
    op.create_index('ix_auth_rate_buckets_expires_at','auth_rate_buckets',['expires_at'])


def downgrade():
    op.drop_table('auth_rate_buckets')
    op.drop_table('account_sessions')
    op.drop_table('account_credentials')
