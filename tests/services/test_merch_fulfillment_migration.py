import importlib.util
from pathlib import Path

import pytest
import sqlalchemy as sa
from alembic.migration import MigrationContext
from alembic.operations import Operations


def test_merch_fulfillment_migration_cycle_constraints_and_used_guard():
    spec=importlib.util.spec_from_file_location('migration',Path('migrations/versions/u218c120261110_merch_fulfillment.py'))
    migration=importlib.util.module_from_spec(spec);spec.loader.exec_module(migration)
    with sa.create_engine('sqlite://').begin() as conn:
        conn.execute(sa.text('PRAGMA foreign_keys=ON'))
        for table in ['members','merch_order_items','merch_round_actions']:
            conn.execute(sa.text(f'CREATE TABLE {table}(id INTEGER PRIMARY KEY)'))
            conn.execute(sa.text(f'INSERT INTO {table} VALUES(1)'))
            conn.execute(sa.text(f'INSERT INTO {table} VALUES(2)'))
        with Operations.context(MigrationContext.configure(conn)):
            migration.upgrade();migration.downgrade();migration.upgrade()
            sql="INSERT INTO merch_fulfillment_movements(id,order_item_id,kind,quantity,occurred_on,reason,actor_id,action_id,void_of_id,created_at) VALUES(:id,:item,:kind,:quantity,'2026-11-10','Synthetic',1,:action,:target,'2026-11-10')"
            normal=dict(id=1,item=1,kind='receipt',quantity=1,action=1,target=None)
            for change in [dict(quantity=0),dict(quantity=-1),dict(kind='unknown'),dict(target=2),dict(item=999),dict(kind='void',quantity=0,target=1)]:
                with pytest.raises(sa.exc.IntegrityError):
                    with conn.begin_nested():conn.execute(sa.text(sql),dict(normal,**change))
            conn.execute(sa.text(sql),normal)
            conn.execute(sa.text(sql),dict(normal,id=2,kind='void',quantity=0,action=2,target=1))
            with pytest.raises(RuntimeError,match='history exists'):migration.downgrade()
            assert conn.execute(sa.text('SELECT kind,quantity FROM merch_fulfillment_movements ORDER BY id')).all()==[('receipt',1),('void',0)]
            with pytest.raises(sa.exc.IntegrityError):
                with conn.begin_nested():conn.execute(sa.text('DELETE FROM merch_order_items WHERE id=1'))
