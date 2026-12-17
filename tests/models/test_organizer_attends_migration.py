"""Datenkorrektur «Wer organisiert, ist dabei»: nur kommende, offene Events ohne Antwort."""
import runpy
from datetime import datetime, timedelta
from pathlib import Path

import sqlalchemy as sa
from alembic.migration import MigrationContext
from alembic.operations import Operations

MIGRATION = Path(__file__).resolve().parents[2] / 'migrations/versions/u40320261216_organizer_attends.py'
ANSWERED = datetime(2026, 1, 2)


def test_migration_follows_the_current_head():
    migration = runpy.run_path(str(MIGRATION))
    assert migration['revision'] == 'u40320261216' and migration['down_revision'] == 'u40220261213'


def test_organizer_gets_signed_up_only_where_nothing_is_decided():
    migration = runpy.run_path(str(MIGRATION))
    engine = sa.create_engine('sqlite:///:memory:')
    future = datetime.utcnow() + timedelta(days=30)
    today = datetime.combine(datetime.utcnow().date(), datetime.max.time().replace(microsecond=0))
    past = datetime.utcnow() - timedelta(days=30)
    with engine.begin() as conn:
        conn.exec_driver_sql(
            'CREATE TABLE events (id INTEGER PRIMARY KEY, datum DATETIME NOT NULL, organisator_id INTEGER, '
            'billbro_closed BOOLEAN NOT NULL DEFAULT 0, rechnungsbetrag_rappen INTEGER, gesamtbetrag_rappen INTEGER)')
        conn.exec_driver_sql(
            'CREATE TABLE participations (id INTEGER PRIMARY KEY, member_id INTEGER NOT NULL, event_id INTEGER NOT NULL, '
            'teilnahme BOOLEAN, billbro_attendance BOOLEAN, guess_bill_amount_rappen INTEGER, responded_at DATETIME, '
            'created_at DATETIME NOT NULL, updated_at DATETIME, UNIQUE (member_id, event_id))')
        event = sa.text('INSERT INTO events VALUES (:id, :datum, 1, :closed, :bill, :total)')
        for row in [
            dict(id=1, datum=future, closed=False, bill=None, total=None),   # ohne Teilnahme
            dict(id=2, datum=future, closed=False, bill=None, total=None),   # Teilnahme ohne Antwort
            dict(id=3, datum=future, closed=False, bill=None, total=None),   # ausdruecklich abgesagt
            dict(id=4, datum=future, closed=False, bill=None, total=None),   # schon zugesagt
            dict(id=5, datum=today, closed=False, bill=None, total=None),    # heute zaehlt als kommend
            dict(id=6, datum=past, closed=False, bill=None, total=None),     # vergangen
            dict(id=7, datum=future, closed=True, bill=None, total=None),    # Runde geschlossen
            dict(id=8, datum=future, closed=False, bill=10000, total=None),  # Rechnung erfasst
            dict(id=9, datum=future, closed=False, bill=10000, total=11000), # abgerechnet
        ]:
            conn.execute(event, row)
        part = sa.text('INSERT INTO participations (member_id, event_id, teilnahme, guess_bill_amount_rappen, responded_at, created_at) '
                       'VALUES (:member, :event, :teilnahme, :guess, :responded, :created)')
        for row in [
            dict(member=1, event=2, teilnahme=None, guess=9000, responded=None),
            dict(member=1, event=3, teilnahme=False, guess=None, responded=ANSWERED),
            dict(member=1, event=4, teilnahme=True, guess=None, responded=ANSWERED),
            dict(member=2, event=1, teilnahme=False, guess=None, responded=ANSWERED),  # anderes Mitglied
        ]:
            conn.execute(part, dict(row, created=ANSWERED))

        def state():
            rows = conn.exec_driver_sql(
                'SELECT event_id, member_id, teilnahme, responded_at IS NOT NULL, guess_bill_amount_rappen '
                'FROM participations ORDER BY event_id, member_id').fetchall()
            return [tuple(row) for row in rows]

        with Operations.context(MigrationContext.configure(conn)):
            migration['upgrade']()
            expected = [
                (1, 1, 1, 1, None),     # neu angelegt
                (1, 2, 0, 1, None),     # andere bleiben unberuehrt
                (2, 1, 1, 1, 9000),     # Antwort nachgetragen, Schaetzung bleibt
                (3, 1, 0, 1, None),     # Absage bleibt
                (4, 1, 1, 1, None),     # unveraendert
                (5, 1, 1, 1, None),     # heute: neu angelegt
            ]
            assert state() == expected
            kept = conn.exec_driver_sql('SELECT responded_at FROM participations WHERE event_id IN (3, 4)').fetchall()
            assert all(str(row[0]).startswith('2026-01-02') for row in kept)

            # Mehrfach ausfuehren und Downgrade aendern nichts mehr.
            migration['upgrade']()
            migration['downgrade']()
            assert state() == expected
    engine.dispose()
