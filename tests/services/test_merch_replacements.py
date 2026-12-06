"""Synthetic consent, immutable money evidence and automatic round follow-up."""
import re
from datetime import date
import pytest
from sqlalchemy import event as sa_event
from sqlalchemy.exc import OperationalError
from backend.extensions import db
from backend.models.merch_v2 import (MerchReplacement as Replacement, MerchRound,
    MerchOrderV2, MerchOrderItemV2 as Item, MerchInvoiceLine as Line,
    MerchRoundAction as Action, MerchVariantV2, MerchRoundStatus as Status)
from backend.models.member import Member, Funktion, Role
from backend.models.accounting import MemberClaim, BookingDirection, FiscalYear, FiscalYearStatus, BankTransaction, Account
from backend.services.merch_replacements import MerchReplacementService as Service
from backend.services.merch_lifecycle import MerchLifecycleService as Lifecycle
from backend.services.merch_rounds import MerchRoundError
from backend.services.merch_finance import MerchFinanceService as Finance
from backend.services.payment_allocations import PaymentAllocationService
from backend.services.bank_import import BankImportService
from backend.services.allocation_reversal import AllocationReversalService
from backend.services.billbro_correction import record
from tests.services.test_merch_rounds import seed, login, another as _another
from tests.services.test_merch_finance import setup, invoice, tx, pay, bank, state, credit_token, credit
from tests.services.test_merch_fulfillment import item_ids, move


def another(app, **kwargs):
    mid=_another(app, **kwargs)
    with app.app_context():
        db.session.get(Member,mid).email=f'synthetic-replacement-{mid}@example.test'
        db.session.commit()
    return mid


def path(rid):return f'/merch/rounds/{rid}/replacements'


def preview(app,client,rid,**changes):
    with app.app_context():
        source=Line.query.order_by(Line.id.desc()).first().id
        variant=MerchVariantV2.query.order_by(MerchVariantV2.id).first().id
    data=dict(action='preview',source_line_id=str(source),variant_id=str(variant),old_quantity='1',quantity='1',price='40',reason='Synthetic concrete replacement')
    data.update(changes)
    response=client.post(path(rid),data=data)
    assert response.status_code==200,response.text
    return re.search(r'name="replacement_token" value="([^"]+)"',response.text).group(1)


def offer(app,client,rid,**changes):
    tok=preview(app,client,rid,**changes)
    response=client.post(path(rid),data=dict(replacement_token=tok,confirmed='yes'))
    assert response.status_code==302,response.text
    with app.app_context():return Replacement.query.order_by(Replacement.id.desc()).first().id


def step_token(app,seed,rid,pid,kind,actor=None):
    with app.app_context():
        return Service.token(db.session.get(MerchRound,rid),db.session.get(Member,actor or seed[0]),kind,db.session.get(Replacement,pid))


def step(app,client,seed,rid,pid,kind,**changes):
    data=dict(replacement_token=step_token(app,seed,rid,pid,kind),confirmed='yes')
    if kind=='manage':data.update(reason='Supplier actually agreed',supplier_agreed='yes',supplier_date=date.today().isoformat())
    if kind=='withdraw':data['reason']='Withdraw after clarification'
    data.update(changes)
    response=client.post(path(rid),data=data)
    return response


def replacement_state(app):
    with app.app_context():return [record(p) for p in Replacement.query.order_by(Replacement.id)]


def prepared(app,client,seed):
    rid=setup(app,client,seed);inv=invoice(app,client,rid)
    return rid,inv


def accept_manage(app,client,seed,rid,pid):
    for kind in ('accept','manage'):
        result=step(app,client,seed,rid,pid,kind)
        assert result.status_code==302,result.text


def incoming(app,seed,rid,amount,mode='allocate'):
    tid=tx(app,seed,amount,BookingDirection.IN)
    with app.app_context():
        claim=MemberClaim.query.filter(MemberClaim.merch_v2_order_id.isnot(None)).one()
        actor=db.session.get(Member,seed[0])
        if mode=='allocate':PaymentAllocationService.allocate(tid,expected_version=0,kind='claim',amount_rappen=amount,actor=actor,claim_id=claim.id)
        else:BankImportService.book_transaction(tid,account_id=Account.query.filter_by(code='3400').one().id,booked_by=actor,claim_id=claim.id)
    return tid


def assert_status(app,status):
    with app.app_context():assert MerchRound.query.one().status==status


def finish_goods(app,client,seed,rid):
    for iid in item_ids(app):
        with app.app_context():remaining=db.session.get(Item,iid).quantity-db.session.get(Item,iid).cancelled_quantity
        if remaining:
            move(app,client,seed,rid,iid,'receipt',remaining)
            move(app,client,seed,rid,iid,'handover',remaining)


def test_consent_then_distinct_management_and_finance_preserve_old_positions_cash_and_claim(app,client,seed):
    rid,inv=prepared(app,client,seed)
    incoming(app,seed,rid,3000)
    with app.app_context():
        claim_id=MemberClaim.query.filter(MemberClaim.merch_v2_order_id.isnot(None)).one().id
        original=[record(i) for i in Item.query.order_by(Item.id)]
        original_invoice=record(db.session.get(Line,Line.query.first().id).invoice)
    original_cash=bank(app)
    tok=preview(app,client,rid)
    page=client.post(path(rid),data=dict(replacement_token=tok,confirmed='yes'));assert page.status_code==302,page.text
    assert client.post(path(rid),data=dict(replacement_token=tok,confirmed='yes')).status_code==302
    with app.app_context():pid=Replacement.query.one().id
    page=client.get(path(rid));assert 'CHF 35.00' in page.text and 'CHF 5.00' in page.text and 'Bruttoeingang' in page.text
    # Neither a member's consent nor supplier clarification changes a claim.
    accept_manage(app,client,seed,rid,pid)
    with app.app_context():assert db.session.get(MemberClaim,claim_id).expected_rappen==3000
    assert step(app,client,seed,rid,pid,'apply').status_code==302
    with app.app_context():
        c=db.session.get(MemberClaim,claim_id);o=MerchOrderV2.query.one();p=Replacement.query.one()
        assert (c.expected_rappen,c.paid_rappen,c.open_rappen,c.refund_due_rappen)==(3500,3000,500,0)
        assert (o.gross_amount_rappen,o.subsidy_amount_rappen)==(5500,2000)
        assert Item.query.count()==3 and p.status=='applied'
        for old in original:
            current=record(db.session.get(Item,old['id']));current['cancelled_quantity']=old['cancelled_quantity']
            assert current==old
        assert db.session.get(Item,original[-1]['id']).cancelled_quantity==1
        assert db.session.get(Item,p.replacement_item_id).unit_price_final_rappen==4000
        assert p.replacement_item_id not in [i['id'] for i in original]
        Finance.validate(MerchRound.query.one());Service.validate(MerchRound.query.one())
        invrow=db.session.get(Line,Line.query.first().id).invoice
        assert invrow.original_total_rappen==original_invoice['original_total_rappen']==5000
        assert invrow.total_rappen==1500
    assert bank(app)==original_cash


@pytest.mark.parametrize('price,subsidy,expected',[('1','20',(1600,1600,0,3000)),('0','20',(1500,1500,0,3000)),('70','20',(8500,2000,6500,0))])
def test_cheaper_and_dearer_replacement_no_intermediate_refund_or_duplicate_subsidy(app,client,seed,price,subsidy,expected):
    rid=setup(app,client,seed,subsidy=subsidy);invoice(app,client,rid);incoming(app,seed,rid,3000)
    pid=offer(app,client,rid,price=price);accept_manage(app,client,seed,rid,pid)
    before=bank(app);assert step(app,client,seed,rid,pid,'apply').status_code==302
    with app.app_context():
        o=MerchOrderV2.query.one();c=MemberClaim.query.filter(MemberClaim.merch_v2_order_id.isnot(None)).one()
        assert (o.gross_amount_rappen,o.subsidy_amount_rappen,c.expected_rappen,c.refund_due_rappen)==expected
        if c.refund_due_rappen:assert Finance.refund_approval(c).action=='replacement_apply'
    assert bank(app)==before


def test_zero_claim_becomes_real_debt_without_invented_cash(app,client,seed):
    rid=setup(app,client,seed,prices=('5','10'));invoice(app,client,rid)
    with app.app_context():assert MemberClaim.query.filter(MemberClaim.merch_v2_order_id.isnot(None)).count()==0
    pid=offer(app,client,rid,price='40');accept_manage(app,client,seed,rid,pid)
    assert step(app,client,seed,rid,pid,'apply').status_code==302
    with app.app_context():
        c=MemberClaim.query.filter(MemberClaim.merch_v2_order_id.isnot(None)).one()
        assert (c.expected_rappen,c.paid_rappen)==(2500,0)


@pytest.mark.parametrize('boundary',['payment','goods','catalogue','price','credit','refund'])
def test_changed_evidence_requires_new_offer_and_new_consent(app,client,seed,boundary):
    rid,inv=prepared(app,client,seed)
    if boundary=='refund':incoming(app,seed,rid,3000)
    pid=offer(app,client,rid);accept_manage(app,client,seed,rid,pid)
    tok=step_token(app,seed,rid,pid,'apply')
    if boundary=='payment':incoming(app,seed,rid,100)
    elif boundary=='goods':move(app,client,seed,rid,item_ids(app)[0],'receipt')
    elif boundary in ('catalogue','price'):
        with app.app_context():
            v=MerchVariantV2.query.first()
            if boundary=='catalogue':v.attributes={'label':'Changed execution'}
            else:v.list_price_rappen+=1
            db.session.commit()
    elif boundary=='credit':assert credit(client,rid,credit_token(app,client,rid,inv)).status_code==302
    else:
        assert credit(client,rid,credit_token(app,client,rid,inv)).status_code==302
        with app.app_context():cid=MemberClaim.query.filter(MemberClaim.merch_v2_order_id.isnot(None)).one().id
        pay(app,seed,rid,cid,tx(app,seed,100,BookingDirection.OUT,date(2027,2,1)),100,'member_refund')
    before=state(app),bank(app),replacement_state(app)
    response=client.post(path(rid),data=dict(replacement_token=tok,confirmed='yes'))
    assert response.status_code==400
    assert (state(app),bank(app),replacement_state(app))==before
    assert 'veraltet' in client.get(path(rid)).text
    assert step(app,client,seed,rid,pid,'apply').status_code==400
    assert step(app,client,seed,rid,pid,'withdraw').status_code==302


def test_accept_decline_only_affected_member_even_for_admin_and_no_finance_for_manager(app,client,seed):
    rid,inv=prepared(app,client,seed);pid=offer(app,client,rid)
    other_admin=another(app,role=Role.ADMIN);other_member=another(app)
    for mid in (other_admin,other_member):
        login(client,mid);page=client.get(path(rid))
        assert page.status_code==200
        if mid==other_member:assert 'Synthetic concrete replacement' not in page.text
        with app.app_context():
            with pytest.raises(MerchRoundError,match='betroffene'):Service.token(MerchRound.query.one(),db.session.get(Member,mid),'accept',Replacement.query.one())
    login(client,seed[0]);assert step(app,client,seed,rid,pid,'accept').status_code==302
    marketer=another(app,function=Funktion.MARKETINGCHEF);login(client,marketer)
    with app.app_context():tok=Service.token(MerchRound.query.one(),db.session.get(Member,marketer),'manage',Replacement.query.one())
    assert client.post(path(rid),data=dict(replacement_token=tok,confirmed='yes',reason='Agreed',supplier_agreed='yes',supplier_date=date.today().isoformat())).status_code==302
    with app.app_context():
        with pytest.raises(MerchRoundError,match='Berechtigung'):Service.token(MerchRound.query.one(),db.session.get(Member,marketer),'apply',Replacement.query.one())
    login(client,seed[0]);assert step(app,client,seed,rid,pid,'apply').status_code==302


def test_decline_and_withdraw_do_not_cancel_or_create_any_money(app,client,seed):
    rid,inv=prepared(app,client,seed);pid=offer(app,client,rid);before=bank(app)
    with app.app_context():original=[record(i) for i in Item.query]
    assert step(app,client,seed,rid,pid,'decline').status_code==302
    with app.app_context():assert original==[record(i) for i in Item.query]
    pid=offer(app,client,rid);assert step(app,client,seed,rid,pid,'accept').status_code==302
    assert step(app,client,seed,rid,pid,'withdraw').status_code==302
    assert bank(app)==before
    with app.app_context():assert Item.query.count()==2


@pytest.mark.parametrize('kind',['offer','accept','manage','apply'])
@pytest.mark.parametrize('failure',['history','commit'])
def test_db_failures_rollback_and_reuse_original_signed_form(app,client,seed,monkeypatch,kind,failure):
    rid,inv=prepared(app,client,seed)
    if kind=='offer':tok=preview(app,client,rid)
    else:
        pid=offer(app,client,rid)
        if kind in ('manage','apply'):assert step(app,client,seed,rid,pid,'accept').status_code==302
        if kind=='apply':assert step(app,client,seed,rid,pid,'manage').status_code==302
        tok=step_token(app,seed,rid,pid,kind)
    data=dict(replacement_token=tok,confirmed='yes',reason=' Retry <script> ',supplier_agreed='yes',supplier_date=date.today().isoformat())
    before=state(app),bank(app),replacement_state(app)
    def fail(*args):raise OperationalError('synthetic',{},Exception('PRIVATE-REPLACEMENT-MARKER'))
    if failure=='commit':
        with monkeypatch.context() as patch:
            patch.setattr(db.session,'commit',fail);response=client.post(path(rid),data=data)
    else:
        sa_event.listen(Action,'before_update',fail)
        try:response=client.post(path(rid),data=data)
        finally:sa_event.remove(Action,'before_update',fail)
    assert response.status_code==400 and 'PRIVATE-REPLACEMENT-MARKER' not in response.text
    assert tok in response.text
    assert (state(app),bank(app),replacement_state(app))==before
    assert client.post(path(rid),data=data).status_code==302
    assert client.post(path(rid),data=data).status_code==302
    assert client.post(path(rid),data=dict(data,reason='Different raw input')).status_code==400


@pytest.mark.parametrize('last',['goods','income','legacy_income','supplier_cash','invoice'])
def test_auto_close_all_real_paths_and_reversal_reopens_without_order_phase(app,client,seed,last):
    rid=setup(app,client,seed,prices=('0','0') if last=='invoice' else ('15','35'))
    inv=None if last=='invoice' else invoice(app,client,rid)
    inc=None
    if last not in ('income','legacy_income','invoice'):inc=incoming(app,seed,rid,3000)
    if last not in ('goods',):finish_goods(app,client,seed,rid)
    out=None
    if last not in ('supplier_cash','invoice'):
        out=tx(app,seed,5000,BookingDirection.OUT);pay(app,seed,rid,inv,out,5000)
    assert_status(app,Status.DELIVERED if last!='goods' else Status.ORDERED_AT_SUPPLIER)
    if last=='goods':finish_goods(app,client,seed,rid)
    elif last in ('income','legacy_income'):inc=incoming(app,seed,rid,3000,'allocate' if last=='income' else 'legacy')
    elif last=='supplier_cash':
        out=tx(app,seed,5000,BookingDirection.OUT);pay(app,seed,rid,inv,out,5000)
    else:inv=invoice(app,client,rid)
    assert_status(app,Status.CLOSED)
    with app.app_context():
        closed_at=MerchRound.query.one().closed_at
        before=state(app)
    assert client.get(f'/merch/rounds/{rid}').status_code==200 and state(app)==before
    if inc:
        with app.app_context():AllocationReversalService.reverse(inc,db.session.get(Member,seed[0]),expected_version=1,reason='Actual bank correction')
        assert_status(app,Status.DELIVERED)
        with app.app_context():assert MerchRound.query.one().closed_at==closed_at
        incoming(app,seed,rid,3000);assert_status(app,Status.CLOSED)
    elif last=='invoice':
        # Closed free goods still support documented returns; no automatic OPEN.
        move(app,client,seed,rid,item_ids(app)[0],'member_return')
        assert_status(app,Status.DELIVERED)
    if out:
        with app.app_context():AllocationReversalService.reverse(out,db.session.get(Member,seed[0]),expected_version=db.session.get(BankTransaction,out).allocation_version,reason='Supplier correction')
        assert_status(app,Status.DELIVERED)


@pytest.mark.parametrize('field,value',[('old_quantity','0'),('old_quantity','2'),('quantity','0'),('quantity','1001'),('quantity','1.5'),('price','-1'),('price','NaN'),('price','1.001'),('reason',''),('source_line_id','999999'),('variant_id','999999')])
def test_invalid_offer_is_readonly_and_retains_raw_values(app,client,seed,field,value):
    rid,inv=prepared(app,client,seed)
    with app.app_context():source=Line.query.order_by(Line.id.desc()).first().id;variant=MerchVariantV2.query.first().id
    data=dict(action='preview',source_line_id=source,variant_id=variant,old_quantity='1',quantity='1',price='40',reason='Synthetic reason')
    data[field]=value;before=state(app),bank(app),replacement_state(app)
    response=client.post(path(rid),data=data)
    assert response.status_code==400
    assert (state(app),bank(app),replacement_state(app))==before
    if field not in ('source_line_id','variant_id','reason'):assert f'value="{value}"' in response.text


@pytest.mark.parametrize('boundary',['no_confirm','tamper','expired','generation','foreign_actor','foreign_round','supplier_missing','supplier_date','supplier_reason'])
def test_token_action_and_supplier_boundaries(app,client,seed,monkeypatch,boundary):
    rid,inv=prepared(app,client,seed);pid=offer(app,client,rid)
    if boundary.startswith('supplier_'):
        assert step(app,client,seed,rid,pid,'accept').status_code==302
        tok=step_token(app,seed,rid,pid,'manage')
    else:tok=step_token(app,seed,rid,pid,'accept')
    data=dict(replacement_token=tok,confirmed='yes',supplier_agreed='yes',supplier_date=date.today().isoformat(),reason='Actual supplier clarification')
    post_rid=rid
    if boundary=='no_confirm':data['confirmed']=''
    if boundary=='tamper':data['replacement_token']+='bad'
    if boundary=='expired':
        from itsdangerous import TimestampSigner
        from time import time
        monkeypatch.setattr(TimestampSigner,'get_timestamp',lambda self:int(time())+1900)
    if boundary=='generation':
        with app.app_context():db.session.get(Member,seed[0]).auth_generation='f'*32;db.session.commit()
        login(client,seed[0])
    if boundary=='foreign_actor':login(client,another(app,role=Role.ADMIN))
    if boundary=='foreign_round':
        with app.app_context():
            r=MerchRound(title='Foreign round',status=Status.ORDERED_AT_SUPPLIER,marketing_chief_id=seed[0]);db.session.add(r);db.session.commit();post_rid=r.id
    if boundary=='supplier_missing':data['supplier_agreed']=''
    if boundary=='supplier_date':data['supplier_date']='2000-01-01'
    if boundary=='supplier_reason':data['reason']=''
    before=state(app),bank(app),replacement_state(app)
    response=client.post(path(post_rid),data=data)
    assert response.status_code==400
    assert (state(app),bank(app),replacement_state(app))==before


def test_csrf_replay_rights_and_parallel_offers(app,client,seed):
    rid,inv=prepared(app,client,seed);tok1=preview(app,client,rid);tok2=preview(app,client,rid)
    app.config['WTF_CSRF_ENABLED']=True
    assert client.post(path(rid),data=dict(replacement_token=tok1,confirmed='yes')).status_code==400
    app.config['WTF_CSRF_ENABLED']=False
    assert client.post(path(rid),data=dict(replacement_token=tok1,confirmed='yes')).status_code==302
    assert client.post(path(rid),data=dict(replacement_token=tok2,confirmed='yes')).status_code==400
    with app.app_context():db.session.get(Member,seed[0]).role=Role.MEMBER;db.session.commit()
    login(client,seed[0]);assert client.post(path(rid),data=dict(replacement_token=tok1,confirmed='yes')).status_code==400
    with app.app_context():assert Replacement.query.count()==1


def test_offer_must_wait_for_actual_original_returns_and_history_tampering_blocks(app,client,seed):
    rid,inv=prepared(app,client,seed);iid=item_ids(app)[-1]
    move(app,client,seed,rid,iid,'receipt');move(app,client,seed,rid,iid,'handover')
    with app.app_context():line=Line.query.filter_by(order_item_id=iid).one();variant=MerchVariantV2.query.first().id;lid=line.id
    form=dict(action='preview',source_line_id=lid,variant_id=variant,old_quantity='1',quantity='1',price='40',reason='Actual replacement')
    assert client.post(path(rid),data=form).status_code==400
    move(app,client,seed,rid,iid,'member_return');assert client.post(path(rid),data=form).status_code==400
    move(app,client,seed,rid,iid,'supplier_return');pid=offer(app,client,rid)
    with app.app_context():p=Replacement.query.one();p.proposal_json=dict(p.proposal_json,price=1);db.session.commit()
    assert 'bestätigten Historie' in client.get(path(rid)).text
    before=state(app),bank(app),replacement_state(app)
    assert step(app,client,seed,rid,pid,'accept').status_code==400
    assert (state(app),bank(app),replacement_state(app))==before


@pytest.mark.parametrize('last',['member_refund','supplier_refund'])
def test_round_waits_for_both_independent_refunds_and_reopens_on_each_reversal(app,client,seed,last):
    rid,inv=prepared(app,client,seed)
    pay(app,seed,rid,inv,tx(app,seed,5000,BookingDirection.OUT),5000)
    incoming(app,seed,rid,3000)
    assert credit(client,rid,credit_token(app,client,rid,inv)).status_code==302
    finish_goods(app,client,seed,rid)
    with app.app_context():cid=MemberClaim.query.filter(MemberClaim.merch_v2_order_id.isnot(None)).one().id
    refunds={}
    for kind,source,amount,direction in [('member_refund',cid,3000,BookingDirection.OUT),('supplier_refund',inv,3500,BookingDirection.IN)]:
        refunds[kind]=(source,amount,tx(app,seed,amount,direction,date(2027,1,2)))
    for kind in ('supplier_refund' if last=='member_refund' else 'member_refund',last):
        source,amount,tid=refunds[kind]
        pay(app,seed,rid,source,tid,amount,kind)
        assert_status(app,Status.CLOSED if kind==last else Status.DELIVERED)
    source,amount,tid=refunds[last]
    with app.app_context():AllocationReversalService.reverse(tid,db.session.get(Member,seed[0]),expected_version=1,reason='Actual refund correction')
    assert_status(app,Status.DELIVERED)
    pay(app,seed,rid,source,tid,amount,last);assert_status(app,Status.CLOSED)


@pytest.mark.parametrize('model_name',['item','credit','claim','proposal'])
def test_apply_storage_failures_have_no_half_credit_or_debt(app,client,seed,model_name):
    from backend.models.merch_v2 import MerchInvoiceCredit
    rid,inv=prepared(app,client,seed);pid=offer(app,client,rid);accept_manage(app,client,seed,rid,pid)
    tok=step_token(app,seed,rid,pid,'apply');before=state(app),bank(app),replacement_state(app)
    model,event={'item':(Item,'before_insert'),'credit':(MerchInvoiceCredit,'before_insert'),
        'claim':(MemberClaim,'before_update'),'proposal':(Replacement,'before_update')}[model_name]
    def fail(*args):raise OperationalError('synthetic',{},Exception('PRIVATE-PARTIAL-WRITE'))
    sa_event.listen(model,event,fail)
    try:response=client.post(path(rid),data=dict(replacement_token=tok,confirmed='yes'))
    finally:sa_event.remove(model,event,fail)
    assert response.status_code==400 and tok in response.text and 'PRIVATE-PARTIAL-WRITE' not in response.text
    assert (state(app),bank(app),replacement_state(app))==before
    assert client.post(path(rid),data=dict(replacement_token=tok,confirmed='yes')).status_code==302


def test_pending_offer_blocks_completion_and_withdrawal_allows_auto_close(app,client,seed):
    rid,inv=prepared(app,client,seed);pid=offer(app,client,rid)
    incoming(app,seed,rid,3000)
    pay(app,seed,rid,inv,tx(app,seed,5000,BookingDirection.OUT),5000)
    finish_goods(app,client,seed,rid)
    assert_status(app,Status.DELIVERED)
    assert 'Ersatzangebot' in client.get(f'/merch/rounds/{rid}').text
    assert step(app,client,seed,rid,pid,'withdraw').status_code==302
    assert_status(app,Status.CLOSED)


def test_partial_replacement_quantity_and_repeat_cycle_keep_once_only_subsidy(app,client,seed):
    rid,inv=prepared(app,client,seed)
    pid=offer(app,client,rid,quantity='2',price='30');accept_manage(app,client,seed,rid,pid)
    assert step(app,client,seed,rid,pid,'apply').status_code==302
    with app.app_context():
        new=Replacement.query.one().replacement_item_id
        old=[i.id for i in Item.query if i.id!=new]
    second=invoice(app,client,rid,reference='SYN-REPLACEMENT',quantities={i:0 for i in old})
    pid=offer(app,client,rid,old_quantity='1',quantity='1',price='5');accept_manage(app,client,seed,rid,pid)
    assert step(app,client,seed,rid,pid,'apply').status_code==302
    with app.app_context():
        o=MerchOrderV2.query.one()
        assert (o.gross_amount_rappen,o.subsidy_amount_rappen,o.member_amount_due_rappen)==(5000,2000,3000)
        assert db.session.get(Item,new).cancelled_quantity==1
        assert Item.query.count()==4 and Replacement.query.filter_by(status='applied').count()==2
        Finance.validate(MerchRound.query.one());Service.validate(MerchRound.query.one())


def test_missing_intermediate_consent_is_not_a_management_or_finance_authorization(app,client,seed):
    rid,inv=prepared(app,client,seed);pid=offer(app,client,rid);accept_manage(app,client,seed,rid,pid)
    with app.app_context():
        a=Action.query.filter_by(action='replacement_accept').one();db.session.delete(a);db.session.commit()
    assert 'Zustimmungsverlauf' in client.get(path(rid)).text
    before=state(app),bank(app),replacement_state(app)
    assert step(app,client,seed,rid,pid,'apply').status_code==400
    assert (state(app),bank(app),replacement_state(app))==before


def test_late_completion_history_failure_rolls_back_cash_and_preserves_retry(app,client,seed):
    from backend.models.accounting import BankTransaction
    from tests.services.test_merch_finance import cash_token
    rid,inv=prepared(app,client,seed);incoming(app,seed,rid,3000);finish_goods(app,client,seed,rid)
    tid=tx(app,seed,5000,BookingDirection.OUT);tok=cash_token(app,seed,rid,inv,tid,'supplier_payment')
    before=state(app),bank(app)
    def fail(mapper,connection,target):
        if target.action=='round_complete':raise OperationalError('synthetic',{},Exception('PRIVATE-CLOSE-MARKER'))
    sa_event.listen(Action,'before_insert',fail)
    try:
        with app.app_context():
            with pytest.raises(MerchRoundError):Finance.cash(db.session.get(Member,seed[0]),tok,'supplier_payment',5000)
    finally:sa_event.remove(Action,'before_insert',fail)
    assert (state(app),bank(app))==before
    with app.app_context():Finance.cash(db.session.get(Member,seed[0]),tok,'supplier_payment',5000)
    assert_status(app,Status.CLOSED)
