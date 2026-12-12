"""Release without forced re-login: pre-versioned sessions stay valid until a rotation."""
import pytest
from flask_login.utils import encode_cookie

from backend.extensions import db
from backend.models.member import Member, Role

PASSWORD = 'Synthetic-legacy-password1!'


@pytest.fixture
def legacy_member(app):
    with app.app_context():
        member = Member(vorname='legacy', nachname='Test', email='legacy@example.com', role=Role.MEMBER)
        member.set_password(PASSWORD)
        db.session.add(member)
        db.session.flush()
        # Accounts existing before the migration carry the server default generation.
        member.auth_generation = '0'
        db.session.commit()
        return member.id


def _seed_legacy_session(client, member_id):
    with client.session_transaction() as state:
        state['_user_id'] = str(member_id)
        state['_fresh'] = True


def test_legacy_session_is_adopted_and_upgraded(client, legacy_member):
    _seed_legacy_session(client, legacy_member)
    assert client.get('/member/profile').status_code == 200
    with client.session_transaction() as state:
        assert state['_user_id'] == f'{legacy_member}:0'
    assert client.get('/member/profile').status_code == 200


def test_legacy_remember_cookie_is_adopted(app, client, legacy_member):
    with app.test_request_context():
        cookie = encode_cookie(str(legacy_member))
    client.set_cookie(app.config.get('REMEMBER_COOKIE_NAME', 'remember_token'), cookie)
    assert client.get('/member/profile').status_code == 200
    with client.session_transaction() as state:
        assert state['_user_id'] == f'{legacy_member}:0'


def test_legacy_session_rejected_after_rotation(app, client, legacy_member):
    with app.app_context():
        db.session.get(Member, legacy_member).rotate_auth_generation()
        db.session.commit()
    _seed_legacy_session(client, legacy_member)
    assert client.get('/member/profile').status_code == 302


def test_legacy_session_rejected_for_inactive_member(app, client, legacy_member):
    with app.app_context():
        db.session.get(Member, legacy_member).is_active = False
        db.session.commit()
    _seed_legacy_session(client, legacy_member)
    assert client.get('/member/profile').status_code == 302


@pytest.mark.parametrize('identifier', ['', '0x1', '1 ', '-1', '999999', '\u0661'])
def test_malformed_or_unknown_legacy_ids_fail_closed(client, legacy_member, identifier):
    with client.session_transaction() as state:
        state['_user_id'] = identifier
    assert client.get('/member/profile').status_code == 302
