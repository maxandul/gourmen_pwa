"""A-118: legacy/current subscriptions share endpoint upsert without device loss."""
from datetime import datetime
from unittest.mock import Mock

import pytest

from backend.extensions import db
from backend.models.member import Member
from backend.models.push_subscription import PushSubscription
from backend.services.notifier import NotifierService
from tests.conftest import auth_id


PATHS = ['/notifications/subscribe', '/api/push/subscribe']


@pytest.fixture
def subscriber(app, client):
    with app.app_context():
        member = Member(vorname='Multi', nachname='Device', email='multi-device@example.test',
                        passwort_hash='unused', password_changed_at=datetime(2026, 1, 1))
        db.session.add(member)
        db.session.commit()
        mid = member.id
    with client.session_transaction() as state:
        state['_user_id'] = auth_id(client, mid)
        state['_fresh'] = True
    return mid


def payload(device, key='synthetic'):
    return {'subscription': {'endpoint': f'https://push.example.test/{device}',
                             'keys': {'p256dh': key, 'auth': key}}}


def rows(app):
    with app.app_context():
        return [(s.id, s.member_id, s.endpoint, s.p256dh_key, s.auth_key, s.is_active)
                for s in PushSubscription.query.order_by(PushSubscription.id)]


@pytest.mark.parametrize('first', PATHS)
@pytest.mark.parametrize('second', PATHS)
def test_both_apis_keep_other_devices_and_repeat_keeps_ids(app, client, subscriber, first, second):
    assert client.post(first, json=payload('one')).status_code == 200
    original = rows(app)[0]
    assert client.post(second, json=payload('two')).status_code == 200
    assert len(rows(app)) == 2 and rows(app)[0] == original
    second_id = rows(app)[1][0]
    for _ in range(2):
        assert client.post(first, json=payload('two', 'updated-key')).status_code == 200
    current = rows(app)
    assert len(current) == 2 and current[0] == original
    assert current[1][0] == second_id and current[1][3:5] == ('updated-key', 'updated-key')


@pytest.mark.parametrize('path', PATHS)
def test_reactivation_changes_only_selected_device(app, client, subscriber, path):
    assert client.post('/api/push/subscribe', json=payload('one')).status_code == 200
    assert client.post('/api/push/subscribe', json=payload('two')).status_code == 200
    with app.app_context():
        PushSubscription.query.filter_by(endpoint=payload('two')['subscription']['endpoint']).one().is_active = False
        db.session.commit()
    before = rows(app)
    assert client.post(path, json=payload('two')).status_code == 200
    after = rows(app)
    assert len(after) == 2 and after[0] == before[0]
    assert after[1][0] == before[1][0] and after[1][-1] is True


@pytest.mark.parametrize('path', PATHS)
def test_missing_keys_preserves_all_existing_devices(app, client, subscriber, path):
    assert client.post('/api/push/subscribe', json=payload('one')).status_code == 200
    assert client.post('/api/push/subscribe', json=payload('two')).status_code == 200
    before = rows(app)
    invalid = payload('three')
    del invalid['subscription']['keys']['auth']
    assert client.post(path, json=invalid).status_code == 400
    assert rows(app) == before
    with app.app_context():
        assert NotifierService.subscribe_user_to_push(subscriber, invalid['subscription']) is False
    assert rows(app) == before


@pytest.mark.parametrize('path', PATHS)
def test_failed_commit_rolls_back_and_retry_keeps_original_device(app, client, subscriber, path, monkeypatch):
    assert client.post('/api/push/subscribe', json=payload('one')).status_code == 200
    before = rows(app)
    with monkeypatch.context() as patch:
        patch.setattr(db.session, 'commit', Mock(side_effect=RuntimeError('synthetic registration commit failure')))
        response = client.post(path, json=payload('two'))
    assert response.status_code == 500
    assert rows(app) == before
    assert client.post(path, json=payload('two')).status_code == 200
    assert len(rows(app)) == 2 and rows(app)[0] == before[0]


@pytest.mark.parametrize('path', PATHS)
def test_login_and_csrf_still_required(app, client, subscriber, path):
    app.config['WTF_CSRF_ENABLED'] = True
    assert client.post(path, json=payload('one')).status_code == 400
    assert rows(app) == []
    app.config['WTF_CSRF_ENABLED'] = False
    assert app.test_client().post(path, json=payload('one')).status_code == 302
    assert rows(app) == []
