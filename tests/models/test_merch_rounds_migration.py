"""UX-6a Migration Merch-Runden: nur Neues, bestehende Zeilen bleiben unveraendert."""
import runpy
from pathlib import Path

import sqlalchemy as sa
from alembic.migration import MigrationContext
from alembic.operations import Operations

MIGRATION = Path(__file__).resolve().parents[2] / 'migrations/versions/u60120261220_merch_rounds.py'


def test_migration_follows_the_current_head():
    migration = runpy.run_path(str(MIGRATION))
    assert migration['revision'] == 'u60120261220' and migration['down_revision'] == 'u40320261216'


def test_upgrade_adds_tables_and_empty_columns_without_touching_rows():
    migration = runpy.run_path(str(MIGRATION))
    engine = sa.create_engine('sqlite:///:memory:')
    with engine.begin() as conn:
        conn.exec_driver_sql('CREATE TABLE members (id INTEGER PRIMARY KEY)')
        conn.exec_driver_sql('CREATE TABLE merch_variants (id INTEGER PRIMARY KEY)')
        conn.exec_driver_sql('CREATE TABLE member_claims (id INTEGER PRIMARY KEY, member_id INTEGER NOT NULL, '
                             'merch_order_id INTEGER, expected_rappen INTEGER NOT NULL)')
        conn.exec_driver_sql('CREATE TABLE receipts (id INTEGER PRIMARY KEY, drive_file_name VARCHAR(255) NOT NULL)')
        conn.exec_driver_sql('INSERT INTO members VALUES (1)')
        conn.exec_driver_sql('INSERT INTO member_claims VALUES (1, 1, 7, 4500), (2, 1, NULL, 60000)')
        conn.exec_driver_sql("INSERT INTO receipts VALUES (1, 'beleg.pdf')")

        with Operations.context(MigrationContext.configure(conn)):
            migration['upgrade']()

        inspector = sa.inspect(conn)
        for table in ('merch_rounds', 'merch_round_items', 'merch_round_orders', 'merch_round_order_items'):
            assert inspector.has_table(table)
            assert conn.exec_driver_sql(f'SELECT COUNT(*) FROM {table}').scalar() == 0
        claims = conn.exec_driver_sql(
            'SELECT id, member_id, merch_order_id, expected_rappen, merch_round_order_id FROM member_claims ORDER BY id').fetchall()
        assert [tuple(r) for r in claims] == [(1, 1, 7, 4500, None), (2, 1, None, 60000, None)]
        receipts = conn.exec_driver_sql('SELECT id, drive_file_name, merch_round_id FROM receipts').fetchall()
        assert [tuple(r) for r in receipts] == [(1, 'beleg.pdf', None)]

        with Operations.context(MigrationContext.configure(conn)):
            migration['downgrade']()
        inspector = sa.inspect(conn)
        assert not inspector.has_table('merch_rounds')
        assert 'merch_round_order_id' not in {c['name'] for c in inspector.get_columns('member_claims')}
        assert conn.exec_driver_sql('SELECT COUNT(*) FROM member_claims').scalar() == 2
    engine.dispose()
