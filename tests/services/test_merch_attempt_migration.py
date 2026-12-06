"""Original migration on an isolated synthetic database, never a real DB."""
import importlib.util
import sqlalchemy as sa
import pytest
from alembic.migration import MigrationContext
from alembic.operations import Operations


def test_attempt_migration_preserves_orders_and_refuses_used_downgrade():
    spec = importlib.util.spec_from_file_location('order_attempt_migration',
        'migrations/versions/a05220261129_order_attempts.py')
    migration = importlib.util.module_from_spec(spec); spec.loader.exec_module(migration)
    engine = sa.create_engine('sqlite://')
    with engine.connect() as conn:
        conn.exec_driver_sql('PRAGMA foreign_keys=ON'); conn.commit()
        with conn.begin(), Operations.context(MigrationContext.configure(conn)):
            conn.exec_driver_sql('CREATE TABLE members(id INTEGER PRIMARY KEY)')
            conn.exec_driver_sql('CREATE TABLE merch_orders_legacy(id INTEGER PRIMARY KEY)')
            conn.exec_driver_sql('INSERT INTO members VALUES(7)')
            conn.exec_driver_sql('INSERT INTO merch_orders_legacy VALUES(21)')
            migration.upgrade(); migration.downgrade(); migration.upgrade()
            assert conn.exec_driver_sql('SELECT id FROM merch_orders_legacy').all() == [(21,)]
            insert = sa.text("INSERT INTO merch_order_attempts VALUES(:token, :member, :request, :order, '2026-12-06')")
            values = dict(token='a'*64,member=7,request='b'*64,order=21)
            conn.execute(insert, values)
            for change in [dict(token='c'*64), dict(token='d'*64, member=999,order=999)]:
                with pytest.raises(sa.exc.IntegrityError), conn.begin_nested():
                    conn.execute(insert,dict(values,**change))
            for table, id_ in [('members',7),('merch_orders_legacy',21)]:
                with pytest.raises(sa.exc.IntegrityError), conn.begin_nested():
                    conn.exec_driver_sql(f'DELETE FROM {table} WHERE id={id_}')
            with pytest.raises(RuntimeError, match='downgrade refused'):
                migration.downgrade()
            assert not conn.exec_driver_sql('PRAGMA foreign_key_check').all()
