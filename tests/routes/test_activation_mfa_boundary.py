"""A-140: complete current activation -> password -> real TOTP login boundary."""
import time
import pyotp
import pytest
from backend.extensions import db
from backend.models.member import Member
from backend.models.member_mfa import MemberMFA
from backend.models.mfa_backup_code import MFABackupCode
from backend.models.auth_token import AuthToken, AuthTokenPurpose
from backend.services.security import SecurityService
from tests.conftest import auth_id
from tests.routes.test_auth_revocation import accounts, token, start, NEW, SECRET


@pytest.mark.parametrize('enabled',[True,False])
def test_activation_preserves_factor_and_requires_it_only_when_configured(app,accounts,enabled):
    uid=accounts[0]
    with app.app_context():
        factor=MemberMFA.query.filter_by(member_id=uid).one()
        factor.is_totp_enabled=enabled
        db.session.add(MFABackupCode(member_id=uid,code_hash=SecurityService.hash_backup_code('AB12CD34')))
        db.session.commit()
        encrypted=factor.totp_secret_encrypted
        codes=[(r.id,r.code_hash,r.used_at,r.revoked_at) for r in MFABackupCode.query.all()]
    raw=token(app,uid,AuthTokenPurpose.ONBOARDING)
    client=app.test_client()
    response=client.post('/auth/activate/'+raw,data={'new_password':NEW,'confirm_password':NEW})
    assert response.status_code==302
    with app.app_context():
        assert db.session.get(Member,uid).check_password(NEW)
        assert AuthToken.query.filter_by(member_id=uid,purpose=AuthTokenPurpose.ONBOARDING).one().used_at is not None
        factor=MemberMFA.query.filter_by(member_id=uid).one()
        assert factor.is_totp_enabled is enabled and factor.totp_secret_encrypted==encrypted
        assert [(r.id,r.code_hash,r.used_at,r.revoked_at) for r in MFABackupCode.query.all()]==codes
    if enabled:
        assert response.location.endswith('/auth/login')
        with client.session_transaction() as state:assert '_user_id' not in state
        assert client.get('/dashboard/').status_code==302
        assert start(client,password=NEW).location.endswith('/auth/2fa/verify')
        with client.session_transaction() as state:
            assert '_user_id' not in state and state['pending_2fa_user_id']==uid
        otp=pyotp.TOTP(SECRET);now=time.time()
        valid={otp.at(now+step*30) for step in range(-2,3)}
        wrong=next(str(n).zfill(6) for n in range(6) if str(n).zfill(6) not in valid)
        assert client.post('/auth/2fa/verify',data={'token':wrong}).status_code==200
        with client.session_transaction() as state:assert '_user_id' not in state
        assert client.post('/auth/2fa/verify',data={'token':otp.now()}).status_code==302
    with client.session_transaction() as state:assert state['_user_id']==auth_id(client,uid)
    assert client.get('/dashboard/').status_code==200
    with app.app_context():
        assert MemberMFA.query.filter_by(member_id=uid).one().totp_secret_encrypted==encrypted
        assert [(r.id,r.code_hash,r.used_at,r.revoked_at) for r in MFABackupCode.query.all()]==codes
