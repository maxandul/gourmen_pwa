"""SQLite structural cycle with preserved referenced originals; PostgreSQL still external."""
import importlib.util
from pathlib import Path
import pytest
import sqlalchemy as sa
from alembic.migration import MigrationContext
from alembic.operations import Operations


def test_replacement_migration_cycle_preserves_original_ids_and_checks_history():
    spec=importlib.util.spec_from_file_location('migration',Path('migrations/versions/u218c220261110_merch_replacements.py'))
    migration=importlib.util.module_from_spec(spec);spec.loader.exec_module(migration)
    engine=sa.create_engine('sqlite://')
    # SQLite batch recreation needs FK enforcement off outside the migration transaction.
    # PostgreSQL alters the unique constraint in place, without recreating this table.
    with engine.begin() as conn:
        for name in ('members','merch_rounds','merch_variants','merch_round_actions'):
            conn.execute(sa.text(f'CREATE TABLE {name}(id INTEGER PRIMARY KEY)'))
            conn.execute(sa.text(f'INSERT INTO {name} VALUES(1)'))
        conn.execute(sa.text('CREATE TABLE merch_order_items(id INTEGER PRIMARY KEY,order_id INTEGER NOT NULL,round_item_id INTEGER NOT NULL,quantity INTEGER NOT NULL, CONSTRAINT uq_order_round_item UNIQUE(order_id,round_item_id))'))
        conn.execute(sa.text('INSERT INTO merch_order_items VALUES(17,1,2,3)'))
        conn.execute(sa.text('CREATE TABLE merch_invoice_lines(id INTEGER PRIMARY KEY, order_item_id INTEGER REFERENCES merch_order_items(id) ON DELETE RESTRICT)'))
        conn.execute(sa.text('INSERT INTO merch_invoice_lines VALUES(21,17)'))
        conn.execute(sa.text('CREATE TABLE merch_fulfillment_movements(id INTEGER PRIMARY KEY,order_item_id INTEGER REFERENCES merch_order_items(id) ON DELETE RESTRICT)'))
        conn.execute(sa.text('INSERT INTO merch_fulfillment_movements VALUES(31,17)'))
        with Operations.context(MigrationContext.configure(conn)):
            migration.upgrade();migration.downgrade();migration.upgrade()
            assert conn.execute(sa.text('SELECT * FROM merch_order_items')).all()==[(17,1,2,3)]
            assert conn.execute(sa.text('SELECT * FROM merch_invoice_lines')).all()==[(21,17)]
            assert conn.execute(sa.text('SELECT * FROM merch_fulfillment_movements')).all()==[(31,17)]
        assert not conn.execute(sa.text('PRAGMA foreign_key_check')).all()
    with engine.connect() as conn:
        conn.execute(sa.text('PRAGMA foreign_keys=ON'));conn.commit()
        with conn.begin(), Operations.context(MigrationContext.configure(conn)):
            sql="INSERT INTO merch_replacements(id,round_id,source_line_id,variant_id,member_id,status,version,proposal_json,basis_hash,created_action_id,last_action_id,replacement_item_id,created_at) VALUES(1,1,:source,1,1,:status,:version,'{}','synthetic',1,1,:item,'2026-11-10')"
            normal=dict(source=21,status='offered',version=0,item=None)
            for change in [dict(source=999),dict(status='unknown'),dict(version=-1),dict(status='applied'),dict(item=17)]:
                with pytest.raises(sa.exc.IntegrityError):
                    with conn.begin_nested():conn.execute(sa.text(sql),dict(normal,**change))
            conn.execute(sa.text(sql),normal)
            with pytest.raises(RuntimeError,match='history exists'):migration.downgrade()
            with pytest.raises(sa.exc.IntegrityError):
                with conn.begin_nested():conn.execute(sa.text('DELETE FROM merch_invoice_lines WHERE id=21'))
            conn.execute(sa.text('INSERT INTO merch_order_items VALUES(18,1,2,1)'))
            assert not conn.execute(sa.text('PRAGMA foreign_key_check')).all()
