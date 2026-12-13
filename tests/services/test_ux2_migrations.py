"""UX-2 F5/F7: Migrationen laufen hin und zurueck und verweigern Datenverlust."""
import importlib.util
from pathlib import Path

import pytest
import sqlalchemy as sa
from alembic.migration import MigrationContext
from alembic.operations import Operations


def _load(name, filename):
    spec = importlib.util.spec_from_file_location(name, Path('migrations/versions') / filename)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_event_beginn_roundtrip_and_guard():
    migration = _load('event_beginn', 'u40120261213_event_beginn.py')
    with sa.create_engine('sqlite://').begin() as conn:
        conn.execute(sa.text('CREATE TABLE events (id INTEGER PRIMARY KEY, datum DATETIME NOT NULL)'))
        conn.execute(sa.text("INSERT INTO events VALUES (1, '2027-01-08 23:59:59')"))
        with Operations.context(MigrationContext.configure(conn)):
            migration.upgrade()
            assert conn.execute(sa.text('SELECT beginn FROM events')).scalar() is None
            migration.downgrade()
            migration.upgrade()
            conn.execute(sa.text("UPDATE events SET beginn = '19:00:00'"))
            with pytest.raises(RuntimeError, match='start time'):
                migration.downgrade()


def test_rating_optional_roundtrip_and_guard():
    migration = _load('rating_optional', 'u40220261213_rating_optional_categories.py')
    with sa.create_engine('sqlite://').begin() as conn:
        conn.execute(sa.text(
            'CREATE TABLE event_ratings (id INTEGER PRIMARY KEY, food_rating INTEGER NOT NULL, '
            'drinks_rating INTEGER NOT NULL, service_rating INTEGER NOT NULL)'))
        conn.execute(sa.text('INSERT INTO event_ratings VALUES (1, 4, 3, 5)'))
        with Operations.context(MigrationContext.configure(conn)):
            migration.upgrade()
            migration.downgrade()
            migration.upgrade()
            conn.execute(sa.text('INSERT INTO event_ratings VALUES (2, 4, NULL, NULL)'))
            with pytest.raises(RuntimeError, match='without drinks or service'):
                migration.downgrade()
            assert conn.execute(sa.text('SELECT drinks_rating FROM event_ratings WHERE id = 1')).scalar() == 3
