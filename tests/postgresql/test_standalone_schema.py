"""Native backend probes; deliberately separate from online transactions/migrations."""
import importlib.util
import io
import subprocess
import pytest
import sqlalchemy as sa
from alembic.migration import MigrationContext
from alembic.operations import Operations
from backend.extensions import db


def test_model_ddl_accepted_natively(pgstandalone):
    statements=[]
    def collect(sql,*args,**kwargs):statements.append(str(sql.compile(dialect=engine.dialect)))
    engine=sa.create_mock_engine('postgresql+psycopg://',collect)
    db.metadata.create_all(engine)
    pgstandalone(';'.join(statements)+';')


def upgrade_sql(path):
    spec=importlib.util.spec_from_file_location('native_migration',path)
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    buffer=io.StringIO()
    with Operations.context(MigrationContext.configure(dialect_name='postgresql',opts={'as_sql':True,'output_buffer':buffer})):
        module.upgrade()
    return buffer.getvalue()


def test_order_attempt_original_upgrade_and_unique_guard(pgstandalone):
    pgstandalone('CREATE TABLE members(id INTEGER PRIMARY KEY); CREATE TABLE merch_orders_legacy(id INTEGER PRIMARY KEY);')
    pgstandalone(upgrade_sql('migrations/versions/a05220261129_order_attempts.py'))
    pgstandalone("INSERT INTO members VALUES(1); INSERT INTO merch_orders_legacy VALUES(2); INSERT INTO merch_order_attempts VALUES('a',1,'b',2,now());")
    with pytest.raises(subprocess.CalledProcessError) as error:
        pgstandalone("INSERT INTO merch_order_attempts VALUES('c',1,'b',2,now());")
    assert '23505' in error.value.stderr


def test_reminder_original_upgrade_and_status_guard(pgstandalone):
    pgstandalone('CREATE TABLE members(id INTEGER PRIMARY KEY); CREATE TABLE events(id INTEGER PRIMARY KEY); CREATE TABLE push_subscriptions(id INTEGER PRIMARY KEY);')
    pgstandalone(upgrade_sql('migrations/versions/a11120261119_reminder_deliveries.py'))
    pgstandalone('INSERT INTO members VALUES(1); INSERT INTO events VALUES(1); INSERT INTO push_subscriptions VALUES(1);')
    with pytest.raises(subprocess.CalledProcessError) as error:
        pgstandalone("INSERT INTO reminder_deliveries VALUES(1,'rating',1,1,'invalid',now());")
    assert '23514' in error.value.stderr


def test_native_sql_error_is_not_silently_accepted(pgstandalone):
    with pytest.raises(subprocess.CalledProcessError):pgstandalone('SELECT * FROM synthetic_missing_table;')
    pgstandalone('SELECT 1;')
