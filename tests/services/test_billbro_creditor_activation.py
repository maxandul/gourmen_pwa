"""G1 first activation: cash evidence retained, active claims unique, no invented income."""
import re
from datetime import date, timedelta
import pytest
from sqlalchemy import event as sa_event
from sqlalchemy.exc import OperationalError
from backend.extensions import db
from backend.models.event import Event, BillPaidBy
from backend.models.member import Member, Role, Funktion
from backend.models.participation import Participation
from backend.models.accounting import (MemberClaim, ClaimType, ClaimStatus, FiscalYear,
    Account, AccountKind, Booking, BankTransaction, BookingDirection)
from backend.models.bank_payment_allocation import BankPaymentAllocation
from backend.models.billbro_correction import BillBroCorrection
from backend.models.billbro_correction_draft import BillBroCorrectionDraft as Draft
from backend.models.billbro_settlement import BillBroSettlementObligation as Obligation, BillBroSettlementPayment
from backend.services.billbro_creditor_activation import BillBroCreditorActivationService as Service
from backend.services.billbro_settlement_payments import BillBroSettlementPaymentService as Outlay
from backend.services.private_reminders import PrivateReminderService
from backend.services.accounting import AccountingService, AccountingValidationError
from backend.services.payment_allocations import PaymentAllocationService
from backend.services.allocation_reversal import AllocationReversalService
from backend.services.claim_refunds import ClaimRefundService
from backend.services.billbro_correction import record
from tests.services.test_billbro_creditor_change import (paid_round, final_round, round_data, seed,
    form, token, store, plan_id, review_token, review, url, login)
from tests.conftest import auth_id


def source(app, ids, direction):
    if direction == 'club_private':
        return ids
    with app.app_context():
        original = db.session.get(Event, ids[1])
        parts = Participation.query.filter_by(event_id=original.id).order_by(Participation.member_id).all()
        event = Event(organisator_id=ids[0], datum=original.datum, season=original.season,
                      event_typ=original.event_typ, published=True, restaurant='Synthetic private source',
                      rechnungsbetrag_rappen=10000, gesamtbetrag_rappen=25200,
                      bill_paid_by=BillPaidBy.MITGLIED, bill_payer_member_id=parts[0].member_id,
                      weights_used_json=original.weights_used_json)
        db.session.add(event); db.session.flush()
        for part in parts:
            db.session.add(Participation(event_id=event.id, member_id=part.member_id, teilnahme=True,
                                         esstyp=part.esstyp, calculated_share_rappen=8400))
            if part.member_id != parts[0].member_id:
                db.session.add(MemberClaim(member_id=part.member_id, creditor_member_id=parts[0].member_id,
                    claim_type=ClaimType.ESSENSANTEIL, event_id=event.id, expected_rappen=8400,
                    paid_rappen=8400, status=ClaimStatus.BEGLICHEN))  # Legacy private counter, never reused.
        db.session.commit()
        return ids[0], event.id, ids[2]


def bank_snapshot(app):
    with app.app_context():
        return {model.__tablename__: [record(r) for r in model.query.order_by(model.id)]
                for model in (BankTransaction, Booking, BankPaymentAllocation)}


def state(app, eid):
    with app.app_context():
        return {model.__tablename__: [record(r) for r in model.query.order_by(model.id)]
                for model in (Event, Participation, MemberClaim, Obligation, BillBroSettlementPayment, BillBroCorrection, Draft)}


def prepared(app, client, ids, direction='club_private', covered=None, restaurant='member'):
    ids = source(app, ids, direction)
    target = 'vereinskonto' if direction == 'private_club' else 'mitglied'
    data = form(app, ids, target=target)
    if covered:
        for mid, value in covered.items():
            data[f'covered_{mid}'] = value
            data[f'clarified_{mid}'] = 'yes'
    if restaurant == 'club':
        data.update(restaurant_paid_by='club', restaurant_payer_member_id='')
    assert store(client, ids, token(client, ids, data)).status_code == 302
    pid = plan_id(app)
    assert review(client, ids, pid, review_token(client, ids, pid)).status_code == 302
    return ids, pid


def activation_url(ids, pid): return f'{url(ids)}/{pid}/activate'


def activation_token(client, ids, pid, **fields):
    data = dict(action='preview', activation_note='Synthetic precise source and activation approval')
    data.update(fields)
    response = client.post(activation_url(ids, pid), data=data)
    assert response.status_code == 200, response.text
    return re.search(r'name="activation_token" value="([^"]+)"', response.text).group(1)


def activate(client, ids, pid, tok):
    return client.post(activation_url(ids, pid), data={'action': 'activate', 'activation_token': tok})


def outbound(app, ids, amount):
    with app.app_context():
        original = db.session.get(BankTransaction, ids[2])
        event = db.session.get(Event, ids[1])
        tx = BankTransaction(import_id=original.import_id, line_key='synthetic-out-' + str(BankTransaction.query.count()),
            booked_date=event.datum.date() + timedelta(days=1), amount_rappen=amount,
            direction=BookingDirection.OUT, buchungstext='Synthetic actual outflow')
        db.session.add(tx); db.session.commit()
        return tx.id


def ensure_account(app, code):
    with app.app_context():
        account = Account.query.filter_by(code=code).first()
        if not account:
            account = Account(code=code, name='Synthetic '+code, kind=AccountKind.EXPENSE)
            db.session.add(account); db.session.commit()
        return account.id


@pytest.mark.parametrize('direction', ['club_private','private_club','private_other'])
def test_three_first_directions_preserve_cash_and_retire_old_demands(app, client, paid_round, direction):
    ids, pid = prepared(app, client, paid_round, direction)
    before_bank = bank_snapshot(app)
    with app.app_context():
        old = {c.id: record(c) for c in MemberClaim.query.filter_by(event_id=ids[1])}
    tok = activation_token(client, ids, pid)
    assert activate(client, ids, pid, tok).status_code == 302
    assert activate(client, ids, pid, tok).status_code == 302
    assert bank_snapshot(app) == before_bank
    with app.app_context():
        new = MemberClaim.query.filter(MemberClaim.event_id==ids[1], MemberClaim.is_current).all()
        assert len(new) == (3 if direction == 'private_club' else 2)
        assert sum(c.open_rappen for c in new) == (25200 if direction == 'private_club' else 16800)
        assert all(c.paid_rappen == 0 for c in new)
        for cid, original in old.items():
            retained = db.session.get(MemberClaim,cid)
            assert retained.expected_rappen == original['expected_rappen']
            assert retained.paid_rappen == original['paid_rappen']
            assert not retained.is_current and retained.open_rappen == 0
        assert db.session.get(Draft,pid).status == 'applied'
        assert len([c for c in BillBroCorrection.query.filter_by(event_id=ids[1]) if c.after_json.get('creditor_activation')]) == 1
        event = db.session.get(Event,ids[1])
        assert event.gesamtbetrag_rappen == 25200 and event.rechnungsbetrag_rappen == 10000
        if direction == 'private_club':
            assert Obligation.query.filter_by(event_id=ids[1]).one().amount_rappen == 25200
        elif direction == 'club_private':
            assert sum(c.refund_due_rappen for c in MemberClaim.query.filter_by(event_id=ids[1])) == 8400
        else:
            assert Obligation.query.filter_by(event_id=ids[1]).count() == 0
    assert client.get(f'/billbro/{ids[1]}/correction-balances').status_code == 200
    history=client.get(url(ids))
    assert history.status_code == 200 and 'Aktiviert; dieser Entwurf' in history.text
    assert 'name="reason"' not in history.text


def test_partial_club_credit_private_remainder_refund_and_6100_payment(app, client, paid_round):
    ids, pid = prepared(app, client, paid_round, covered={paid_round[0]: '42.00'})
    tok = activation_token(client, ids, pid, **{f'retained_{ids[0]}': '42.00'})
    assert activate(client, ids, pid, tok).status_code == 302
    with app.app_context():
        current = MemberClaim.query.filter_by(event_id=ids[1], member_id=ids[0]).filter(MemberClaim.is_current).one()
        assert current.expected_rappen == 8400 and current.settlement_credit_rappen == 4200
        assert current.paid_rappen == 0 and current.private_due_rappen == 4200
        actor = db.session.get(Member,ids[0])
        rows = PrivateReminderService.rows(actor, event_id=ids[1])
        assert len(rows) == 1 and rows[0]['claim'].id == current.id
        old = MemberClaim.query.filter_by(event_id=ids[1],member_id=ids[0]).filter(~MemberClaim.is_current).one()
        assert old.paid_rappen == 8400 and old.retained_rappen == 4200 and old.refund_due_rappen == 4200
        oid, old_id, correction_id = Obligation.query.one().id, old.id, old.superseded_by_correction_id
    assert '42.00' in client.get(f'/events/{ids[1]}?tab=billbro').text
    ensure_account(app,'6100'); ensure_account(app,'6710')
    tx_id = outbound(app,ids,8400)
    with app.app_context():
        payment = Outlay.allocate(tx_id,oid,db.session.get(Member,ids[0]),expected_version=0,amount_rappen=4200)
        assert payment.allocation.booking.account.code == '6100'
        assert db.session.get(Obligation,oid).open_rappen == 0
        tx = db.session.get(BankTransaction,tx_id)
        refund = ClaimRefundService.allocate(tx.id,old_id,correction_id,db.session.get(Member,ids[0]),
            expected_version=tx.allocation_version,amount_rappen=4200)
        assert refund.allocation.booking.account.code == '6710'
        assert db.session.get(MemberClaim,old_id).refund_due_rappen == 0
        assert db.session.get(MemberClaim,old_id).paid_rappen == 8400
        tx = db.session.get(BankTransaction,tx_id)
        AllocationReversalService.reverse(tx.id,db.session.get(Member,ids[0]),expected_version=tx.allocation_version,reason='Synthetic reverse outflow')
        assert db.session.get(Obligation,oid).open_rappen == 4200
        assert db.session.get(MemberClaim,old_id).refund_due_rappen == 4200
        original = db.session.get(BankTransaction,ids[2])
        with pytest.raises(AccountingValidationError,match='G1'):
            AllocationReversalService.reverse(original.id,db.session.get(Member,ids[0]),expected_version=original.allocation_version,reason='Must not invalidate retained credit')


def test_own_share_recognition_reduces_private_outlay_not_bank_income(app, client, paid_round):
    ids, pid = prepared(app,client,paid_round,'private_club',covered={paid_round[0]:'84.00'})
    before_bank = bank_snapshot(app)
    assert activate(client,ids,pid,activation_token(client,ids,pid)).status_code == 302
    with app.app_context():
        claim=MemberClaim.query.filter_by(event_id=ids[1],member_id=ids[0]).filter(MemberClaim.is_current).one()
        assert claim.open_rappen == 0 and claim.paid_rappen == 0 and claim.settlement_credit_rappen == 8400
        assert Obligation.query.filter_by(event_id=ids[1]).one().amount_rappen == 16800
        assert sum(c.open_rappen for c in MemberClaim.query.filter_by(event_id=ids[1]).filter(MemberClaim.is_current)) == 16800
    assert bank_snapshot(app) == before_bank


def booked_source(app, ids, code, direction, amount, member_id=None):
    aid = ensure_account(app, code)
    with app.app_context():
        account = db.session.get(Account, aid)
        account.kind = AccountKind.INCOME if direction == BookingDirection.IN else AccountKind.EXPENSE
        original = db.session.get(BankTransaction, ids[2])
        event = db.session.get(Event, ids[1])
        tx = BankTransaction(import_id=original.import_id, line_key='proof-'+str(BankTransaction.query.count()),
            booked_date=event.datum.date()+timedelta(days=1), amount_rappen=amount,
            direction=direction, buchungstext='Synthetic actual payment proof')
        db.session.add(tx); db.session.commit()
        row = PaymentAllocationService.allocate(tx.id,expected_version=0,kind='booking',amount_rappen=amount,
            actor=db.session.get(Member,ids[0]),account_id=aid,member_id=member_id,event_id=ids[1])
        return row.id


def test_actual_club_restaurant_requires_expense_proof_and_creates_separate_receivable(app,client,paid_round):
    expense = booked_source(app,paid_round,'6100',BookingDirection.OUT,25200)
    ids,pid = prepared(app,client,paid_round,covered={paid_round[0]:'42'},restaurant='club')
    before = state(app,ids[1]); bank = bank_snapshot(app)
    response=client.post(activation_url(ids,pid),data=dict(action='preview',activation_note='Proof required'))
    assert response.status_code == 400 and '6100' in response.text
    assert state(app,ids[1]) == before
    tok=activation_token(client,ids,pid,restaurant_booking_ids=[str(expense)],**{f'retained_{ids[0]}':'42'})
    assert activate(client,ids,pid,tok).status_code == 302
    assert bank_snapshot(app) == bank
    with app.app_context():
        claim=MemberClaim.query.filter_by(event_id=ids[1],billbro_component='settlement').one()
        assert claim.is_club_claim and claim.expected_rappen == 21000 and claim.is_current
        assert Obligation.query.count() == 0
        row=db.session.get(BankPaymentAllocation,expense)
        with pytest.raises(AccountingValidationError,match='G1'):
            AllocationReversalService.reverse(row.bank_transaction_id,db.session.get(Member,ids[0]),
                expected_version=row.transaction.allocation_version,reason='Protected G1 proof')


def test_private_to_club_actual_club_payment_needs_real_3310_credit(app,client,paid_round):
    ids=source(app,paid_round,'private_club')
    expense=booked_source(app,ids,'6100',BookingDirection.OUT,25200)
    income=booked_source(app,ids,'3310',BookingDirection.IN,8400,ids[0])
    # Use the private source directly, so prepared does not create another event.
    data=form(app,ids,target='vereinskonto')
    data.update(restaurant_paid_by='club',restaurant_payer_member_id='')
    data[f'covered_{ids[0]}']='84'; data[f'clarified_{ids[0]}']='yes'
    assert store(client,ids,token(client,ids,data)).status_code == 302
    pid=plan_id(app); assert review(client,ids,pid,review_token(client,ids,pid)).status_code == 302
    missing=client.post(activation_url(ids,pid),data=dict(action='preview',activation_note='No invented income',restaurant_booking_ids=[str(expense)]))
    assert missing.status_code == 400 and '3310' in missing.text
    before_bank=bank_snapshot(app)
    tok=activation_token(client,ids,pid,restaurant_booking_ids=[str(expense)],**{f'income_credit_{ids[0]}':str(income)})
    assert activate(client,ids,pid,tok).status_code == 302
    assert bank_snapshot(app) == before_bank
    with app.app_context():
        claim=MemberClaim.query.filter_by(event_id=ids[1],member_id=ids[0]).filter(MemberClaim.is_current).one()
        assert claim.paid_rappen == 0 and claim.settlement_credit_rappen == 8400 and claim.open_rappen == 0
        assert Obligation.query.count() == 0
        row=db.session.get(BankPaymentAllocation,income)
        with pytest.raises(AccountingValidationError,match='G1'):
            AllocationReversalService.reverse(row.bank_transaction_id,db.session.get(Member,ids[0]),
                expected_version=row.transaction.allocation_version,reason='Protected actual income')


@pytest.mark.parametrize('field,value', [('retained_self','84'),('retained_99999','1'),('income_credit_self','99999'),('restaurant_booking_ids',['99999']),('activation_note','')])
def test_invalid_financial_allocation_is_readonly(app,client,paid_round,field,value):
    ids,pid=prepared(app,client,paid_round)
    before=state(app,ids[1]); bank=bank_snapshot(app)
    field=field.replace('self',str(ids[0]))
    response=client.post(activation_url(ids,pid),data={'action':'preview','activation_note':'Synthetic proof',field:value})
    assert response.status_code == 400
    assert state(app,ids[1]) == before and bank_snapshot(app) == bank


@pytest.mark.parametrize('boundary',['claim','review','booking','year','expired','generation','forged'])
def test_stale_or_invalid_activation_cannot_write(app,client,paid_round,boundary,monkeypatch):
    ids,pid=prepared(app,client,paid_round)
    tok=activation_token(client,ids,pid)
    with app.app_context():
        if boundary == 'claim': MemberClaim.query.filter_by(event_id=ids[1]).first().note='Changed'
        if boundary == 'review': db.session.get(Draft,pid).review_note='Changed'
        if boundary == 'booking': Booking.query.first().description='Changed'
        if boundary == 'year':
            from backend.models.accounting import FiscalYearStatus
            FiscalYear.query.first().status=FiscalYearStatus.CLOSED
        if boundary == 'generation': db.session.get(Member,ids[0]).auth_generation='f'*32
        db.session.commit()
    if boundary == 'expired':
        from itsdangerous import TimestampSigner
        from time import time
        monkeypatch.setattr(TimestampSigner,'get_timestamp',lambda self:int(time())+1900)
    if boundary == 'generation': login(client,ids[0])
    if boundary == 'forged': tok+='tampered'
    before=state(app,ids[1]); bank=bank_snapshot(app)
    assert activate(client,ids,pid,tok).status_code == 400
    assert state(app,ids[1]) == before and bank_snapshot(app) == bank


@pytest.mark.parametrize('role',['member','organizer','reader','other_finance'])
def test_activation_scope_and_actor_binding(app,client,paid_round,role):
    ids,pid=prepared(app,client,paid_round); tok=activation_token(client,ids,pid)
    with app.app_context():
        actor=Participation.query.filter(Participation.event_id==ids[1],Participation.member_id!=ids[0]).first().member
        mid=actor.id
        if role=='organizer': db.session.get(Event,ids[1]).organisator_id=mid
        if role=='reader': actor.funktion=Funktion.RECHNUNGSPRUEFER
        if role=='other_finance': actor.funktion=Funktion.SCHATZMEISTER
        db.session.commit()
    login(client,mid); before=state(app,ids[1])
    assert activate(client,ids,pid,tok).status_code == (400 if role=='other_finance' else 403)
    assert state(app,ids[1]) == before


def test_activation_csrf_and_hidden_event(app,client,paid_round):
    from backend.models.event import EventAudience
    ids,pid=prepared(app,client,paid_round); tok=activation_token(client,ids,pid)
    app.config['WTF_CSRF_ENABLED']=True
    assert activate(client,ids,pid,tok).status_code == 400
    app.config['WTF_CSRF_ENABLED']=False
    with app.app_context():
        actor=Participation.query.filter(Participation.event_id==ids[1],Participation.member_id!=ids[0]).first().member
        mid=actor.id; actor.funktion=Funktion.SCHATZMEISTER
        db.session.get(Event,ids[1]).audience=EventAudience.BOARD
        db.session.commit()
    login(client,mid); before=state(app,ids[1])
    assert client.get(activation_url(ids,pid)).status_code == 403
    assert activate(client,ids,pid,tok).status_code == 403
    assert state(app,ids[1]) == before


@pytest.mark.parametrize('failure',['new_claim','obligation','commit'])
def test_activation_database_failure_rolls_back_and_token_retries(app,client,paid_round,failure,monkeypatch):
    ids,pid=prepared(app,client,paid_round,covered={paid_round[0]:'42'})
    tok=activation_token(client,ids,pid,**{f'retained_{ids[0]}':'42'})
    before=state(app,ids[1]); bank=bank_snapshot(app)
    def fail(*args): raise OperationalError('synthetic',{},Exception('PRIVATE-FAILURE-MARKER'))
    if failure=='commit':
        with monkeypatch.context() as patch:
            patch.setattr(db.session,'commit',fail)
            response=activate(client,ids,pid,tok)
    else:
        model=MemberClaim if failure=='new_claim' else Obligation
        sa_event.listen(model,'before_insert',fail)
        try: response=activate(client,ids,pid,tok)
        finally: sa_event.remove(model,'before_insert',fail)
    assert response.status_code == 400 and 'PRIVATE-FAILURE-MARKER' not in response.text
    assert f'name="activation_token" value="{tok}"' in response.text
    assert 'name="retained_' + str(ids[0]) + '" inputmode="decimal" value="42.00"' in response.text
    assert state(app,ids[1]) == before and bank_snapshot(app) == bank
    assert activate(client,ids,pid,tok).status_code == 302


def test_two_previews_and_ordinary_sync_cannot_overwrite_activation(app,client,paid_round):
    ids,pid=prepared(app,client,paid_round)
    first=activation_token(client,ids,pid); second=activation_token(client,ids,pid)
    assert activate(client,ids,pid,first).status_code == 302
    before=state(app,ids[1]); bank=bank_snapshot(app)
    assert activate(client,ids,pid,second).status_code == 400
    with app.app_context():
        event=db.session.get(Event,ids[1])
        for call in (lambda:AccountingService.create_claims_for_billbro(event),lambda:AccountingService.reset_claims_for_event(event)):
            with pytest.raises(AccountingValidationError,match='G1'): call()
            db.session.rollback()
    assert state(app,ids[1]) == before and bank_snapshot(app) == bank


@pytest.mark.parametrize('boundary',['over_amount','version','closed_year','too_early','reader','missing_account','over_bank_rest','database'])
def test_outlay_payment_failure_preserves_cash_and_obligation(app,client,paid_round,boundary,monkeypatch):
    ids,pid=prepared(app,client,paid_round,'private_club')
    assert activate(client,ids,pid,activation_token(client,ids,pid)).status_code == 302
    ensure_account(app,'6100')
    tx_id=outbound(app,ids,12600)
    with app.app_context():
        actor=db.session.get(Member,ids[0]); oid=Obligation.query.one().id
        amount,version=12600,0
        if boundary=='over_amount': amount=25201
        if boundary=='over_bank_rest': amount=16800
        if boundary=='version': version=1
        if boundary=='closed_year':
            from backend.models.accounting import FiscalYearStatus
            FiscalYear.query.first().status=FiscalYearStatus.CLOSED
        if boundary=='too_early':
            db.session.get(BankTransaction,tx_id).booked_date=db.session.get(Event,ids[1]).datum.date()-timedelta(days=1)
        if boundary=='reader': actor.role=Role.MEMBER; actor.funktion=Funktion.RECHNUNGSPRUEFER
        if boundary=='missing_account': Account.query.filter_by(code='6100').one().is_active=False
        db.session.commit()
    before=state(app,ids[1]); bank=bank_snapshot(app)
    def fail(*args): raise OperationalError('synthetic',{},Exception('PRIVATE-PAYMENT-MARKER'))
    with app.app_context(), monkeypatch.context() as patch:
        if boundary=='database': patch.setattr(db.session,'commit',fail)
        with pytest.raises(AccountingValidationError):
            Outlay.allocate(tx_id,oid,db.session.get(Member,ids[0]),expected_version=version,amount_rappen=amount)
    assert state(app,ids[1]) == before and bank_snapshot(app) == bank


def test_outlay_bank_ui_csrf_and_own_view(app,client,paid_round):
    ids,pid=prepared(app,client,paid_round,'private_club')
    assert activate(client,ids,pid,activation_token(client,ids,pid)).status_code == 302
    ensure_account(app,'6100'); tx_id=outbound(app,ids,25200)
    with app.app_context():
        obligation=Obligation.query.one(); oid,payee=obligation.id,obligation.payee_member_id
        other=Participation.query.filter(Participation.event_id==ids[1],Participation.member_id!=payee).first().member_id
    response=client.get(f'/accounting/import/tx/{tx_id}/allocations')
    assert response.status_code == 200 and f'/import/tx/{tx_id}/settlement-payment' in response.text
    path=f'/accounting/import/tx/{tx_id}/settlement-payment'
    data=dict(obligation_id=oid,amount_chf='252.00',version='0')
    app.config['WTF_CSRF_ENABLED']=True
    assert client.post(path,data=data).status_code == 400
    app.config['WTF_CSRF_ENABLED']=False
    from tests.services.test_accounting_year_guards import csrf
    data['csrf_token']=csrf(client,app)
    assert client.post(path,data=data).status_code == 302
    with app.app_context(): assert db.session.get(Obligation,oid).open_rappen == 0
    login(client,other)
    response=client.get(f'/billbro/{ids[1]}/correction-balances')
    assert response.status_code == 200 and 'Auslagen-/Empfängerausgleich an' not in response.text
    assert f'/import/tx/{tx_id}/' not in response.text
    assert client.post(path,data=data).status_code == 403
    login(client,payee)
    response=client.get(f'/billbro/{ids[1]}/correction-balances')
    assert response.status_code == 200 and 'Auslagen-/Empfängerausgleich an' in response.text
    assert 'Auslagenzahlung 252.00 CHF' in response.text


def test_outlay_partial_payment_detects_corrupt_prior_evidence(app,client,paid_round):
    ids,pid=prepared(app,client,paid_round,'private_club')
    assert activate(client,ids,pid,activation_token(client,ids,pid)).status_code == 302
    ensure_account(app,'6100'); tx_id=outbound(app,ids,25200)
    with app.app_context():
        oid=Obligation.query.one().id
        link=Outlay.allocate(tx_id,oid,db.session.get(Member,ids[0]),expected_version=0,amount_rappen=4200)
        link.allocation.booking.member_id=None
        db.session.commit()
    before=bank_snapshot(app)
    with app.app_context():
        with pytest.raises(AccountingValidationError,match='nachweis'):
            Outlay.allocate(tx_id,oid,db.session.get(Member,ids[0]),expected_version=1,amount_rappen=4200)
    assert bank_snapshot(app) == before


def test_outlay_cross_year_partial_and_reversal_preserve_closed_origin(app,client,paid_round):
    from backend.models.accounting import FiscalYearStatus
    ids,pid=prepared(app,client,paid_round,'private_club')
    assert activate(client,ids,pid,activation_token(client,ids,pid)).status_code == 302
    ensure_account(app,'6100'); tx_id=outbound(app,ids,25200)
    with app.app_context():
        FiscalYear.query.first().status=FiscalYearStatus.CLOSED
        db.session.get(BankTransaction,tx_id).booked_date=date(2027,1,2)
        db.session.commit()
        oid=Obligation.query.one().id
        first=Outlay.allocate(tx_id,oid,db.session.get(Member,ids[0]),expected_version=0,amount_rappen=8400)
        assert first.allocation.booking.fiscal_year.year == 2027
        assert db.session.get(Obligation,oid).open_rappen == 16800
        Outlay.allocate(tx_id,oid,db.session.get(Member,ids[0]),expected_version=1,amount_rappen=16800)
        assert db.session.get(Obligation,oid).open_rappen == 0
        AllocationReversalService.reverse(tx_id,db.session.get(Member,ids[0]),expected_version=2,reason='Cross-year correction')
        assert db.session.get(Obligation,oid).open_rappen == 25200
        assert FiscalYear.query.filter_by(year=2026).one().status == FiscalYearStatus.CLOSED
        assert BillBroSettlementPayment.query.count() == 2
