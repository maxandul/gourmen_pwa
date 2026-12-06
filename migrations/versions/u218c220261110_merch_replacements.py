"""Preserve original positions and journal explicit replacement consent."""
from alembic import op
import sqlalchemy as sa

revision = 'u218c220261110'
down_revision = 'u218c120261110'
branch_labels = None
depends_on = None


def upgrade():
    # Native constraint alteration on PostgreSQL avoids copying referenced history.
    with op.batch_alter_table('merch_order_items') as batch:
        batch.drop_constraint('uq_order_round_item', type_='unique')
    op.create_table('merch_replacements',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('round_id', sa.Integer(), sa.ForeignKey('merch_rounds.id', ondelete='RESTRICT'), nullable=False),
        sa.Column('source_line_id', sa.Integer(), sa.ForeignKey('merch_invoice_lines.id', ondelete='RESTRICT'), nullable=False),
        sa.Column('variant_id', sa.Integer(), sa.ForeignKey('merch_variants.id', ondelete='RESTRICT'), nullable=False),
        sa.Column('member_id', sa.Integer(), sa.ForeignKey('members.id', ondelete='RESTRICT'), nullable=False),
        sa.Column('status', sa.String(24), nullable=False),
        sa.Column('version', sa.Integer(), nullable=False),
        sa.Column('proposal_json', sa.JSON(), nullable=False),
        sa.Column('basis_hash', sa.String(64), nullable=False),
        sa.Column('created_action_id', sa.Integer(), sa.ForeignKey('merch_round_actions.id', ondelete='RESTRICT'), nullable=False, unique=True),
        sa.Column('last_action_id', sa.Integer(), sa.ForeignKey('merch_round_actions.id', ondelete='RESTRICT'), nullable=False, unique=True),
        sa.Column('replacement_item_id', sa.Integer(), sa.ForeignKey('merch_order_items.id', ondelete='RESTRICT'), unique=True),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.CheckConstraint("status IN ('offered','accepted','declined','managed','applied','withdrawn')", name='ck_merch_replacement_status'),
        sa.CheckConstraint('version >= 0', name='ck_merch_replacement_version'),
        sa.CheckConstraint("(status = 'applied' AND replacement_item_id IS NOT NULL) OR (status <> 'applied' AND replacement_item_id IS NULL)", name='ck_merch_replacement_item'))
    op.create_index('ix_merch_replacement_round', 'merch_replacements', ['round_id'])


def downgrade():
    conn = op.get_bind()
    if conn.execute(sa.text('SELECT id FROM merch_replacements LIMIT 1')).first():
        raise RuntimeError('Merch replacement history exists; downgrade refused')
    if conn.execute(sa.text('SELECT order_id FROM merch_order_items GROUP BY order_id, round_item_id HAVING COUNT(*) > 1 LIMIT 1')).first():
        raise RuntimeError('Repeated execution history exists; downgrade refused')
    op.drop_table('merch_replacements')
    with op.batch_alter_table('merch_order_items') as batch:
        batch.create_unique_constraint('uq_order_round_item', ['order_id', 'round_item_id'])
