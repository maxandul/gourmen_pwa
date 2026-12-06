"""D-01: case/space ownership, retained inactive accounts and atomic rejected change."""
import pytest
from backend.extensions import db
from backend.models.member import Member
from backend.models.auth_token import AuthToken
from backend.models.drive_access_task import DriveAccessTask
from backend.services.google_email_verification import GoogleEmailVerificationService as Verification
from tests.routes.test_google_email_verification import google_case, issue


@pytest.mark.parametrize('inactive',[False,True])
def test_other_account_address_rejected_without_changing_old_links_or_permissions(app,client,google_case,inactive):
    uid,mail,invited=google_case
    token=issue(client,mail,'old@example.com')
    mail.reset_mock()
    with app.app_context():
        other=Member(vorname='Other',nachname='Private',email='other@example.test',passwort_hash='unused',
            google_email=' Shared@Example.com ',is_active=not inactive)
        db.session.add(other);db.session.commit()
        before=[(t.id,t.used_at,t.token_hash) for t in AuthToken.query.all()]
        tasks=DriveAccessTask.query.count()
    response=client.post('/member/google-email/save',data={'google_email':'SHARED@example.com'})
    assert response.status_code==302
    with client.session_transaction() as state:
        assert 'anderen Mitgliedskonto' in str(state['_flashes']) and 'Private' not in str(state['_flashes'])
    mail.assert_not_called();assert not invited
    with app.app_context():
        assert db.session.get(Member,uid).google_email=='old@example.com'
        assert [(t.id,t.used_at,t.token_hash) for t in AuthToken.query.all()]==before
        assert DriveAccessTask.query.count()==tasks
    assert client.get('/member/google-email/verify/'+token).status_code==302
    assert invited==[(uid,'old@example.com')]


def test_database_constraint_closes_stale_precheck_and_allows_following_correction(app,client,google_case,monkeypatch):
    uid,mail,invited=google_case
    with app.app_context():
        db.session.add(Member(vorname='Other',nachname='Owner',email='owner@example.test',passwort_hash='unused',
                             google_email='reserved@example.com'))
        db.session.commit()
    monkeypatch.setattr(Verification,'address_conflict',staticmethod(lambda *args:False))
    response=client.post('/member/google-email/save',data={'google_email':'reserved@example.com'})
    assert response.status_code==302
    mail.assert_not_called()
    with app.app_context():
        assert db.session.get(Member,uid).google_email is None
        assert AuthToken.query.count()==DriveAccessTask.query.count()==0
    assert client.post('/member/google-email/save',data={'google_email':'free@example.com'}).status_code==302
    assert mail.call_count==1
    with app.app_context():assert db.session.get(Member,uid).google_email=='free@example.com'


def test_same_owner_can_resend_and_normalize_own_address(app,client,google_case):
    uid,mail,invited=google_case
    token=issue(client,mail,'OWN@example.com')
    assert client.post('/member/google-email/resend').status_code==302
    assert mail.call_count==2
    with app.app_context():assert db.session.get(Member,uid).google_email=='own@example.com'
