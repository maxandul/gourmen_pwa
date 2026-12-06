"""G1 plans/reviews preserve all effective claims, bank evidence and private uncertainty."""
import re
from datetime import date
import pytest
from sqlalchemy import event as sa_event
from sqlalchemy.exc import OperationalError
from backend.extensions import db
from backend.models.event import Event, BillPaidBy, EventAudience
from backend.models.member import Member, Role, Funktion
from backend.models.participation import Participation
from backend.models.accounting import FiscalYear, MemberClaim, Booking
from backend.models.billbro_correction_draft import BillBroCorrectionDraft as Draft
from backend.services.billbro_creditor_change import BillBroCreditorChangeService as Service
from backend.services.billbro_correction import digest, record
from backend.services.allocation_reversal import AllocationReversalService
from tests.services.test_billbro_drafts import paid_round, finances
from tests.services.test_billbro_drafts import proposal as club_proposal, save as club_save
from tests.services.test_billbro_correction import final_round, preview, confirm
from tests.services.test_billbro_shares import round_data
from tests.services.test_audit_failure_boundary import seed
from tests.conftest import auth_id


def url(ids): return f'/billbro/{ids[1]}/creditor-change'


def form(app, ids, target='mitglied', payer=None, complete=True):
    with app.app_context():
        parts = Participation.query.filter_by(event_id=ids[1]).order_by(Participation.member_id).all()
        event = db.session.get(Event, ids[1])
        payer = payer or parts[-1].member_id
        data = dict(reason='Synthetic G1 correction', paid_by=target,
                    payer_member_id=str(payer) if target == 'mitglied' else '',
                    restaurant_paid_by='member' if complete else 'unknown',
                    restaurant_payer_member_id=str(parts[0].member_id) if complete else '',
                    restaurant_paid_amount=f'{event.gesamtbetrag_rappen / 100:.2f}' if complete else '',
                    restaurant_note='Actual restaurant payment clarified' if complete else '',
                    intercreditor_note='Actual settlement documented without any automatic transfer' if complete else '')
        for part in parts:
            mid = part.member_id
            if complete:
                data[f'resolution_{mid}'] = 'Individual agreement including own share clarified'
                if target != 'mitglied' or mid != payer:
                    data[f'covered_{mid}'] = '0'
                    data[f'clarified_{mid}'] = 'yes'
        return data


def token(client, ids, data):
    response = client.post(url(ids), data=data)
    assert response.status_code == 200, response.text
    return re.search(r'name="preview_token" value="([^"]+)"', response.text).group(1)


def store(client, ids, tok):
    return client.post(url(ids), data={'action': 'save', 'preview_token': tok})


def plan_id(app):
    with app.app_context():
        return Draft.query.filter_by(workflow='creditor_change').order_by(Draft.id.desc()).first().id


def review_url(ids, pid): return f'{url(ids)}/{pid}/review'


def review_token(client, ids, pid):
    response = client.get(review_url(ids, pid))
    assert response.status_code == 200, response.text
    return re.search(r'name="review_token" value="([^"]+)"', response.text).group(1)


def review(client, ids, pid, tok, reason='Synthetic financial clarification complete'):
    return client.post(review_url(ids, pid), data={'action': 'review', 'review_token': tok, 'reason': reason})


@pytest.mark.parametrize('direction', ['club_private', 'private_club', 'private_other'])
def test_complete_plan_review_and_retry_do_not_apply_new_creditor(app, client, paid_round, direction):
    ids = paid_round
    if direction != 'club_private':
        # Use a separate unbooked synthetic event for historical private uncertainty.
        with app.app_context():
            event = db.session.get(Event, ids[1])
            claims = MemberClaim.query.filter_by(event_id=event.id).all()
            # Original bank evidence must not be deleted: use a second event for private cases.
            parts = Participation.query.filter_by(event_id=event.id).order_by(Participation.member_id).all()
            original = event
            event = Event(organisator_id=ids[0], datum=original.datum, season=original.season,
                          event_typ=original.event_typ, published=True, restaurant='Synthetic private',
                          rechnungsbetrag_rappen=10000, gesamtbetrag_rappen=25200,
                          bill_paid_by=BillPaidBy.MITGLIED, bill_payer_member_id=parts[0].member_id,
                          weights_used_json=original.weights_used_json)
            db.session.add(event); db.session.flush()
            for part in parts:
                db.session.add(Participation(member_id=part.member_id, event_id=event.id, teilnahme=True,
                                              esstyp=part.esstyp, calculated_share_rappen=8400))
                if part.member_id != parts[0].member_id:
                    db.session.add(MemberClaim(member_id=part.member_id, creditor_member_id=parts[0].member_id,
                        event_id=event.id, claim_type=claims[0].claim_type, expected_rappen=8400))
            db.session.flush()
            # Retained legacy private counter is explicitly not bank evidence.
            legacy = MemberClaim.query.filter_by(event_id=event.id).order_by(MemberClaim.member_id).first()
            legacy.paid_rappen = 8400
            from backend.models.accounting import ClaimStatus
            legacy.status = ClaimStatus.BEGLICHEN
            db.session.commit()
            ids = (ids[0], event.id, ids[2])
    before = finances(app, ids)
    values = form(app, ids, target='vereinskonto' if direction == 'private_club' else 'mitglied')
    t = token(client, ids, values)
    assert finances(app, ids) == before
    assert store(client, ids, t).status_code == 302
    assert store(client, ids, t).status_code == 302
    pid = plan_id(app)
    rt = review_token(client, ids, pid)
    assert review(client, ids, pid, rt).status_code == 302
    assert review(client, ids, pid, rt).status_code == 302
    assert finances(app, ids) == before
    with app.app_context():
        plan = db.session.get(Draft, pid)
        assert plan.status == 'reviewed' and plan.review_hash
        assert plan.workflow == 'creditor_change'
        assert 'noch unverändert' in plan.status_label
        assert sum(row['nominal'] for row in plan.preview_json['rows']) == 25200
        if direction != 'club_private':
            assert all(row['private_unknown'] and row['bank'] is None for row in plan.preview_json['rows'])
            legacy_row = next(r for r in plan.preview_json['rows'] if r['legacy_private_counter'] == 8400)
            assert legacy_row['remaining'] == 8400
        if direction == 'private_club':
            assert plan.preview_json['private_outlay'] == 25200
        else:
            own = next(row for row in plan.preview_json['rows'] if row['own_share'])
            assert own['target_claim'] == 0 and own['nominal'] == 8400
            assert own['covered'] is None and own['remaining'] == 0
    # Cannot cross into effective club-correction approval.
    assert client.get(f'/billbro/{ids[1]}/correction-drafts/{pid}/approve').status_code == 404
    assert 'Klärungsstand bestätigt' in client.get(url(ids)).text


def test_unknown_resolutions_remain_unknown(app, client, paid_round):
    data = form(app, paid_round, complete=False)
    assert store(client, paid_round, token(client, paid_round, data)).status_code == 302
    pid = plan_id(app)
    response = client.get(review_url(paid_round, pid))
    assert response.status_code == 200
    assert 'name="review_token"' not in response.text
    assert 'Unbekannt' in response.text
    with app.app_context():
        assert db.session.get(Draft, pid).preview_json['issues']
    assert review(client, paid_round, pid, 'invalid').status_code == 400


@pytest.mark.parametrize('value', ['-1', '84.001', 'NaN', 'Infinity', '1e2', '9999999999999999999', '1000'])
def test_invalid_or_overcovered_amounts_preserve_everything(app, client, paid_round, value):
    data = form(app, paid_round)
    data[f'covered_{paid_round[0]}'] = value
    before = finances(app, paid_round)
    response = client.post(url(paid_round), data=data)
    assert response.status_code == 400
    assert finances(app, paid_round) == before
    with app.app_context():
        assert Draft.query.count() == 0


@pytest.mark.parametrize('case', ['missing_statement', 'missing_note', 'blank_but_confirmed', 'outsider_key', 'no_change', 'absent_payer', 'unknown_restaurant_with_amount', 'source_private_missing_payer'])
def test_inconsistent_clarification_rejected(app, client, paid_round, case):
    data = form(app, paid_round)
    if case == 'missing_statement': data.pop(f'clarified_{paid_round[0]}')
    if case == 'missing_note': data.pop(f'resolution_{paid_round[0]}')
    if case == 'blank_but_confirmed': data[f'covered_{paid_round[0]}'] = ''
    if case == 'outsider_key': data['covered_99999'] = '0'
    if case == 'no_change': data['paid_by'] = 'vereinskonto'
    if case == 'absent_payer': data['payer_member_id'] = '99999'
    if case == 'unknown_restaurant_with_amount': data['restaurant_paid_by'] = 'unknown'
    if case == 'source_private_missing_payer':
        with app.app_context():
            event = db.session.get(Event, paid_round[1])
            event.bill_paid_by = BillPaidBy.MITGLIED
            event.bill_payer_member_id = None
            db.session.commit()
    assert client.post(url(paid_round), data=data).status_code == 400


def test_workflows_do_not_supersede_or_apply_each_other(app, client, paid_round):
    assert club_save(client, paid_round, club_proposal(client, paid_round)).status_code == 302
    first = token(client, paid_round, form(app, paid_round))
    assert store(client, paid_round, first).status_code == 302
    pid = plan_id(app)
    assert client.post(f'/billbro/{paid_round[1]}/correction-drafts', data={
        'action': 'withdraw', 'draft_id': pid, 'withdraw_reason': 'Cross workflow'}).status_code == 400
    assert review(client, paid_round, pid, review_token(client, paid_round, pid)).status_code == 302
    new = token(client, paid_round, form(app, paid_round))
    assert store(client, paid_round, new).status_code == 302
    with app.app_context():
        assert Draft.query.filter_by(workflow='club_amount').one().status == 'pending'
        assert db.session.get(Draft, pid).status == 'superseded'
        assert db.session.get(Draft, pid).review_hash
        assert db.session.get(Draft, pid).review_note == 'Synthetic financial clarification complete'
        assert db.session.get(Draft, pid).review_actor_id == paid_round[0]
    assert 'Synthetic paid correction' not in client.get(url(paid_round)).text


def test_stale_payment_blocks_save_and_financial_review(app, client, paid_round):
    tok = token(client, paid_round, form(app, paid_round))
    assert store(client, paid_round, tok).status_code == 302
    pid = plan_id(app)
    rt = review_token(client, paid_round, pid)
    another = token(client, paid_round, form(app, paid_round))
    with app.app_context():
        from backend.models.accounting import BankTransaction
        tx = db.session.get(BankTransaction, paid_round[2])
        AllocationReversalService.reverse(tx.id, db.session.get(Member, paid_round[0]),
            expected_version=tx.allocation_version, reason='Synthetic reversal')
    before = finances(app, paid_round)
    assert store(client, paid_round, another).status_code == 400
    assert review(client, paid_round, pid, rt).status_code == 400
    assert finances(app, paid_round) == before
    assert 'inzwischen geändert' in client.get(url(paid_round)).text


@pytest.mark.parametrize('operation', ['save', 'review', 'return'])
def test_failures_roll_back_and_retry(app, client, paid_round, monkeypatch, operation):
    tok = token(client, paid_round, form(app, paid_round))
    if operation != 'save':
        assert store(client, paid_round, tok).status_code == 302
        pid = plan_id(app)
        rt = review_token(client, paid_round, pid)
    before = finances(app, paid_round)
    original = db.session.commit
    def fail(): raise OperationalError('synthetic', {}, Exception('PRIVATE-SQL-MARKER'))
    monkeypatch.setattr(db.session, 'commit', fail)
    if operation == 'save': response = store(client, paid_round, tok)
    elif operation == 'review': response = review(client, paid_round, pid, rt)
    else: response = client.post(review_url(paid_round, pid), data={'action': 'return', 'reason': 'Please clarify'})
    assert response.status_code == 400 and 'PRIVATE-SQL-MARKER' not in response.text
    if operation == 'save':
        assert 'name="preview_token"' in response.text
        assert 'Synthetic G1 correction' in response.text
    monkeypatch.setattr(db.session, 'commit', original)
    assert finances(app, paid_round) == before
    if operation == 'save': assert store(client, paid_round, tok).status_code == 302
    elif operation == 'review': assert review(client, paid_round, pid, rt).status_code == 302
    else: assert client.post(review_url(paid_round, pid), data={'action': 'return', 'reason': 'Please clarify'}).status_code == 302


def login(client, mid):
    with client.session_transaction() as session:
        session['_user_id'], session['_fresh'] = auth_id(client, mid), True


@pytest.mark.parametrize('role,can_read,can_prepare,can_review', [
    ('member', False, False, False), ('organizer', True, True, False),
    ('reader', True, False, False), ('finance', True, False, True),
])
def test_roles_at_each_entry_and_direct_post(app, client, paid_round, role, can_read, can_prepare, can_review):
    data = form(app, paid_round)
    tok = token(client, paid_round, data)
    assert store(client, paid_round, tok).status_code == 302
    pid = plan_id(app)
    rt = review_token(client, paid_round, pid)
    with app.app_context():
        actor = Participation.query.filter(Participation.event_id == paid_round[1], Participation.member_id != paid_round[0]).first().member
        mid = actor.id
        if role == 'organizer': db.session.get(Event, paid_round[1]).organisator_id = mid
        if role == 'reader': actor.funktion = Funktion.RECHNUNGSPRUEFER
        if role == 'finance': actor.funktion = Funktion.SCHATZMEISTER
        db.session.commit()
    login(client, mid)
    assert client.get(url(paid_round)).status_code == (200 if can_read else 403)
    assert client.post(url(paid_round), data=data).status_code == (200 if can_prepare else 403)
    response = client.get(review_url(paid_round, pid))
    assert response.status_code in ((200, 400) if can_review else (403,))
    # The admin's previously-issued review is not transferable even to another financier.
    assert review(client, paid_round, pid, rt).status_code == (400 if can_review else 403)
    assert client.post(url(paid_round), data={'action': 'save', 'preview_token': tok}).status_code == (400 if can_prepare else 403)
    with app.app_context():
        assert db.session.get(Draft, pid).status == 'pending'


@pytest.mark.parametrize('entry', ['prepare', 'review'])
def test_hidden_event_and_csrf_do_not_allow_mutation(app, client, paid_round, entry):
    tok = token(client, paid_round, form(app, paid_round))
    assert store(client, paid_round, tok).status_code == 302
    pid = plan_id(app)
    path = url(paid_round) if entry == 'prepare' else review_url(paid_round, pid)
    app.config['WTF_CSRF_ENABLED'] = True
    assert client.post(path, data={'action': 'review', 'preview_token': tok}).status_code == 400
    app.config['WTF_CSRF_ENABLED'] = False
    with app.app_context():
        member = Participation.query.filter(Participation.event_id == paid_round[1], Participation.member_id != paid_round[0]).first().member
        mid = member.id
        member.funktion = Funktion.SCHATZMEISTER
        db.session.get(Event, paid_round[1]).audience = EventAudience.BOARD
        db.session.commit()
    login(client, mid)
    assert client.get(path).status_code == 403
    assert client.post(path, data={'action': 'save', 'preview_token': tok}).status_code == 403
    with app.app_context():
        assert db.session.get(Draft, pid).status == 'pending'


def test_return_and_withdraw_require_reason_and_preserve_history(app, client, paid_round):
    tok = token(client, paid_round, form(app, paid_round))
    assert store(client, paid_round, tok).status_code == 302
    pid = plan_id(app)
    before = finances(app, paid_round)
    assert client.post(review_url(paid_round, pid), data={'action': 'return', 'reason': ''}).status_code == 400
    assert client.post(review_url(paid_round, pid), data={'action': 'return', 'reason': '<script>return</script>'}).status_code == 302
    assert '<script>return</script>' not in client.get(url(paid_round)).text
    with app.app_context():
        assert db.session.get(Draft, pid).status == 'withdrawn'
        assert db.session.get(Draft, pid).status_reason.endswith('<script>return</script>')
    assert store(client, paid_round, token(client, paid_round, form(app, paid_round))).status_code == 302
    second = plan_id(app)
    assert client.post(url(paid_round), data={'action': 'withdraw', 'draft_id': second, 'reason': 'Organisation clarified'}).status_code == 302
    assert finances(app, paid_round) == before


@pytest.mark.parametrize('boundary', ['restaurant_partial', 'unproven_bank', 'year_closed', 'waived_claim', 'missing_own_note'])
def test_draft_can_record_open_questions_but_review_cannot_bypass_them(app, client, paid_round, boundary):
    from backend.models.accounting import FiscalYearStatus, ClaimStatus
    data = form(app, paid_round)
    if boundary == 'restaurant_partial': data['restaurant_paid_amount'] = '100'
    with app.app_context():
        if boundary == 'unproven_bank':
            MemberClaim.query.filter_by(event_id=paid_round[1]).order_by(MemberClaim.paid_rappen.desc()).first().paid_rappen += 1
        if boundary == 'year_closed':
            FiscalYear.query.one().status = FiscalYearStatus.CLOSED
        if boundary == 'waived_claim':
            MemberClaim.query.filter_by(event_id=paid_round[1]).first().status = ClaimStatus.ERLASSEN
        if boundary == 'missing_own_note':
            data.pop('resolution_' + data['payer_member_id'])
        db.session.commit()
    before = finances(app, paid_round)
    assert store(client, paid_round, token(client, paid_round, data)).status_code == 302
    pid = plan_id(app)
    response = client.get(review_url(paid_round, pid))
    assert response.status_code == 200
    assert 'name="review_token"' not in response.text
    assert review(client, paid_round, pid, 'invalid').status_code == 400
    assert finances(app, paid_round) == before


@pytest.mark.parametrize('which', ['save', 'review'])
def test_expired_tokens_and_generation_change_do_not_mutate(app, client, paid_round, monkeypatch, which):
    from itsdangerous import TimestampSigner
    tok = token(client, paid_round, form(app, paid_round))
    assert store(client, paid_round, tok).status_code == 302
    pid = plan_id(app)
    rt = review_token(client, paid_round, pid)
    before = finances(app, paid_round)
    from time import time
    monkeypatch.setattr(TimestampSigner, 'get_timestamp', lambda self: int(time()) + 1900)
    if which == 'save':
        assert store(client, paid_round, tok).status_code == 400
    else:
        assert review(client, paid_round, pid, rt).status_code == 400
    assert finances(app, paid_round) == before


@pytest.mark.parametrize('event_type', ['insert', 'update'])
def test_real_orm_failure_preserves_previous_review_and_retry(app, client, paid_round, event_type):
    first = token(client, paid_round, form(app, paid_round))
    assert store(client, paid_round, first).status_code == 302
    pid = plan_id(app)
    if event_type == 'insert':
        second = token(client, paid_round, form(app, paid_round))
        call = lambda: store(client, paid_round, second)
        listener = 'before_insert'
    else:
        rt = review_token(client, paid_round, pid)
        call = lambda: review(client, paid_round, pid, rt)
        listener = 'before_update'
    def fail(*args): raise OperationalError('synthetic', {}, Exception('PRIVATE-ORM-MARKER'))
    before = finances(app, paid_round)
    sa_event.listen(Draft, listener, fail)
    try:
        response = call()
        assert response.status_code == 400 and 'PRIVATE-ORM-MARKER' not in response.text
    finally:
        sa_event.remove(Draft, listener, fail)
    with app.app_context():
        assert db.session.get(Draft, pid).status == 'pending'
    assert finances(app, paid_round) == before
    assert call().status_code == 302


def test_two_previews_and_superseded_review_cannot_overwrite(app, client, paid_round):
    data = form(app, paid_round)
    first = token(client, paid_round, data)
    stale = token(client, paid_round, data)
    assert store(client, paid_round, first).status_code == 302
    assert store(client, paid_round, stale).status_code == 400
    pid = plan_id(app)
    rt = review_token(client, paid_round, pid)
    fresh = token(client, paid_round, data)
    assert store(client, paid_round, fresh).status_code == 302
    assert review(client, paid_round, pid, rt).status_code == 400
    with app.app_context():
        assert db.session.get(Draft, pid).status == 'superseded'


def test_versioned_access_and_forged_tokens_are_rejected(app, client, paid_round):
    tok = token(client, paid_round, form(app, paid_round))
    assert store(client, paid_round, tok).status_code == 302
    pid = plan_id(app)
    rt = review_token(client, paid_round, pid)
    with app.app_context():
        actor = db.session.get(Member, paid_round[0])
        actor.auth_generation = '0123456789abcdef0123456789abcdef'
        db.session.commit()
    login(client, paid_round[0])
    before = finances(app, paid_round)
    assert store(client, paid_round, tok).status_code == 400
    assert review(client, paid_round, pid, rt).status_code == 400
    assert store(client, paid_round, tok + 'tampered').status_code == 400
    assert review(client, paid_round, pid, rt + 'tampered').status_code == 400
    assert finances(app, paid_round) == before


def test_partial_recognition_is_a_proposal_not_a_private_payment(app, client, paid_round):
    data = form(app, paid_round)
    data[f'covered_{paid_round[0]}'] = '42.00'
    before = finances(app, paid_round)
    assert store(client, paid_round, token(client, paid_round, data)).status_code == 302
    with app.app_context():
        plan = Draft.query.filter_by(workflow='creditor_change').one()
        row = next(r for r in plan.preview_json['rows'] if r['member_id'] == paid_round[0])
        assert row['covered'] == 4200 and row['remaining'] == 4200
        assert row['bank']['gross'] == 8400 and row['bank']['verified']
    assert finances(app, paid_round) == before
