"""Original Alembic chain to the current head, including both historical bases."""
import pytest
from alembic import command
from flask_migrate import upgrade
from sqlalchemy import inspect,text
from backend.extensions import db
from tests.postgresql.schema_inventory import inventory, compare_schemas, save_report


def test_original_chain_reaches_head_and_keeps_registered_tables(pgapp):
    with pgapp.app_context():
        upgrade()
        assert db.session.execute(text('SELECT version_num FROM alembic_version')).scalar()=='e1420261211'
        assert set(db.metadata.tables) <= set(inspect(db.engine).get_table_names())
        indexes=inspect(db.engine).get_indexes('members')
        assert any(i['name']=='uq_members_google_email_normalized' and i['unique'] for i in indexes)


def test_complete_application_schema_matches_models(pgapp,pgmodel_reference,request):
    with pgapp.app_context():
        upgrade()
        assert db.session.execute(text('SHOW server_version_num')).scalar_one()[:2]=='17'
        migrated=inventory(db.engine)
    with pgmodel_reference.app_context():
        model=inventory(db.engine)
    report=compare_schemas(model,migrated)
    save_report(getattr(request.config,'_gourmen_pg_evidence_dir',None),model,migrated,report)
    assert report['passed'], f"Schema drift: {report['difference_count']} differences {report['summary']}; unsupported={report['unsupported_objects']}. See schema-comparison.json"


def test_application_columns_and_enums_after_cold_upgrade(pgapp):
    with pgapp.app_context():
        upgrade()
        catalog = inventory(db.engine)['objects']

    for table, column in [('members', 'beitritt'), ('events', 'billbro_closed')]:
        actual = catalog['columns'][f'{table}.{column}']
        expected = db.metadata.tables[table].c[column]
        assert actual['type'] == str(expected.type).lower()
        assert actual['not_null'] is not expected.nullable

    for table, column in [
        ('members', 'funktion'), ('events', 'event_typ'), ('audit_events', 'action')
    ]:
        expected = db.metadata.tables[table].c[column].type
        assert set(catalog['enums'][expected.name]['labels']) == set(expected.enums)


def _insert_event(connection, event_type):
    member_id = connection.execute(text("""
        INSERT INTO members (role, is_active, vorname, nachname, email,
                             passwort_hash, created_at)
        VALUES ('MEMBER', true, 'Synthetic', 'Test', 'synthetic@example.invalid',
                'test-only', now())
        RETURNING id
    """)).scalar_one()
    event_id = connection.execute(text("""
        INSERT INTO events (organisator_id, datum, season, event_typ, published,
                            allow_ratings, created_at)
        VALUES (:member, now(), 2026, CAST(:event_type AS eventtype), false, true, now())
        RETURNING id
    """), {'member': member_id, 'event_type': event_type}).scalar_one()
    return member_id, event_id


def test_upgrade_keeps_existing_values_and_handles_partially_current_enum(pgapp):
    with pgapp.app_context():
        upgrade(revision='d0120261206')
        with db.engine.begin() as conn:
            conn.execute(text('ALTER TABLE members ADD COLUMN beitritt date'))
            conn.execute(text('ALTER TABLE events ADD COLUMN billbro_closed boolean NOT NULL DEFAULT false'))
            conn.execute(text("ALTER TYPE eventtype ADD VALUE 'MONATSESSEN'"))
            conn.execute(text("ALTER TYPE auditaction ADD VALUE 'RESET_PASSWORD'"))
        with db.engine.begin() as conn:
            member_id, event_id = _insert_event(conn, 'MONATSESSEN')
            conn.execute(text("UPDATE members SET beitritt = DATE '2021-05-01' WHERE id = :id"),
                         {'id': member_id})
            conn.execute(text('UPDATE events SET billbro_closed = true WHERE id = :id'),
                         {'id': event_id})
            conn.execute(text("""
                INSERT INTO audit_events (actor_id, action, entity, at)
                VALUES (:id, 'RESET_PASSWORD', 'member', now())
            """), {'id': member_id})

        upgrade()
        with db.engine.connect() as conn:
            assert conn.execute(text('SELECT beitritt::text FROM members')).scalar_one() == '2021-05-01'
            assert conn.execute(text('SELECT billbro_closed, event_typ::text FROM events')).one() == (True, 'MONATSESSEN')
            assert conn.execute(text('SELECT action::text FROM audit_events')).scalar_one() == 'RESET_PASSWORD'


@pytest.mark.parametrize(
    ('existing_column', 'event_type', 'message'),
    [(False, 'AUSFLUG', 'Cannot infer billbro_closed'),
     (True, 'ESSEN', 'Legacy enum label eventtype.ESSEN is in use')],
)
def test_upgrade_refuses_ambiguous_events_without_changes(pgapp, existing_column, event_type, message):
    with pgapp.app_context():
        upgrade(revision='d0120261206')
        with db.engine.begin() as conn:
            if existing_column:
                conn.execute(text('ALTER TABLE events ADD COLUMN billbro_closed boolean NOT NULL DEFAULT false'))
            _insert_event(conn, event_type)

        config = pgapp.extensions['migrate'].migrate.get_config()
        with pytest.raises(RuntimeError, match=message):
            command.upgrade(config, 'head')

        with db.engine.connect() as conn:
            assert conn.execute(text('SELECT version_num FROM alembic_version')).scalar_one() == 'd0120261206'
            assert conn.execute(text('SELECT event_typ::text FROM events')).scalar_one() == event_type
            assert 'beitritt' not in {item['name'] for item in inspect(conn).get_columns('members')}
