"""G1 withdrawal preserves cash, creates explicit compensation and allows a fresh cycle."""
import re
import pytest
from sqlalchemy import event as sa_event
from sqlalchemy.exc import OperationalError
from backend.extensions import db
from backend.models.accounting import MemberClaim, ClaimType, FiscalYear, FiscalYearStatus, BankTransaction, BookingDirection
from backend.models.event import Event
from backend.models.member import Member, Funktion, Role
from backend.models.participation import Participation
from backend.models.billbro_correction import BillBroCorrection
from backend.models.billbro_creditor_reversal import BillBroCreditorReversal as Reversal
from backend.models.billbro_settlement import BillBroSettlementObligation as Obligation
from backend.services.billbro_creditor_reversal import BillBroCreditorReversalService as Service
from backend.services.billbro_creditor_lifecycle import BillBroCreditorLifecycle as Lifecycle
from backend.services.billbro_correction import CorrectionError, record
from backend.services.accounting import AccountingService, AccountingValidationError
from backend.services.billbro_settlement_payments import BillBroSettlementPaymentService as Outlay
from backend.services.payment_allocations import PaymentAllocationService
from backend.services.allocation_reversal import AllocationReversalService
from backend.services.claim_refunds import ClaimRefundService
from backend.services.private_reminders import PrivateReminderService
from tests.services.test_billbro_creditor_activation import (paid_round, final_round, round_data, seed,
    prepared, activation_token, activate, bank_snapshot, state as old_state, ensure_account, outbound,
    booked_source, source)
from tests.services.test_billbro_creditor_change import form, token, store, plan_id, review_token, review, url, login


def activated(app,client,ids,direction='club_private',**kwargs):
    ids,pid=prepared(app,client,ids,direction,**kwargs)
    assert activate(client,ids,pid,activation_token(client,ids,pid)).status_code==302
    with app.app_context(): aid=Lifecycle.active_activations(ids[1])[0].id
    return ids,aid


def reverse_url(ids,aid): return f'/billbro/{ids[1]}/creditor-change/{aid}/reverse'


def reversal_data(app,ids,**updates):
    with app.app_context(): mids=[p.member_id for p in Participation.query.filter_by(event_id=ids[1])]
    data=dict(reason='Synthetic withdrawal: all external settlement clarified')
    for mid in mids:
        data.update({f'clarified_{mid}':'yes',f'resolution_{mid}':'Prior and current private payments expressly reconciled',f'restored_covered_{mid}':'0'})
    data.update(updates)
    return data


def reversal_token(app,client,ids,aid,**updates):
    response=client.post(reverse_url(ids,aid),data=dict(action='preview',**reversal_data(app,ids,**updates)))
    assert response.status_code==200,response.text
    return re.search(r'name="reversal_token" value="([^"]+)"',response.text).group(1)


def reverse(client,ids,aid,tok):
    return client.post(reverse_url(ids,aid),data=dict(action='reverse',reversal_token=tok))


def state(app,ids):
    result=old_state(app,ids[1])
    with app.app_context(): result['reversals']=[record(r) for r in Reversal.query.order_by(Reversal.id)]
    return result


@pytest.mark.parametrize('direction',['club_private','private_club','private_other'])
def test_restore_original_ids_retire_demands_and_prepare_new_cycle(app,client,paid_round,direction):
    ids,aid=activated(app,client,paid_round,direction)
    with app.app_context():
        history=db.session.get(BillBroCorrection,aid); old_ids=history.after_json['creditor_activation']['retired_claim_ids']
        new_ids=history.after_json['creditor_activation']['new_claim_ids']
        initial={c.id:(c.paid_rappen,c.expected_rappen) for c in MemberClaim.query.filter_by(event_id=ids[1])}
    bank=bank_snapshot(app); before=state(app,ids)
    tok=reversal_token(app,client,ids,aid)
    assert state(app,ids)==before
    assert reverse(client,ids,aid,tok).status_code==302
    assert reverse(client,ids,aid,tok).status_code==302
    assert bank_snapshot(app)==bank
    with app.app_context():
        assert Reversal.query.count()==1 and not Lifecycle.active_activations(ids[1])
        assert {c.id for c in MemberClaim.query.filter(MemberClaim.event_id==ids[1],MemberClaim.is_current)}==set(old_ids)
        assert all(not db.session.get(MemberClaim,cid).is_current for cid in new_ids)
        for cid,(gross,nominal) in initial.items():
            c=db.session.get(MemberClaim,cid); assert (c.paid_rappen,c.expected_rappen)==(gross,nominal)
        assert not Lifecycle.pending_balances(ids[1])
        assert all(o.open_rappen==0 and not o.is_current for o in Obligation.query.filter_by(event_id=ids[1]))
    response=client.get(url(ids)); assert response.status_code==200 and 'Aktivierung zurückgenommen' in response.text
    data=form(app,ids,target='mitglied' if direction=='club_private' else 'vereinskonto')
    assert store(client,ids,token(client,ids,data)).status_code==302
    pid=plan_id(app); assert review(client,ids,pid,review_token(client,ids,pid)).status_code==302
    assert activate(client,ids,pid,activation_token(client,ids,pid)).status_code==302
    with app.app_context():
        assert len(Lifecycle.active_activations(ids[1]))==1
        newer=Lifecycle.active_activations(ids[1])[0].id
    assert reverse(client,ids,newer,reversal_token(app,client,ids,newer)).status_code==302
    with app.app_context(): assert Reversal.query.count()==2


def test_real_payments_create_3620_recovery_and_6710_refund_without_cash_change(app,client,paid_round):
    ids,aid=activated(app,client,paid_round,'private_club')
    ensure_account(app,'6100');ensure_account(app,'6710');ensure_account(app,'3620')
    with app.app_context():
        from backend.models.accounting import Account,AccountKind
        db.session.query(Account).filter_by(code='3620').one().kind=AccountKind.INCOME;db.session.commit()
        claim=MemberClaim.query.filter(MemberClaim.event_id==ids[1],MemberClaim.is_current).first(); cid=claim.id
        oid=Obligation.query.filter_by(event_id=ids[1]).one().id
    incoming=outbound(app,ids,8400)
    with app.app_context():
        db.session.get(BankTransaction,incoming).direction=BookingDirection.IN;db.session.commit()
        PaymentAllocationService.allocate(incoming,expected_version=0,kind='claim',amount_rappen=8400,actor=db.session.get(Member,ids[0]),claim_id=cid)
    outgoing=outbound(app,ids,10000)
    with app.app_context(): Outlay.allocate(outgoing,oid,db.session.get(Member,ids[0]),expected_version=0,amount_rappen=10000)
    bank=bank_snapshot(app)
    assert reverse(client,ids,aid,reversal_token(app,client,ids,aid)).status_code==302
    assert bank_snapshot(app)==bank
    with app.app_context():
        recovery=MemberClaim.query.filter_by(event_id=ids[1],claim_type=ClaimType.SONSTIGES).one(); rid=recovery.id
        assert recovery.open_rappen==10000 and recovery.paid_rappen==0
        retired=db.session.get(MemberClaim,cid); assert not retired.is_current and retired.refund_due_rappen==8400
        hid=retired.superseded_by_correction_id
        assert len(Lifecycle.pending_balances(ids[1]))==2
        assert db.session.get(Obligation,oid).paid_rappen==10000 and db.session.get(Obligation,oid).open_rappen==0
        actor=db.session.get(Member,ids[0])
        with pytest.raises(AccountingValidationError,match='G1'): AccountingService.settle_claim(rid)
        db.session.rollback()
        with pytest.raises(AccountingValidationError,match='Gegenbewegung'):
            AllocationReversalService.reverse(outgoing,actor,expected_version=1,reason='Do not delete cash')
        with pytest.raises(AccountingValidationError,match='zurückgenommen'):
            Outlay.allocate(outbound(app,ids,1000),oid,actor,expected_version=0,amount_rappen=1000)
    blocked=client.post(url(ids),data=form(app,ids,target='vereinskonto'))
    assert blocked.status_code==400 and 'zuerst tatsächlich' in blocked.text
    receipt=outbound(app,ids,10000); refund=outbound(app,ids,8400)
    with app.app_context():
        from datetime import date
        db.session.get(BankTransaction,receipt).direction=BookingDirection.IN
        db.session.get(BankTransaction,receipt).booked_date=date(2027,1,2)
        db.session.get(BankTransaction,refund).booked_date=date(2027,1,3)
        FiscalYear.query.filter_by(year=2026).one().status=FiscalYearStatus.CLOSED;db.session.commit()
        row=PaymentAllocationService.allocate(receipt,expected_version=0,kind='claim',amount_rappen=10000,actor=db.session.get(Member,ids[0]),claim_id=rid)
        assert row.booking.account.code=='3620' and row.booking.fiscal_year.year==2027
        ClaimRefundService.allocate(refund,cid,hid,db.session.get(Member,ids[0]),expected_version=0,amount_rappen=8400)
        assert not Lifecycle.pending_balances(ids[1])
        assert FiscalYear.query.filter_by(year=2026).one().status==FiscalYearStatus.CLOSED
    response=client.get(f'/billbro/{ids[1]}/correction-balances')
    assert response.status_code==200 and 'Rückforderung ausgezahlter Auslage' in response.text
    # Completed compensation permits another full cycle without touching the paid recovery.
    with app.app_context():
        FiscalYear.query.filter_by(year=2026).one().status=FiscalYearStatus.OPEN;db.session.commit()
    data=form(app,ids,target='vereinskonto')
    assert store(client,ids,token(client,ids,data)).status_code==302
    pid=plan_id(app);assert review(client,ids,pid,review_token(client,ids,pid)).status_code==302
    assert activate(client,ids,pid,activation_token(client,ids,pid)).status_code==302
    with app.app_context(): newer=Lifecycle.active_activations(ids[1])[0].id
    assert reverse(client,ids,newer,reversal_token(app,client,ids,newer)).status_code==302
    with app.app_context():
        assert db.session.get(MemberClaim,rid).paid_rappen==10000
        assert not Lifecycle.pending_balances(ids[1])


def test_old_refunds_and_retained_funds_release_without_deleting_evidence(app,client,paid_round):
    ids,pid=prepared(app,client,paid_round,covered={paid_round[0]:'42'})
    assert activate(client,ids,pid,activation_token(client,ids,pid,**{f'retained_{ids[0]}':'42'})).status_code==302
    ensure_account(app,'6710')
    tx=outbound(app,ids,4200)
    with app.app_context():
        aid=Lifecycle.active_activations(ids[1])[0].id
        old=MemberClaim.query.filter(MemberClaim.event_id==ids[1],~MemberClaim.is_current,MemberClaim.member_id==ids[0]).one(); cid=old.id
        ClaimRefundService.allocate(tx,cid,aid,db.session.get(Member,ids[0]),expected_version=0,amount_rappen=4200)
    bank=bank_snapshot(app)
    assert reverse(client,ids,aid,reversal_token(app,client,ids,aid)).status_code==302
    assert bank_snapshot(app)==bank
    with app.app_context():
        old=db.session.get(MemberClaim,cid)
        assert old.is_current and old.paid_rappen==8400 and old.refunded_rappen==4200
        assert old.retained_rappen==0 and old.open_rappen==4200 and old.refund_due_rappen==0
        assert not Lifecycle.pending_balances(ids[1])


def test_private_restoration_requires_new_credit_and_invalidates_old_reminder(app,client,paid_round):
    ids,aid=activated(app,client,paid_round,'private_other')
    with app.app_context():
        old=MemberClaim.query.filter(MemberClaim.event_id==ids[1],~MemberClaim.is_current).first(); mid,cid=old.member_id,old.id
        old.private_reminder_hidden=True;db.session.commit()
    tok=reversal_token(app,client,ids,aid,**{f'restored_covered_{mid}':'42'})
    assert reverse(client,ids,aid,tok).status_code==302
    with app.app_context():
        old=db.session.get(MemberClaim,cid)
        assert old.paid_rappen==8400 and old.private_due_rappen==4200 and old.settlement_credit_rappen==4200
        assert old.private_reminder_changed and not old.private_reminder_hidden
        assert any(r['claim'].id==cid for r in PrivateReminderService.rows(db.session.get(Member,mid),event_id=ids[1]))
        assert Lifecycle.blocks_ordinary_correction(ids[1])


@pytest.mark.parametrize('boundary',['claim','review','cash','year','expired','generation','forged','other_preview'])
def test_stale_reversal_preserves_everything(app,client,paid_round,boundary,monkeypatch):
    ids,aid=activated(app,client,paid_round)
    tok=reversal_token(app,client,ids,aid)
    with app.app_context():
        if boundary=='claim': MemberClaim.query.filter_by(event_id=ids[1]).first().note='Changed evidence'
        if boundary=='review':
            from backend.models.billbro_correction_draft import BillBroCorrectionDraft
            BillBroCorrectionDraft.query.filter_by(event_id=ids[1],workflow='creditor_change').one().review_note='Changed review'
        if boundary=='year': FiscalYear.query.one().status=FiscalYearStatus.CLOSED
        if boundary=='generation': db.session.get(Member,ids[0]).auth_generation='e'*32
        db.session.commit()
    if boundary=='cash':
        with app.app_context():
            row=db.session.get(BankTransaction,ids[2])
            AllocationReversalService.reverse(row.id,db.session.get(Member,ids[0]),expected_version=row.allocation_version,reason='Fresh bank change')
    if boundary=='generation': login(client,ids[0])
    if boundary=='forged': tok+='tampered'
    if boundary=='expired':
        from itsdangerous import TimestampSigner
        from time import time
        monkeypatch.setattr(TimestampSigner,'get_timestamp',lambda self:int(time())+1900)
    if boundary=='other_preview':
        other=reversal_token(app,client,ids,aid)
        assert reverse(client,ids,aid,other).status_code==302
    before=state(app,ids); bank=bank_snapshot(app)
    assert reverse(client,ids,aid,tok).status_code==400
    assert state(app,ids)==before and bank_snapshot(app)==bank


@pytest.mark.parametrize('role',['member','organizer','reader','other_finance'])
def test_reversal_role_and_actor_binding(app,client,paid_round,role):
    ids,aid=activated(app,client,paid_round); tok=reversal_token(app,client,ids,aid)
    with app.app_context():
        actor=Participation.query.filter(Participation.event_id==ids[1],Participation.member_id!=ids[0]).first().member
        mid=actor.id
        if role=='organizer': db.session.get(Event,ids[1]).organisator_id=mid
        if role=='reader': actor.funktion=Funktion.RECHNUNGSPRUEFER
        if role=='other_finance': actor.funktion=Funktion.SCHATZMEISTER
        db.session.commit()
    login(client,mid); before=state(app,ids)
    assert reverse(client,ids,aid,tok).status_code==(400 if role=='other_finance' else 403)
    assert state(app,ids)==before


@pytest.mark.parametrize('boundary',['missing_reason','missing_confirmation','missing_note','unknown_member','negative_credit','blank_credit','excess_credit','club_credit'])
def test_missing_financial_clarification_cannot_reverse(app,client,paid_round,boundary):
    ids,aid=activated(app,client,paid_round,'private_other' if boundary!='club_credit' else 'club_private')
    with app.app_context():
        old=MemberClaim.query.filter(MemberClaim.event_id==ids[1],~MemberClaim.is_current).first(); mid=old.member_id
    data=reversal_data(app,ids)
    if boundary=='missing_reason': data['reason']=''
    if boundary=='missing_confirmation': data.pop(f'clarified_{mid}')
    if boundary=='missing_note': data[f'resolution_{mid}']=''
    if boundary=='unknown_member': data['restored_covered_99999']='1'
    if boundary=='negative_credit': data[f'restored_covered_{mid}']='-1'
    if boundary=='blank_credit': data[f'restored_covered_{mid}']=''
    if boundary=='excess_credit': data[f'restored_covered_{mid}']='84.01'
    if boundary=='club_credit': data[f'restored_covered_{mid}']='1'
    before=state(app,ids);bank=bank_snapshot(app)
    assert client.post(reverse_url(ids,aid),data=dict(action='preview',**data)).status_code==400
    assert state(app,ids)==before and bank_snapshot(app)==bank


@pytest.mark.parametrize('failure',['history','link','commit'])
def test_database_failure_retains_original_preview_and_retries(app,client,paid_round,failure,monkeypatch):
    ids,aid=activated(app,client,paid_round,'private_other')
    tok=reversal_token(app,client,ids,aid)
    before=state(app,ids);bank=bank_snapshot(app)
    def fail(*args): raise OperationalError('synthetic',{},Exception('PRIVATE-REVERSE-MARKER'))
    if failure=='commit':
        with monkeypatch.context() as patch:
            patch.setattr(db.session,'commit',fail);response=reverse(client,ids,aid,tok)
    else:
        model=BillBroCorrection if failure=='history' else Reversal
        sa_event.listen(model,'before_insert',fail)
        try: response=reverse(client,ids,aid,tok)
        finally: sa_event.remove(model,'before_insert',fail)
    assert response.status_code==400 and 'PRIVATE-REVERSE-MARKER' not in response.text
    assert f'name="reversal_token" value="{tok}"' in response.text
    assert 'Prior and current private payments expressly reconciled' in response.text
    assert state(app,ids)==before and bank_snapshot(app)==bank
    assert reverse(client,ids,aid,tok).status_code==302


def test_reversal_csrf_and_hidden_event(app,client,paid_round):
    from backend.models.event import EventAudience
    ids,aid=activated(app,client,paid_round);tok=reversal_token(app,client,ids,aid)
    app.config['WTF_CSRF_ENABLED']=True
    assert reverse(client,ids,aid,tok).status_code==400
    app.config['WTF_CSRF_ENABLED']=False
    with app.app_context():
        member=Participation.query.filter(Participation.event_id==ids[1],Participation.member_id!=ids[0]).first().member
        mid=member.id;member.funktion=Funktion.SCHATZMEISTER
        db.session.get(Event,ids[1]).audience=EventAudience.BOARD;db.session.commit()
    login(client,mid);before=state(app,ids)
    assert client.get(reverse_url(ids,aid)).status_code==403
    assert reverse(client,ids,aid,tok).status_code==403
    assert state(app,ids)==before


def test_actual_restaurant_receipt_source_released_after_reversal(app,client,paid_round):
    expense=booked_source(app,paid_round,'6100',BookingDirection.OUT,25200)
    ids,pid=prepared(app,client,paid_round,restaurant='club')
    assert activate(client,ids,pid,activation_token(client,ids,pid,restaurant_booking_ids=[str(expense)])).status_code==302
    with app.app_context(): aid=Lifecycle.active_activations(ids[1])[0].id
    assert reverse(client,ids,aid,reversal_token(app,client,ids,aid)).status_code==302
    with app.app_context():
        from backend.models.bank_payment_allocation import BankPaymentAllocation
        row=db.session.get(BankPaymentAllocation,expense)
        AllocationReversalService.reverse(row.bank_transaction_id,db.session.get(Member,ids[0]),expected_version=row.transaction.allocation_version,reason='Source correction after G1 reversal')
        assert row.reversal_id is not None


def test_paid_restaurant_settlement_claim_remains_refundable(app,client,paid_round):
    expense=booked_source(app,paid_round,'6100',BookingDirection.OUT,25200)
    ids,pid=prepared(app,client,paid_round,restaurant='club')
    assert activate(client,ids,pid,activation_token(client,ids,pid,restaurant_booking_ids=[str(expense)])).status_code==302
    tx=outbound(app,ids,4200)
    with app.app_context():
        aid=Lifecycle.active_activations(ids[1])[0].id
        claim=MemberClaim.query.filter_by(event_id=ids[1],billbro_component='settlement').one();cid=claim.id
        db.session.get(BankTransaction,tx).direction=BookingDirection.IN;db.session.commit()
        PaymentAllocationService.allocate(tx,expected_version=0,kind='claim',amount_rappen=4200,actor=db.session.get(Member,ids[0]),claim_id=cid)
    bank=bank_snapshot(app)
    assert reverse(client,ids,aid,reversal_token(app,client,ids,aid)).status_code==302
    assert bank_snapshot(app)==bank
    with app.app_context():
        retired=db.session.get(MemberClaim,cid)
        assert not retired.is_current and retired.paid_rappen==4200 and retired.refund_due_rappen==4200
        assert len(Lifecycle.pending_balances(ids[1]))==1
        assert any(r['claim'].id==cid for r in ClaimRefundService.available(db.session.get(Member,ids[0])))


def test_recovery_claim_insert_failure_rolls_back_cash_and_retirement(app,client,paid_round):
    ids,aid=activated(app,client,paid_round,'private_club');ensure_account(app,'6100')
    tx=outbound(app,ids,4200)
    with app.app_context():
        Outlay.allocate(tx,Obligation.query.filter_by(event_id=ids[1]).one().id,db.session.get(Member,ids[0]),expected_version=0,amount_rappen=4200)
    tok=reversal_token(app,client,ids,aid);before=state(app,ids);bank=bank_snapshot(app)
    def fail(*args): raise OperationalError('synthetic',{},Exception('PRIVATE-RECOVERY-MARKER'))
    sa_event.listen(MemberClaim,'before_insert',fail)
    try: response=reverse(client,ids,aid,tok)
    finally: sa_event.remove(MemberClaim,'before_insert',fail)
    assert response.status_code==400 and 'PRIVATE-RECOVERY-MARKER' not in response.text
    assert state(app,ids)==before and bank_snapshot(app)==bank
    assert reverse(client,ids,aid,tok).status_code==302


def test_private_credit_change_reopens_hidden_reminder_even_if_nominal_unchanged(app,client,paid_round):
    ids,aid=activated(app,client,paid_round,'private_other')
    with app.app_context():
        claim=MemberClaim.query.filter(MemberClaim.event_id==ids[1],MemberClaim.is_current).first()
        claim.private_reminder_hidden=True;db.session.commit()
        # Exercise the shared copy primitive used by a later G1 activation.
        new=MemberClaim(expected_rappen=claim.expected_rappen,creditor_member_id=claim.creditor_member_id,settlement_credit_rappen=4200)
        PrivateReminderService.copy_for_correction(claim,new)
        assert new.private_reminder_changed and not new.private_reminder_hidden
