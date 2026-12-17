"""UX-2 F5 (Beginn) und F7 (Getraenke/Service optional)."""
from datetime import datetime, time

import pytest

from tests.conftest import auth_id
from backend.extensions import db
from backend.models.event import Event, EventType
from backend.models.member import Member, Role
from backend.models.participation import Participation
from backend.models.rating import EventRating


@pytest.fixture
def case(app, client):
    with app.app_context():
        admin = Member(password_changed_at=datetime(2026, 1, 1), vorname='Synthetic', nachname='Admin',
                       email='ux2-admin@example.test', passwort_hash='unused', role=Role.ADMIN)
        db.session.add(admin)
        db.session.flush()
        event = Event(organisator_id=admin.id, datum=datetime(2026, 1, 9, 23, 59, 59),
                      event_typ=EventType.MONATSESSEN, season=2026, restaurant='Synthetic',
                      published=True, allow_ratings=True)
        db.session.add(event)
        db.session.flush()
        db.session.add(Participation(event_id=event.id, member_id=admin.id, teilnahme=True,
                                     responded_at=datetime(2026, 1, 1)))
        db.session.commit()
        ids = admin.id, event.id
    with client.session_transaction() as state:
        state['_user_id'] = auth_id(client, ids[0])
        state['_fresh'] = True
    return ids


def _form(event_id, **extra):
    data = {'datum': '2026-01-09', 'event_typ': 'MONATSESSEN', 'audience': 'all',
            'organisator_id': str(extra.pop('organisator_id')), 'allow_ratings': 'y',
            'restaurant': 'Synthetic'}
    data.update(extra)
    return data


def test_beginn_saved_shown_and_cleared(app, client, case):
    admin_id, event_id = case
    response = client.post(f'/events/{event_id}/edit', data=_form(event_id, organisator_id=admin_id, beginn='19:00'))
    assert response.status_code == 302
    with app.app_context():
        event = db.session.get(Event, event_id)
        assert event.beginn == time(19, 0)
        assert event.datum.time() == time(23, 59, 59)  # Tag bleibt, Uhrzeit separat
    assert 'ab 19:00' in client.get(f'/events/{event_id}').get_data(as_text=True)
    client.post(f'/events/{event_id}/edit', data=_form(event_id, organisator_id=admin_id, beginn=''))
    with app.app_context():
        assert db.session.get(Event, event_id).beginn is None


def test_rating_without_drinks_and_service(app, client, case):
    admin_id, event_id = case
    response = client.post(f'/ratings/event/{event_id}/rate',
                           data={'food_rating': '4', 'drinks_rating': '', 'service_rating': ''})
    assert response.status_code == 302
    with app.app_context():
        rating = EventRating.query.one()
        assert (rating.food_rating, rating.drinks_rating, rating.service_rating) == (4, None, None)
        assert rating.average_rating == 4.0
        averages = db.session.get(Event, event_id).get_average_ratings()
        assert averages['drinks'] is None and averages['overall'] == 4.0
    page = client.get(f'/events/{event_id}?tab=ratings').get_data(as_text=True)
    assert 'Keine Angabe' in page


def test_average_ignores_missing_categories(app, case):
    admin_id, event_id = case
    with app.app_context():
        other = Member(password_changed_at=datetime(2026, 1, 1), vorname='Synthetic', nachname='Other',
                       email='ux2-other@example.test', passwort_hash='unused')
        db.session.add(other)
        db.session.flush()
        db.session.add_all([
            EventRating(event_id=event_id, participant_id=admin_id, food_rating=5, drinks_rating=None, service_rating=3),
            EventRating(event_id=event_id, participant_id=other.id, food_rating=3, drinks_rating=4, service_rating=None),
        ])
        db.session.commit()
        averages = db.session.get(Event, event_id).get_average_ratings()
    assert averages == {'food': 4.0, 'drinks': 4.0, 'service': 3.0, 'overall': 3.8, 'count': 2}  # (4.0 + 3.5) / 2
