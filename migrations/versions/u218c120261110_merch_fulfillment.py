"""Add an append-only physical merch movement journal; no inferred deliveries."""
from alembic import op
import sqlalchemy as sa

revision = 'u218c120261110'
down_revision = 'u218b20261110'
branch_labels = None
depends_on = None


def upgrade():
    op.create_table('merch_fulfillment_movements',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('order_item_id', sa.Integer(), sa.ForeignKey('merch_order_items.id', ondelete='RESTRICT'), nullable=False),
        sa.Column('kind', sa.String(24), nullable=False),
        sa.Column('quantity', sa.Integer(), nullable=False),
        sa.Column('occurred_on', sa.Date(), nullable=False),
        sa.Column('reason', sa.String(1000), nullable=False),
        sa.Column('actor_id', sa.Integer(), sa.ForeignKey('members.id', ondelete='RESTRICT'), nullable=False),
        sa.Column('action_id', sa.Integer(), sa.ForeignKey('merch_round_actions.id', ondelete='RESTRICT'), nullable=False, unique=True),
        sa.Column('void_of_id', sa.Integer(), sa.ForeignKey('merch_fulfillment_movements.id', ondelete='RESTRICT'), unique=True),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.CheckConstraint("(kind IN ('receipt','handover','member_return','supplier_return') AND quantity > 0 AND void_of_id IS NULL) OR (kind = 'void' AND quantity = 0 AND void_of_id IS NOT NULL)", name='ck_merch_fulfillment_kind'),
        sa.CheckConstraint('void_of_id IS NULL OR void_of_id <> id', name='ck_merch_fulfillment_not_self'))
    op.create_index('ix_merch_fulfillment_item', 'merch_fulfillment_movements', ['order_item_id'])


def downgrade():
    if op.get_bind().execute(sa.text('SELECT id FROM merch_fulfillment_movements LIMIT 1')).first():
        raise RuntimeError('Merch fulfillment history exists; downgrade refused')
    op.drop_table('merch_fulfillment_movements')
