"""Keep replaced claims and trace G1 credits, outlays and real bank outflows."""
from alembic import op
import sqlalchemy as sa

revision = 'u217c2c20261110'
down_revision = 'u217c2a20261110'
branch_labels = None
depends_on = None


def upgrade():
    with op.batch_alter_table('member_claims') as batch:
        batch.add_column(sa.Column('superseded_by_correction_id', sa.Integer()))
        batch.add_column(sa.Column('source_correction_id', sa.Integer()))
        batch.add_column(sa.Column('settlement_credit_rappen', sa.Integer(), nullable=False, server_default='0'))
        batch.add_column(sa.Column('retained_rappen', sa.Integer(), nullable=False, server_default='0'))
        batch.add_column(sa.Column('billbro_component', sa.String(16), nullable=False, server_default='share'))
        batch.create_foreign_key('fk_claim_superseded', 'billbro_corrections', ['superseded_by_correction_id'], ['id'], ondelete='RESTRICT')
        batch.create_foreign_key('fk_claim_source', 'billbro_corrections', ['source_correction_id'], ['id'], ondelete='RESTRICT')
        batch.create_check_constraint('ck_claim_settlement_credit', 'settlement_credit_rappen >= 0 AND (settlement_credit_rappen = 0 OR settlement_credit_rappen <= expected_rappen)')
        batch.create_check_constraint('ck_claim_retained', 'retained_rappen >= 0 AND (retained_rappen = 0 OR retained_rappen <= paid_rappen)')
        batch.create_check_constraint('ck_claim_component', "billbro_component IN ('share','settlement')")
    op.create_table('billbro_settlement_obligations',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('correction_id', sa.Integer(), sa.ForeignKey('billbro_corrections.id', ondelete='RESTRICT'), nullable=False),
        sa.Column('event_id', sa.Integer(), sa.ForeignKey('events.id', ondelete='RESTRICT'), nullable=False),
        sa.Column('payee_member_id', sa.Integer(), sa.ForeignKey('members.id', ondelete='RESTRICT'), nullable=False),
        sa.Column('amount_rappen', sa.Integer(), nullable=False),
        sa.Column('note', sa.String(1000), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.CheckConstraint('amount_rappen > 0', name='ck_settlement_obligation_positive'))
    op.create_table('billbro_settlement_payments',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('obligation_id', sa.Integer(), sa.ForeignKey('billbro_settlement_obligations.id', ondelete='RESTRICT'), nullable=False),
        sa.Column('allocation_id', sa.Integer(), sa.ForeignKey('bank_payment_allocations.id', ondelete='RESTRICT'), nullable=False, unique=True))
    with op.batch_alter_table('billbro_correction_drafts') as batch:
        batch.drop_constraint('ck_billbro_draft_apply_workflow', type_='check')


def downgrade():
    bind = op.get_bind()
    if bind.execute(sa.text('SELECT id FROM billbro_settlement_obligations LIMIT 1')).first() or bind.execute(sa.text('SELECT id FROM member_claims WHERE superseded_by_correction_id IS NOT NULL OR source_correction_id IS NOT NULL OR settlement_credit_rappen <> 0 OR retained_rappen <> 0 OR billbro_component <> \'share\' LIMIT 1')).first() or bind.execute(sa.text("SELECT id FROM billbro_correction_drafts WHERE workflow='creditor_change' AND status='applied' LIMIT 1")).first():
        raise RuntimeError('G1 activation history exists; downgrade refused')
    with op.batch_alter_table('billbro_correction_drafts') as batch:
        batch.create_check_constraint('ck_billbro_draft_apply_workflow', "status != 'applied' OR workflow = 'club_amount'")
    op.drop_table('billbro_settlement_payments')
    op.drop_table('billbro_settlement_obligations')
    with op.batch_alter_table('member_claims') as batch:
        batch.drop_constraint('ck_claim_component', type_='check')
        batch.drop_constraint('ck_claim_retained', type_='check')
        batch.drop_constraint('ck_claim_settlement_credit', type_='check')
        batch.drop_constraint('fk_claim_source', type_='foreignkey')
        batch.drop_constraint('fk_claim_superseded', type_='foreignkey')
        for column in ['billbro_component','retained_rappen','settlement_credit_rappen','source_correction_id','superseded_by_correction_id']:
            batch.drop_column(column)
