"""Allow unrated drinks/service without inventing historical values."""
from alembic import op
import sqlalchemy as sa

revision = 'u303d120261110'
down_revision = 'u30120261021'
branch_labels = None
depends_on = None


def upgrade():
    with op.batch_alter_table('event_ratings') as batch:
        batch.alter_column('drinks_rating', existing_type=sa.Integer(), nullable=True)
        batch.alter_column('service_rating', existing_type=sa.Integer(), nullable=True)


def downgrade():
    missing = op.get_bind().execute(sa.text(
        'SELECT id FROM event_ratings WHERE drinks_rating IS NULL OR service_rating IS NULL LIMIT 1'
    )).first()
    if missing is not None:
        raise RuntimeError('Unrated categories exist; downgrade refused without inventing values')
    with op.batch_alter_table('event_ratings') as batch:
        batch.alter_column('drinks_rating', existing_type=sa.Integer(), nullable=False)
        batch.alter_column('service_rating', existing_type=sa.Integer(), nullable=False)
