"""Add classified merch invoices, commercial credits and actual cash links."""
from alembic import op
import sqlalchemy as sa
revision = 'u218b20261110'
down_revision = 'u218a20261110'
branch_labels = None
depends_on = None


def upgrade():
    with op.batch_alter_table('merch_round_supplier_invoices') as batch:
        batch.add_column(sa.Column('supplier_id',sa.Integer()))
        batch.add_column(sa.Column('reference',sa.String(160)))
        batch.add_column(sa.Column('invoice_date',sa.Date()))
        for name in ['original_total_rappen','total_rappen','member_part_rappen','subsidy_part_rappen']:
            batch.add_column(sa.Column(name,sa.Integer()))
        for name in ['version','revision']:
            batch.add_column(sa.Column(name,sa.Integer(),nullable=False,server_default='0'))
        batch.create_foreign_key('fk_merch_invoice_supplier','merch_suppliers',['supplier_id'],['id'],ondelete='RESTRICT')
        batch.create_unique_constraint('uq_merch_supplier_reference',['round_id','supplier_id','reference'])
    with op.batch_alter_table('merch_order_items') as batch:
        batch.add_column(sa.Column('cancelled_quantity',sa.Integer(),nullable=False,server_default='0'))
    op.create_table('merch_invoice_lines',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('invoice_id', sa.Integer(), nullable=False),
    sa.Column('order_item_id', sa.Integer(), nullable=False),
    sa.Column('quantity', sa.Integer(), nullable=False),
    sa.Column('cancelled_quantity', sa.Integer(), server_default='0', nullable=False),
    sa.CheckConstraint('quantity > 0 AND cancelled_quantity >= 0 AND cancelled_quantity <= quantity', name='ck_merch_invoice_quantity'),
    sa.ForeignKeyConstraint(['invoice_id'], ['merch_round_supplier_invoices.id'], ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['order_item_id'], ['merch_order_items.id'], ondelete='RESTRICT'),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_table('merch_invoice_credits',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('invoice_id', sa.Integer(), nullable=False),
    sa.Column('action_id', sa.Integer(), nullable=False),
    sa.Column('credit_date', sa.Date(), nullable=False),
    sa.Column('amount_rappen', sa.Integer(), nullable=False),
    sa.Column('reason', sa.String(length=1000), nullable=False),
    sa.CheckConstraint('amount_rappen >= 0', name='ck_merch_credit_amount'),
    sa.ForeignKeyConstraint(['action_id'], ['merch_round_actions.id'], ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['invoice_id'], ['merch_round_supplier_invoices.id'], ondelete='RESTRICT'),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('action_id')
    )
    op.create_table('merch_finance_allocations',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('invoice_id', sa.Integer(), nullable=True),
    sa.Column('claim_id', sa.Integer(), nullable=True),
    sa.Column('allocation_id', sa.Integer(), nullable=False),
    sa.Column('action_id', sa.Integer(), nullable=False),
    sa.Column('kind', sa.String(length=24), nullable=False),
    sa.Column('revision', sa.Integer(), nullable=False),
    sa.Column('basis_json', sa.JSON(), nullable=False),
    sa.CheckConstraint("(kind IN ('supplier_payment','supplier_refund') AND invoice_id IS NOT NULL AND claim_id IS NULL) OR (kind='member_refund' AND invoice_id IS NULL AND claim_id IS NOT NULL)", name='ck_merch_finance_source'),
    sa.ForeignKeyConstraint(['action_id'], ['merch_round_actions.id'], ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['allocation_id'], ['bank_payment_allocations.id'], ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['claim_id'], ['member_claims.id'], ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['invoice_id'], ['merch_round_supplier_invoices.id'], ondelete='RESTRICT'),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('allocation_id')
    )


def downgrade():
    bind=op.get_bind()
    for table in ['merch_finance_allocations','merch_invoice_credits','merch_invoice_lines']:
        if bind.execute(sa.text('SELECT id FROM '+table+' LIMIT 1')).first():
            raise RuntimeError('Merch finance history exists; downgrade refused')
    if bind.execute(sa.text('SELECT id FROM merch_round_supplier_invoices WHERE supplier_id IS NOT NULL OR reference IS NOT NULL OR invoice_date IS NOT NULL OR original_total_rappen IS NOT NULL OR total_rappen IS NOT NULL OR member_part_rappen IS NOT NULL OR subsidy_part_rappen IS NOT NULL OR version <> 0 OR revision <> 0 LIMIT 1')).first() or bind.execute(sa.text('SELECT id FROM merch_order_items WHERE cancelled_quantity <> 0 LIMIT 1')).first():
        raise RuntimeError('Merch financial invoice exists; downgrade refused')
    for table in ['merch_finance_allocations','merch_invoice_credits','merch_invoice_lines']:
        op.drop_table(table)
    with op.batch_alter_table('merch_order_items') as batch:
        batch.drop_column('cancelled_quantity')
    with op.batch_alter_table('merch_round_supplier_invoices') as batch:
        batch.drop_constraint('uq_merch_supplier_reference',type_='unique')
        batch.drop_constraint('fk_merch_invoice_supplier',type_='foreignkey')
        for name in ['revision','version','subsidy_part_rappen','member_part_rappen','total_rappen','original_total_rappen','invoice_date','reference','supplier_id']:
            batch.drop_column(name)
