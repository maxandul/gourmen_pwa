import runpy

from alembic.migration import MigrationContext
from alembic.operations import Operations
from alembic.script import ScriptDirectory
import pytest
from sqlalchemy import create_engine, inspect, text
from sqlalchemy.exc import IntegrityError


def test_migration_preserves_existing_data_and_enforces_unique_delivery():
    path = "migrations/versions/a11120261119_reminder_deliveries.py"
    migration = runpy.run_path(path)
    assert migration["revision"] in {
        rev.revision for rev in ScriptDirectory("migrations").iterate_revisions("heads", "base")
    }

    with create_engine("sqlite:///:memory:").begin() as conn:
        for table in ("members", "events", "push_subscriptions"):
            conn.exec_driver_sql(f"CREATE TABLE {table} (id INTEGER PRIMARY KEY)")
            conn.exec_driver_sql(f"INSERT INTO {table} VALUES (1)")
        with Operations.context(MigrationContext.configure(conn)):
            migration["upgrade"]()
            insert = text("INSERT INTO reminder_deliveries VALUES (1, 'synthetic', 1, 1, 'sending', CURRENT_TIMESTAMP)")
            conn.execute(insert)
            with pytest.raises(IntegrityError):
                conn.execute(insert)
            migration["downgrade"]()
            assert "reminder_deliveries" not in inspect(conn).get_table_names()
            assert conn.exec_driver_sql("SELECT id FROM events").scalar_one() == 1
            migration["upgrade"]()
            assert conn.exec_driver_sql("SELECT COUNT(*) FROM reminder_deliveries").scalar_one() == 0
