"""Dashboard als Startseite (UX-3, Steckbrief DASHBOARD, bestaetigt 18.12.2026).

- Ohne Aufgaben steht «Alles erledigt.», nie «TBD».
- Keine privaten Betragserinnerungen mehr (entfernt 18.12.2026).
- Am Eventtag derselbe Hero wie auf Events; «Nächstes Event» ist dann das naechste
  nach heute, und die Zu-/Absage fuer heute steht nicht doppelt in «Zu erledigen».
"""
from datetime import datetime, timedelta

import pytest

from backend.extensions import db
from backend.models.event import Event, EventType
from backend.models.member import Member
from tests.conftest import auth_id


@pytest.fixture
def member_client(app, client):
    with app.app_context():
        member = Member(vorname='Dora', nachname='Dash', email='dora@example.test',
                        passwort_hash='unused', password_changed_at=datetime(2026, 1, 1))
        db.session.add(member)
        db.session.commit()
        member_id = member.id
    with client.session_transaction() as state:
        state['_user_id'] = auth_id(client, member_id)
        state['_fresh'] = True
    return client, member_id


def _event(organizer_id, day, restaurant):
    event = Event(organisator_id=organizer_id, datum=datetime.combine(day, datetime.min.time()) + timedelta(hours=19),
                  event_typ=EventType.MONATSESSEN, season=day.year, restaurant=restaurant, published=True)
    db.session.add(event)
    return event


def test_quiet_dashboard_without_tasks_or_placeholders(app, member_client):
    client, _ = member_client
    body = client.get('/dashboard/').text
    assert 'Alles erledigt.' in body
    assert 'TBD' not in body
    for sentence in ('Keines geplant', 'Noch keiner', 'Noch keine Punkte', 'Keine offene Bestellung'):
        assert sentence in body
    # Private Betragserinnerungen sind entfernt (18.12.2026), auch unter «Erkunden».
    assert 'Private Betragserinnerungen' not in body
    assert 'Private Erinnerungen' not in body and 'private-reminders' not in body
    explore = body[body.index('dashboard-explore-heading'):]
    assert 'Merch' in explore and 'Statistik' in explore


def test_event_day_shows_hero_and_next_event_after_today(app, member_client):
    client, _ = member_client
    today = datetime.utcnow().date()
    with app.app_context():
        host = Member(vorname='Olga', nachname='Org', email='olga@example.test',
                      passwort_hash='unused', password_changed_at=datetime(2026, 1, 1))
        db.session.add(host)
        db.session.flush()
        _event(host.id, today, 'Heute Hier')
        _event(host.id, today + timedelta(days=5), 'Bald Bistro')
        db.session.commit()
    body = client.get('/dashboard/').text
    assert 'class="hero"' in body and 'Heute Hier' in body
    assert 'Du hast noch nicht geantwortet.' in body  # Zusagen/Absagen im Hero
    info = body[body.index('dashboard-info-heading'):]
    assert 'Bald Bistro' in info and 'Heute Hier' not in info
    assert 'Zu-/Absage' not in body
