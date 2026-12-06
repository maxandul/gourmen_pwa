"""Bind successful legacy order attempts without rewriting historical orders."""
from alembic import op
import sqlalchemy as sa

revision = 'a05220261129'
down_revision = 'a11120261119'
branch_labels = None
depends_on = None


def upgrade():
    op.create_table('merch_order_attempts',
        sa.Column('token_hash', sa.String(64), primary_key=True),
        sa.Column('member_id', sa.Integer(), sa.ForeignKey('members.id', ondelete='RESTRICT'), nullable=False),
        sa.Column('request_hash', sa.String(64), nullable=False),
        sa.Column('order_id', sa.Integer(), sa.ForeignKey('merch_orders_legacy.id', ondelete='RESTRICT'), nullable=False, unique=True),
        sa.Column('created_at', sa.DateTime(), nullable=False),
    )
    op.create_index('ix_merch_order_attempts_member_id', 'merch_order_attempts', ['member_id'])


def downgrade():
    if op.get_bind().execute(sa.text('SELECT count(*) FROM merch_order_attempts')).scalar():
        raise RuntimeError('Saved order attempts exist; downgrade refused to preserve replay protection')
    op.drop_table('merch_order_attempts')
