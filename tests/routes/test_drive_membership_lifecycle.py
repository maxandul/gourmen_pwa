"""Drive retry across actual profile and admin requests with a simulated transport."""
from unittest.mock import Mock, call

from backend.extensions import db
from backend.models.drive_access_task import DriveAccessTask
from backend.models.member import Member, Role
from backend.services.mail import MailService
from tests.action_confirmation_helpers import confirmed_post
from tests.routes.test_google_email_verification import issue
from tests.services.test_drive_access import case, login, member_form

PASSWORD = 'Synthetic-drive-admin1!'


def test_address_roundtrip_blocks_invite_until_admin_retries_original_drive(app, case, monkeypatch):
    uid, aid, transport = case
    member, admin = app.test_client(), app.test_client()
    login(member, uid)
    login(admin, aid)
    mail = Mock()
    monkeypatch.setattr(MailService, 'send_async', mail)
    transport.side_effect = TimeoutError('Synthetic transport response')

    old_link = issue(member, mail, 'intermediate@example.com')
    app.config['GOOGLE_DRIVE_ID'] = 'new-synthetic-drive'
    current_link = issue(member, mail, 'old@example.com')
    verify = '/member/google-email/verify/'
    assert member.get(verify + old_link).status_code == 302
    with app.app_context():
        assert not db.session.get(Member, uid).google_email_verified
    assert member.get(verify + current_link).status_code == 302
    with app.app_context():
        assert db.session.get(Member, uid).google_email_verified
        invite = DriveAccessTask.query.filter_by(member_id=uid, action='invite').one()
        assert (invite.drive_id, invite.status, invite.attempts) == ('new-synthetic-drive', 'pending', 0)
    original_revoke = call('synthetic-drive', 'old@example.com', 'revoke')
    assert transport.call_args_list and all(entry == original_revoke for entry in transport.call_args_list)
    assert 'Offene Drive-Aufgaben' in admin.get('/admin/').text

    transport.reset_mock(side_effect=True)
    retry = f'/admin/drive-access/{uid}/retry'
    assert admin.post(retry).status_code == 302
    assert admin.post(retry).status_code == 302
    assert member.get(verify + current_link).status_code == 302
    assert transport.call_args_list == [
        original_revoke,
        call('new-synthetic-drive', 'intermediate@example.com', 'revoke'),
        call('new-synthetic-drive', 'old@example.com', 'invite'),
    ]
    with app.app_context():
        assert DriveAccessTask.query.filter_by(member_id=uid, status='done').count() == 3


def test_last_admin_guard_precedes_drive_revocation_and_allows_handover(app, case):
    peer_id, admin_id, transport = case
    browser = app.test_client()
    login(browser, admin_id)
    with app.app_context():
        admin = db.session.get(Member, admin_id)
        admin.google_email = 'operator@example.com'
        admin.google_email_verified = True
        db.session.commit()

    path = f'/admin/members/{admin_id}/edit'
    deactivate = dict(member_form(), vorname='Edited', email='admin@example.com', role='ADMIN')
    rejected = confirmed_post(browser, path, data=deactivate, password=PASSWORD)
    assert rejected.status_code == 200
    assert 'Mindestens ein aktiver Admin muss erhalten bleiben.' in rejected.text
    with app.app_context():
        admin = db.session.get(Member, admin_id)
        assert (admin.vorname, admin.is_active, admin.google_email_verified) == ('Admin', True, True)
        assert DriveAccessTask.query.count() == 0
    transport.assert_not_called()

    promote = dict(member_form(active=True), role='ADMIN')
    assert confirmed_post(browser, f'/admin/members/{peer_id}/edit', data=promote,
                          password=PASSWORD).status_code == 302
    assert confirmed_post(browser, path, data=deactivate, password=PASSWORD).status_code == 302
    with app.app_context():
        admin = db.session.get(Member, admin_id)
        assert not admin.is_active and not admin.google_email_verified
        assert Member.query.filter_by(role=Role.ADMIN, is_active=True).one().id == peer_id
        task = DriveAccessTask.query.one()
        assert (task.member_id, task.email, task.action, task.status) == (
            admin_id, 'operator@example.com', 'revoke', 'done',
        )
    transport.assert_called_once_with('synthetic-drive', 'operator@example.com', 'revoke')
