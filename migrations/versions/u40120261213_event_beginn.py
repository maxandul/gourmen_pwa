"""UX-2 F5: optionale Uhrzeit «Beginn» fuer Events (bestehende Events bleiben leer)."""
from alembic import op
import sqlalchemy as sa

revision = 'u40120261213'
down_revision = 'u30120261021'
branch_labels = None
depends_on = None


def upgrade():
    op.add_column('events', sa.Column('beginn', sa.Time(), nullable=True))


def downgrade():
    if op.get_bind().execute(sa.text('SELECT count(*) FROM events WHERE beginn IS NOT NULL')).scalar():
        raise RuntimeError('Events with a start time exist; downgrade refused')
    with op.batch_alter_table('events') as batch:
        batch.drop_column('beginn')
