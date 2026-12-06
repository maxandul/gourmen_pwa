"""A-139: committed snapshots, obsolete attempts and real result-write failures."""
import hashlib
from datetime import datetime, timedelta
from unittest.mock import Mock, patch
import pytest
from sqlalchemy.exc import SQLAlchemyError
from backend.extensions import db
from backend.models.member import Member
from backend.models.auth_token import AuthToken, AuthTokenPurpose
from backend.models.audit_event import AuditEvent
from backend.services.onboarding import OnboardingService as Onboarding
from tests.routes.test_member_creation_confirmation import creation
from tests.services.test_audit_failure_boundary import failed_audit


@pytest.fixture
def queued(app,client,creation):
    with app.test_request_context('/synthetic-queued-invitation'):
        member=Member(vorname='Queued',nachname='Synthetic',email='queued@example.test')
        member.set_password('Synthetic-Queued-Password-472!')
        db.session.add(member)
        raw,row=Onboarding.prepare(member)
        db.session.commit()
        return member.id,row.id,raw,creation[0],creation[1]


def deliver(app,case,**extra):
    with app.test_request_context('/synthetic-delivery'):
        return Onboarding.deliver(case[1],case[2],case[3],**extra)


def snapshot(app,case):
    with app.app_context():
        row=db.session.get(AuthToken,case[1])
        return row.token_hash,row.delivery_status,row.used_at,row.recipient_email,row.issued_generation


@pytest.mark.parametrize('reason',['expired','used','email','generation','inactive','raw_mismatch'])
def test_obsolete_before_transport_never_sends_and_keeps_original_token(app,queued,reason):
    c=queued
    with app.app_context():
        row=db.session.get(AuthToken,c[1]);member=db.session.get(Member,c[0])
        if reason=='expired':row.expires_at=datetime.utcnow()-timedelta(seconds=1)
        if reason=='used':row.used_at=datetime.utcnow()
        if reason=='email':member.email='other@example.test'
        if reason=='generation':member.rotate_auth_generation()
        if reason=='inactive':member.is_active=False
        db.session.commit()
    if reason=='raw_mismatch':c=(*c[:2],'synthetic-wrong-raw',*c[3:])
    before=snapshot(app,c)
    assert deliver(app,c)=='obsolete'
    after=snapshot(app,c)
    assert after[0]==before[0] and after[2:]==before[2:] and after[1]=='obsolete'
    c[4].assert_not_called()


@pytest.mark.parametrize('reason',['missing','purpose','legacy'])
def test_unusable_token_records_are_not_dispatched_or_reclassified(app,queued,reason):
    c=queued
    with app.app_context():
        row=db.session.get(AuthToken,c[1])
        if reason=='missing':db.session.delete(row)
        if reason=='purpose':row.purpose=AuthTokenPurpose.PASSWORD_RESET
        if reason=='legacy':row.issued_generation=None
        db.session.commit()
    assert deliver(app,c)=='obsolete';c[4].assert_not_called()
    with app.app_context():
        row=db.session.get(AuthToken,c[1])
        if reason=='missing':assert row is None
        else:assert row.delivery_status=='pending' and AuditEvent.query.count()==0


@pytest.mark.parametrize('status',['accepted','unconfirmed','obsolete'])
def test_recorded_result_is_returned_without_another_transport_or_audit(app,queued,status):
    c=queued
    with app.app_context():db.session.get(AuthToken,c[1]).delivery_status=status;db.session.commit()
    before=snapshot(app,c)
    assert deliver(app,c)==status and snapshot(app,c)==before
    c[4].assert_not_called()
    with app.app_context():assert AuditEvent.query.count()==0


@pytest.mark.parametrize('fault',['audit_insert','commit'])
def test_actual_database_failure_after_mail_preserves_durable_pending_link(app,queued,fault,caplog):
    c=queued;before=snapshot(app,c)
    assert before[0]==hashlib.sha256(c[2].encode()).hexdigest()
    if fault=='audit_insert':
        with failed_audit():assert deliver(app,c,created=True)=='pending'
    else:
        with patch.object(db.session,'commit',side_effect=SQLAlchemyError('Synthetic-private-provider-value')):
            assert deliver(app,c,created=True)=='pending'
    c[4].assert_called_once()
    assert snapshot(app,c)==before
    with app.app_context():
        assert AuditEvent.query.count()==0
        assert Onboarding.matches(db.session.get(Member,c[0]),db.session.get(AuthToken,c[1]))
        db.session.commit()
    assert c[2] not in caplog.text and 'Synthetic-private-provider-value' not in caplog.text
    assert 'result could not be persisted' in caplog.text


def test_mail_observes_committed_snapshot_and_accepted_is_not_sent_twice(app,queued):
    c=queued
    def send(**kwargs):
        # A rollback removes merely flushed changes; these records must survive.
        db.session.rollback()
        row=db.session.get(AuthToken,c[1]);member=db.session.get(Member,c[0])
        assert row.token_hash==hashlib.sha256(c[2].encode()).hexdigest()
        assert row.delivery_status=='pending' and kwargs['to']==row.recipient_email==member.email
        assert c[2] in kwargs['text']
        return {'success':True}
    c[4].side_effect=send
    assert deliver(app,c)=='accepted'
    assert snapshot(app,c)[1]=='accepted'
    assert deliver(app,c)=='accepted';c[4].assert_called_once()
    with app.app_context():
        rows=AuditEvent.query.all();assert len(rows)==1
        assert rows[0].extra_json=={'status':'accepted','token_id':c[1]}
        assert c[2] not in str(rows[0].extra_json)
