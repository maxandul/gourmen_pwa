"""Link creditor activations to immutable financial reversal history."""
from alembic import op
import sqlalchemy as sa

revision = 'u217c2d20261110'
down_revision = 'u217c2c20261110'
branch_labels = None
depends_on = None


def upgrade():
    op.create_table('billbro_creditor_reversals',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('activation_id', sa.Integer(), sa.ForeignKey('billbro_corrections.id', ondelete='RESTRICT'), nullable=False, unique=True),
        sa.Column('correction_id', sa.Integer(), sa.ForeignKey('billbro_corrections.id', ondelete='RESTRICT'), nullable=False, unique=True))


def downgrade():
    if op.get_bind().execute(sa.text('SELECT id FROM billbro_creditor_reversals LIMIT 1')).first():
        raise RuntimeError('Creditor reversal history exists; downgrade refused')
    op.drop_table('billbro_creditor_reversals')
