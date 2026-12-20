"""UX-6a Merch: Bestellrunden (Steckbrief MERCH_DATENMODELL, bestaetigt 20.12.2026).

Legt nur Neues an:
- Tabellen merch_rounds, merch_round_items, merch_round_orders,
  merch_round_order_items (leer),
- Spalte member_claims.merch_round_order_id (leer erlaubt, FK, Index),
- Spalte receipts.merch_round_id (leer erlaubt, FK, Index),
- Audit-Aktionen MERCH_ROUND_* (nur PostgreSQL-Enum).

Liest und aendert keine bestehenden Daten. merch_orders, merch_order_items,
merch_articles, merch_variants, member_claims und receipts behalten Anzahl und
Inhalt; die zwei neuen Spalten sind in allen bestehenden Zeilen leer.

Downgrade entfernt die neuen Spalten und Tabellen (nur sinnvoll, solange noch
keine Runde angelegt ist). Werte eines PostgreSQL-Enums lassen sich nicht
entfernen; die Audit-Aktionen bleiben stehen.
"""
from alembic import op
import sqlalchemy as sa

revision = 'u60120261220'
down_revision = 'u40320261216'
branch_labels = None
depends_on = None

ROUND_STATUS = ('ENTWURF', 'OFFEN', 'GESCHLOSSEN', 'BESTELLT', 'PREISE_FEST', 'BELEG_ERLEDIGT', 'GELIEFERT', 'ABGEBROCHEN')
ORDER_STATUS = ('EINGEREICHT', 'STORNIERT', 'VERRECHNET')
AUDIT_ACTIONS = ('MERCH_ROUND_STEP', 'MERCH_ROUND_PRICES_SET', 'MERCH_ROUND_CANCEL', 'MERCH_ROUND_DELETE',
                 'MERCH_ROUND_HANDOVER')


def upgrade():
    round_status = sa.Enum(*ROUND_STATUS, name='merchroundstatus')
    order_status = sa.Enum(*ORDER_STATUS, name='merchroundorderstatus')

    op.create_table(
        'merch_rounds',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('title', sa.String(120), nullable=False),
        sa.Column('description', sa.Text()),
        sa.Column('supplier', sa.String(120)),
        sa.Column('deadline', sa.Date()),
        sa.Column('subsidy_rappen', sa.Integer(), nullable=False),
        sa.Column('status', round_status, nullable=False),
        sa.Column('invoice_rappen', sa.Integer()),
        sa.Column('cancel_reason', sa.String(500)),
        sa.Column('created_by_id', sa.Integer(), sa.ForeignKey('members.id', ondelete='SET NULL'), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime()),
        sa.Column('opened_at', sa.DateTime()),
        sa.Column('closed_at', sa.DateTime()),
        sa.Column('ordered_at', sa.DateTime()),
        sa.Column('priced_at', sa.DateTime()),
        sa.Column('receipt_done_at', sa.DateTime()),
        sa.Column('delivered_at', sa.DateTime()),
        sa.Column('cancelled_at', sa.DateTime()),
    )
    op.create_index('ix_merch_rounds_status', 'merch_rounds', ['status'])

    op.create_table(
        'merch_round_items',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('round_id', sa.Integer(), sa.ForeignKey('merch_rounds.id', ondelete='CASCADE'), nullable=False),
        sa.Column('variant_id', sa.Integer(), sa.ForeignKey('merch_variants.id', ondelete='RESTRICT'), nullable=False),
        sa.Column('article_name', sa.String(200), nullable=False),
        sa.Column('color', sa.String(50), nullable=False),
        sa.Column('size', sa.String(20), nullable=False),
        sa.Column('provisional_price_rappen', sa.Integer(), nullable=False),
        sa.Column('final_price_rappen', sa.Integer()),
        sa.UniqueConstraint('round_id', 'variant_id', name='uq_merch_round_items_round_variant'),
    )
    op.create_index('ix_merch_round_items_round_id', 'merch_round_items', ['round_id'])
    op.create_index('ix_merch_round_items_variant_id', 'merch_round_items', ['variant_id'])

    op.create_table(
        'merch_round_orders',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('round_id', sa.Integer(), sa.ForeignKey('merch_rounds.id', ondelete='CASCADE'), nullable=False),
        sa.Column('member_id', sa.Integer(), sa.ForeignKey('members.id', ondelete='RESTRICT'), nullable=False),
        sa.Column('status', order_status, nullable=False),
        sa.Column('goods_rappen', sa.Integer(), nullable=False),
        sa.Column('subsidy_rappen', sa.Integer(), nullable=False),
        sa.Column('due_rappen', sa.Integer(), nullable=False),
        sa.Column('submitted_at', sa.DateTime()),
        sa.Column('cancelled_at', sa.DateTime()),
        sa.Column('handed_over_at', sa.DateTime()),
        sa.Column('handed_over_by_id', sa.Integer(), sa.ForeignKey('members.id', ondelete='SET NULL'), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime()),
        sa.UniqueConstraint('round_id', 'member_id', name='uq_merch_round_orders_round_member'),
    )
    op.create_index('ix_merch_round_orders_round_id', 'merch_round_orders', ['round_id'])
    op.create_index('ix_merch_round_orders_member_id', 'merch_round_orders', ['member_id'])
    op.create_index('ix_merch_round_orders_status', 'merch_round_orders', ['status'])

    op.create_table(
        'merch_round_order_items',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('order_id', sa.Integer(), sa.ForeignKey('merch_round_orders.id', ondelete='CASCADE'), nullable=False),
        sa.Column('round_item_id', sa.Integer(), sa.ForeignKey('merch_round_items.id', ondelete='RESTRICT'), nullable=False),
        sa.Column('quantity', sa.Integer(), nullable=False),
        sa.Column('submitted_price_rappen', sa.Integer(), nullable=False),
        sa.Column('final_price_rappen', sa.Integer()),
        sa.UniqueConstraint('order_id', 'round_item_id', name='uq_merch_round_order_items_order_item'),
    )
    op.create_index('ix_merch_round_order_items_order_id', 'merch_round_order_items', ['order_id'])
    op.create_index('ix_merch_round_order_items_round_item_id', 'merch_round_order_items', ['round_item_id'])

    with op.batch_alter_table('member_claims') as batch:
        batch.add_column(sa.Column('merch_round_order_id', sa.Integer(), nullable=True))
        batch.create_foreign_key('fk_member_claims_merch_round_order_id', 'merch_round_orders',
                                 ['merch_round_order_id'], ['id'], ondelete='RESTRICT')
        batch.create_index('ix_member_claims_merch_round_order_id', ['merch_round_order_id'])

    with op.batch_alter_table('receipts') as batch:
        batch.add_column(sa.Column('merch_round_id', sa.Integer(), nullable=True))
        batch.create_foreign_key('fk_receipts_merch_round_id', 'merch_rounds',
                                 ['merch_round_id'], ['id'], ondelete='SET NULL')
        batch.create_index('ix_receipts_merch_round_id', ['merch_round_id'])

    if op.get_bind().dialect.name == 'postgresql':
        for value in AUDIT_ACTIONS:
            op.execute(f"ALTER TYPE auditaction ADD VALUE IF NOT EXISTS '{value}'")


def downgrade():
    with op.batch_alter_table('receipts') as batch:
        batch.drop_index('ix_receipts_merch_round_id')
        batch.drop_constraint('fk_receipts_merch_round_id', type_='foreignkey')
        batch.drop_column('merch_round_id')
    with op.batch_alter_table('member_claims') as batch:
        batch.drop_index('ix_member_claims_merch_round_order_id')
        batch.drop_constraint('fk_member_claims_merch_round_order_id', type_='foreignkey')
        batch.drop_column('merch_round_order_id')
    op.drop_table('merch_round_order_items')
    op.drop_table('merch_round_orders')
    op.drop_table('merch_round_items')
    op.drop_table('merch_rounds')
    if op.get_bind().dialect.name == 'postgresql':
        op.execute('DROP TYPE IF EXISTS merchroundorderstatus')
        op.execute('DROP TYPE IF EXISTS merchroundstatus')
