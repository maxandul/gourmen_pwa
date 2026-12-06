"""Authentication gates across complete synthetic account recovery flows."""
import logging
import re
from urllib.parse import urlencode

import pyotp

from backend.extensions import db
from backend.models.auth_token import AuthToken, AuthTokenPurpose
from backend.models.member import Member
from backend.models.member_mfa import MemberMFA
from backend.models.mfa_backup_code import MFABackupCode
from backend.services.security import SecurityService
from tests.action_confirmation_helpers import confirmed_post
from tests.conftest import auth_id
from tests.routes.test_auth_revocation import PASSWORD, accounts, login as login_with_totp, token
from tests.routes.test_mfa_reset_confirmation import csrf_from
from tests.routes.test_required_password_change import OLD, NEW, SECRET, change, login, pending

SENSITIVE = '/member/profile?tab=sensitive'
BACKUP = 'EF56AB78'


def confirm_step_up(client, password):
    response = client.post('/auth/step-up', data={'password': password, 'next': SENSITIVE})
    assert (response.status_code, response.location) == (302, SENSITIVE)
    assert client.get(SENSITIVE).status_code == 200


def add_backup(uid):
    row = MFABackupCode(member_id=uid, code_hash=SecurityService.hash_backup_code(BACKUP))
    db.session.add(row)
    db.session.flush()
    return row.id


def test_backup_login_keeps_required_password_and_step_up_gates_in_order(app, client, pending):
    target = SENSITIVE + '#sensitive-data'
    with app.app_context():
        db.session.add(MemberMFA(member_id=pending, is_totp_enabled=True,
                                totp_secret_encrypted=SecurityService.encrypt_json(SECRET)))
        backup_id = add_backup(pending)
        db.session.commit()

    assert login(client, next=target).location == '/auth/2fa/verify'
    response = client.post('/auth/2fa/verify', data={'backup_code': BACKUP})
    assert response.location == '/auth/change-password'
    assert client.get(SENSITIVE).location == '/auth/change-password'
    assert client.get('/auth/step-up').location == '/auth/change-password'
    assert change(client).location == target

    sensitive = client.get(SENSITIVE)
    assert sensitive.status_code == 302 and sensitive.location.startswith('/auth/step-up')
    assert client.post('/auth/step-up', data={'password': OLD, 'next': SENSITIVE}).status_code == 200
    confirm_step_up(client, NEW)
    with app.app_context():
        member = db.session.get(Member, pending)
        assert member.check_password(NEW) and not member.needs_password_change
        assert MemberMFA.query.filter_by(member_id=pending).one().is_totp_enabled
        assert db.session.get(MFABackupCode, backup_id).used_at is not None
    with client.session_transaction() as state:
        assert state['sensitive_access_member_id'] == auth_id(client, pending)
        assert 'password_change_return' not in state
        assert 'remembered_device' not in state


def test_confirmed_factor_reset_reenrollment_and_new_backup_login(app, accounts, monkeypatch, caplog):
    uid = accounts[0]
    with app.app_context():
        add_backup(uid)
        db.session.commit()
    previous, recovery, backup_client = (app.test_client() for _ in range(3))
    login_with_totp(previous)
    confirm_step_up(previous, PASSWORD)
    previous_identity = auth_id(previous, uid)
    reset_url = '/auth/2fa/reset/' + token(app, uid, AuthTokenPurpose.MFA_RESET)

    with monkeypatch.context() as patch:
        patch.setitem(app.config, 'WTF_CSRF_ENABLED', True)
        confirmation = recovery.get(reset_url)
        assert confirmation.status_code == 200
        assert confirmation.headers['Cache-Control'] == 'no-store'
        assert auth_id(previous, uid) == previous_identity
        assert previous.get(SENSITIVE).status_code == 200
        assert recovery.post(reset_url, data={'csrf_token': csrf_from(confirmation),
                                             'confirm': 'y'}).location == '/auth/login'

    assert previous.get(SENSITIVE).status_code == 302
    with previous.session_transaction() as state:
        assert not {'_user_id', 'remembered_device', 'sensitive_access_member_id'}.intersection(state)
    assert auth_id(recovery, uid) != previous_identity
    with app.app_context():
        assert not MemberMFA.query.filter_by(member_id=uid).one().is_totp_enabled
        assert MFABackupCode.query.filter_by(member_id=uid).count() == 0
        assert AuthToken.query.filter_by(member_id=uid).one().used_at is not None

    credentials = {'email': 'member@example.com', 'password': PASSWORD}
    assert recovery.post('/auth/login', data=credentials).location == '/dashboard/'
    assert recovery.get('/auth/2fa/enroll').status_code == 200
    with recovery.session_transaction() as state:
        secret = state['2fa_secret']
    totp = pyotp.TOTP(secret).now()
    with caplog.at_level(logging.DEBUG, logger=app.logger.name):
        enrollment = confirmed_post(recovery, '/auth/2fa/enroll', data={'token': totp}, password=PASSWORD)
        assert enrollment.status_code == 200
        assert enrollment.headers['Cache-Control'] == 'no-store'
        codes = re.findall(r'class="backup-code"[^>]*>\s*(\w+)\s*</div>', enrollment.text)
        assert len(set(codes)) == len(codes) == 10
        target = '/member/profile?tab=details#contact'
        assert backup_client.post('/auth/login?' + urlencode({'next': target}),
                                  data=credentials).location == '/auth/2fa/verify'
        assert backup_client.post('/auth/2fa/verify', data={'backup_code': codes[0]}).location == target

    assert backup_client.get('/member/profile').status_code == 200
    assert backup_client.get(SENSITIVE).location.startswith('/auth/step-up')
    with app.app_context():
        codes_in_db = MFABackupCode.query.filter_by(member_id=uid).all()
        assert len(codes_in_db) == 10
        used, = [code for code in codes_in_db if code.used_at is not None]
        assert SecurityService.check_backup_code(used.code_hash, codes[0])
    with recovery.session_transaction() as state:
        assert '2fa_secret' not in state and 'remembered_device' not in state
    assert all(value not in caplog.text for value in (PASSWORD, secret, BACKUP, *codes))
    assert not any(totp in record.getMessage() for record in caplog.records if record.name == app.logger.name)
