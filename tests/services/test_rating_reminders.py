"""A-045: synthetic transport, shared eligibility and a registered form target."""
from datetime import datetime
from unittest.mock import Mock

import pytest

from backend.extensions import db
from backend.models.event import Event, EventAudience, EventType
from backend.models.member import Member
from backend.models.participation import Participation
from backend.models.push_subscription import PushSubscription
from backend.models.rating import EventRating
from backend.services import push_notifications, rating_prompt
from backend.services.push_notifications import PushNotificationService as Push
from tests.routes.test_rating_return_target import rating_case


class Clock:
    @staticmethod
    def utcnow():
        return datetime(2026, 8, 10, 12)


@pytest.fixture
def reminder_case(app, client, rating_case, monkeypatch):
    event_id = rating_case('success')
    monkeypatch.setattr(push_notifications, 'datetime', Clock)
    monkeypatch.setattr(rating_prompt, 'datetime', Clock)
    transport = Mock(return_value={'success': True})
    monkeypatch.setattr(Push, '_send_with_cleanup', transport)
    with app.app_context():
        event = db.session.get(Event, event_id)
        event.datum = datetime(2026, 8, 9, 19)
        part = Participation.query.filter_by(event_id=event_id).one()
        mid = part.member_id
        db.session.add(PushSubscription(member_id=mid, endpoint='https://push.example.test/synthetic',
                                       p256dh_key='unused', auth_key='unused'))
        db.session.add(PushSubscription(member_id=mid, endpoint='https://push.example.test/inactive',
                                       p256dh_key='unused', auth_key='unused', is_active=False))
        db.session.commit()
    return event_id, mid, transport


@pytest.mark.parametrize('case,expected', [
    ('normal', 1), ('disabled', 0), ('unpublished', 0), ('future', 0), ('now', 0),
    ('absent', 0), ('rsvp_yes_but_absent', 0), ('rsvp_no_but_present', 1),
    ('inactive', 0), ('rated', 0), ('lost_visibility', 0), ('inactive_subscription', 0),
    ('missing_participation', 0),
])
def test_direct_sender_rechecks_eligibility_in_app_only_context(app, reminder_case, case, expected):
    event_id, mid, transport = reminder_case
    with app.app_context():
        event = db.session.get(Event, event_id)
        part = Participation.query.filter_by(event_id=event_id).one()
        if case == 'disabled':
            event.allow_ratings = False
        if case == 'unpublished':
            event.published = False
        if case in ('future', 'now'):
            event.datum = datetime(2026, 8, 11) if case == 'future' else Clock.utcnow()
        if case == 'absent':
            part.teilnahme = False
        if case == 'rsvp_yes_but_absent':
            part.billbro_attendance = False
        if case == 'rsvp_no_but_present':
            part.teilnahme, part.billbro_attendance = False, True
        if case == 'inactive':
            db.session.get(Member, mid).is_active = False
        if case == 'rated':
            db.session.add(EventRating(event_id=event_id, participant_id=mid,
                                       food_rating=4, drinks_rating=4, service_rating=4))
        if case == 'lost_visibility':
            event.audience = EventAudience.BOARD
        if case == 'inactive_subscription':
            for sub in PushSubscription.query.all():
                sub.is_active = False
        if case == 'missing_participation':
            db.session.delete(part)
        db.session.commit()
        result = Push.send_rating_reminder_to_participants(event_id)
    assert transport.call_count == expected
    if expected:
        assert result['sent_count'] == 1
        assert result['participants_count'] == 1
        assert result['total_subscriptions'] == 1
    else:
        assert result.get('sent_count', 0) == 0


def test_payload_link_opens_original_rating_form(app, client, reminder_case):
    event_id, mid, transport = reminder_case
    with app.app_context():
        assert Push.send_rating_reminder_to_participants(event_id)['sent_count'] == 1
    payload = transport.call_args.args[1]
    target = payload['data']['url']
    assert target == f'/events/{event_id}?tab=ratings#event-ratings-form'
    response = client.get(target)
    assert response.status_code == 200
    assert f'action="/ratings/event/{event_id}/rate"' in response.text
    assert payload['tag'] == f'event-rating-reminder-{event_id}'


@pytest.mark.parametrize('stamp,selected', [
    (datetime(2026, 8, 8, 23, 59, 59, 999999), 0),
    (datetime(2026, 8, 9), 1),
    (datetime(2026, 8, 9, 23, 59, 59, 999999), 1),
    (datetime(2026, 8, 10), 0),
])
def test_cron_utc_previous_day_boundaries(app, reminder_case, stamp, selected):
    event_id, mid, transport = reminder_case
    with app.app_context():
        db.session.get(Event, event_id).datum = stamp
        db.session.commit()
        result = Push.check_and_send_rating_reminders()
    assert result['success'] is True
    assert result['processed_events'] == selected
    assert transport.call_count == selected


@pytest.mark.parametrize('case', ['disabled', 'unpublished', 'other_event_type'])
def test_cron_filters_event_before_sender(app, reminder_case, monkeypatch, case):
    event_id, mid, transport = reminder_case
    sender = Mock(side_effect=AssertionError('excluded event reached sender'))
    monkeypatch.setattr(Push, 'send_rating_reminder_to_participants', sender)
    with app.app_context():
        event = db.session.get(Event, event_id)
        if case == 'disabled':
            event.allow_ratings = False
        if case == 'unpublished':
            event.published = False
        if case == 'other_event_type':
            event.event_typ = EventType.AUSFLUG
        db.session.commit()
        result = Push.check_and_send_rating_reminders()
    assert result['success'] is True
    assert result['processed_events'] == 0
    sender.assert_not_called()
    transport.assert_not_called()


def test_repeated_rating_cron_preserves_acceptance_without_resending(app, reminder_case):
    event_id, mid, transport = reminder_case
    with app.app_context():
        first = Push.check_and_send_rating_reminders()
        second = Push.check_and_send_rating_reminders()
        assert first['results'][0]['reminder_result']['sent_count'] == 1
        assert second['results'][0]['reminder_result']['sent_count'] == 0
        assert second['success'] and second['status'] == 'skipped'
        assert second['skipped_devices'] == 1
        transport.assert_called_once()
        assert EventRating.query.count() == 0


def test_cron_link_builder_respects_application_root_without_http_request(app, reminder_case):
    event_id, mid, transport = reminder_case
    app.config['APPLICATION_ROOT'] = '/club'
    with app.app_context():
        assert Push.send_rating_reminder_to_participants(event_id)['sent_count'] == 1
    assert transport.call_args.args[1]['data']['url'] == f'/club/events/{event_id}?tab=ratings#event-ratings-form'


def test_missing_event_never_reaches_transport(app, reminder_case):
    event_id, mid, transport = reminder_case
    with app.app_context():
        result = Push.send_rating_reminder_to_participants(event_id + 999)
    assert result['success'] is False
    transport.assert_not_called()
