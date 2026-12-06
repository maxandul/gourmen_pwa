"""Require one account per normalized nonempty Google address, retaining history."""
from alembic import op
import sqlalchemy as sa

revision = 'd0120261206'
down_revision = 'a05220261129'
branch_labels = None
depends_on = None
NORMALIZED = "nullif(lower(trim(google_email, ' \t\r\n\v\f')), '')"


def upgrade():
    conflicts = op.get_bind().execute(sa.text(
        f'SELECT count(*) FROM (SELECT {NORMALIZED} AS address FROM members '
        f'WHERE {NORMALIZED} IS NOT NULL GROUP BY {NORMALIZED} HAVING count(*) > 1) AS duplicates'
    )).scalar()
    if conflicts:
        raise RuntimeError(f'Google address conflicts in {conflicts} groups; resolve explicitly before upgrade. No addresses changed.')
    op.create_index('uq_members_google_email_normalized', 'members', [sa.text(NORMALIZED)], unique=True)


def downgrade():
    op.drop_index('uq_members_google_email_normalized', table_name='members')
