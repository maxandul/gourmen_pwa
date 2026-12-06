"""A-044: one RSVP population for pending recipients, statistics and cron callers."""
from datetime import datetime, timedelta
from unittest.mock import Mock

import pytest

from backend.extensions import db
from backend.models.event import Event, EventAudience, EventType
from backend.models.member import Member
from backend.models.participation import Participation
from backend.models.push_subscription import PushSubscription
from backend.services.push_notifications import PushNotificationService as Push
from backend.services.retro_cleanup import RetroCleanupService
from tests.conftest import auth_id


@pytest.fixture
def rsvp_case(app, client, monkeypatch):
    transport = Mock(return_value={'success': True})
    monkeypatch.setattr(Push, '_send_with_cleanup', transport)
    with app.app_context():
        names = ['organizer', 'missing', 'placeholder', 'legacy_yes', 'legacy_no',
                 'timestamp_only', 'yes', 'no', 'outside', 'inactive', 'no_device', 'inactive_device']
        members = {name: Member(vorname=name, nachname='RSVP', email=f'{name}@example.test',
                               passwort_hash='unused', password_changed_at=datetime(2026, 1, 1),
                               vorstandsmitglied=name != 'outside', is_active=name != 'inactive')
                   for name in names}
        db.session.add_all(members.values())
        db.session.flush()
        event = Event(organisator_id=members['organizer'].id, datum=datetime.utcnow()+timedelta(days=21),
                      event_typ=EventType.MONATSESSEN, season=2026, published=True)
        db.session.add(event)
        db.session.flush()
        stamp = datetime(2026, 1, 2)
        for name, answer, responded, attending in [
            ('organizer', True, stamp, True), ('placeholder', None, None, True),
            ('legacy_yes', True, None, True), ('legacy_no', False, None, False),
            ('timestamp_only', None, stamp, True), ('yes', True, stamp, False),
            ('no', False, stamp, True), ('inactive', True, stamp, True),
        ]:
            db.session.add(Participation(member_id=members[name].id, event_id=event.id,
                                        teilnahme=answer, responded_at=responded, billbro_attendance=attending))
        for name, member in members.items():
            if name != 'no_device':
                db.session.add(PushSubscription(member_id=member.id, endpoint=f'https://push.example.test/{name}',
                                               p256dh_key='unused', auth_key='unused', is_active=name != 'inactive_device'))
        db.session.commit()
        ids = {name: m.id for name, m in members.items()}
        eid = event.id
    with client.session_transaction() as state:
        state['_user_id'] = auth_id(client, ids['organizer'])
        state['_fresh'] = True
    return eid, ids, transport


@pytest.mark.parametrize('audience', ['all', 'board'])
def test_pending_population_matches_statistics_and_actual_transport(app, rsvp_case, audience):
    eid, ids, transport = rsvp_case
    pending = ['missing', 'placeholder', 'legacy_yes', 'legacy_no', 'timestamp_only', 'no_device', 'inactive_device']
    if audience == 'all':
        pending.append('outside')
    with app.app_context():
        db.session.get(Event, eid).audience = EventAudience(audience)
        db.session.commit()
        stats = Push.get_event_participation_stats(eid)
        result = Push.send_participation_reminder_to_members(eid)
        assert stats['participated'] == 2 and stats['declined'] == 1
        assert stats['no_response'] == len(pending)
        assert stats['total_members'] == len(pending)+3
        assert result['members_count'] == len(pending)
        assert result['total_subscriptions'] == result['sent_count'] == len(pending)-2
        assert {call.args[0].member_id for call in transport.call_args_list} == {
            ids[name] for name in pending if name not in ('no_device', 'inactive_device')}


def test_weekly_uses_explicit_yes_and_same_active_audience(app, rsvp_case):
    eid, ids, transport = rsvp_case
    with app.app_context():
        db.session.get(Event, eid).audience = EventAudience.BOARD
        db.session.commit()
        result = Push.send_event_week_reminder_to_participants(eid)
        assert result['participants_count'] == 2
        assert {call.args[0].member_id for call in transport.call_args_list} == {ids['organizer'], ids['yes']}


def test_organizer_message_does_not_claim_unsent_delivery_and_uses_same_count(app, rsvp_case):
    eid, ids, transport = rsvp_case
    with app.app_context():
        db.session.get(Event, eid).audience = EventAudience.BOARD
        db.session.commit()
        assert Push.send_event_reminder_to_organizer(eid)
        body = transport.call_args.args[1]['body']
        assert '7 berechtigte Mitglieder' in body
        assert 'erhalten' not in body
        transport.reset_mock()
        db.session.get(Member, ids['organizer']).is_active = False
        db.session.commit()
        assert not Push.send_event_reminder_to_organizer(eid)
        transport.assert_not_called()


@pytest.mark.parametrize('entry', ['legacy', 'api'])
def test_real_sender_route_distinguishes_failed_devices_from_missing_devices(app, client, rsvp_case, entry):
    eid, ids, transport = rsvp_case
    transport.return_value = {'success': False, 'status': 503}
    url = f'/events/{eid}/send_rsvp_reminder' if entry == 'legacy' else f'/events/api/events/{eid}/send-reminders'
    response = client.post(url, follow_redirects=entry == 'legacy')
    assert response.status_code == 200
    if entry == 'legacy':
        assert 'fehlgeschlagen' in response.text
        assert 'aber keine Push-Subscriptions' not in response.text
    else:
        assert response.json['failed_count'] == response.json['total_subscriptions'] > 0
        assert response.json['sent_count'] == 0


def test_cron_uses_real_selection_with_only_transport_replaced(app, rsvp_case):
    eid, ids, transport = rsvp_case
    with app.app_context():
        result = Push.check_and_send_3_week_reminders()
        assert result['processed_events'] == 1
        member_calls = [call for call in transport.call_args_list
                        if call.args[1]['data']['type'] == 'event_participation_reminder']
        assert ids['placeholder'] in {call.args[0].member_id for call in member_calls}
        assert ids['no'] not in {call.args[0].member_id for call in member_calls}


@pytest.mark.parametrize('endpoint', ['compute', 'record_guess', 'update_guess'])
@pytest.mark.parametrize('answer', [None, True])
def test_guess_actions_preserve_original_response_and_prompt(app, client, rsvp_case, endpoint, answer):
    eid, ids, transport = rsvp_case
    mid = ids['placeholder']
    stamp = datetime(2026, 1, 2) if answer else None
    with app.app_context():
        part = Participation.query.filter_by(event_id=eid, member_id=mid).one()
        part.teilnahme, part.responded_at = answer, stamp
        db.session.commit()
    if endpoint != 'record_guess':
        with client.session_transaction() as state:
            state['_user_id'] = auth_id(client, mid)
            state['_fresh'] = True
    suffix = f'/{mid}' if endpoint == 'record_guess' else ''
    assert client.post(f'/billbro/{eid}/{endpoint}{suffix}', data={'esstyp': 'NORMAL', 'guess_amount': '99'}).status_code == 302
    with app.app_context():
        part = Participation.query.filter_by(event_id=eid, member_id=mid).one()
        assert (part.teilnahme, part.responded_at) == (answer, stamp)
        prompt = RetroCleanupService.get_upcoming_rsvp_prompt_event(mid)
        assert (prompt is not None) == (answer is None)


@pytest.mark.parametrize('raises', [False, True])
def test_partial_device_failures_keep_exact_counts_and_continue(app, rsvp_case, raises):
    eid, ids, transport = rsvp_case
    def send(subscription, payload):
        if subscription.member_id == ids['legacy_yes']:
            if raises:
                raise RuntimeError('synthetic transport error')
            return {'success': False, 'status': 503}
        return {'success': True}
    transport.side_effect = send
    with app.app_context():
        db.session.add(PushSubscription(member_id=ids['missing'], endpoint='https://push.example.test/second',
                                       p256dh_key='unused', auth_key='unused'))
        db.session.commit()
        result = Push.send_participation_reminder_to_members(eid)
        assert (result['members_count'], result['total_subscriptions']) == (8, 7)
        assert (result['sent_count'], result['failed_count'], result['sent_members_count']) == (6, 1, 5)
        assert transport.call_count == 7
        assert '1 fehlgeschlagen' in result['message']


def test_no_active_devices_is_not_a_transport_failure(app, rsvp_case):
    eid, ids, transport = rsvp_case
    with app.app_context():
        PushSubscription.query.update({'is_active': False})
        db.session.commit()
        result = Push.send_participation_reminder_to_members(eid)
        assert result['success'] and result['members_count'] == 8
        assert result['sent_count'] == result['total_subscriptions'] == result['failed_count'] == 0
        assert 'keine aktiven Push-Subscriptions' in result['message']
        transport.assert_not_called()


def test_timestamp_without_explicit_answer_remains_an_upcoming_prompt(app, rsvp_case):
    eid, ids, _ = rsvp_case
    with app.app_context():
        assert RetroCleanupService.get_upcoming_rsvp_prompt_event(ids['timestamp_only']).id == eid
        assert RetroCleanupService.get_upcoming_rsvp_prompt_event(ids['no']) is None


@pytest.mark.parametrize('case', ['missing', 'past'])
def test_rejected_event_never_reaches_transport(app, rsvp_case, case):
    eid, ids, transport = rsvp_case
    with app.app_context():
        if case == 'past':
            db.session.get(Event, eid).datum = datetime.utcnow()-timedelta(days=1)
            db.session.commit()
        result = Push.send_participation_reminder_to_members(eid if case == 'past' else eid+999)
        assert result['success'] is False
        transport.assert_not_called()
