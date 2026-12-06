import importlib.util
from pathlib import Path
import pytest
import sqlalchemy as sa
from alembic.migration import MigrationContext
from alembic.operations import Operations


@pytest.mark.parametrize('used',['none','invoice','line','credit','payment','cancelled'])
def test_merch_finance_migration_cycle_and_downgrade_guard(used):
    spec=importlib.util.spec_from_file_location('migration',Path('migrations/versions/u218b20261110_merch_finance.py'))
    migration=importlib.util.module_from_spec(spec);spec.loader.exec_module(migration)
    with sa.create_engine('sqlite://').begin() as conn:
        for table in ['merch_suppliers','merch_round_actions','member_claims','bank_payment_allocations']:
            conn.execute(sa.text(f'CREATE TABLE {table}(id INTEGER PRIMARY KEY)'))
            conn.execute(sa.text(f'INSERT INTO {table} VALUES(1)'))
        conn.execute(sa.text('CREATE TABLE merch_round_supplier_invoices(id INTEGER PRIMARY KEY,round_id INTEGER,drive_file_id TEXT)'))
        conn.execute(sa.text("INSERT INTO merch_round_supplier_invoices VALUES(1,1,'synthetic-old-file')"))
        conn.execute(sa.text('CREATE TABLE merch_order_items(id INTEGER PRIMARY KEY,quantity INTEGER)'))
        conn.execute(sa.text('INSERT INTO merch_order_items VALUES(1,1)'))
        with Operations.context(MigrationContext.configure(conn)):
            migration.upgrade();migration.downgrade();migration.upgrade()
            assert conn.execute(sa.text('SELECT drive_file_id,original_total_rappen,version FROM merch_round_supplier_invoices')).one()==('synthetic-old-file',None,0)
            assert conn.execute(sa.text('SELECT quantity,cancelled_quantity FROM merch_order_items')).one()==(1,0)
            if used=='none':migration.downgrade()
            else:
                if used=='invoice':sql='UPDATE merch_round_supplier_invoices SET member_part_rappen=0'
                if used=='cancelled':sql='UPDATE merch_order_items SET cancelled_quantity=1'
                if used=='line':sql='INSERT INTO merch_invoice_lines(id,invoice_id,order_item_id,quantity) VALUES(1,1,1,1)'
                if used=='credit':sql="INSERT INTO merch_invoice_credits(id,invoice_id,action_id,credit_date,amount_rappen,reason) VALUES(1,1,1,'2026-11-10',0,'Synthetic')"
                if used=='payment':sql="INSERT INTO merch_finance_allocations(id,invoice_id,allocation_id,action_id,kind,revision,basis_json) VALUES(1,1,1,1,'supplier_payment',0,'{}')"
                conn.execute(sa.text(sql))
                with pytest.raises(RuntimeError,match='exists'):migration.downgrade()
