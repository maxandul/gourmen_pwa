"""Retain legacy merch identities and introduce the documented v2 round model."""
from alembic import op
import sqlalchemy as sa

revision = 'u218a20261110'
down_revision = 'u217c2d20261110'
branch_labels = None
depends_on = None

LEGACY = ['merch_articles','merch_variants','merch_orders','merch_order_items']


def rename_pg_indexes(table, to_legacy):
    bind=op.get_bind()
    if bind.dialect.name != 'postgresql':
        return
    quote=bind.dialect.identifier_preparer.quote
    inspector=sa.inspect(bind)
    for constraint in [inspector.get_pk_constraint(table), *inspector.get_unique_constraints(table)]:
        old=constraint.get('name')
        if old:
            new='audit_legacy_'+old if to_legacy else old.removeprefix('audit_legacy_')
            if new != old:
                op.execute(sa.text(f'ALTER TABLE {quote(table)} RENAME CONSTRAINT {quote(old)} TO {quote(new)}'))


def upgrade():
    for name in LEGACY:
        op.rename_table(name,name+'_legacy')
        rename_pg_indexes(name+'_legacy',True)
    op.create_table('merch_colors',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('slug', sa.String(length=80), nullable=False),
    sa.Column('label', sa.String(length=160), nullable=False),
    sa.Column('sort_order', sa.Integer(), nullable=False),
    sa.Column('created_at', sa.DateTime(), nullable=False),
    sa.Column('updated_at', sa.DateTime(), nullable=True),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('slug')
    )
    op.create_table('merch_sizes',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('slug', sa.String(length=80), nullable=False),
    sa.Column('label', sa.String(length=160), nullable=False),
    sa.Column('sort_order', sa.Integer(), nullable=False),
    sa.Column('created_at', sa.DateTime(), nullable=False),
    sa.Column('updated_at', sa.DateTime(), nullable=True),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('slug')
    )
    op.create_table('merch_suppliers',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('name', sa.String(length=200), nullable=False),
    sa.Column('contact_email', sa.String(length=200), nullable=True),
    sa.Column('website_url', sa.String(length=500), nullable=True),
    sa.Column('notes', sa.Text(), nullable=True),
    sa.Column('is_archived', sa.Boolean(), nullable=False),
    sa.Column('created_at', sa.DateTime(), nullable=False),
    sa.Column('updated_at', sa.DateTime(), nullable=True),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_table('merch_articles',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('name', sa.String(length=200), nullable=False),
    sa.Column('description', sa.Text(), nullable=True),
    sa.Column('supplier_id', sa.Integer(), nullable=False),
    sa.Column('list_price_rappen', sa.Integer(), nullable=False),
    sa.Column('image_drive_file_id', sa.String(length=200), nullable=True),
    sa.Column('variant_schema', sa.JSON(), nullable=True),
    sa.Column('is_archived', sa.Boolean(), nullable=False),
    sa.Column('created_at', sa.DateTime(), nullable=False),
    sa.Column('updated_at', sa.DateTime(), nullable=True),
    sa.ForeignKeyConstraint(['supplier_id'], ['merch_suppliers.id'], ondelete='RESTRICT'),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_table('merch_rounds',
    sa.Column('version', sa.Integer(), server_default='0', nullable=False),
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('title', sa.String(length=200), nullable=False),
    sa.Column('description', sa.Text(), nullable=True),
    sa.Column('status', sa.Enum('DRAFT', 'OPEN', 'LOCKED', 'ORDERED_AT_SUPPLIER', 'DELIVERED', 'CLOSED', 'CANCELLED', name='merchroundstatus'), nullable=False),
    sa.Column('deadline_communicated', sa.Date(), nullable=True),
    sa.Column('subsidy_per_member_rappen', sa.Integer(), nullable=False),
    sa.Column('supplier_invoice_drive_file_id', sa.String(length=200), nullable=True),
    sa.Column('supplier_invoice_total_rappen', sa.Integer(), nullable=True),
    sa.Column('supplier_invoice_completed_at', sa.DateTime(), nullable=True),
    sa.Column('notes', sa.Text(), nullable=True),
    sa.Column('cancellation_reason', sa.Text(), nullable=True),
    sa.Column('marketing_chief_id', sa.Integer(), nullable=False),
    sa.Column('opened_at', sa.DateTime(), nullable=True),
    sa.Column('locked_at', sa.DateTime(), nullable=True),
    sa.Column('ordered_at', sa.DateTime(), nullable=True),
    sa.Column('delivered_at', sa.DateTime(), nullable=True),
    sa.Column('closed_at', sa.DateTime(), nullable=True),
    sa.Column('cancelled_at', sa.DateTime(), nullable=True),
    sa.Column('created_at', sa.DateTime(), nullable=False),
    sa.Column('updated_at', sa.DateTime(), nullable=True),
    sa.ForeignKeyConstraint(['marketing_chief_id'], ['members.id'], ondelete='RESTRICT'),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_table('merch_orders',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('round_id', sa.Integer(), nullable=False),
    sa.Column('member_id', sa.Integer(), nullable=False),
    sa.Column('status', sa.Enum('DRAFT', 'CONFIRMED', 'INVOICED', 'PICKED_UP', 'PAID', 'CANCELLED', name='merchorderv2status'), nullable=False),
    sa.Column('gross_amount_rappen', sa.Integer(), nullable=True),
    sa.Column('subsidy_amount_rappen', sa.Integer(), nullable=True),
    sa.Column('member_amount_due_rappen', sa.Integer(), nullable=True),
    sa.Column('confirmed_at', sa.DateTime(), nullable=True),
    sa.Column('invoiced_at', sa.DateTime(), nullable=True),
    sa.Column('picked_up_at', sa.DateTime(), nullable=True),
    sa.Column('picked_up_by_member_id', sa.Integer(), nullable=True),
    sa.Column('paid_at', sa.DateTime(), nullable=True),
    sa.Column('paid_by_member_id', sa.Integer(), nullable=True),
    sa.Column('cancelled_at', sa.DateTime(), nullable=True),
    sa.Column('cancellation_reason', sa.Text(), nullable=True),
    sa.Column('created_at', sa.DateTime(), nullable=False),
    sa.Column('updated_at', sa.DateTime(), nullable=True),
    sa.ForeignKeyConstraint(['member_id'], ['members.id'], ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['paid_by_member_id'], ['members.id'], ),
    sa.ForeignKeyConstraint(['picked_up_by_member_id'], ['members.id'], ),
    sa.ForeignKeyConstraint(['round_id'], ['merch_rounds.id'], ondelete='RESTRICT'),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('round_id', 'member_id', name='uq_round_member')
    )
    op.create_table('merch_round_actions',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('round_id', sa.Integer(), nullable=True),
    sa.Column('actor_id', sa.Integer(), nullable=False),
    sa.Column('action', sa.String(length=32), nullable=False),
    sa.Column('request_hash', sa.String(length=64), nullable=False),
    sa.Column('payload_json', sa.JSON(), nullable=False),
    sa.Column('before_json', sa.JSON(), nullable=False),
    sa.Column('after_json', sa.JSON(), nullable=False),
    sa.Column('created_at', sa.DateTime(), nullable=False),
    sa.ForeignKeyConstraint(['actor_id'], ['members.id'], ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['round_id'], ['merch_rounds.id'], ondelete='RESTRICT'),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('request_hash')
    )
    op.create_table('merch_round_supplier_invoices',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('round_id', sa.Integer(), nullable=False),
    sa.Column('drive_file_id', sa.String(length=200), nullable=True),
    sa.Column('original_filename', sa.String(length=255), nullable=True),
    sa.Column('created_at', sa.DateTime(), nullable=False),
    sa.ForeignKeyConstraint(['round_id'], ['merch_rounds.id'], ondelete='RESTRICT'),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_table('merch_variants',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('article_id', sa.Integer(), nullable=False),
    sa.Column('color_id', sa.Integer(), nullable=True),
    sa.Column('size_id', sa.Integer(), nullable=True),
    sa.Column('variant_key', sa.String(length=128), nullable=False),
    sa.Column('attributes', sa.JSON(), nullable=False),
    sa.Column('list_price_rappen', sa.Integer(), nullable=True),
    sa.Column('is_active', sa.Boolean(), nullable=False),
    sa.Column('created_at', sa.DateTime(), nullable=False),
    sa.Column('updated_at', sa.DateTime(), nullable=True),
    sa.ForeignKeyConstraint(['article_id'], ['merch_articles.id'], ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['color_id'], ['merch_colors.id'], ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['size_id'], ['merch_sizes.id'], ondelete='RESTRICT'),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('article_id', 'variant_key', name='uq_nv2_merch_variants_article_variant_key')
    )
    op.create_table('merch_round_items',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('round_id', sa.Integer(), nullable=False),
    sa.Column('variant_id', sa.Integer(), nullable=False),
    sa.Column('list_price_snapshot_rappen', sa.Integer(), nullable=False),
    sa.Column('effective_supplier_price_rappen', sa.Integer(), nullable=True),
    sa.Column('member_price_rappen', sa.Integer(), nullable=True),
    sa.ForeignKeyConstraint(['round_id'], ['merch_rounds.id'], ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['variant_id'], ['merch_variants.id'], ondelete='RESTRICT'),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('round_id', 'variant_id', name='uq_round_variant')
    )
    op.create_table('merch_order_items',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('order_id', sa.Integer(), nullable=False),
    sa.Column('round_item_id', sa.Integer(), nullable=False),
    sa.Column('quantity', sa.Integer(), nullable=False),
    sa.Column('unit_price_at_confirm_rappen', sa.Integer(), nullable=False),
    sa.Column('unit_price_final_rappen', sa.Integer(), nullable=True),
    sa.Column('created_at', sa.DateTime(), nullable=False),
    sa.ForeignKeyConstraint(['order_id'], ['merch_orders.id'], ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['round_item_id'], ['merch_round_items.id'], ondelete='RESTRICT'),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('order_id', 'round_item_id', name='uq_order_round_item')
    )
    with op.batch_alter_table('member_claims') as batch:
        batch.add_column(sa.Column('merch_v2_order_id',sa.Integer(),nullable=True))
        batch.create_foreign_key('fk_claim_merch_v2','merch_orders',['merch_v2_order_id'],['id'],ondelete='RESTRICT')
        batch.create_unique_constraint('uq_claim_merch_v2',['merch_v2_order_id'])


def downgrade():
    bind=op.get_bind()
    for name in NEW_TABLES:
        if bind.execute(sa.text('SELECT id FROM '+name+' LIMIT 1')).first():
            raise RuntimeError('Merch v2 history exists; downgrade refused')
    if bind.execute(sa.text('SELECT id FROM member_claims WHERE merch_v2_order_id IS NOT NULL LIMIT 1')).first():
        raise RuntimeError('Merch v2 claim exists; downgrade refused')
    with op.batch_alter_table('member_claims') as batch:
        batch.drop_constraint('uq_claim_merch_v2',type_='unique')
        batch.drop_constraint('fk_claim_merch_v2',type_='foreignkey')
        batch.drop_column('merch_v2_order_id')
    for name in reversed(NEW_TABLES):
        op.drop_table(name)
    if bind.dialect.name == 'postgresql':
        for name in ['merchroundstatus','merchorderv2status']:
            sa.Enum(name=name).drop(bind,checkfirst=True)
    for name in reversed(LEGACY):
        rename_pg_indexes(name+'_legacy',False)
        op.rename_table(name+'_legacy',name)

NEW_TABLES = ['merch_colors', 'merch_sizes', 'merch_suppliers', 'merch_articles', 'merch_rounds', 'merch_orders', 'merch_round_actions', 'merch_round_supplier_invoices', 'merch_variants', 'merch_round_items', 'merch_order_items']
