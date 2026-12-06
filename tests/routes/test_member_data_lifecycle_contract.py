"""Joined validation and sensitive-data recovery through the real forms."""
import re

import pytest

from backend.extensions import db
from backend.models.member import Member
from backend.models.member_sensitive import MemberSensitive
from backend.services.security import SecurityService
from tests.action_confirmation_helpers import confirmed_post
from tests.routes.test_admin_email_conflict import admin_case, data
from tests.routes.test_sensitive_data_preservation import sensitive_case, snapshot, store


@pytest.mark.parametrize('entry', ['profile', 'edit', 'create'])
def test_combined_email_and_number_errors_allow_a_corrected_submission(app, client, admin_case, entry):
    ids, mail, audit = admin_case
    prefix = 'profile-' if entry == 'profile' else ''
    path = {'profile': '/member/profile', 'edit': f'/admin/members/{ids[1]}/edit',
            'create': '/admin/members/new'}[entry]
    target_id = ids[0] if entry == 'profile' else ids[1]

    def submit(email, size):
        fields = data(email)
        fields.update(koerpergroesse=size, koerpergewicht='0', schuhgroesse='43.5')
        fields = {prefix + key: value for key, value in fields.items()}
        if entry == 'create':
            return confirmed_post(client, path, data=fields, password='Synthetic-admin-password-123')
        return client.post(path, data=fields)

    rejected = submit('  TaKeN@example.com  ', '-5')
    assert rejected.status_code == 200
    assert 'Diese E-Mail-Adresse wird bereits verwendet.' in rejected.text
    assert 'Bitte gib eine nicht negative ganze Zahl' in rejected.text
    assert 'value="Edited"' in rejected.text and 'value="43.5"' in rejected.text
    with app.app_context():
        assert Member.query.count() == 3
        member = db.session.get(Member, target_id)
        assert (member.vorname, member.koerpergroesse, member.koerpergewicht, member.schuhgroesse) == (
            'Original', None, None, None,
        )
    mail.assert_not_called()
    audit.assert_not_called()

    assert submit('  FreeMixed@example.com  ', '').status_code == 302
    with app.app_context():
        assert Member.query.count() == (4 if entry == 'create' else 3)
        corrected = Member.query.filter_by(email='freemixed@example.com').one()
        if entry != 'create':
            assert corrected.id == target_id
        assert (corrected.vorname, corrected.koerpergroesse, corrected.koerpergewicht, corrected.schuhgroesse) == (
            'Edited', None, 0, 43.5,
        )
    assert mail.call_count == (1 if entry == 'create' else 0)


@pytest.mark.parametrize('sensitive_case', ['self', 'admin'], indirect=True)
def test_sensitive_data_can_be_corrected_after_a_failed_read_with_csrf(app, sensitive_case, monkeypatch):
    client, url, uid, prefix = sensitive_case
    app.config['WTF_CSRF_ENABLED'] = True
    with app.app_context():
        initial_payload = SecurityService.encrypt_json({'pass_nummer': 'SYNTHETIC-ORIGINAL'})
    original = store(app, uid, initial_payload)

    first = client.get(url)
    assert first.status_code == 200 and 'SYNTHETIC-ORIGINAL' in first.text
    csrf_name = prefix + 'csrf_token'
    match = re.search(rf'name="{csrf_name}"[^>]*value="([^"]+)"', first.text)
    assert match is not None
    proposed = {'active_tab': 'sensitive', prefix + 'pass_nummer': 'SYNTHETIC-CORRECTED'}
    assert client.post(url, data=proposed).status_code == 400
    assert snapshot(app, uid) == original
    proposed[csrf_name] = match.group(1)

    def temporarily_unreadable(_):
        raise ValueError('Synthetic read failure')

    with monkeypatch.context() as patch:
        patch.setattr(SecurityService, 'decrypt_json', temporarily_unreadable)
        assert client.get(url).status_code == 500
        assert client.post(url, data=proposed).status_code == 500
        assert snapshot(app, uid) == original

    assert client.post(url, data=proposed).status_code == 302
    corrected = client.get(url)
    assert corrected.status_code == 200 and 'SYNTHETIC-CORRECTED' in corrected.text
    with app.app_context():
        row = MemberSensitive.query.filter_by(member_id=uid).one()
        assert row.id == original[0] and row.created_at == original[2]
        assert row.payload_encrypted != initial_payload
        assert SecurityService.decrypt_json(row.payload_encrypted)['pass_nummer'] == 'SYNTHETIC-CORRECTED'
