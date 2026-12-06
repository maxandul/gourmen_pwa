"""Synthetic quantities, physical returns, cash independence and signed retries."""
from datetime import date, timedelta

import pytest
from sqlalchemy import event as sa_event
from sqlalchemy.exc import OperationalError

from backend.extensions import db
from backend.models.merch_v2 import (MerchFulfillmentMovement as Movement, MerchRound,
    MerchRoundAction as Action, MerchOrderV2, MerchOrderItemV2, MerchRoundStatus as Status,
    MerchInvoiceLine as Line)
from backend.models.member import Member, Funktion, Role
from backend.models.accounting import MemberClaim, BookingDirection
from backend.services.merch_fulfillment import MerchFulfillmentService as Goods, MerchFulfillmentError
from backend.services.payment_allocations import PaymentAllocationService
from backend.services.allocation_reversal import AllocationReversalService
from backend.services.billbro_correction import record
from tests.services.test_merch_rounds import seed, ordered, command, price_token, finalize, login, another
from tests.services.test_merch_finance import setup, invoice, tx, pay, credit, credit_token, bank, state


def path(rid):
    return f'/merch/rounds/{rid}/goods'


def item_ids(app):
    with app.app_context():
        return [i.id for i in MerchOrderItemV2.query.order_by(MerchOrderItemV2.id)]


def token(app, seed, rid, item, kind, target=None):
    with app.app_context():
        return Goods.token(db.session.get(MerchRound,rid), db.session.get(Member,seed[0]), kind, item, target)


def data(tok, quantity=1, **kwargs):
    result = dict(goods_token=tok, quantity=str(quantity), occurred_on=date.today().isoformat(),
        reason='Synthetic actual goods record', actual_confirmed='yes')
    result.update(kwargs)
    return result


def move(app,client,seed,rid,item,kind,quantity=1,target=None):
    response=client.post(path(rid),data=data(token(app,seed,rid,item,kind,target),quantity))
    assert response.status_code==302,response.text
    with app.app_context():return Movement.query.order_by(Movement.id.desc()).first().id


def goods_state(app,rid):
    with app.app_context():
        r=db.session.get(MerchRound,rid)
        q,states=Goods.order_states(r,r.orders)
        return r.status,q,states,[record(m) for m in Movement.query.order_by(Movement.id)]


def test_partial_receipt_handover_and_returns_preserve_original_money(app,client,seed):
    rid,round_items=ordered(app,client,seed)
    assert command(client,rid,'order',**{f'quantity_{round_items[0]}':'3'}).status_code==302
    assert command(client,rid,'lock').status_code==302
    assert finalize(client,rid,price_token(client,rid,round_items)).status_code==302
    iid=item_ids(app)[0]
    with app.app_context():
        original=[record(o) for o in MerchOrderV2.query], [record(c) for c in MemberClaim.query]
    cash_before=bank(app)
    move(app,client,seed,rid,iid,'receipt',2)
    move(app,client,seed,rid,iid,'handover',1)
    status,q,states,_=goods_state(app,rid)
    assert status==Status.ORDERED_AT_SUPPLIER
    assert (q[iid]['received'],q[iid]['handed'],q[iid]['awaiting_delivery'],q[iid]['available'])==(2,1,1,1)
    assert not next(iter(states.values()))['complete']
    move(app,client,seed,rid,iid,'member_return')
    move(app,client,seed,rid,iid,'supplier_return')
    move(app,client,seed,rid,iid,'receipt',2)
    status,q,_,_=goods_state(app,rid)
    assert status==Status.DELIVERED and q[iid]['received']==3
    move(app,client,seed,rid,iid,'handover',3)
    page=client.get(f'/merch/rounds/{rid}')
    assert 'Übergabe vollständig' in page.text and 'Zahlung / Rückzahlung offen' in page.text
    assert 'Bestellung erfüllt' not in page.text and 'Übergabe offen 0' in page.text
    assert bank(app)==cash_before
    with app.app_context():
        assert original==([record(o) for o in MerchOrderV2.query],[record(c) for c in MemberClaim.query])
        assert MerchOrderItemV2.query.one().quantity==3


def test_payment_and_reversal_change_current_completion_without_fictitious_handover(app,client,seed):
    rid=setup(app,client,seed)
    incoming=tx(app,seed,3000,BookingDirection.IN)
    with app.app_context():
        cid=MemberClaim.query.filter(MemberClaim.merch_v2_order_id.isnot(None)).one().id
        PaymentAllocationService.allocate(incoming,expected_version=0,kind='claim',amount_rappen=3000,
            actor=db.session.get(Member,seed[0]),claim_id=cid)
    page=client.get(f'/merch/rounds/{rid}')
    assert 'Zahlung ausgeglichen' in page.text and 'Übergabe offen' in page.text
    assert 'Bestellung erfüllt' not in page.text
    for iid in item_ids(app):
        move(app,client,seed,rid,iid,'receipt')
        move(app,client,seed,rid,iid,'handover')
    assert 'Bestellung erfüllt' in client.get(f'/merch/rounds/{rid}').text
    with app.app_context():
        assert MerchRound.query.one().status==Status.DELIVERED
        AllocationReversalService.reverse(incoming,db.session.get(Member,seed[0]),expected_version=1,reason='Synthetic reversal')
    page=client.get(f'/merch/rounds/{rid}')
    assert 'Übergabe vollständig' in page.text and 'Zahlung / Rückzahlung offen' in page.text
    assert 'Bestellung erfüllt' not in page.text


def test_free_goods_still_need_physical_handover(app,client,seed):
    rid=setup(app,client,seed,prices=('0','0'))
    assert 'Bestellung erfüllt' not in client.get(f'/merch/rounds/{rid}').text
    for iid in item_ids(app):
        move(app,client,seed,rid,iid,'receipt')
        move(app,client,seed,rid,iid,'handover')
    assert 'Bestellung erfüllt' in client.get(f'/merch/rounds/{rid}').text
    with app.app_context():
        assert MemberClaim.query.filter(MemberClaim.merch_v2_order_id.isnot(None)).count()==0
        assert MerchRound.query.one().status!=Status.CLOSED


def test_cancelled_goods_need_no_handover_but_actual_member_refund_stays_open(app,client,seed):
    rid=setup(app,client,seed);inv=invoice(app,client,rid)
    incoming=tx(app,seed,3000,BookingDirection.IN)
    with app.app_context():
        cid=MemberClaim.query.filter(MemberClaim.merch_v2_order_id.isnot(None)).one().id
        PaymentAllocationService.allocate(incoming,expected_version=0,kind='claim',amount_rappen=3000,
            actor=db.session.get(Member,seed[0]),claim_id=cid)
    assert credit(client,rid,credit_token(app,client,rid,inv)).status_code==302
    iid=item_ids(app)[0]
    move(app,client,seed,rid,iid,'receipt');move(app,client,seed,rid,iid,'handover')
    page=client.get(f'/merch/rounds/{rid}')
    assert 'Übergabe vollständig' in page.text and 'Rückzahlung offen CHF 30.00' in page.text
    assert 'Bestellung erfüllt' not in page.text
    outgoing=tx(app,seed,3000,BookingDirection.OUT,date(2026,12,2))
    pay(app,seed,rid,cid,outgoing,3000,'member_refund')
    assert 'Bestellung erfüllt' in client.get(f'/merch/rounds/{rid}').text
    with app.app_context():
        assert Movement.query.count()==2 and MemberClaim.query.filter_by(id=cid).one().paid_rappen==3000
        assert MerchRound.query.one().status!=Status.CLOSED
        AllocationReversalService.reverse(outgoing,db.session.get(Member,seed[0]),expected_version=1,reason='Synthetic refund reversal')
    assert 'Bestellung erfüllt' not in client.get(f'/merch/rounds/{rid}').text


def test_received_and_handed_goods_need_actual_returns_before_credit(app,client,seed):
    rid=setup(app,client,seed);inv=invoice(app,client,rid);iid=item_ids(app)[-1]
    with app.app_context():line=Line.query.filter_by(order_item_id=iid).one().id
    move(app,client,seed,rid,iid,'receipt');move(app,client,seed,rid,iid,'handover')
    proposal=dict(action='credit_preview',invoice_id=inv,supplier_agreed='yes',reason='Agreed return',
        credit_date='2027-01-01',**{f'credit_qty_{line}':'1'})
    response=client.post(f'/merch/rounds/{rid}/finance',data=proposal)
    assert response.status_code==400 and 'retournieren' in response.text
    move(app,client,seed,rid,iid,'member_return')
    assert client.post(f'/merch/rounds/{rid}/finance',data=proposal).status_code==400
    move(app,client,seed,rid,iid,'supplier_return')
    assert credit(client,rid,credit_token(app,client,rid,inv,{line:1})).status_code==302
    q=goods_state(app,rid)[1][iid]
    assert (q['remaining'],q['received'],q['handed'])==(0,0,0)
    response=client.post(path(rid),data=data(token(app,seed,rid,iid,'receipt')))
    assert response.status_code==400


def test_void_retains_history_and_cannot_orphan_handover_or_reuse_old_finance(app,client,seed):
    rid=setup(app,client,seed);inv=invoice(app,client,rid);iid=item_ids(app)[0]
    old_credit=credit_token(app,client,rid,inv)
    received=move(app,client,seed,rid,iid,'receipt')
    handed=move(app,client,seed,rid,iid,'handover')
    before=goods_state(app,rid)
    invalid=token(app,seed,rid,iid,'void',received)
    assert client.post(path(rid),data=data(invalid,0)).status_code==400
    assert goods_state(app,rid)==before
    move(app,client,seed,rid,iid,'void',0,handed)
    move(app,client,seed,rid,iid,'void',0,received)
    assert goods_state(app,rid)[1][iid]['received']==0
    assert credit(client,rid,old_credit).status_code==400
    page=client.get(path(rid));assert page.text.count('korrigiert, nicht mehr mengenwirksam')==2
    with app.app_context():assert Movement.query.count()==4
    assert client.post(path(rid),data=data(token(app,seed,rid,iid,'void',received),0)).status_code==400


@pytest.mark.parametrize('boundary',['zero','negative','decimal','too_many','no_confirm','no_reason','future','early','handover','member_return','supplier_return'])
def test_invalid_physical_input_is_atomic_and_retains_valid_original_form(app,client,seed,boundary):
    rid=setup(app,client,seed);iid=item_ids(app)[0]
    kind=boundary if boundary in ('handover','member_return','supplier_return') else 'receipt'
    tok=token(app,seed,rid,iid,kind);form=data(tok)
    changes={'zero':dict(quantity='0'),'negative':dict(quantity='-1'),'decimal':dict(quantity='1.5'),
        'too_many':dict(quantity='2'),'no_confirm':dict(actual_confirmed=''), 'no_reason':dict(reason=''),
        'future':dict(occurred_on=(date.today()+timedelta(days=1)).isoformat()),'early':dict(occurred_on='2000-01-01')}
    form.update(changes.get(boundary,{}));before=state(app),bank(app),goods_state(app,rid)
    response=client.post(path(rid),data=form)
    assert response.status_code==400,response.text
    assert (state(app),bank(app),goods_state(app,rid))==before
    if kind=='receipt':assert tok in response.text
    if boundary=='decimal':assert 'value="1.5"' in response.text


@pytest.mark.parametrize('failure',['movement','history','commit'])
def test_db_failure_rolls_back_with_original_retry_token_and_no_secret_echo(app,client,seed,monkeypatch,failure):
    rid=setup(app,client,seed);iid=item_ids(app)[0];tok=token(app,seed,rid,iid,'receipt')
    form=data(tok,reason='Original <script> record')
    before=state(app),bank(app),goods_state(app,rid)
    def fail(*args):raise OperationalError('synthetic',{},Exception('PRIVATE-GOODS-MARKER'))
    if failure=='commit':
        with monkeypatch.context() as patch:
            patch.setattr(db.session,'commit',fail);response=client.post(path(rid),data=form)
    else:
        model,event=(Movement,'before_insert') if failure=='movement' else (Action,'before_update')
        sa_event.listen(model,event,fail)
        try:response=client.post(path(rid),data=form)
        finally:sa_event.remove(model,event,fail)
    assert response.status_code==400 and 'PRIVATE-GOODS-MARKER' not in response.text
    assert tok in response.text and 'Original &lt;script&gt; record' in response.text
    assert (state(app),bank(app),goods_state(app,rid))==before
    assert client.post(path(rid),data=form).status_code==302
    assert client.post(path(rid),data=form).status_code==302
    with app.app_context():assert Movement.query.count()==1
    altered=dict(form,quantity='2')
    assert client.post(path(rid),data=altered).status_code==400


@pytest.mark.parametrize('boundary',['tamper','expired','generation','other_manager','stale','foreign_item','foreign_round','closed','cancelled'])
def test_signed_boundaries_and_current_status(app,client,seed,monkeypatch,boundary):
    rid=setup(app,client,seed);iid=item_ids(app)[0]
    tok=token(app,seed,rid,iid if boundary!='foreign_item' else 999999,'receipt')
    post_rid=rid
    if boundary=='tamper':tok+='bad'
    if boundary=='expired':
        from itsdangerous import TimestampSigner
        from time import time
        monkeypatch.setattr(TimestampSigner,'get_timestamp',lambda self:int(time())+1900)
    if boundary=='generation':
        with app.app_context():db.session.get(Member,seed[0]).auth_generation='c'*32;db.session.commit()
        login(client,seed[0])
    if boundary=='other_manager':login(client,another(app,function=Funktion.MARKETINGCHEF))
    if boundary=='stale':move(app,client,seed,rid,item_ids(app)[-1],'receipt')
    if boundary in ('closed','cancelled'):
        with app.app_context():MerchRound.query.one().status=Status.CLOSED if boundary=='closed' else Status.CANCELLED;db.session.commit()
    if boundary=='foreign_round':
        with app.app_context():
            other=MerchRound(title='Other round',status=Status.ORDERED_AT_SUPPLIER,marketing_chief_id=seed[0]);db.session.add(other);db.session.commit();post_rid=other.id
    before=state(app),bank(app)
    response=client.post(path(post_rid),data=data(tok))
    assert response.status_code==(403 if boundary=='cancelled' else 400),response.text
    assert (state(app),bank(app))==before


@pytest.mark.parametrize('function',[None,Funktion.RECHNUNGSPRUEFER,Funktion.SCHATZMEISTER])
def test_finance_and_members_cannot_manage_goods_and_direct_service_rechecks(app,client,seed,function):
    rid=setup(app,client,seed);iid=item_ids(app)[0];tok=token(app,seed,rid,iid,'receipt')
    member=another(app,function=function);login(client,member)
    assert client.get(path(rid)).status_code==403
    assert client.post(path(rid),data=data(tok)).status_code==403
    with app.app_context():
        with pytest.raises(MerchFulfillmentError,match='Berechtigung'):Goods.move(db.session.get(Member,member),tok,data(tok))
    page=client.get(f'/merch/rounds/{rid}')
    if function is None:
        assert 'Synthetic Original' not in page.text and 'Wareneingang, Teilübergaben' not in page.text


def test_member_sees_only_own_actual_partial_quantities(app,client,seed):
    rid,round_items=ordered(app,client,seed)
    member=another(app);login(client,member)
    assert command(client,rid,'order',**{f'quantity_{round_items[0]}':'2'}).status_code==302
    login(client,seed[0]);assert command(client,rid,'lock').status_code==302
    assert finalize(client,rid,price_token(client,rid,round_items)).status_code==302
    with app.app_context():
        own=MerchOrderV2.query.filter_by(member_id=member).one().order_items[0].id
        other=MerchOrderV2.query.filter_by(member_id=seed[0]).one().order_items[0].id
    move(app,client,seed,rid,other,'receipt')
    login(client,member);page=client.get(f'/merch/rounds/{rid}')
    assert 'Synthetic Original' not in page.text and 'erhalten 0' in page.text and 'Übergabe offen 2' in page.text
    login(client,seed[0]);move(app,client,seed,rid,own,'receipt',2);move(app,client,seed,rid,own,'handover')
    login(client,member);page=client.get(f'/merch/rounds/{rid}')
    assert 'Synthetic Original' not in page.text and 'erhalten 2' in page.text and 'übergeben 1' in page.text
    assert 'Wareneingang, Teilübergaben' not in page.text


def test_permission_is_rechecked_before_successful_request_replay(app,client,seed):
    rid=setup(app,client,seed);iid=item_ids(app)[0];tok=token(app,seed,rid,iid,'receipt')
    form=data(tok);assert client.post(path(rid),data=form).status_code==302
    with app.app_context():db.session.get(Member,seed[0]).role=Role.MEMBER;db.session.commit()
    login(client,seed[0]);assert client.post(path(rid),data=form).status_code==403
    with app.app_context():
        with pytest.raises(MerchFulfillmentError,match='Berechtigung'):Goods.move(db.session.get(Member,seed[0]),tok,form)
        assert Movement.query.count()==1


def test_csrf_bank_staleness_and_journal_tampering_fail_closed(app,client,seed):
    rid=setup(app,client,seed);inv=invoice(app,client,rid);iid=item_ids(app)[0]
    tok=token(app,seed,rid,iid,'receipt')
    app.config['WTF_CSRF_ENABLED']=True
    assert client.post(path(rid),data=data(tok)).status_code==400
    app.config['WTF_CSRF_ENABLED']=False
    out=tx(app,seed,5000,BookingDirection.OUT);pay(app,seed,rid,inv,out,5000)
    assert client.post(path(rid),data=data(tok)).status_code==400
    mid=move(app,client,seed,rid,iid,'receipt')
    with app.app_context():db.session.get(Movement,mid).reason='Changed outside journal';db.session.commit()
    page=client.get(path(rid))
    assert page.status_code==400 and 'bestätigten Historie' in page.text and 'goods_token' not in page.text
    assert 'Bestellung erfüllt' not in client.get(f'/merch/rounds/{rid}').text


def test_missing_journal_row_is_detected_even_when_net_quantities_look_possible(app,client,seed):
    rid=setup(app,client,seed);iid=item_ids(app)[0]
    mid=move(app,client,seed,rid,iid,'receipt')
    with app.app_context():
        db.session.delete(db.session.get(Movement,mid));db.session.commit()
    page=client.get(path(rid))
    assert page.status_code==400 and 'unvollständig' in page.text


@pytest.mark.parametrize('field',['paid_rappen','expected_rappen'])
def test_inconsistent_claim_never_displays_false_completion(app,client,seed,field):
    rid=setup(app,client,seed)
    for iid in item_ids(app):
        move(app,client,seed,rid,iid,'receipt');move(app,client,seed,rid,iid,'handover')
    with app.app_context():
        c=MemberClaim.query.filter(MemberClaim.merch_v2_order_id.isnot(None)).one()
        setattr(c,field,3000 if field=='paid_rappen' else 0);db.session.commit()
    page=client.get(f'/merch/rounds/{rid}')
    assert 'Bestellung erfüllt' not in page.text and 'zuerst klären' in page.text


def test_round_delivery_status_steps_back_after_real_return_and_preserves_first_date(app,client,seed):
    rid=setup(app,client,seed)
    for iid in item_ids(app):move(app,client,seed,rid,iid,'receipt')
    with app.app_context():first_date=MerchRound.query.one().delivered_at
    move(app,client,seed,rid,iid,'supplier_return')
    with app.app_context():
        r=MerchRound.query.one()
        assert r.status==Status.ORDERED_AT_SUPPLIER and r.delivered_at==first_date
    move(app,client,seed,rid,iid,'receipt')
    with app.app_context():assert MerchRound.query.one().delivered_at==first_date
