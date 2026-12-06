"""Separate creditor-change clarification from effective club corrections."""
from alembic import op
import sqlalchemy as sa

revision = 'u217c2a20261110'
down_revision = 'u303d120261110'
branch_labels = None
depends_on = None


def upgrade():
    with op.batch_alter_table('billbro_correction_drafts') as batch:
        batch.add_column(sa.Column('workflow', sa.String(24), nullable=False, server_default='club_amount'))
        batch.add_column(sa.Column('review_hash', sa.String(64), nullable=True))
        batch.add_column(sa.Column('review_actor_id', sa.Integer(), nullable=True))
        batch.add_column(sa.Column('reviewed_at', sa.DateTime(), nullable=True))
        batch.add_column(sa.Column('review_note', sa.String(1000), nullable=True))
        batch.create_foreign_key('fk_billbro_draft_review_actor', 'members', ['review_actor_id'], ['id'], ondelete='RESTRICT')
        batch.create_unique_constraint('uq_billbro_draft_review_hash', ['review_hash'])
        batch.drop_constraint('ck_billbro_draft_status', type_='check')
        batch.create_check_constraint('ck_billbro_draft_status', "status IN ('pending','superseded','withdrawn','applied','reviewed')")
        batch.create_check_constraint('ck_billbro_draft_workflow', "workflow IN ('club_amount','creditor_change')")
        batch.create_check_constraint('ck_billbro_draft_apply_workflow', "status != 'applied' OR workflow = 'club_amount'")
        batch.create_check_constraint('ck_billbro_draft_review_workflow', "status != 'reviewed' OR workflow = 'creditor_change'")


def downgrade():
    if op.get_bind().execute(sa.text("SELECT id FROM billbro_correction_drafts WHERE workflow != 'club_amount' OR review_hash IS NOT NULL OR status = 'reviewed' OR review_actor_id IS NOT NULL OR reviewed_at IS NOT NULL OR review_note IS NOT NULL LIMIT 1")).first():
        raise RuntimeError('Creditor clarification history exists; downgrade refused')
    with op.batch_alter_table('billbro_correction_drafts') as batch:
        batch.drop_constraint('ck_billbro_draft_apply_workflow', type_='check')
        batch.drop_constraint('ck_billbro_draft_review_workflow', type_='check')
        batch.drop_constraint('ck_billbro_draft_workflow', type_='check')
        batch.drop_constraint('ck_billbro_draft_status', type_='check')
        batch.create_check_constraint('ck_billbro_draft_status', "status IN ('pending','superseded','withdrawn','applied')")
        batch.drop_constraint('uq_billbro_draft_review_hash', type_='unique')
        batch.drop_constraint('fk_billbro_draft_review_actor', type_='foreignkey')
        batch.drop_column('review_note')
        batch.drop_column('reviewed_at')
        batch.drop_column('review_actor_id')
        batch.drop_column('review_hash')
        batch.drop_column('workflow')
