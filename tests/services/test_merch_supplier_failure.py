"""Atomic multi-invoice supplier failure, independent cash and current evidence."""
import re
from datetime import date
import pytest
from sqlalchemy import event as sa_event
from sqlalchemy.exc import OperationalError
from backend.extensions import db
from backend.models.merch_v2 import (MerchRound,MerchInvoiceLine as Line,MerchInvoiceCredit as Credit,
    MerchRoundAction as Action,MerchOrderV2,MerchOrderItemV2 as Item,MerchRoundStatus as Status,
    MerchSupplier,MerchRoundSupplierInvoice as Invoice)
from backend.models.member import Member, Funktion
from backend.models.accounting import MemberClaim,BookingDirection
from backend.services.merch_supplier_failure import MerchSupplierFailureService as Service
from backend.services.merch_finance import MerchFinanceService as Finance
from backend.services.merch_rounds import MerchRoundError
from backend.services.billbro_correction import record
from tests.services.test_merch_rounds import seed,login,another
from tests.services.test_merch_finance import setup,invoice,tx,pay,bank,state
from tests.services.test_merch_fulfillment import item_ids,move
from tests.services.test_merch_replacements import incoming,offer,assert_status


def path(rid):return f'/merch/rounds/{rid}/supplier-failure'


def preview(app,client,rid,**changes):
    with app.app_context():supplier=Line.query.first().invoice.supplier_id
    form=dict(action='preview',supplier_id=supplier,reason='Confirmed full supplier failure',
        supplier_agreed='yes',credit_date=date.today().isoformat())
    form.update(changes)
    response=client.post(path(rid),data=form)
    assert response.status_code==200,response.text
    return re.search(r'name="failure_token" value="([^"]+)"',response.text).group(1)


def confirm(client,rid,tok):
    return client.post(path(rid),data=dict(action='confirm',failure_token=tok,confirmed='yes'))


def two_invoices(app,client,seed):
    rid=setup(app,client,seed);a,b=item_ids(app)
    first=invoice(app,client,rid,quantities={a:1,b:0})
    second=invoice(app,client,rid,reference='SYN-SECOND',quantities={a:0,b:1})
    return rid,first,second


def test_multi_invoice_failure_preserves_originals_and_cash_until_both_refunds(app,client,seed):
    rid,first,second=two_invoices(app,client,seed)
    incoming(app,seed,rid,3000)
    pay(app,seed,rid,first,tx(app,seed,1500,BookingDirection.OUT),1500)
    pay(app,seed,rid,second,tx(app,seed,3500,BookingDirection.OUT),3500)
    before=bank(app)
    with app.app_context():
        originals=[record(i) for i in Item.query]
        cid=MemberClaim.query.filter(MemberClaim.merch_v2_order_id.isnot(None)).one().id
    tok=preview(app,client,rid)
    assert confirm(client,rid,tok).status_code==302
    assert confirm(client,rid,tok).status_code==302
    with app.app_context():
        c=db.session.get(MemberClaim,cid);o=MerchOrderV2.query.one()
        assert (c.expected_rappen,c.paid_rappen,c.refund_due_rappen)==(0,3000,3000)
        assert (o.gross_amount_rappen,o.subsidy_amount_rappen)==(0,0)
        assert Credit.query.count()==2 and Action.query.filter_by(action='supplier_failure').count()==1
        for row in originals:
            current=record(db.session.get(Item,row['id']));current['cancelled_quantity']=row['cancelled_quantity'];assert current==row
        Finance.validate(MerchRound.query.one())
    assert bank(app)==before
    assert_status(app,Status.ORDERED_AT_SUPPLIER)
    pay(app,seed,rid,cid,tx(app,seed,3000,BookingDirection.OUT,date(2027,1,1)),3000,'member_refund')
    for iid,amount in ((first,1500),(second,3500)):
        pay(app,seed,rid,iid,tx(app,seed,amount,BookingDirection.IN,date(2027,1,1)),amount,'supplier_refund')
    assert_status(app,Status.CLOSED)


def test_unpaid_full_failure_needs_no_fictitious_goods_or_cash(app,client,seed):
    rid,first,second=two_invoices(app,client,seed)
    tok=preview(app,client,rid);assert confirm(client,rid,tok).status_code==302
    assert_status(app,Status.CLOSED)
    with app.app_context():assert all(i.cancelled_quantity==i.quantity for i in Item.query)
    assert all(not rows for rows in bank(app).values())


@pytest.mark.parametrize('failure',['second_credit','claim','history','commit'])
def test_second_invoice_or_late_failure_never_leaves_partial_cancellation(app,client,seed,monkeypatch,failure):
    rid,first,second=two_invoices(app,client,seed);tok=preview(app,client,rid);before=state(app),bank(app)
    calls=[]
    def fail(*args):
        calls.append(1)
        if failure!='second_credit' or len(calls)==2:raise OperationalError('synthetic',{},Exception('PRIVATE-FAILURE-MARKER'))
    if failure=='commit':
        with monkeypatch.context() as patch:
            patch.setattr(db.session,'commit',fail);response=confirm(client,rid,tok)
    else:
        model,event={'second_credit':(Credit,'before_insert'),'claim':(MemberClaim,'before_update'),'history':(Action,'before_update')}[failure]
        sa_event.listen(model,event,fail)
        try:response=confirm(client,rid,tok)
        finally:sa_event.remove(model,event,fail)
    assert response.status_code==400 and tok in response.text and 'PRIVATE-FAILURE-MARKER' not in response.text
    assert (state(app),bank(app))==before
    assert confirm(client,rid,tok).status_code==302


@pytest.mark.parametrize('boundary',['goods','payment','pending_offer','missing_invoice','missing_agreement','bad_date','no_reason','tamper','expired'])
def test_stale_or_unresolved_failure_has_no_side_effects(app,client,seed,monkeypatch,boundary):
    rid=setup(app,client,seed);a,b=item_ids(app)
    invoice(app,client,rid,quantities={a:1,b:0} if boundary=='missing_invoice' else None)
    if boundary in ('goods','payment','tamper','expired'):
        tok=preview(app,client,rid)
        if boundary=='goods':move(app,client,seed,rid,a,'receipt')
        if boundary=='payment':incoming(app,seed,rid,100)
        if boundary=='tamper':tok+='bad'
        if boundary=='expired':
            from itsdangerous import TimestampSigner
            from time import time
            monkeypatch.setattr(TimestampSigner,'get_timestamp',lambda self:int(time())+1900)
        before=state(app),bank(app);response=confirm(client,rid,tok)
    else:
        if boundary=='pending_offer':offer(app,client,rid)
        with app.app_context():sid=Line.query.first().invoice.supplier_id
        form=dict(action='preview',supplier_id=sid,supplier_agreed='yes',credit_date=date.today().isoformat(),reason='Agreed failure')
        if boundary=='missing_agreement':form['supplier_agreed']=''
        if boundary=='bad_date':form['credit_date']='2000-01-01'
        if boundary=='no_reason':form['reason']=''
        before=state(app),bank(app);response=client.post(path(rid),data=form)
    assert response.status_code==400
    assert (state(app),bank(app))==before


@pytest.mark.parametrize('function',[None,Funktion.MARKETINGCHEF,Funktion.RECHNUNGSPRUEFER])
def test_only_finance_writes_and_rechecks_replay(app,client,seed,function):
    rid,first,second=two_invoices(app,client,seed);tok=preview(app,client,rid)
    mid=another(app,function=function);login(client,mid)
    assert client.get(path(rid)).status_code==403
    assert confirm(client,rid,tok).status_code==403
    with app.app_context():
        with pytest.raises(MerchRoundError,match='Berechtigung'):Service.confirm(db.session.get(Member,mid),tok)


def test_foreign_supplier_is_untouched_and_single_subsidy_redistributed(app,client,seed):
    rid=setup(app,client,seed);a,b=item_ids(app)
    with app.app_context():
        supplier=MerchSupplier(name='Other synthetic supplier');db.session.add(supplier);db.session.flush()
        db.session.get(Item,b).round_item.variant.article.supplier_id=supplier.id;db.session.commit()
    inv=invoice(app,client,rid,quantities={a:1,b:0})
    assert confirm(client,rid,preview(app,client,rid)).status_code==302
    with app.app_context():
        assert db.session.get(Item,a).cancelled_quantity==1 and db.session.get(Item,b).cancelled_quantity==0
        o=MerchOrderV2.query.one();assert (o.gross_amount_rappen,o.subsidy_amount_rappen,o.member_amount_due_rappen)==(3500,2000,1500)
        Finance.validate(MerchRound.query.one())


def test_two_members_are_shown_before_atomic_cancellation_and_keep_separate_refunds(app,client,seed):
    from tests.services.test_merch_rounds import ordered,command,price_token,finalize
    from backend.models.accounting import Account,AccountKind
    from backend.services.payment_allocations import PaymentAllocationService
    rid,round_items=ordered(app,client,seed)
    mid=another(app);login(client,mid)
    assert command(client,rid,'order',**{f'quantity_{i}':'1' for i in round_items}).status_code==302
    login(client,seed[0]);assert command(client,rid,'lock').status_code==302
    assert finalize(client,rid,price_token(client,rid,round_items,('15','35'))).status_code==302
    with app.app_context():
        db.session.add(Account(code='3400',name='Synthetic merch income',kind=AccountKind.INCOME));db.session.commit()
        claims=[c.id for c in MemberClaim.query.filter(MemberClaim.merch_v2_order_id.isnot(None)).order_by(MemberClaim.id)]
    invoice(app,client,rid)
    for cid,amount in zip(claims,(3000,1000)):
        tid=tx(app,seed,amount,BookingDirection.IN)
        with app.app_context():PaymentAllocationService.allocate(tid,expected_version=0,kind='claim',amount_rappen=amount,actor=db.session.get(Member,seed[0]),claim_id=cid)
    before=bank(app);tok=preview(app,client,rid)
    with app.app_context():
        signed=Service.decode(db.session.get(Member,seed[0]),tok)
        view=Service.projection(MerchRound.query.one(),signed['proposal']['supplier'])
        assert len(view['members'])==2 and sorted(r['refund'] for r in view['members'])==[1000,3000]
    assert confirm(client,rid,tok).status_code==302
    assert bank(app)==before
    with app.app_context():assert sorted(db.session.get(MemberClaim,c).refund_due_rappen for c in claims)==[1000,3000]


def test_returns_checked_across_multiple_invoices_of_one_item_not_one_invoice_at_a_time(app,client,seed):
    from tests.services.test_merch_rounds import ordered,command,price_token,finalize
    rid,round_items=ordered(app,client,seed)
    assert command(client,rid,'order',**{f'quantity_{round_items[0]}':'2',f'quantity_{round_items[1]}':'0'}).status_code==302
    assert command(client,rid,'lock').status_code==302
    assert finalize(client,rid,price_token(client,rid,round_items,('15','35'))).status_code==302
    iid=item_ids(app)[0]
    invoice(app,client,rid,quantities={iid:1});invoice(app,client,rid,reference='SYN-SECOND',quantities={iid:1})
    move(app,client,seed,rid,iid,'receipt',1)
    with app.app_context():supplier=Line.query.first().invoice.supplier_id
    response=client.post(path(rid),data=dict(action='preview',supplier_id=supplier,supplier_agreed='yes',credit_date=date.today().isoformat(),reason='Actual failure'))
    assert response.status_code==400 and 'retournieren' in response.text
    move(app,client,seed,rid,iid,'supplier_return',1)
    assert confirm(client,rid,preview(app,client,rid)).status_code==302
    assert_status(app,Status.CLOSED)


def test_csrf_confirmation_and_revoked_finance_precede_replay(app,client,seed):
    from backend.models.member import Role
    rid,first,second=two_invoices(app,client,seed);tok=preview(app,client,rid)
    assert client.post(path(rid),data=dict(action='confirm',failure_token=tok)).status_code==400
    app.config['WTF_CSRF_ENABLED']=True
    assert confirm(client,rid,tok).status_code==400
    app.config['WTF_CSRF_ENABLED']=False
    assert confirm(client,rid,tok).status_code==302
    with app.app_context():db.session.get(Member,seed[0]).role=Role.MEMBER;db.session.commit()
    login(client,seed[0]);assert confirm(client,rid,tok).status_code==403
