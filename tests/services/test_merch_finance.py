"""Actual expense splits, independent refunds, commercial credits and preserved years."""
from tests.accounting_index_helpers import assert_index_claim_balances_match
import re
from datetime import date
import pytest
from sqlalchemy import event as sa_event
from sqlalchemy.exc import OperationalError
from backend.extensions import db
from backend.models.merch_v2 import (MerchRound,MerchOrderV2,MerchOrderItemV2,MerchRoundSupplierInvoice as Invoice,MerchInvoiceLine as Line,MerchInvoiceCredit as Credit,MerchFinanceAllocation as Link,MerchRoundAction as Action)
from backend.models.accounting import (MemberClaim,Account,AccountKind,FiscalYear,FiscalYearStatus,BankStatementImport,BankTransaction,Booking,BookingDirection)
from backend.models.bank_payment_allocation import BankPaymentAllocation
from backend.models.member import Member,Role,Funktion
from backend.services.merch_finance import MerchFinanceService as Service,MerchFinanceError
from backend.services.accounting import AccountingService,AccountingValidationError
from backend.services.payment_allocations import PaymentAllocationService
from backend.services.allocation_reversal import AllocationReversalService
from backend.services.billbro_correction import record
from tests.services.test_merch_rounds import seed,ordered,command,price_token,finalize,login,another


def url(rid):return f'/merch/rounds/{rid}/finance'


def setup(app,client,seed,prices=('15','35'),subsidy='20'):
    rid,items=ordered(app,client,seed,subsidy)
    assert command(client,rid,'lock').status_code==302
    assert finalize(client,rid,price_token(client,rid,items,prices)).status_code==302
    with app.app_context():
        for code in ['3400','6650','6660','3620','6710']:
            db.session.add(Account(code=code,name='Synthetic '+code,kind=AccountKind.INCOME if code in ('3400','3620') else AccountKind.EXPENSE))
        db.session.commit()
    return rid


def invoice(app,client,rid,reference='SYN-1',quantities=None):
    page=client.get(url(rid));assert page.status_code==200,page.text
    tok=re.search(r'name="finance_token" value="([^"]+)"',page.text).group(1)
    with app.app_context():
        lines=MerchOrderItemV2.query.join(MerchOrderV2).filter(MerchOrderV2.round_id==rid).order_by(MerchOrderItemV2.id).all()
        supplier=lines[0].round_item.variant.article.supplier_id
        data={f'invoice_qty_{i.id}':str((quantities or {}).get(i.id,i.quantity)) for i in lines}
    data.update(action='invoice',finance_token=tok,supplier_id=supplier,reference=reference,invoice_date='2026-11-10')
    response=client.post(url(rid),data=data);assert response.status_code==302,response.text
    with app.app_context():return Invoice.query.order_by(Invoice.id.desc()).first().id


def tx(app,seed,amount,direction,day=date(2026,12,1)):
    with app.app_context():
        fy=FiscalYear.query.filter_by(year=2026).one()
        statement=BankStatementImport.query.first()
        if not statement:
            statement=BankStatementImport(fiscal_year_id=fy.id,filename='synthetic',imported_by=seed[0]);db.session.add(statement);db.session.flush()
        row=BankTransaction(import_id=statement.id,line_key='synthetic-finance-'+str(BankTransaction.query.count()),booked_date=day,amount_rappen=amount,direction=direction,buchungstext='Synthetic merch bank movement')
        db.session.add(row);db.session.commit();return row.id


def cash_token(app,seed,rid,iid,txid,kind):
    with app.app_context():return Service.token(db.session.get(MerchRound,rid),db.session.get(Member,seed[0]),kind,iid,db.session.get(BankTransaction,txid))


def pay(app,seed,rid,iid,txid,amount,kind='supplier_payment'):
    tok=cash_token(app,seed,rid,iid,txid,kind)
    with app.app_context():return Service.cash(db.session.get(Member,seed[0]),tok,kind,amount)


def credit_token(app,client,rid,iid,changes=None):
    with app.app_context():
        lines=Line.query.filter_by(invoice_id=iid).order_by(Line.id).all()
        data={f'credit_qty_{l.id}':str((changes or {}).get(l.id,1 if l.id==lines[-1].id else 0)) for l in lines}
    data.update(action='credit_preview',invoice_id=iid,credit_date='2027-01-01',reason='Synthetic agreed non-delivery credit',supplier_agreed='yes')
    response=client.post(url(rid),data=data);assert response.status_code==200,response.text
    return re.search(r'name="finance_token" value="([^"]+)"',response.text[response.text.index('Gutschrift freigeben'):]).group(1)


def credit(client,rid,tok):return client.post(url(rid),data=dict(action='credit',finance_token=tok))


def bank(app):
    with app.app_context():return {m.__tablename__:[record(r) for r in m.query.order_by(m.id)] for m in (Booking,BankTransaction,BankPaymentAllocation)}


def state(app):
    with app.app_context():return {m.__tablename__:[record(r) for r in m.query.order_by(m.id)] for m in (MerchRound,MerchOrderV2,MerchOrderItemV2,Invoice,Line,Credit,Link,Action,MemberClaim,FiscalYear)}


def test_fully_paid_credit_independent_refunds_and_closed_year_net_cost(app,client,seed):
    rid=setup(app,client,seed);iid=invoice(app,client,rid)
    out=tx(app,seed,5000,BookingDirection.OUT)
    tok=cash_token(app,seed,rid,iid,out,'supplier_payment')
    with app.app_context():
        actor=db.session.get(Member,seed[0])
        Service.cash(actor,tok,'supplier_payment',5000);Service.cash(actor,tok,'supplier_payment',5000)
        assert [(l.allocation.booking.account.code,l.allocation.amount_rappen) for l in Link.query.order_by(Link.id)]==[('6650',3000),('6660',2000)]
        cid=MemberClaim.query.filter(MemberClaim.merch_v2_order_id.isnot(None)).one().id
    incoming=tx(app,seed,3000,BookingDirection.IN)
    with app.app_context():
        PaymentAllocationService.allocate(incoming,expected_version=0,kind='claim',amount_rappen=3000,actor=db.session.get(Member,seed[0]),claim_id=cid)
        FiscalYear.query.filter_by(year=2026).one().status=FiscalYearStatus.CLOSED;db.session.commit()
    original=bank(app);tok=credit_token(app,client,rid,iid)
    assert credit(client,rid,tok).status_code==302
    assert credit(client,rid,tok).status_code==302
    assert bank(app)==original
    with app.app_context():
        inv=db.session.get(Invoice,iid);c=db.session.get(MemberClaim,cid)
        assert (inv.original_total_rappen,inv.total_rappen,inv.member_part_rappen,inv.subsidy_part_rappen)==(5000,1500,0,1500)
        assert inv.refund_due_rappen==3500 and inv.open_rappen==0
        assert c.paid_rappen==3000 and c.expected_rappen==0 and c.refund_due_rappen==3000
        assert FiscalYear.query.filter_by(year=2026).one().status==FiscalYearStatus.CLOSED
        with pytest.raises(AccountingValidationError,match='Bankabgleich'):AccountingService.settle_claim(cid)
        db.session.rollback()
    # Member refund can precede the supplier's actual return.
    refund=tx(app,seed,3000,BookingDirection.OUT,date(2027,1,2))
    pay(app,seed,rid,cid,refund,3000,'member_refund')
    with app.app_context():
        assert db.session.get(MemberClaim,cid).net_paid_rappen==0
        assert_index_claim_balances_match()
        assert db.session.get(Invoice,iid).refund_due_rappen==3500
    returned=tx(app,seed,3500,BookingDirection.IN,date(2027,1,3))
    pay(app,seed,rid,iid,returned,3500,'supplier_refund')
    with app.app_context():
        inv=db.session.get(Invoice,iid);assert inv.net_paid_rappen==1500 and inv.refund_due_rappen==0
        assert sum(b.amount_rappen if b.direction==BookingDirection.IN else -b.amount_rappen for b in Booking.query.filter_by(reversal_id=None))==-1500
        assert sum(b.amount_rappen for b in Booking.query.join(Account).filter(Account.code=='6660'))==2000
        assert FiscalYear.query.filter_by(year=2026).one().status==FiscalYearStatus.CLOSED
        AllocationReversalService.reverse(returned,db.session.get(Member,seed[0]),expected_version=1,reason='Return correction')
        assert inv.refund_due_rappen==3500
        AllocationReversalService.reverse(refund,db.session.get(Member,seed[0]),expected_version=1,reason='Refund correction')
        assert db.session.get(MemberClaim,cid).refund_due_rappen==3000
        assert_index_claim_balances_match()
    page=client.get(url(rid));assert page.status_code==200 and 'Historische Ausgabeteile' in page.text


def test_credit_without_outflow_only_reduces_remaining_liability(app,client,seed):
    rid=setup(app,client,seed);iid=invoice(app,client,rid);before=bank(app)
    assert credit(client,rid,credit_token(app,client,rid,iid)).status_code==302
    assert bank(app)==before
    with app.app_context():
        inv=db.session.get(Invoice,iid);assert inv.open_rappen==1500 and inv.refund_due_rappen==0


def test_partial_payment_new_credit_distribution_keeps_original_split(app,client,seed):
    rid=setup(app,client,seed);iid=invoice(app,client,rid)
    first=tx(app,seed,1000,BookingDirection.OUT);pay(app,seed,rid,iid,first,1000)
    original=bank(app)
    assert credit(client,rid,credit_token(app,client,rid,iid)).status_code==302
    assert bank(app)==original
    final=tx(app,seed,500,BookingDirection.OUT,date(2027,1,2));pay(app,seed,rid,iid,final,500)
    with app.app_context():
        assert db.session.get(Invoice,iid).open_rappen==0
        assert [(l.allocation.booking.account.code,l.allocation.amount_rappen) for l in Link.query.order_by(Link.id)]==[('6650',600),('6660',400),('6660',500)]


def test_rounding_partials_end_exactly_on_member_and_subsidy_totals(app,client,seed):
    rid=setup(app,client,seed,prices=('0.01','0.02'),subsidy='0.01');iid=invoice(app,client,rid)
    for _ in range(3):pay(app,seed,rid,iid,tx(app,seed,1,BookingDirection.OUT),1)
    with app.app_context():
        links=Link.query.all()
        assert sum(l.allocation.amount_rappen for l in links if l.allocation.booking.account.code=='6650')==2
        assert sum(l.allocation.amount_rappen for l in links if l.allocation.booking.account.code=='6660')==1
        assert db.session.get(Invoice,iid).open_rappen==0


def test_multiple_invoices_do_not_duplicate_subsidy_or_quantities(app,client,seed):
    rid=setup(app,client,seed)
    with app.app_context():items=[i.id for i in MerchOrderItemV2.query.order_by(MerchOrderItemV2.id)]
    one=invoice(app,client,rid,'PART-1',{items[0]:1,items[1]:0})
    two=invoice(app,client,rid,'PART-2',{items[0]:0,items[1]:1})
    with app.app_context():
        first,second=db.session.get(Invoice,one),db.session.get(Invoice,two)
        assert (first.total_rappen,first.subsidy_part_rappen)==(1500,600)
        assert (second.total_rappen,second.subsidy_part_rappen)==(3500,1400)
    page=client.get(url(rid));tok=re.search(r'name="finance_token" value="([^"]+)"',page.text).group(1)
    before=state(app)
    assert client.post(url(rid),data=dict(action='invoice',finance_token=tok,supplier_id=1,reference='DUPLICATE',invoice_date='2026-11-10',**{f'invoice_qty_{items[0]}':'1'})).status_code==400
    assert state(app)==before
    assert credit(client,rid,credit_token(app,client,rid,two)).status_code==302
    with app.app_context():
        first,second=db.session.get(Invoice,one),db.session.get(Invoice,two)
        assert (first.total_rappen,first.subsidy_part_rappen)==(1500,1500)
        assert second.total_rappen==0 and second.subsidy_part_rappen==0


@pytest.mark.parametrize('boundary',['too_much','negative','stale_bank','stale_round','closed_year','missing_account','reader','wrong_direction'])
def test_failed_cash_action_is_atomic(app,client,seed,boundary):
    rid=setup(app,client,seed);iid=invoice(app,client,rid);out=tx(app,seed,5000,BookingDirection.OUT)
    tok=cash_token(app,seed,rid,iid,out,'supplier_payment');amount=5000
    with app.app_context():
        if boundary=='too_much':amount=5001
        if boundary=='negative':amount=-1
        if boundary=='stale_bank':db.session.get(BankTransaction,out).allocation_version+=1
        if boundary=='stale_round':db.session.get(MerchRound,rid).version+=1
        if boundary=='closed_year':FiscalYear.query.one().status=FiscalYearStatus.CLOSED
        if boundary=='missing_account':Account.query.filter_by(code='6660').one().is_active=False
        if boundary=='reader':
            actor=db.session.get(Member,seed[0]);actor.role=Role.MEMBER;actor.funktion=Funktion.RECHNUNGSPRUEFER
        if boundary=='wrong_direction':db.session.get(BankTransaction,out).direction=BookingDirection.IN
        db.session.commit()
    before,original=state(app),bank(app)
    with app.app_context():
        with pytest.raises(MerchFinanceError):Service.cash(db.session.get(Member,seed[0]),tok,'supplier_payment',amount)
    assert state(app)==before and bank(app)==original


@pytest.mark.parametrize('boundary',['unknown_line','excess_quantity','missing_agreement','bad_date','missing_reason','reader','marketing'])
def test_credit_clarification_and_scope_fail_readonly(app,client,seed,boundary):
    rid=setup(app,client,seed);iid=invoice(app,client,rid)
    with app.app_context():lid=Line.query.filter_by(invoice_id=iid).first().id
    data=dict(action='credit_preview',invoice_id=iid,credit_date='2027-01-01',supplier_agreed='yes',reason='Actual agreement',**{f'credit_qty_{lid}':'1'})
    if boundary=='unknown_line':data['credit_qty_99999']='1'
    if boundary=='excess_quantity':data[f'credit_qty_{lid}']='2'
    if boundary=='missing_agreement':data.pop('supplier_agreed')
    if boundary=='bad_date':data['credit_date']='2025-01-01'
    if boundary=='missing_reason':data['reason']=''
    if boundary in ('reader','marketing'):
        mid=another(app,function=Funktion.RECHNUNGSPRUEFER if boundary=='reader' else Funktion.MARKETINGCHEF)
        login(client,mid)
    before,original=state(app),bank(app)
    assert client.post(url(rid),data=data).status_code==(403 if boundary in ('reader','marketing') else 400)
    assert state(app)==before and bank(app)==original


@pytest.mark.parametrize('boundary',['member','reader','marketing'])
def test_finance_read_create_and_direct_service_permissions(app,client,seed,boundary):
    rid=setup(app,client,seed)
    mid=another(app,function=Funktion.RECHNUNGSPRUEFER if boundary=='reader' else Funktion.MARKETINGCHEF if boundary=='marketing' else None)
    login(client,mid);page=client.get(url(rid))
    assert page.status_code==(403 if boundary=='member' else 200)
    if boundary=='reader':
        assert 'name="action" value="invoice"' not in page.text
        with app.app_context():
            with pytest.raises(MerchFinanceError):Service.token(db.session.get(MerchRound,rid),db.session.get(Member,mid),'invoice')
    if boundary=='marketing':assert 'name="action" value="invoice"' in page.text


@pytest.mark.parametrize('failure',['credit_row','history','commit'])
def test_credit_database_failure_preserves_original_preview_and_cash(app,client,seed,failure,monkeypatch):
    rid=setup(app,client,seed);iid=invoice(app,client,rid);tok=credit_token(app,client,rid,iid)
    before,original=state(app),bank(app)
    def fail(*args):raise OperationalError('synthetic',{},Exception('PRIVATE-CREDIT-MARKER'))
    if failure=='commit':
        with monkeypatch.context() as patch:
            patch.setattr(db.session,'commit',fail);response=credit(client,rid,tok)
    else:
        model=Credit if failure=='credit_row' else Action
        sa_event.listen(model,'before_insert',fail)
        try:response=credit(client,rid,tok)
        finally:sa_event.remove(model,'before_insert',fail)
    assert response.status_code==400 and 'PRIVATE-CREDIT-MARKER' not in response.text
    assert f'name="finance_token" value="{tok}"' in response.text
    assert 'Synthetic agreed non-delivery credit' in response.text
    assert state(app)==before and bank(app)==original
    assert credit(client,rid,tok).status_code==302


def test_cash_database_failure_and_retry_leave_no_partial_split(app,client,seed,monkeypatch):
    rid=setup(app,client,seed);iid=invoice(app,client,rid);out=tx(app,seed,5000,BookingDirection.OUT)
    tok=cash_token(app,seed,rid,iid,out,'supplier_payment');before,original=state(app),bank(app)
    def fail(*args):raise OperationalError('synthetic',{},Exception('PRIVATE-CASH-MARKER'))
    with app.app_context(),monkeypatch.context() as patch:
        patch.setattr(db.session,'commit',fail)
        with pytest.raises(MerchFinanceError):Service.cash(db.session.get(Member,seed[0]),tok,'supplier_payment',5000)
    assert state(app)==before and bank(app)==original
    with app.app_context():Service.cash(db.session.get(Member,seed[0]),tok,'supplier_payment',5000)
    with app.app_context():assert Link.query.count()==2 and db.session.get(Invoice,iid).open_rappen==0


def test_bank_form_scope_csrf_original_token_and_receipt_label(app,client,seed,monkeypatch):
    from tests.services.test_accounting_year_guards import csrf
    rid=setup(app,client,seed);iid=invoice(app,client,rid);out=tx(app,seed,5000,BookingDirection.OUT)
    page=client.get(f'/accounting/import/tx/{out}/allocations')
    assert page.status_code==200 and 'SYN-1' in page.text and '6650/6660' in page.text
    token=re.search(r'<option value="([^"]+)"[^>]*>Synthetic round',page.text).group(1)
    path=f'/accounting/import/tx/{out}/merch-finance'
    data=dict(kind='supplier_payment',finance_token=token,amount_chf='50.00')
    app.config['WTF_CSRF_ENABLED']=True
    assert client.post(path,data=data).status_code==400
    app.config['WTF_CSRF_ENABLED']=False;data['csrf_token']=csrf(client,app)
    before,original=state(app),bank(app)
    def fail(*args):raise OperationalError('synthetic',{},Exception('PRIVATE-UI-CASH-MARKER'))
    with monkeypatch.context() as patch:
        patch.setattr(db.session,'commit',fail);response=client.post(path,data=data)
    assert response.status_code==400 and 'PRIVATE-UI-CASH-MARKER' not in response.text
    assert token in response.text and 'Zuvor geprüfte Zuordnung' in response.text
    assert state(app)==before and bank(app)==original
    assert client.post(path,data=data).status_code==302
    assert client.post(path,data=data).status_code==302
    mid=another(app,function=Funktion.RECHNUNGSPRUEFER);login(client,mid)
    assert client.post(path,data=data).status_code==403


def test_bank_reversal_cannot_leave_supplier_net_negative(app,client,seed):
    rid=setup(app,client,seed);iid=invoice(app,client,rid)
    out=tx(app,seed,5000,BookingDirection.OUT);pay(app,seed,rid,iid,out,5000)
    assert credit(client,rid,credit_token(app,client,rid,iid)).status_code==302
    refund=tx(app,seed,3500,BookingDirection.IN,date(2027,1,2));pay(app,seed,rid,iid,refund,3500,'supplier_refund')
    before,original=state(app),bank(app)
    with app.app_context():
        with pytest.raises(AccountingValidationError,match='negativ'):
            AllocationReversalService.reverse(out,db.session.get(Member,seed[0]),expected_version=2,reason='Do not orphan refund')
    assert state(app)==before and bank(app)==original


def test_credit_stale_claim_and_second_preview_cannot_overwrite(app,client,seed):
    rid=setup(app,client,seed);iid=invoice(app,client,rid)
    first=credit_token(app,client,rid,iid);second=credit_token(app,client,rid,iid)
    assert credit(client,rid,first).status_code==302
    before,original=state(app),bank(app)
    assert credit(client,rid,second).status_code==400
    assert state(app)==before and bank(app)==original


def test_earmarked_position_uses_its_own_subsidy_instead_of_invoice_ratio(app,client,seed):
    rid,round_items=ordered(app,client,seed)
    mid=another(app);login(client,mid)
    assert command(client,rid,'order',**{f'quantity_{round_items[0]}':'1'}).status_code==302
    login(client,seed[0]);assert command(client,rid,'lock').status_code==302
    assert finalize(client,rid,price_token(client,rid,round_items,('15','35'))).status_code==302
    with app.app_context():
        for code in ['6650','6660']:db.session.add(Account(code=code,name='Synthetic '+code,kind=AccountKind.EXPENSE))
        db.session.commit()
    iid=invoice(app,client,rid)
    with app.app_context():
        own=next(l.id for l in Line.query.filter_by(invoice_id=iid) if l.order_item.order.member_id==mid)
        inv=db.session.get(Invoice,iid)
        assert (inv.total_rappen,inv.member_part_rappen,inv.subsidy_part_rappen)==(6500,3000,3500)
    out=tx(app,seed,1500,BookingDirection.OUT)
    with app.app_context():
        tok=Service.token(db.session.get(MerchRound,rid),db.session.get(Member,seed[0]),'supplier_payment',iid,db.session.get(BankTransaction,out),position=own)
        Service.cash(db.session.get(Member,seed[0]),tok,'supplier_payment',1500)
        assert [(l.allocation.booking.account.code,l.allocation.amount_rappen) for l in Link.query.all()]==[('6660',1500)]
    other=tx(app,seed,1000,BookingDirection.OUT);before,original=state(app),bank(app)
    with app.app_context():
        general=Service.token(db.session.get(MerchRound,rid),db.session.get(Member,seed[0]),'supplier_payment',iid,db.session.get(BankTransaction,other))
        with pytest.raises(MerchFinanceError,match='mischen'):Service.cash(db.session.get(Member,seed[0]),general,'supplier_payment',1000)
    assert state(app)==before and bank(app)==original


def test_partial_quantities_across_invoices_have_exact_total_subsidy(app,client,seed):
    rid,round_items=ordered(app,client,seed,subsidy='0.01')
    assert command(client,rid,'order',**{f'quantity_{round_items[0]}':'3'}).status_code==302
    assert command(client,rid,'lock').status_code==302
    assert finalize(client,rid,price_token(client,rid,round_items,('0.01','0'))).status_code==302
    with app.app_context():item=MerchOrderItemV2.query.one().id
    for i in range(3):invoice(app,client,rid,'PART-'+str(i),{item:1})
    with app.app_context():
        invoices=Invoice.query.order_by(Invoice.id).all()
        assert [i.subsidy_part_rappen for i in invoices]==[0,0,1]
        assert sum(i.member_part_rappen for i in invoices)==2


def test_distinct_supplier_positions_cannot_be_billed_to_wrong_supplier(app,client,seed):
    from backend.models.merch_v2 import MerchSupplier
    rid,round_items=ordered(app,client,seed)
    with app.app_context():
        supplier=MerchSupplier(name='Synthetic second supplier');db.session.add(supplier);db.session.flush()
        # Distinct suppliers set before binding final prices.
        from backend.models.merch_v2 import MerchRoundItem
        db.session.get(MerchRoundItem,round_items[1]).variant.article.supplier_id=supplier.id;db.session.commit()
    assert command(client,rid,'lock').status_code==302
    assert finalize(client,rid,price_token(client,rid,round_items)).status_code==302
    page=client.get(url(rid));tok=re.search(r'name="finance_token" value="([^"]+)"',page.text).group(1)
    with app.app_context():items=[i.id for i in MerchOrderItemV2.query.order_by(MerchOrderItemV2.id)]
    before=state(app)
    response=client.post(url(rid),data=dict(action='invoice',finance_token=tok,supplier_id=1,reference='WRONG',invoice_date='2026-11-10',**{f'invoice_qty_{i}':'1' for i in items}))
    assert response.status_code==400 and state(app)==before


@pytest.mark.parametrize('failure',['line','commit'])
def test_invoice_failure_retains_form_token_and_rolls_back(app,client,seed,failure,monkeypatch):
    rid=setup(app,client,seed);page=client.get(url(rid));tok=re.search(r'name="finance_token" value="([^"]+)"',page.text).group(1)
    with app.app_context():items=MerchOrderItemV2.query.all();data={f'invoice_qty_{i.id}':'1' for i in items}
    data.update(action='invoice',finance_token=tok,supplier_id=1,reference='ORIGINAL-REF',invoice_date='2026-11-10')
    before,original=state(app),bank(app)
    def fail(*args):raise OperationalError('synthetic',{},Exception('PRIVATE-INVOICE-MARKER'))
    if failure=='commit':
        with monkeypatch.context() as patch:
            patch.setattr(db.session,'commit',fail);response=client.post(url(rid),data=data)
    else:
        sa_event.listen(Line,'before_insert',fail)
        try:response=client.post(url(rid),data=data)
        finally:sa_event.remove(Line,'before_insert',fail)
    assert response.status_code==400 and 'PRIVATE-INVOICE-MARKER' not in response.text
    assert f'name="finance_token" value="{tok}"' in response.text and 'ORIGINAL-REF' in response.text
    assert state(app)==before and bank(app)==original
    assert client.post(url(rid),data=data).status_code==302


@pytest.mark.parametrize('boundary',['expired','tampered','generation','other_finance','claim_changed'])
def test_credit_token_bound_to_current_finance_access_and_state(app,client,seed,boundary,monkeypatch):
    rid=setup(app,client,seed);iid=invoice(app,client,rid);tok=credit_token(app,client,rid,iid)
    if boundary=='expired':
        from itsdangerous import TimestampSigner
        from time import time
        monkeypatch.setattr(TimestampSigner,'get_timestamp',lambda self:int(time())+1900)
    if boundary=='tampered':tok+='tampered'
    if boundary=='generation':
        with app.app_context():db.session.get(Member,seed[0]).auth_generation='d'*32;db.session.commit()
        login(client,seed[0])
    if boundary=='other_finance':login(client,another(app,function=Funktion.SCHATZMEISTER))
    if boundary=='claim_changed':
        with app.app_context():MemberClaim.query.filter(MemberClaim.merch_v2_order_id.isnot(None)).one().note='Changed';db.session.commit()
    before,original=state(app),bank(app)
    assert credit(client,rid,tok).status_code==400
    assert state(app)==before and bank(app)==original


def test_modified_allocation_history_cannot_advance_payment(app,client,seed):
    rid=setup(app,client,seed);iid=invoice(app,client,rid)
    pay(app,seed,rid,iid,tx(app,seed,1000,BookingDirection.OUT),1000)
    with app.app_context():link=Link.query.first();link.basis_json={'total':1};db.session.commit()
    another_tx=tx(app,seed,1000,BookingDirection.OUT);tok=cash_token(app,seed,rid,iid,another_tx,'supplier_payment')
    before,original=state(app),bank(app)
    with app.app_context():
        with pytest.raises(MerchFinanceError,match='Historie'):Service.cash(db.session.get(Member,seed[0]),tok,'supplier_payment',1000)
    assert state(app)==before and bank(app)==original


def test_credit_can_refund_fully_subsidized_goods_without_member_claim(app,client,seed):
    rid=setup(app,client,seed,prices=('5','10'));iid=invoice(app,client,rid)
    with app.app_context():assert MemberClaim.query.filter(MemberClaim.merch_v2_order_id.isnot(None)).count()==0
    pay(app,seed,rid,iid,tx(app,seed,1500,BookingDirection.OUT),1500)
    assert credit(client,rid,credit_token(app,client,rid,iid)).status_code==302
    with app.app_context():
        inv=db.session.get(Invoice,iid);assert inv.total_rappen==500 and inv.subsidy_part_rappen==500 and inv.refund_due_rappen==1000
        assert MemberClaim.query.filter(MemberClaim.merch_v2_order_id.isnot(None)).count()==0
