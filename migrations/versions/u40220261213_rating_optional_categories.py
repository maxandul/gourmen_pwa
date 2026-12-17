"""UX-2 F7: Getraenke und Service in Bewertungen optional (bestehende Werte bleiben)."""
from alembic import op
import sqlalchemy as sa

revision = 'u40220261213'
down_revision = 'u40120261213'
branch_labels = None
depends_on = None


def upgrade():
    with op.batch_alter_table('event_ratings') as batch:
        batch.alter_column('drinks_rating', existing_type=sa.Integer(), nullable=True)
        batch.alter_column('service_rating', existing_type=sa.Integer(), nullable=True)


def downgrade():
    if op.get_bind().execute(sa.text(
            'SELECT count(*) FROM event_ratings WHERE drinks_rating IS NULL OR service_rating IS NULL')).scalar():
        raise RuntimeError('Ratings without drinks or service exist; downgrade refused')
    with op.batch_alter_table('event_ratings') as batch:
        batch.alter_column('drinks_rating', existing_type=sa.Integer(), nullable=False)
        batch.alter_column('service_rating', existing_type=sa.Integer(), nullable=False)
