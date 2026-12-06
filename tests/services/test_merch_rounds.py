"""Round workflow uses documented v2 identities and retains legacy/accounting evidence."""
import re
from datetime import date
import pytest
from sqlalchemy import event as sa_event
from sqlalchemy.exc import OperationalError
from backend.extensions import db
from backend.models.merch_v2 import (MerchRound,MerchRoundItem,MerchOrderV2,MerchOrderItemV2,MerchArticleV2,MerchVariantV2,MerchSupplier,MerchRoundAction,MerchRoundStatus as Status)
from backend.models.accounting import (MemberClaim,FiscalYear,FiscalYearStatus,Account,AccountKind,BankStatementImport,BankTransaction,Booking,BookingDirection)
from backend.models.bank_payment_allocation import BankPaymentAllocation
from backend.models.member import Member,Role,Funktion
from backend.services.merch_rounds import MerchRoundService as Service,MerchRoundError
from backend.services.payment_allocations import PaymentAllocationService
from backend.services.allocation_reversal import AllocationReversalService
from backend.services.billbro_correction import record
from tests.services.test_audit_failure_boundary import seed
from tests.conftest import auth_id


def login(client,mid):
    with client.session_transaction() as s:s['_user_id']=auth_id(client,mid);s['_fresh']=True


def path(rid=0): return f'/merch/rounds/{rid}' if rid else '/merch/rounds/'


def token(client,rid,action):
    page=client.get(path(rid));assert page.status_code==200,page.text
    for body in re.findall(r'<form\b.*?>(.*?)</form>',page.text,re.S):
        if f'name="action" value="{action}"' in body:
            return re.search(r'name="form_token" value="([^"]+)"',body).group(1)
    raise AssertionError('Missing action '+action)


def command(client,rid,action,**data):
    tok=token(client,rid,action)
    return client.post(path(rid),data=dict(action=action,form_token=tok,**data))


def snapshot(app):
    with app.app_context():return {m.__tablename__:[record(r) for r in m.query.order_by(m.id)] for m in (MerchRound,MerchRoundItem,MerchOrderV2,MerchOrderItemV2,MerchArticleV2,MerchVariantV2,MerchSupplier,MerchRoundAction,MemberClaim,FiscalYear,Booking,BankTransaction,BankPaymentAllocation)}


def opened(app,client,seed,subsidy='20'):
    login(client,seed[0])
    for article,label,price in [('Shirt','Navy / M','32'),('Hoodie','Navy / L','60')]:
        assert command(client,0,'catalogue',supplier='Synthetic supplier',article=article,label=label,price=price).status_code==302
    assert command(client,0,'create',title='Synthetic round',subsidy=subsidy).status_code==302
    with app.app_context():rid=MerchRound.query.order_by(MerchRound.id.desc()).first().id;vids=[v.id for v in MerchVariantV2.query.order_by(MerchVariantV2.id)]
    assert command(client,rid,'sortiment',variant_ids=vids).status_code==302
    assert command(client,rid,'open').status_code==302
    return rid


def ordered(app,client,seed,subsidy='20'):
    rid=opened(app,client,seed,subsidy)
    with app.app_context():items=[i.id for i in MerchRoundItem.query.order_by(MerchRoundItem.id)]
    assert command(client,rid,'order',**{f'quantity_{i}':'1' for i in items}).status_code==302
    return rid,items


def price_token(client,rid,items,values=('32','60')):
    data={f'price_{i}':v for i,v in zip(items,values)};data.update(action='pricing_preview',supplier_order_confirmed='yes')
    response=client.post(path(rid),data=data);assert response.status_code==200,response.text
    return re.search(r'name="pricing_token" value="([^"]+)"',response.text).group(1)


def finalize(client,rid,tok):return client.post(path(rid),data=dict(action='prices',pricing_token=tok))


def test_complete_round_exact_subsidy_and_bank_partial_payment(app,client,seed):
    rid,items=ordered(app,client,seed)
    with app.app_context():
        assert MemberClaim.query.count()==0 and MerchOrderV2.query.one().member_amount_due_rappen is None
    assert command(client,rid,'lock').status_code==302
    before=snapshot(app);tok=price_token(client,rid,items)
    assert snapshot(app)==before
    assert finalize(client,rid,tok).status_code==302
    assert finalize(client,rid,tok).status_code==302
    with app.app_context():
        order=MerchOrderV2.query.one();claim=MemberClaim.query.one()
        assert (order.gross_amount_rappen,order.subsidy_amount_rappen,order.member_amount_due_rappen)==(9200,2000,7200)
        assert claim.merch_order_id is None and claim.merch_v2_order_id==order.id and claim.expected_rappen==7200
        assert claim.paid_rappen==0 and MerchRound.query.one().status==Status.ORDERED_AT_SUPPLIER
        db.session.add(Account(code='3400',name='Synthetic merch income',kind=AccountKind.INCOME))
        fy=FiscalYear.query.one();statement=BankStatementImport(fiscal_year_id=fy.id,filename='synthetic',imported_by=seed[0]);db.session.add(statement);db.session.flush()
        tx=BankTransaction(import_id=statement.id,line_key='synthetic-round',booked_date=date(2027,1,2),amount_rappen=4200,direction=BookingDirection.IN,buchungstext='Synthetic round payment')
        db.session.add(tx);db.session.commit();cid,txid=claim.id,tx.id
        row=PaymentAllocationService.allocate(txid,expected_version=0,kind='claim',amount_rappen=4200,actor=db.session.get(Member,seed[0]),claim_id=cid)
        assert row.booking.account.code=='3400' and row.booking.fiscal_year.year==2027
        assert db.session.get(MemberClaim,cid).open_rappen==3000
        assert MerchOrderV2.query.one().paid_at is None
        assert MerchRound.query.one().status==Status.ORDERED_AT_SUPPLIER
        AllocationReversalService.reverse(txid,db.session.get(Member,seed[0]),expected_version=1,reason='Synthetic incoming correction')
        assert db.session.get(MemberClaim,cid).open_rappen==7200
    page=client.get(path(rid));assert page.status_code==200 and 'fester Zuschuss CHF 20.00' in page.text
    assert 'Synthetic round' in client.get(f'/accounting/import/tx/{txid}/allocations').text
    assert f'/merch/rounds/{rid}' in client.get('/dashboard/').text


@pytest.mark.parametrize('prices,expected',[ (('5','10'),(1500,1500,0)),(('0','0'),(0,0,0)),(('32.01','60.02'),(9203,2000,7203)) ])
def test_subsidy_is_capped_once_without_margin(app,client,seed,prices,expected):
    rid,items=ordered(app,client,seed);assert command(client,rid,'lock').status_code==302
    assert finalize(client,rid,price_token(client,rid,items,prices)).status_code==302
    with app.app_context():
        o=MerchOrderV2.query.one();assert (o.gross_amount_rappen,o.subsidy_amount_rappen,o.member_amount_due_rappen)==expected
        assert MemberClaim.query.count()==(1 if expected[2] else 0)
        assert all(i.member_price_rappen==i.effective_supplier_price_rappen for i in MerchRoundItem.query)


def test_cancel_and_reorder_do_not_multiply_subsidy(app,client,seed):
    rid,items=ordered(app,client,seed)
    assert command(client,rid,'cancel').status_code==302
    assert command(client,rid,'lock').status_code==400
    assert command(client,rid,'order',**{f'quantity_{items[0]}':'2'}).status_code==302
    assert command(client,rid,'lock').status_code==302
    assert finalize(client,rid,price_token(client,rid,items)).status_code==302
    with app.app_context():
        assert MerchOrderV2.query.count()==1
        o=MerchOrderV2.query.one();assert (o.gross_amount_rappen,o.subsidy_amount_rappen,o.member_amount_due_rappen)==(6400,2000,4400)


@pytest.mark.parametrize('bad',['-1','NaN','1.001','21474836.48','1e4',''])
def test_bad_prices_are_readonly_and_input_is_retained(app,client,seed,bad):
    rid,items=ordered(app,client,seed);assert command(client,rid,'lock').status_code==302
    before=snapshot(app)
    response=client.post(path(rid),data=dict(action='pricing_preview',supplier_order_confirmed='yes',**{f'price_{items[0]}':bad,f'price_{items[1]}':'60'}))
    assert response.status_code==400 and f'name="price_{items[0]}" inputmode="decimal" required value="{bad}"' in response.text
    assert snapshot(app)==before


@pytest.mark.parametrize('bad',['-1','1.5','NaN','1001',''])
def test_invalid_quantity_or_foreign_variant_leaves_order_unchanged(app,client,seed,bad):
    rid,items=ordered(app,client,seed);before=snapshot(app)
    assert command(client,rid,'order',**{f'quantity_{items[0]}':bad}).status_code==400
    assert snapshot(app)==before


def test_unknown_fields_and_missing_supplier_confirmation_are_blocked(app,client,seed):
    rid,items=ordered(app,client,seed)
    assert command(client,rid,'order',quantity_99999='1').status_code==400
    with app.app_context(): stale_sortiment=Service.token(rid,'sortiment',db.session.get(Member,seed[0]))
    assert client.post(path(rid),data=dict(action='sortiment',form_token=stale_sortiment,variant_ids=['99999'])).status_code==400
    assert command(client,rid,'lock').status_code==302
    before=snapshot(app)
    for extra in ({},{'supplier_order_confirmed':'yes','price_99999':'1'}):
        response=client.post(path(rid),data=dict(action='pricing_preview',**{f'price_{i}':'10' for i in items},**extra));assert response.status_code==400
    assert snapshot(app)==before


@pytest.mark.parametrize('boundary',['round','year','variant','generation','expired','tampered','two_previews'])
def test_pricing_signature_and_staleness(app,client,seed,boundary,monkeypatch):
    rid,items=ordered(app,client,seed);assert command(client,rid,'lock').status_code==302
    tok=price_token(client,rid,items)
    with app.app_context():
        if boundary=='round':MerchRound.query.one().subsidy_per_member_rappen=1000
        if boundary=='year':
            AccountingYear=FiscalYear(year=2026,start_date=date(2026,1,1),end_date=date(2026,12,31),status=FiscalYearStatus.CLOSED);db.session.add(AccountingYear)
        if boundary=='variant':MerchVariantV2.query.first().is_active=False
        if boundary=='generation':db.session.get(Member,seed[0]).auth_generation='a'*32
        db.session.commit()
    if boundary=='generation':login(client,seed[0])
    if boundary=='expired':
        from itsdangerous import TimestampSigner
        from time import time
        monkeypatch.setattr(TimestampSigner,'get_timestamp',lambda self:int(time())+1900)
    if boundary=='tampered':tok+='tampered'
    if boundary=='two_previews': assert finalize(client,rid,price_token(client,rid,items)).status_code==302
    before=snapshot(app);assert finalize(client,rid,tok).status_code==400;assert snapshot(app)==before


@pytest.mark.parametrize('failure',['claim','history','commit'])
def test_finalization_database_failure_rolls_back_and_keeps_preview(app,client,seed,failure,monkeypatch):
    rid,items=ordered(app,client,seed);assert command(client,rid,'lock').status_code==302
    tok=price_token(client,rid,items);before=snapshot(app)
    def fail(*args):raise OperationalError('synthetic',{},Exception('PRIVATE-ROUND-MARKER'))
    if failure=='commit':
        with monkeypatch.context() as patch:
            patch.setattr(db.session,'commit',fail);response=finalize(client,rid,tok)
    else:
        model=MemberClaim if failure=='claim' else MerchRoundAction
        sa_event.listen(model,'before_insert',fail)
        try:response=finalize(client,rid,tok)
        finally:sa_event.remove(model,'before_insert',fail)
    assert response.status_code==400 and 'PRIVATE-ROUND-MARKER' not in response.text
    assert f'name="pricing_token" value="{tok}"' in response.text
    assert snapshot(app)==before
    assert finalize(client,rid,tok).status_code==302


def another(app,role=Role.MEMBER,function=None):
    with app.app_context():
        m=Member(vorname='Other',nachname='Synthetic',email='synthetic-second@example.test',role=role,funktion=function)
        m.set_password('SyntheticRoundPassword-472!');db.session.add(m);db.session.commit();return m.id


def test_member_only_changes_and_sees_own_order_and_finance_cannot_finalize(app,client,seed):
    rid,items=ordered(app,client,seed)
    mid=another(app);login(client,mid)
    assert command(client,rid,'order',member_id=str(seed[0]),**{f'quantity_{items[0]}':'1'}).status_code==302
    page=client.get(path(rid));assert page.status_code==200 and 'Synthetic Original' not in page.text
    with app.app_context():
        assert MerchOrderV2.query.count()==2
        assert len(MerchOrderV2.query.filter_by(member_id=seed[0]).one().order_items)==2
        m=db.session.get(Member,mid);m.funktion=Funktion.SCHATZMEISTER;db.session.commit()
    page=client.get(path(rid));assert 'Synthetic Original' in page.text
    assert client.post(path(rid),data=dict(action='pricing_preview')).status_code==403
    assert client.post(path(),data=dict(action='create',title='No',subsidy='0')).status_code==403
    login(client,seed[0]);assert command(client,rid,'lock').status_code==302
    assert finalize(client,rid,price_token(client,rid,items)).status_code==302
    with app.app_context():
        assert sorted((o.subsidy_amount_rappen,o.member_amount_due_rappen) for o in MerchOrderV2.query)==[(2000,1200),(2000,7200)]


def test_draft_visibility_and_csrf(app,client,seed):
    login(client,seed[0]);assert command(client,0,'create',title='Draft hidden',subsidy='0').status_code==302
    with app.app_context():rid=MerchRound.query.one().id
    mid=another(app);login(client,mid)
    assert client.get(path(rid)).status_code==403
    assert 'Draft hidden' not in client.get(path()).text
    login(client,seed[0]);tok=token(client,0,'create')
    app.config['WTF_CSRF_ENABLED']=True
    before=snapshot(app)
    assert client.post(path(),data=dict(action='create',form_token=tok,title='Forged',subsidy='0')).status_code==400
    assert snapshot(app)==before


@pytest.mark.parametrize('role',['marketing','delegated','reader'])
def test_existing_scope_policy_applies_to_v2(app,client,seed,role):
    mid=another(app,function=Funktion.MARKETINGCHEF if role=='marketing' else Funktion.RECHNUNGSPRUEFER if role=='reader' else None)
    if role=='delegated':
        from backend.models.member_area_grant import MemberAreaGrant
        with app.app_context():
            db.session.add(MemberAreaGrant(member_id=mid,scope='merch_manage',granted_by=seed[0]));db.session.commit()
    login(client,mid)
    response=client.get(path());assert response.status_code==200
    if role=='reader':assert 'name="action" value="create"' not in response.text
    else:assert command(client,0,'create',title='Authorized round',subsidy='0').status_code==302


def test_command_retry_and_other_form_version_are_safe(app,client,seed):
    login(client,seed[0]);tok=token(client,0,'create')
    data=dict(action='create',form_token=tok,title='Same request',subsidy='20')
    assert client.post(path(),data=data).status_code==302
    assert client.post(path(),data=data).status_code==302
    assert client.post(path(),data={**data,'title':'Changed request'}).status_code==400
    with app.app_context():assert MerchRound.query.count()==1
    rid=opened(app,client,seed)
    stale=token(client,rid,'order')
    with app.app_context():item=MerchRoundItem.query.filter_by(round_id=rid).first().id
    assert command(client,rid,'order',**{f'quantity_{item}':'1'}).status_code==302
    before=snapshot(app)
    assert client.post(path(rid),data=dict(action='order',form_token=stale,**{f'quantity_{item}':'2'})).status_code==400
    assert snapshot(app)==before


@pytest.mark.parametrize('action',['create','catalogue','order'])
def test_command_commit_failure_retains_idempotency_token_and_input(app,client,seed,action,monkeypatch):
    login(client,seed[0]);rid=0
    if action=='create':data=dict(title='Original title',subsidy='20')
    elif action=='catalogue':data=dict(article='Original shirt',supplier='Original supplier',label='Navy M',price='32')
    else:
        rid=opened(app,client,seed)
        with app.app_context():item=MerchRoundItem.query.first().id
        data={f'quantity_{item}':'2'}
    tok=token(client,rid,action);before=snapshot(app)
    def fail(*args):raise OperationalError('synthetic',{},Exception('PRIVATE-COMMAND-MARKER'))
    with monkeypatch.context() as patch:
        patch.setattr(db.session,'commit',fail)
        response=client.post(path(rid),data=dict(action=action,form_token=tok,**data))
    assert response.status_code==400 and 'PRIVATE-COMMAND-MARKER' not in response.text
    assert f'name="form_token" value="{tok}"' in response.text
    assert snapshot(app)==before
    assert client.post(path(rid),data=dict(action=action,form_token=tok,**data)).status_code==302
