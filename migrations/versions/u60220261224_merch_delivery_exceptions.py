"""UX-6b Merch: Lieferausnahmen (Steckbrief MERCH_LIEFERAUSNAHMEN, bestaetigt 24.12.2026).

Legt nur Neues an:
- Tabelle merch_round_order_changes (leer): Verlauf und Ersatzangebote je
  Rundenbestellung,
- Spalte merch_round_order_items.missing_quantity (Standard 0, fehlende Menge
  bei Teillieferung),
- Spalte claim_refund_payments.merch_change_id (leer erlaubt, FK): Bankausgang
  einer Merch-Rueckzahlung (L7 = R1),
- Audit-Aktion MERCH_ROUND_ORDER_CHANGE (nur PostgreSQL-Enum).

Einzige Lockerung: claim_refund_payments.correction_id darf leer sein. Eine
Pruefung verlangt genau einen Verweis (BillBro-Korrektur oder Merch-Aenderung);
alle bestehenden Zeilen haben ihre Korrektur und erfuellen sie. Werte bestehender
Zeilen aendern sich nicht.

Downgrade entfernt das Neue wieder (nur sinnvoll, solange keine Merch-Rueckzahlung
abgeglichen ist; sonst bricht NOT NULL ab). Werte eines PostgreSQL-Enums lassen sich
nicht entfernen; die Audit-Aktion bleibt stehen.
"""
from alembic import op
import sqlalchemy as sa

revision = 'u60220261224'
down_revision = 'u60120261220'
branch_labels = None
depends_on = None

CHANGE_KIND = ('STORNO', 'ERSATZ', 'FEHLT', 'NACHLIEFERUNG', 'AUSFALL')
CHANGE_STATE = ('ERLEDIGT', 'ANGEBOTEN', 'ANGENOMMEN', 'ABGELEHNT', 'ZURUECKGEZOGEN')
CHECK_NAME = 'ck_claim_refund_payments_one_source'


def upgrade():
    op.create_table(
        'merch_round_order_changes',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('order_id', sa.Integer(), sa.ForeignKey('merch_round_orders.id', ondelete='RESTRICT'), nullable=False),
        sa.Column('kind', sa.Enum(*CHANGE_KIND, name='merchorderchangekind'), nullable=False),
        sa.Column('state', sa.Enum(*CHANGE_STATE, name='merchorderchangestate'), nullable=False),
        sa.Column('reason_kind', sa.String(30)),
        sa.Column('reason', sa.String(500)),
        sa.Column('message', sa.String(500)),
        sa.Column('round_item_id', sa.Integer(), sa.ForeignKey('merch_round_items.id', ondelete='RESTRICT'), nullable=False),
        sa.Column('item_label', sa.String(300), nullable=False),
        sa.Column('quantity', sa.Integer(), nullable=False),
        sa.Column('replacement_variant_id', sa.Integer(), sa.ForeignKey('merch_variants.id', ondelete='RESTRICT')),
        sa.Column('replacement_label', sa.String(300)),
        sa.Column('replacement_price_rappen', sa.Integer()),
        sa.Column('goods_before_rappen', sa.Integer(), nullable=False),
        sa.Column('goods_after_rappen', sa.Integer(), nullable=False),
        sa.Column('due_before_rappen', sa.Integer(), nullable=False),
        sa.Column('due_after_rappen', sa.Integer(), nullable=False),
        sa.Column('paid_rappen', sa.Integer(), nullable=False),
        sa.Column('created_by_id', sa.Integer(), sa.ForeignKey('members.id', ondelete='SET NULL'), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('decided_by_id', sa.Integer(), sa.ForeignKey('members.id', ondelete='SET NULL'), nullable=True),
        sa.Column('decided_at', sa.DateTime()),
    )
    op.create_index('ix_merch_round_order_changes_order_id', 'merch_round_order_changes', ['order_id'])
    op.create_index('ix_merch_round_order_changes_state', 'merch_round_order_changes', ['state'])

    with op.batch_alter_table('merch_round_order_items') as batch:
        batch.add_column(sa.Column('missing_quantity', sa.Integer(), nullable=False, server_default='0'))

    with op.batch_alter_table('claim_refund_payments') as batch:
        batch.add_column(sa.Column('merch_change_id', sa.Integer(), nullable=True))
        batch.create_foreign_key('fk_claim_refund_payments_merch_change_id', 'merch_round_order_changes',
                                 ['merch_change_id'], ['id'], ondelete='RESTRICT')
        batch.alter_column('correction_id', existing_type=sa.Integer(), nullable=True)
        batch.create_check_constraint(CHECK_NAME, '(correction_id IS NULL) <> (merch_change_id IS NULL)')

    if op.get_bind().dialect.name == 'postgresql':
        op.execute("ALTER TYPE auditaction ADD VALUE IF NOT EXISTS 'MERCH_ROUND_ORDER_CHANGE'")


def downgrade():
    with op.batch_alter_table('claim_refund_payments') as batch:
        batch.drop_constraint(CHECK_NAME, type_='check')
        batch.alter_column('correction_id', existing_type=sa.Integer(), nullable=False)
        batch.drop_constraint('fk_claim_refund_payments_merch_change_id', type_='foreignkey')
        batch.drop_column('merch_change_id')
    with op.batch_alter_table('merch_round_order_items') as batch:
        batch.drop_column('missing_quantity')
    op.drop_table('merch_round_order_changes')
    if op.get_bind().dialect.name == 'postgresql':
        op.execute('DROP TYPE IF EXISTS merchorderchangestate')
        op.execute('DROP TYPE IF EXISTS merchorderchangekind')
