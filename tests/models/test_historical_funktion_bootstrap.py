"""Historical bootstrap fix: type creation/cast order and unchanged SQLite data."""
import importlib.util
import io
from pathlib import Path

import sqlalchemy as sa
from alembic.migration import MigrationContext
from alembic.operations import Operations


PATH = Path('migrations/versions/b09d3e9b4b86_add_funktion_enum_to_member_model.py')


def migration():
    spec = importlib.util.spec_from_file_location('historical_funktion', PATH)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def postgres_sql(direction):
    output = io.StringIO()
    context = MigrationContext.configure(dialect_name='postgresql', opts={
        'as_sql': True, 'output_buffer': output,
    })
    with Operations.context(context):
        getattr(migration(), direction)()
    return output.getvalue()


def test_postgres_bootstrap_creates_type_before_using_explicit_cast():
    sql = postgres_sql('upgrade')
    assert sql.index('CREATE TYPE funktion AS ENUM') < sql.index('ALTER TABLE members')
    assert 'USING funktion::text::funktion' in sql
    assert "'PRAESIDENT'" in sql and "'MARKETINGKOMMISSAR'" in sql
    assert 'UPDATE members' not in sql


def test_postgres_downgrade_preserves_strings_and_does_not_drop_shared_type():
    sql = postgres_sql('downgrade')
    assert 'USING funktion::text' in sql
    assert 'DROP TYPE' not in sql


def test_sqlite_upgrade_downgrade_upgrade_preserves_member_values_and_ids():
    engine = sa.create_engine('sqlite:///:memory:')
    with engine.begin() as conn:
        conn.execute(sa.text('CREATE TABLE members (id INTEGER PRIMARY KEY, funktion VARCHAR(100))'))
        conn.execute(sa.text("INSERT INTO members VALUES (7, 'MEMBER'), (9, NULL)"))
        with Operations.context(MigrationContext.configure(conn)):
            module = migration()
            for direction in ('upgrade', 'downgrade', 'upgrade'):
                getattr(module, direction)()
                assert conn.execute(sa.text('SELECT id, funktion FROM members ORDER BY id')).all() == [(7, 'MEMBER'), (9, None)]
    engine.dispose()


def test_revision_and_parent_preserved():
    module = migration()
    assert module.revision == 'b09d3e9b4b86'
    assert module.down_revision == '5c8e2b9f3a12'
