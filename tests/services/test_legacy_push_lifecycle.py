"""A-116/A-117: legacy callers share active lifecycle and truthful BillBro results."""
from datetime import datetime, timedelta
from unittest.mock import Mock

import pytest
from requests.exceptions import Timeout

from backend.extensions import db
from backend.models.event import Event, EventAudience, EventType
from backend.models.member import Member
from backend.models.participation import Participation
from backend.models.push_subscription import PushSubscription
from backend.models.audit_event import AuditEvent
from backend.services.notifier import NotifierService as Notify
from backend.services.push_notifications import PushNotificationService as Push
from tests.conftest import auth_id


@pytest.fixture
def legacy_case(app, client, monkeypatch):
    transport = Mock(return_value={'success': True})
    monkeypatch.setattr(Push, 'send_push_notification', transport)
    with app.app_context():
        names = ['org', 'ok', 'failed', 'no_device', 'inactive_device', 'inactive_member', 'outsider', 'absent', 'guessed']
        members = {name: Member(vorname=name, nachname='Legacy', email=f'legacy-{name}@example.test',
                               passwort_hash='unused', password_changed_at=datetime(2026, 1, 1),
                               vorstandsmitglied=name != 'outsider', is_active=name != 'inactive_member')
                   for name in names}
        db.session.add_all(members.values())
        db.session.flush()
        event = Event(organisator_id=members['org'].id, datum=datetime.utcnow()+timedelta(days=1),
                      event_typ=EventType.MONATSESSEN, season=2026, audience=EventAudience.BOARD, published=True)
        db.session.add(event)
        db.session.flush()
        for name, member in members.items():
            db.session.add(Participation(member_id=member.id, event_id=event.id, teilnahme=True,
                                        responded_at=datetime(2026, 1, 2), billbro_attendance=name != 'absent',
                                        guess_bill_amount_rappen=12345 if name == 'guessed' else None))
            if name != 'no_device':
                db.session.add(PushSubscription(member_id=member.id, endpoint=f'https://push.example.test/{name}',
                                               p256dh_key='synthetic', auth_key='synthetic', is_active=name != 'inactive_device'))
        db.session.add(PushSubscription(member_id=members['ok'].id, endpoint='https://push.example.test/ok-second',
                                       p256dh_key='synthetic', auth_key='synthetic'))
        db.session.commit()
        ids = {name: m.id for name, m in members.items()}
        eid = event.id
    with client.session_transaction() as state:
        state['_user_id'] = auth_id(client, ids['org'])
        state['_fresh'] = True
    return eid, ids, transport


@pytest.mark.parametrize('failure', [503, 404, 'timeout'])
def test_temporary_failure_keeps_original_subscription(app, legacy_case, failure):
    _, ids, transport = legacy_case
    if failure == 'timeout':
        transport.side_effect = Timeout('synthetic timeout')
    else:
        transport.return_value = {'success': False, 'status': failure}
    with app.app_context():
        sub = PushSubscription.query.filter_by(member_id=ids['failed']).one()
        before = (sub.id, sub.endpoint, sub.p256dh_key, sub.auth_key)
        assert Notify.send_push_notification(ids['failed'], 'Synthetic', 'Synthetic body') is False
        db.session.expire_all()
        sub = PushSubscription.query.filter_by(member_id=ids['failed']).one()
        assert (sub.id, sub.endpoint, sub.p256dh_key, sub.auth_key) == before
        assert sub.is_active and sub.last_used_at is None


def test_confirmed_expiration_deactivates_without_deleting(app, legacy_case):
    _, ids, transport = legacy_case
    transport.return_value = {'success': False, 'status': 410}
    with app.app_context():
        sub = PushSubscription.query.filter_by(member_id=ids['failed']).one()
        sid = sub.id
        assert not Notify.send_push_notification(ids['failed'], 'Synthetic', 'Synthetic body')
        db.session.expire_all()
        assert db.session.get(PushSubscription, sid).is_active is False
        assert PushSubscription.query.filter_by(id=sid).count() == 1


@pytest.mark.parametrize('who', ['no_device', 'inactive_device', 'inactive_member'])
def test_no_transport_or_false_fallback_success_for_ineligible_devices(app, legacy_case, who):
    _, ids, transport = legacy_case
    with app.app_context():
        assert Notify.send_push_notification(ids[who], 'Synthetic', 'Synthetic body') is False
        assert Notify._send_fallback_notification(ids[who], 'Synthetic', 'Synthetic body') is False
    transport.assert_not_called()


@pytest.mark.parametrize('action', ['start_session', 'send_reminder'])
def test_real_billbro_post_shows_only_accepted_device_and_member_counts(app, client, legacy_case, action):
    eid, ids, transport = legacy_case
    def send(info, payload, **kwargs):
        return {'success': not info['endpoint'].endswith('/failed'), 'status': 503}
    transport.side_effect = send
    response = client.post(f'/billbro/{eid}/{action}', follow_redirects=True)
    assert response.status_code == 200
    expected_sent = 3 if action == 'send_reminder' else 4  # Org + two ok devices, optional guessed.
    assert f'Versand an {expected_sent} von {expected_sent+1} Geräten angenommen' in response.text
    assert '1 fehlgeschlagen' in response.text
    endpoints = {call.args[0]['endpoint'] for call in transport.call_args_list}
    assert 'https://push.example.test/inactive_device' not in endpoints
    assert 'https://push.example.test/inactive_member' not in endpoints
    assert 'https://push.example.test/outsider' not in endpoints
    assert 'https://push.example.test/absent' not in endpoints
    if action == 'send_reminder':
        assert 'https://push.example.test/guessed' not in endpoints
    for call in transport.call_args_list:
        assert call.args[1]['data']['url'] == f'/events/{eid}?tab=billbro'
        assert call.args[1]['data']['event_id'] == eid
    with app.app_context():
        report = AuditEvent.query.order_by(AuditEvent.id.desc()).first().extra_json
        assert report['participants_notified'] == (2 if action == 'send_reminder' else 3)
        assert report['devices_sent'] == expected_sent and report['devices_failed'] == 1


@pytest.mark.parametrize('action', ['start_session', 'send_reminder'])
def test_no_devices_never_claims_a_billbro_dispatch(app, client, legacy_case, action):
    eid, ids, transport = legacy_case
    with app.app_context():
        PushSubscription.query.delete()
        db.session.commit()
    response = client.post(f'/billbro/{eid}/{action}', follow_redirects=True)
    assert response.status_code == 200
    assert 'keine aktiven Push-Subscriptions' in response.text
    assert 'Teilnehmer gesendet' not in response.text
    transport.assert_not_called()


def test_duplicate_ids_do_not_duplicate_attempts_and_prefix_target_is_registered(app, legacy_case):
    eid, ids, transport = legacy_case
    app.config['APPLICATION_ROOT'] = '/club'
    with app.app_context():
        result = Notify.send_billbro_start_result(eid, [ids['ok'], ids['ok'], ids['outsider']])
        assert (result['members_count'], result['sent_count'], result['sent_members_count']) == (1, 2, 1)
        assert all(call.args[1]['data']['url'] == f'/club/events/{eid}?tab=billbro'
                   for call in transport.call_args_list)


def test_generic_boolean_and_nested_notification_data_remain_compatible(app, legacy_case):
    eid, ids, transport = legacy_case
    with app.app_context():
        assert Notify.send_push_notification(ids['ok'], 'Synthetic', 'Synthetic body',
                                             {'url': '/accounting/'}, 'accounting') is True
    assert transport.call_count == 2
    payload = transport.call_args.args[1]
    assert payload['url'] == payload['data']['url'] == '/accounting/'
    assert payload['title'] == 'Synthetic' and payload['body'] == 'Synthetic body'


@pytest.mark.parametrize('action', ['start_session', 'send_reminder'])
def test_unauthorized_member_never_dispatches(app, client, legacy_case, action):
    eid, ids, transport = legacy_case
    with client.session_transaction() as state:
        state['_user_id'] = auth_id(client, ids['ok'])
        state['_fresh'] = True
    assert client.post(f'/billbro/{eid}/{action}').status_code == 302
    transport.assert_not_called()


@pytest.mark.parametrize('state', ['closed', 'finalized', 'non_ggl'])
def test_billbro_service_does_not_invite_to_unavailable_guess_round(app, legacy_case, state):
    eid, ids, transport = legacy_case
    with app.app_context():
        event = db.session.get(Event, eid)
        if state == 'closed': event.billbro_closed = True
        if state == 'finalized': event.gesamtbetrag_rappen = 10000
        if state == 'non_ggl': event.event_typ = EventType.AUSFLUG
        db.session.commit()
        assert Notify.send_billbro_start(eid, list(ids.values())) is False
        assert Notify.send_billbro_reminder(eid, list(ids.values())) is False
    transport.assert_not_called()
