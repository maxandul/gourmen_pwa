"""A-034: existing same-day dinners survive planning and repeat creates nothing."""
from datetime import datetime, time, timedelta

import pytest
from sqlalchemy import event as sa_event
from sqlalchemy.exc import OperationalError

from backend.extensions import db
from backend.models.event import Event, EventType
from backend.models.member import Member, Role
from backend.models.participation import Participation
from backend.routes.events import get_second_friday_of_month
from tests.conftest import auth_id
from tests.services.test_audit_failure_boundary import seed


@pytest.fixture
def planner(app, client, seed):
    with client.session_transaction() as state:
        state['_user_id'] = auth_id(client, seed[0])
        state['_fresh'] = True
    return seed


@pytest.mark.parametrize('clock', [time.min, time(18, 30), time(23, 59, 59)])
def test_existing_manual_datetime_is_preserved_and_repeat_is_empty(app, client, planner, clock):
    with app.app_context():
        day = get_second_friday_of_month(2027, 1)
        existing = Event(organisator_id=planner[0], datum=datetime.combine(day, clock),
                         event_typ=EventType.MONATSESSEN, season=2027, published=False,
                         restaurant='Existing manual marker')
        db.session.add(existing)
        db.session.commit()
        original_id = existing.id
    for expected_new in (11, 0):
        response = client.post('/events/year-planning', data={'year': '2027'}, follow_redirects=True)
        assert response.status_code == 200
        assert (f'{expected_new} Monatsessen geplant' if expected_new else 'bereits vorhanden') in response.text
        with app.app_context():
            rows = Event.query.filter_by(season=2027).order_by(Event.datum).all()
            assert len(rows) == 12
            original = db.session.get(Event, original_id)
            assert original.datum == datetime.combine(day, clock)
            assert original.restaurant == 'Existing manual marker' and not original.published
            assert all(row.datum.time() == time(23, 59, 59) for row in rows if row.id != original_id)
            assert Participation.query.count() == 1  # The original unrelated seed participation only.


def test_other_event_type_and_adjacent_dates_do_not_hide_planned_day(app, client, planner):
    with app.app_context():
        day = get_second_friday_of_month(2027, 1)
        for delta, typ in [(0, EventType.AUSFLUG), (-1, EventType.MONATSESSEN), (1, EventType.MONATSESSEN)]:
            db.session.add(Event(organisator_id=planner[0], datum=datetime.combine(day, time.min)+timedelta(days=delta),
                                 event_typ=typ, season=2027))
        db.session.commit()
    response = client.post('/events/year-planning', data={'year': '2027'}, follow_redirects=True)
    assert response.status_code == 200 and '12 Monatsessen geplant' in response.text
    with app.app_context():
        assert Event.query.filter_by(season=2027).count() == 15


def test_insert_failure_rolls_back_whole_plan_and_retry_succeeds(app, client, planner):
    inserted = []
    def fail(mapper, connection, target):
        inserted.append(target)
        if len(inserted) == 2:
            raise OperationalError('synthetic', {}, Exception('synthetic planning error'))
    sa_event.listen(Event, 'before_insert', fail)
    try:
        response = client.post('/events/year-planning', data={'year': '2027'})
    finally:
        sa_event.remove(Event, 'before_insert', fail)
    assert response.status_code == 200 and 'konnte nicht gespeichert' in response.text
    assert 'value="2027"' in response.text
    with app.app_context():
        assert Event.query.filter_by(season=2027).count() == 0
    assert client.post('/events/year-planning', data={'year': '2027'}).status_code == 302
    with app.app_context():
        assert Event.query.filter_by(season=2027).count() == 12


def test_nonadmin_and_invalid_year_cannot_create_events(app, client, planner):
    assert client.post('/events/year-planning', data={'year': '2031'}).status_code == 200
    with app.app_context():
        db.session.get(Member, planner[0]).role = Role.MEMBER
        db.session.commit()
    # Refresh the synthetic identity after the role mutation's access revocation.
    with client.session_transaction() as state:
        state['_user_id'] = auth_id(client, planner[0])
        state['_fresh'] = True
    response = client.post('/events/year-planning', data={'year': '2027'}, follow_redirects=True)
    assert response.status_code == 200 and 'Nur Admins' in response.text
    with app.app_context():
        assert Event.query.filter_by(season=2027).count() == 0


def test_stable_rotation_uses_only_active_members(app, client, planner):
    with app.app_context():
        second = Member(vorname='Second', nachname='Planner', email='second-planner@example.test',
                        passwort_hash='unused', password_changed_at=datetime(2026, 1, 1))
        inactive = Member(vorname='Inactive', nachname='Planner', email='inactive-planner@example.test',
                          passwort_hash='unused', is_active=False)
        db.session.add_all([second, inactive])
        db.session.commit()
        expected = [planner[0], second.id] * 6
    assert client.post('/events/year-planning', data={'year': '2027'}).status_code == 302
    with app.app_context():
        rows = Event.query.filter_by(season=2027).order_by(Event.datum).all()
        assert [e.organisator_id for e in rows] == expected
        assert all(e.datum.weekday() == 4 and 8 <= e.datum.day <= 14 for e in rows)


def test_existing_duplicate_history_is_kept_without_more_duplicates(app, client, planner):
    with app.app_context():
        day = get_second_friday_of_month(2027, 1)
        original_ids = []
        for clock in (time.min, time(23, 59, 59)):
            row = Event(organisator_id=planner[0], datum=datetime.combine(day, clock),
                        event_typ=EventType.MONATSESSEN, season=2027, restaurant='Keep original')
            db.session.add(row)
            db.session.flush()
            original_ids.append(row.id)
        db.session.commit()
    for _ in range(2):
        assert client.post('/events/year-planning', data={'year': '2027'}).status_code == 302
    with app.app_context():
        assert Event.query.filter_by(season=2027).count() == 13
        assert all(db.session.get(Event, eid).restaurant == 'Keep original' for eid in original_ids)
