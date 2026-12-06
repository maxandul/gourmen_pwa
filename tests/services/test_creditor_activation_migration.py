import importlib.util
from pathlib import Path
import pytest
import sqlalchemy as sa
from alembic.migration import MigrationContext
from alembic.operations import Operations


@pytest.mark.parametrize('used', [False, True])
@pytest.mark.parametrize('legacy_paid', [8400, -1])
def test_activation_schema_cycle_and_history_guard(used, legacy_paid):
    spec = importlib.util.spec_from_file_location('migration', Path('migrations/versions/u217c2c20261110_creditor_activation.py'))
    migration = importlib.util.module_from_spec(spec); spec.loader.exec_module(migration)
    with sa.create_engine('sqlite://').begin() as conn:
        for table in ['members','events','billbro_corrections','bank_payment_allocations']:
            conn.execute(sa.text(f'CREATE TABLE {table} (id INTEGER PRIMARY KEY)'))
            conn.execute(sa.text(f'INSERT INTO {table} VALUES (1)'))
        conn.execute(sa.text('CREATE TABLE member_claims (id INTEGER PRIMARY KEY, event_id INTEGER REFERENCES events(id), member_id INTEGER REFERENCES members(id), expected_rappen INTEGER NOT NULL, paid_rappen INTEGER NOT NULL)'))
        conn.execute(sa.text('INSERT INTO member_claims VALUES (1,1,1,8400,:paid)'), {'paid':legacy_paid})
        conn.execute(sa.text("CREATE TABLE billbro_correction_drafts (id INTEGER PRIMARY KEY, workflow TEXT, status TEXT, CONSTRAINT ck_billbro_draft_apply_workflow CHECK (status != 'applied' OR workflow = 'club_amount'))"))
        with Operations.context(MigrationContext.configure(conn)):
            migration.upgrade()
            assert conn.execute(sa.text('SELECT expected_rappen,paid_rappen,settlement_credit_rappen,retained_rappen,billbro_component FROM member_claims')).one() == (8400,legacy_paid,0,0,'share')
            migration.downgrade(); migration.upgrade()
            if used:
                conn.execute(sa.text('UPDATE member_claims SET superseded_by_correction_id=1'))
                with pytest.raises(RuntimeError, match='history exists'): migration.downgrade()
            else:
                migration.downgrade()
                assert conn.execute(sa.text('SELECT * FROM member_claims')).one() == (1,1,1,8400,legacy_paid)
