"""Migrate synthetic legacy rows, keep their claim FK, and refuse used-v2 downgrade."""
import importlib.util
from pathlib import Path
import pytest
import sqlalchemy as sa
from alembic.migration import MigrationContext
from alembic.operations import Operations


@pytest.mark.parametrize('used',[False,True])
def test_round_migration_preserves_legacy_identity_and_cycle(used):
    spec=importlib.util.spec_from_file_location('migration',Path('migrations/versions/u218a20261110_merch_v2_rounds.py'))
    migration=importlib.util.module_from_spec(spec);spec.loader.exec_module(migration)
    engine=sa.create_engine('sqlite://')
    with engine.connect() as conn:
        conn.exec_driver_sql('PRAGMA foreign_keys=ON')
        conn.execute(sa.text('CREATE TABLE members (id INTEGER PRIMARY KEY)'))
        conn.execute(sa.text('INSERT INTO members VALUES (1)'))
        conn.execute(sa.text('CREATE TABLE merch_articles (id INTEGER PRIMARY KEY, name TEXT)'))
        conn.execute(sa.text('CREATE TABLE merch_variants (id INTEGER PRIMARY KEY, article_id INTEGER REFERENCES merch_articles(id))'))
        conn.execute(sa.text('CREATE TABLE merch_orders (id INTEGER PRIMARY KEY, member_id INTEGER REFERENCES members(id), amount INTEGER)'))
        conn.execute(sa.text('CREATE TABLE merch_order_items (id INTEGER PRIMARY KEY, order_id INTEGER REFERENCES merch_orders(id), variant_id INTEGER REFERENCES merch_variants(id))'))
        conn.execute(sa.text('CREATE TABLE member_claims (id INTEGER PRIMARY KEY, merch_order_id INTEGER REFERENCES merch_orders(id), paid_rappen INTEGER)'))
        for sql in ["INSERT INTO merch_articles VALUES(1,'Synthetic old')",'INSERT INTO merch_variants VALUES(1,1)','INSERT INTO merch_orders VALUES(1,1,1900)','INSERT INTO merch_order_items VALUES(1,1,1)','INSERT INTO member_claims VALUES(1,1,500)']:
            conn.execute(sa.text(sql))
        conn.commit()
        with Operations.context(MigrationContext.configure(conn)):
            migration.upgrade()
            assert conn.execute(sa.text('SELECT * FROM merch_orders_legacy')).one()==(1,1,1900)
            assert conn.execute(sa.text('SELECT merch_order_id,paid_rappen,merch_v2_order_id FROM member_claims')).one()==(1,500,None)
            assert any(fk['referred_table']=='merch_orders_legacy' for fk in sa.inspect(conn).get_foreign_keys('member_claims'))
            assert conn.execute(sa.text('PRAGMA foreign_key_check')).all()==[]
            if used:
                conn.execute(sa.text("INSERT INTO merch_suppliers(id,name,is_archived,created_at) VALUES(1,'Synthetic new',0,'2026-11-10')"))
                with pytest.raises(RuntimeError,match='history exists'):migration.downgrade()
            else:
                migration.downgrade();migration.upgrade()
                assert conn.execute(sa.text('SELECT paid_rappen FROM member_claims')).scalar()==500
                migration.downgrade()
                assert conn.execute(sa.text('SELECT * FROM merch_orders')).one()==(1,1,1900)
                assert conn.execute(sa.text('PRAGMA foreign_key_check')).all()==[]
