"""Persist sync progress, timestamps and per-account visible resource snapshots."""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import JSONB

revision = '0003_canvas_sync_state'
down_revision = '0002_document_embeddings'
branch_labels = None
depends_on = None


def upgrade():
    json_type=sa.JSON().with_variant(JSONB(),'postgresql')
    op.create_table('canvas_sync_states',
        sa.Column('user_id',sa.Integer(),sa.ForeignKey('users.id',ondelete='CASCADE'),primary_key=True),
        sa.Column('run_id',sa.String(36)),
        sa.Column('status',sa.String(32),nullable=False,server_default='idle'),
        sa.Column('started_at',sa.DateTime(timezone=True)),sa.Column('finished_at',sa.DateTime(timezone=True)),
        sa.Column('heartbeat_at',sa.DateTime(timezone=True)),sa.Column('last_success_at',sa.DateTime(timezone=True)),
        sa.Column('progress',sa.Integer(),nullable=False,server_default='0'),sa.Column('message',sa.String(500)),
        sa.Column('warnings',json_type,nullable=False),sa.Column('counts',json_type,nullable=False),
        sa.Column('snapshot',json_type))


def downgrade():
    op.drop_table('canvas_sync_states')
