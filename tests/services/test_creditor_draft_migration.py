import importlib.util
from pathlib import Path
import pytest
import sqlalchemy as sa
from alembic.migration import MigrationContext
from alembic.operations import Operations


@pytest.mark.parametrize('used', [False, True])
def test_creditor_draft_migration_preserves_legacy_and_history(used):
    spec = importlib.util.spec_from_file_location('migration', Path('migrations/versions/u217c2a20261110_creditor_drafts.py'))
    migration = importlib.util.module_from_spec(spec); spec.loader.exec_module(migration)
    with sa.create_engine('sqlite://').begin() as conn:
        conn.execute(sa.text("CREATE TABLE members (id INTEGER PRIMARY KEY)"))
        conn.execute(sa.text("CREATE TABLE billbro_correction_drafts (id INTEGER PRIMARY KEY, actor_id INTEGER REFERENCES members(id), status VARCHAR(16) NOT NULL, before_json JSON, CONSTRAINT ck_billbro_draft_status CHECK (status IN ('pending','superseded','withdrawn','applied')))"))
        conn.execute(sa.text("INSERT INTO billbro_correction_drafts (id,status,before_json) VALUES (1,'applied','{}')"))
        with Operations.context(MigrationContext.configure(conn)):
            migration.upgrade()
            assert conn.execute(sa.text('SELECT status,workflow,review_hash FROM billbro_correction_drafts')).one() == ('applied','club_amount',None)
            migration.downgrade(); migration.upgrade()
            if used:
                conn.execute(sa.text("UPDATE billbro_correction_drafts SET workflow='creditor_change',status='reviewed',review_hash='synthetic'"))
                with pytest.raises(RuntimeError, match='history exists'): migration.downgrade()
                assert conn.execute(sa.text('SELECT review_hash FROM billbro_correction_drafts')).scalar() == 'synthetic'
            else:
                migration.downgrade()
                assert conn.execute(sa.text('SELECT id,status,before_json FROM billbro_correction_drafts')).one() == (1,'applied','{}')


@pytest.mark.parametrize('workflow,status', [('creditor_change','applied'), ('club_amount','reviewed'), ('unknown','pending')])
def test_workflow_status_constraints_are_real_database_boundaries(workflow, status):
    spec = importlib.util.spec_from_file_location('migration', Path('migrations/versions/u217c2a20261110_creditor_drafts.py'))
    migration = importlib.util.module_from_spec(spec); spec.loader.exec_module(migration)
    with sa.create_engine('sqlite://').begin() as conn:
        conn.execute(sa.text('CREATE TABLE members (id INTEGER PRIMARY KEY)'))
        conn.execute(sa.text("CREATE TABLE billbro_correction_drafts (id INTEGER PRIMARY KEY, actor_id INTEGER REFERENCES members(id), status VARCHAR(16) NOT NULL, CONSTRAINT ck_billbro_draft_status CHECK (status IN ('pending','superseded','withdrawn','applied')))"))
        with Operations.context(MigrationContext.configure(conn)):
            migration.upgrade()
        with pytest.raises(sa.exc.IntegrityError):
            conn.execute(sa.text('INSERT INTO billbro_correction_drafts (id,status,workflow) VALUES (1,:status,:workflow)'), dict(status=status,workflow=workflow))
