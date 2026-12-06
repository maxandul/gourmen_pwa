"""Synthetic migration cycle; never apply migrations to a real database."""
import importlib.util
from pathlib import Path
import pytest
import sqlalchemy as sa
from alembic.migration import MigrationContext
from alembic.operations import Operations


@pytest.mark.parametrize('used',[False,True])
def test_reversal_migration_cycle_and_history_guard(used):
    spec=importlib.util.spec_from_file_location('migration',Path('migrations/versions/u217c2d20261110_creditor_reversals.py'))
    migration=importlib.util.module_from_spec(spec);spec.loader.exec_module(migration)
    with sa.create_engine('sqlite://').begin() as conn:
        conn.execute(sa.text('CREATE TABLE billbro_corrections (id INTEGER PRIMARY KEY)'))
        conn.execute(sa.text('INSERT INTO billbro_corrections VALUES (1),(2)'))
        with Operations.context(MigrationContext.configure(conn)):
            migration.upgrade();migration.downgrade();migration.upgrade()
            assert conn.execute(sa.text('SELECT id FROM billbro_corrections ORDER BY id')).all()==[(1,),(2,)]
            if used:
                conn.execute(sa.text('INSERT INTO billbro_creditor_reversals (id,activation_id,correction_id) VALUES (1,1,2)'))
                with pytest.raises(RuntimeError,match='history exists'):migration.downgrade()
                with pytest.raises(sa.exc.IntegrityError):
                    conn.execute(sa.text('INSERT INTO billbro_creditor_reversals (id,activation_id,correction_id) VALUES (2,1,2)'))
            else:
                migration.downgrade()
