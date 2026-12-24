"""UX-6b Migration Lieferausnahmen: nur Neues, bestehende Zeilen bleiben unveraendert."""
import runpy
from pathlib import Path

import pytest
import sqlalchemy as sa
from alembic.migration import MigrationContext
from alembic.operations import Operations

MIGRATION = Path(__file__).resolve().parents[2] / 'migrations/versions/u60220261224_merch_delivery_exceptions.py'


def test_migration_follows_the_current_head():
    migration = runpy.run_path(str(MIGRATION))
    assert migration['revision'] == 'u60220261224' and migration['down_revision'] == 'u60120261220'


def _schema(conn):
    for sql in (
        'CREATE TABLE members (id INTEGER PRIMARY KEY)',
        'CREATE TABLE merch_variants (id INTEGER PRIMARY KEY)',
        'CREATE TABLE merch_round_items (id INTEGER PRIMARY KEY)',
        'CREATE TABLE merch_round_orders (id INTEGER PRIMARY KEY)',
        'CREATE TABLE merch_round_order_items (id INTEGER PRIMARY KEY, order_id INTEGER NOT NULL, '
        'round_item_id INTEGER NOT NULL, quantity INTEGER NOT NULL, submitted_price_rappen INTEGER NOT NULL)',
        'CREATE TABLE claim_refund_payments (id INTEGER PRIMARY KEY, claim_id INTEGER NOT NULL, '
        'correction_id INTEGER NOT NULL, allocation_id INTEGER NOT NULL UNIQUE)',
        'INSERT INTO merch_round_order_items VALUES (1, 1, 1, 2, 3200)',
        'INSERT INTO claim_refund_payments VALUES (1, 5, 9, 11)',
    ):
        conn.exec_driver_sql(sql)


def test_upgrade_adds_only_new_parts_and_keeps_rows():
    migration = runpy.run_path(str(MIGRATION))
    engine = sa.create_engine('sqlite:///:memory:')
    with engine.begin() as conn:
        _schema(conn)
        with Operations.context(MigrationContext.configure(conn)):
            migration['upgrade']()
        inspector = sa.inspect(conn)
        assert inspector.has_table('merch_round_order_changes')
        assert conn.exec_driver_sql('SELECT COUNT(*) FROM merch_round_order_changes').scalar() == 0
        items = conn.exec_driver_sql('SELECT id, quantity, submitted_price_rappen, missing_quantity '
                                     'FROM merch_round_order_items').fetchall()
        assert [tuple(r) for r in items] == [(1, 2, 3200, 0)]
        refunds = conn.exec_driver_sql('SELECT id, claim_id, correction_id, allocation_id, merch_change_id '
                                       'FROM claim_refund_payments').fetchall()
        assert [tuple(r) for r in refunds] == [(1, 5, 9, 11, None)]
        # genau ein Verweis: Merch allein geht, keiner oder beide nicht
        conn.exec_driver_sql('INSERT INTO claim_refund_payments (id, claim_id, correction_id, allocation_id, '
                             'merch_change_id) VALUES (2, 6, NULL, 12, 3)')
        for values in ('(3, 6, NULL, 13, NULL)', '(4, 6, 9, 14, 3)'):
            with pytest.raises(sa.exc.IntegrityError):
                with conn.begin_nested():
                    conn.exec_driver_sql('INSERT INTO claim_refund_payments (id, claim_id, correction_id, '
                                         f'allocation_id, merch_change_id) VALUES {values}')
        conn.exec_driver_sql('DELETE FROM claim_refund_payments WHERE id = 2')

        with Operations.context(MigrationContext.configure(conn)):
            migration['downgrade']()
        inspector = sa.inspect(conn)
        assert not inspector.has_table('merch_round_order_changes')
        assert 'missing_quantity' not in {c['name'] for c in inspector.get_columns('merch_round_order_items')}
        assert 'merch_change_id' not in {c['name'] for c in inspector.get_columns('claim_refund_payments')}
        assert conn.exec_driver_sql('SELECT COUNT(*) FROM claim_refund_payments').scalar() == 1
    engine.dispose()
