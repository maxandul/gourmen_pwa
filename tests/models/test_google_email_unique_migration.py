"""No automatic merge/normalization; fail safely on existing address conflicts."""
import importlib.util
import pytest
import sqlalchemy as sa
from alembic.migration import MigrationContext
from alembic.operations import Operations


def migration():
    spec=importlib.util.spec_from_file_location('google_unique_migration','migrations/versions/d0120261206_google_email_unique.py')
    mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod);return mod


def test_conflicting_history_stops_before_index_or_data_change():
    engine=sa.create_engine('sqlite://')
    with engine.begin() as conn, Operations.context(MigrationContext.configure(conn)):
        conn.exec_driver_sql('CREATE TABLE members(id INTEGER PRIMARY KEY, google_email TEXT)')
        conn.execute(sa.text('INSERT INTO members VALUES(1,:a),(2,:b)'),dict(a=' Shared@Example.test ',b='shared@example.test'))
        before=conn.exec_driver_sql('SELECT * FROM members').all()
        with pytest.raises(RuntimeError,match='1 groups') as error:migration().upgrade()
        assert 'Shared@' not in str(error.value)
        assert conn.exec_driver_sql('SELECT * FROM members').all()==before
        assert not conn.exec_driver_sql("SELECT name FROM sqlite_master WHERE type='index'").all()


def test_index_normalizes_case_and_ascii_space_keeps_empty_and_inactive_history():
    engine=sa.create_engine('sqlite://')
    with engine.begin() as conn, Operations.context(MigrationContext.configure(conn)):
        conn.exec_driver_sql('CREATE TABLE members(id INTEGER PRIMARY KEY, google_email TEXT)')
        conn.execute(sa.text('INSERT INTO members VALUES(1,:a),(2,NULL),(3,:b),(4,:c)'),
            dict(a=' Owner@Example.test ',b='',c=' \t\n'))
        before=conn.exec_driver_sql('SELECT * FROM members').all()
        mod=migration();mod.upgrade();mod.downgrade();mod.upgrade()
        assert conn.exec_driver_sql('SELECT * FROM members').all()==before
        with pytest.raises(sa.exc.IntegrityError),conn.begin_nested():
            conn.execute(sa.text('INSERT INTO members VALUES(5,:a)'),dict(a='\towner@example.TEST\r'))
        conn.execute(sa.text('INSERT INTO members VALUES(6,NULL),(7,:a)'),dict(a=''))
        assert conn.exec_driver_sql('SELECT google_email FROM members WHERE id=1').scalar()==' Owner@Example.test '
