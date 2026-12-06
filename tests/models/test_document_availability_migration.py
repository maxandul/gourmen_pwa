"""A-093 adds a nullable marker while preserving the existing document row."""
from pathlib import Path
import runpy

from alembic.migration import MigrationContext
from alembic.operations import Operations
from alembic.script import ScriptDirectory
import sqlalchemy as sa


def test_document_availability_column_roundtrip():
    migrations = Path(__file__).resolve().parents[2] / "migrations"
    migration = runpy.run_path(str(migrations / "versions/a09320261118_document_availability.py"))
    scripts = ScriptDirectory(str(migrations))
    head = scripts.get_current_head()
    assert migration["revision"] in {revision.revision for revision in scripts.iterate_revisions(head, "base")}
    with sa.create_engine("sqlite:///:memory:").begin() as conn:
        conn.exec_driver_sql("CREATE TABLE documents (id INTEGER PRIMARY KEY, uploader_id INTEGER, event_id INTEGER)")
        conn.exec_driver_sql("INSERT INTO documents VALUES (10, 20, 30)")
        with Operations.context(MigrationContext.configure(conn)):
            migration["upgrade"]()
            assert conn.exec_driver_sql("SELECT * FROM documents").one() == (10, 20, 30, None)
            migration["downgrade"]()
            assert conn.exec_driver_sql("SELECT * FROM documents").one() == (10, 20, 30)
            migration["upgrade"]()
            assert conn.exec_driver_sql("SELECT * FROM documents").one() == (10, 20, 30, None)
