"""Synthetic SQLite migration cycle and loss prevention for optional categories."""
import importlib.util
from pathlib import Path

import pytest
import sqlalchemy as sa
from alembic.migration import MigrationContext
from alembic.operations import Operations


@pytest.mark.parametrize('missing', [None, 'drinks_rating', 'service_rating', 'both'])
def test_optional_rating_migration_preserves_rows_and_refuses_loss(missing):
    spec = importlib.util.spec_from_file_location('migration', Path('migrations/versions/u303d120261110_optional_ratings.py'))
    migration = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(migration)
    with sa.create_engine('sqlite://').begin() as conn:
        conn.execute(sa.text('CREATE TABLE members (id INTEGER PRIMARY KEY)'))
        conn.execute(sa.text('CREATE TABLE events (id INTEGER PRIMARY KEY)'))
        conn.execute(sa.text('INSERT INTO members VALUES (7)'))
        conn.execute(sa.text('INSERT INTO events VALUES (8)'))
        conn.execute(sa.text('''CREATE TABLE event_ratings (
            id INTEGER PRIMARY KEY, event_id INTEGER NOT NULL REFERENCES events(id),
            participant_id INTEGER NOT NULL REFERENCES members(id), food_rating INTEGER NOT NULL,
            drinks_rating INTEGER NOT NULL, service_rating INTEGER NOT NULL,
            highlights TEXT, created_at TEXT, updated_at TEXT)'''))
        conn.execute(sa.text("INSERT INTO event_ratings VALUES (9,8,7,5,4,3,'Original ä','2020-01-01','2020-02-01')"))
        original = conn.execute(sa.text('SELECT * FROM event_ratings')).one()
        with Operations.context(MigrationContext.configure(conn)):
            migration.upgrade()
            assert conn.execute(sa.text('SELECT * FROM event_ratings')).one() == original
            assert len(sa.inspect(conn).get_foreign_keys('event_ratings')) == 2
            columns = {c['name']: c['nullable'] for c in sa.inspect(conn).get_columns('event_ratings')}
            assert columns['drinks_rating'] and columns['service_rating'] and not columns['food_rating']
            migration.downgrade()
            assert not any(c['nullable'] for c in sa.inspect(conn).get_columns('event_ratings') if c['name'] in ['drinks_rating', 'service_rating'])
            migration.upgrade()
            if missing:
                for field in (['drinks_rating', 'service_rating'] if missing == 'both' else [missing]):
                    conn.execute(sa.text(f'UPDATE event_ratings SET {field}=NULL'))
                before = conn.execute(sa.text('SELECT * FROM event_ratings')).one()
                with pytest.raises(RuntimeError, match='downgrade refused'):
                    migration.downgrade()
                assert conn.execute(sa.text('SELECT * FROM event_ratings')).one() == before
                assert all(c['nullable'] for c in sa.inspect(conn).get_columns('event_ratings') if c['name'] in ['drinks_rating', 'service_rating'])
            else:
                assert conn.execute(sa.text('SELECT * FROM event_ratings')).one() == original
            assert conn.execute(sa.text('PRAGMA foreign_key_check')).all() == []
