"""Retain the local identity of Drive documents that disappear."""

from alembic import op
import sqlalchemy as sa

revision = "a09320261118"
down_revision = "u218c220261110"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("documents", sa.Column("unavailable_since", sa.DateTime(), nullable=True))


def downgrade():
    with op.batch_alter_table("documents") as batch:
        batch.drop_column("unavailable_since")
