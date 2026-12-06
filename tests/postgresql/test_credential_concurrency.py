"""PG-03 preparation: original services, real locks, no provider dispatch."""
from backend.extensions import db
from backend.models.auth_token import AuthToken
from backend.models.drive_access_task import DriveAccessTask
from backend.models.member import Member
from backend.models.mfa_backup_code import MFABackupCode
from backend.services.google_email_verification import GoogleEmailVerificationService as Verification
from backend.services.security import SecurityService
from tests.postgresql.race_helpers import run_contended


def seed_member(email):
    member = Member(vorname='Synthetic', nachname='Race', email=email,
                    passwort_hash='unused')
    db.session.add(member)
    db.session.commit()
    return member.id


def member_lock(sql):
    return 'from members' in sql and 'for update' in sql


def test_google_address_race_rolls_back_losing_address_tokens_and_revocations(pgmodels):
    app = pgmodels
    with app.app_context():
        ids = {which: seed_member(which + '@example.test') for which in ('first', 'second')}
        old_tokens = {}
        for which, uid in ids.items():
            delivery, error = Verification.issue(uid, email=which + '-old@example.test')
            assert error is None and delivery is not None
            old_tokens[which] = AuthToken.query.filter_by(member_id=uid).one().id

    def change(which):
        delivery, error = Verification.issue(ids[which], email=' Shared@Example.test ')
        return delivery is not None, error

    first, second = run_contended(
        app, change, lambda sql: sql.startswith('update members '),
        synchronize_sql=lambda sql: 'nullif(' in sql and 'members.id !=' in sql,
    )
    assert first == (True, None)
    assert second == (False, 'conflict')
    with app.app_context():
        assert db.session.get(Member, ids['first']).google_email == 'shared@example.test'
        assert db.session.get(Member, ids['second']).google_email == 'second-old@example.test'
        assert db.session.get(AuthToken, old_tokens['first']).used_at is not None
        assert db.session.get(AuthToken, old_tokens['second']).used_at is None
        assert AuthToken.query.filter_by(member_id=ids['first']).count() == 2
        assert AuthToken.query.filter_by(member_id=ids['second']).count() == 1
        assert DriveAccessTask.query.filter_by(member_id=ids['first'], action='revoke').count() == 1
        assert DriveAccessTask.query.filter_by(member_id=ids['second']).count() == 0
        # The rejected change must allow a later corrected attempt.
        delivery, error = Verification.issue(ids['second'], email='free@example.test')
        assert delivery is not None and error is None


def test_google_verification_token_creates_only_one_invite_under_contention(pgmodels):
    app = pgmodels
    with app.app_context():
        uid = seed_member('verify@example.test')
        delivery, error = Verification.issue(uid, email='verify-google@example.test')
        assert error is None
        token = delivery.token

    def consume(which):
        verified, error = Verification.consume(token)
        return verified is not None, error

    assert run_contended(app, consume, member_lock) == ((True, None), (False, 'used'))
    with app.app_context():
        assert db.session.get(Member, uid).google_email_verified is True
        assert AuthToken.query.filter_by(member_id=uid).one().used_at is not None
        task = DriveAccessTask.query.filter_by(member_id=uid).one()
        assert (task.action, task.status, task.attempts) == ('invite', 'pending', 0)
        assert task.email == 'verify-google@example.test'


def test_backup_code_only_one_request_consumes_under_real_update_lock(pgmodels):
    app = pgmodels
    with app.app_context():
        uid = seed_member('backup@example.test')
        row = MFABackupCode(member_id=uid, code_hash=SecurityService.hash_backup_code('AB12CD34'))
        db.session.add(row)
        db.session.commit()
        code_id, original_hash = row.id, row.code_hash

    def consume(which):
        return SecurityService.consume_backup_code(uid, 'AB12CD34')

    assert run_contended(app, consume, lambda sql: sql.startswith('update mfa_backup_codes ')) == (code_id, None)
    with app.app_context():
        row = db.session.get(MFABackupCode, code_id)
        assert row.used_at is not None and row.revoked_at is None
        assert row.code_hash == original_hash
        assert MFABackupCode.query.count() == 1
