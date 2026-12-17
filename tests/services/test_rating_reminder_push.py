"""A-045: Bewertungs-Erinnerung zeigt auf den Bewertungs-Tab und entfaellt bei ausgeschalteten Bewertungen."""

from datetime import datetime

from backend.extensions import db
from backend.models.event import Event, EventType
from backend.models.member import Member
from backend.models.participation import Participation
from backend.models.push_subscription import PushSubscription
from backend.services.push_notifications import PushNotificationService


def _event(app, allow_ratings):
    with app.app_context():
        member = Member(password_changed_at=datetime(2026, 1, 1), vorname='Synthetic', nachname='Rater',
                        email='synthetic.rater@example.test', passwort_hash='unused')
        db.session.add(member)
        db.session.flush()
        event = Event(organisator_id=member.id, datum=datetime(2026, 1, 9, 23, 59, 59),
                      event_typ=EventType.MONATSESSEN, season=2026, published=True,
                      allow_ratings=allow_ratings)
        db.session.add(event)
        db.session.flush()
        db.session.add(Participation(member_id=member.id, event_id=event.id, teilnahme=True,
                                     responded_at=datetime(2026, 1, 1)))
        db.session.add(PushSubscription(member_id=member.id, endpoint='https://push.example.test/1',
                                        p256dh_key='k', auth_key='a', is_active=True))
        db.session.commit()
        return event.id


def _capture(monkeypatch):
    payloads = []

    def fake_send(subscription, payload):
        payloads.append(payload)
        return {'success': True}

    monkeypatch.setattr(PushNotificationService, '_send_with_cleanup', staticmethod(fake_send))
    return payloads


def test_no_rating_reminder_when_ratings_off(app, monkeypatch):
    event_id = _event(app, allow_ratings=False)
    payloads = _capture(monkeypatch)
    with app.app_context():
        result = PushNotificationService.send_rating_reminder_to_participants(event_id)
    assert result['sent_count'] == 0 and payloads == []


def test_rating_reminder_links_to_ratings_tab(app, monkeypatch):
    event_id = _event(app, allow_ratings=True)
    payloads = _capture(monkeypatch)
    with app.app_context():
        result = PushNotificationService.send_rating_reminder_to_participants(event_id)
    assert result['sent_count'] == 1
    assert payloads[0]['data']['url'] == f'/events/{event_id}?tab=ratings'
