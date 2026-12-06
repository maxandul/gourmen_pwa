"""A-112/A-115: actual batch, HTTP and CLI outcomes with synthetic transport only."""
from datetime import datetime, timedelta
from unittest.mock import Mock

import pytest
from requests.exceptions import Timeout

from backend.extensions import db
from backend.models.event import Event
from backend.models.participation import Participation
from backend.models.push_subscription import PushSubscription
from backend.services import push_notifications
from backend.services import rating_prompt
from backend.models import event as event_model
from backend.services.push_notifications import PushNotificationService as Push
from tests.services.test_rsvp_reminder_selection import rsvp_case


class Clock:
    @staticmethod
    def utcnow():
        return datetime(2026, 8, 10, 12)  # Monday


@pytest.fixture
def outcome_case(app, rsvp_case, monkeypatch):
    eid, ids, transport = rsvp_case
    monkeypatch.setattr(push_notifications, 'datetime', Clock)
    monkeypatch.setattr(event_model, 'datetime', Clock)
    monkeypatch.setattr(rating_prompt, 'datetime', Clock)
    def prepare(kind):
        with app.app_context():
            event = db.session.get(Event, eid)
            event.datum = Clock.utcnow()+timedelta(days=21 if kind == '3-week' else 2 if kind == 'weekly' else -1)
            db.session.commit()
        return eid, ids, transport
    return prepare


@pytest.mark.parametrize('kind', ['3-week', 'weekly', 'rating'])
@pytest.mark.parametrize('mode', ['all_failed', 'partial', 'no_devices'])
def test_cron_http_propagates_partial_and_total_failure_but_not_skips(app, client, outcome_case, kind, mode):
    eid, ids, transport = outcome_case(kind)
    with app.app_context():
        if mode == 'no_devices':
            PushSubscription.query.update({'is_active': False})
            db.session.commit()
    transport.side_effect = lambda sub, payload: {'success': mode != 'all_failed' and (mode != 'partial' or sub.member_id == ids['organizer'])}
    app.config['CRON_AUTH_TOKEN'] = 'synthetic-cron-token'
    response = client.post(f'/cron/{kind}-reminders', headers={'X-Cron-Auth': 'synthetic-cron-token'})
    assert response.status_code == (200 if mode == 'no_devices' else 500)
    body = response.json
    assert body['processed_events'] == 1 and len(body['results']) == 1
    assert body['processing_success'] is True
    assert body['status'] == {'all_failed': 'failed', 'partial': 'partial', 'no_devices': 'skipped'}[mode]
    assert body['success'] is (mode == 'no_devices')
    assert body['failed_count'] == body['total_subscriptions'] - body['sent_count']
    if mode != 'no_devices':
        assert body['failed_jobs'] > 0 and body['failed_count'] > 0
    else:
        assert body['total_subscriptions'] == body['failed_jobs'] == 0
        transport.assert_not_called()


def test_batch_retains_query_failure_as_processing_error(app, outcome_case, monkeypatch):
    eid, _, _ = outcome_case('weekly')
    monkeypatch.setattr(Push, 'send_event_week_reminder_to_participants', Mock(return_value={'success': False, 'message': 'synthetic query failure'}))
    with app.app_context():
        result = Push.check_and_send_weekly_reminders()
        assert result['success'] is result['processing_success'] is False
        assert result['status'] == 'failed' and result['failed_jobs'] == 1
        assert result['results'][0]['reminder_result']['message'] == 'synthetic query failure'


@pytest.mark.parametrize('mode,expected', [('all_failed', 1), ('partial', 1), ('no_devices', 0)])
def test_original_cli_exit_reflects_actual_sender_results_in_synthetic_app(app, outcome_case, monkeypatch, mode, expected):
    from backend import app as app_module
    from run_cron_reminders import run_all_reminders
    eid, ids, transport = outcome_case('3-week')
    transport.side_effect = lambda sub, payload: {'success': mode == 'partial' and sub.member_id == ids['organizer']}
    if mode == 'no_devices':
        with app.app_context():
            PushSubscription.query.update({'is_active': False})
            db.session.commit()
    monkeypatch.setattr(app_module, 'create_app', lambda: app)
    assert run_all_reminders() == expected


def test_query_exception_returns_explicit_failed_processing_contract(app, outcome_case, monkeypatch):
    from backend.services.event_rsvp import EventRsvpService
    eid, _, _ = outcome_case('weekly')
    monkeypatch.setattr(EventRsvpService, 'snapshot', Mock(side_effect=RuntimeError('synthetic query error')))
    with app.app_context():
        result = Push.check_and_send_weekly_reminders()
        assert result['success'] is result['processing_success'] is False
        assert result['status'] == 'failed'
        assert 'synthetic query error' in result['results'][0]['reminder_result']['message']


def test_empty_batch_and_non_monday_skip_are_successful_without_transport(app, outcome_case, monkeypatch):
    eid, _, transport = outcome_case('weekly')
    with app.app_context():
        db.session.get(Event, eid).published = False
        db.session.commit()
        result = Push.check_and_send_weekly_reminders()
        assert result['success'] and result['processing_success']
        assert result['status'] == 'skipped' and result['processed_events'] == 0
    class Tuesday:
        @staticmethod
        def utcnow():
            return datetime(2026, 8, 11, 12)
    monkeypatch.setattr(push_notifications, 'datetime', Tuesday)
    with app.app_context():
        result = Push.check_and_send_weekly_reminders()
        assert result['success'] and result['status'] == 'skipped'
        assert result['message'] == 'Not Monday, skipped'
    transport.assert_not_called()


def test_real_webpush_boundary_receives_finite_timeout_and_batch_continues(app, outcome_case, monkeypatch):
    from backend.services.vapid_service import VAPIDService
    eid, ids, transport = outcome_case('3-week')
    # Restore the real adapter while replacing only its lowest network/key boundaries.
    monkeypatch.undo()
    monkeypatch.setattr(push_notifications, 'datetime', Clock)
    monkeypatch.setattr(event_model, 'datetime', Clock)
    monkeypatch.setattr(rating_prompt, 'datetime', Clock)
    monkeypatch.setattr(push_notifications, 'WEBPUSH_AVAILABLE', True)
    monkeypatch.setattr(VAPIDService, 'get_vapid_private_key', lambda: 'synthetic-key-material')
    monkeypatch.setattr(VAPIDService, 'get_vapid_public_key', lambda: 'synthetic-public-material')
    monkeypatch.setattr(push_notifications.Vapid02, 'from_file', Mock(return_value=object()))
    calls = []
    def webpush(**kwargs):
        calls.append(kwargs)
        assert isinstance(kwargs.get('timeout'), (int, float)) and 0 < kwargs['timeout'] <= 60
        if len(calls) == 1:
            raise Timeout('synthetic transport timeout')
        return object()
    monkeypatch.setattr(push_notifications, 'webpush', webpush)
    with app.app_context():
        result = Push.check_and_send_3_week_reminders()
        assert len(calls) > 1
        assert result['failed_count'] == 1 and result['sent_count'] == len(calls)-1
        assert result['status'] == 'partial' and result['success'] is False


def test_legacy_webpush_boundary_uses_the_same_finite_timeout(app, rsvp_case, monkeypatch):
    from backend.services import notifier
    from backend.services.vapid_service import VAPIDService
    eid, ids, _ = rsvp_case
    monkeypatch.undo()
    transport = Mock(return_value=Mock(status_code=201))
    monkeypatch.setattr(push_notifications, 'WEBPUSH_AVAILABLE', True)
    monkeypatch.setattr(VAPIDService, 'get_vapid_private_key', lambda: 'synthetic-key-material')
    monkeypatch.setattr(VAPIDService, 'get_vapid_public_key', lambda: 'synthetic-public-material')
    monkeypatch.setattr(push_notifications.Vapid02, 'from_file', Mock(return_value=object()))
    monkeypatch.setattr(push_notifications, 'webpush', transport)
    with app.app_context():
        subscription = PushSubscription.query.filter_by(member_id=ids['organizer']).one()
        assert notifier.NotifierService._send_to_subscription(subscription, {'title': 'Synthetic'})
    assert transport.call_args.kwargs['timeout'] == push_notifications.PUSH_TIMEOUT_SECONDS == 10
