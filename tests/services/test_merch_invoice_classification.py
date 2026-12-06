"""Existing document identity, pure exact preview, role boundaries and atomic adoption."""
import re
from datetime import date
import pytest
from sqlalchemy import event as sa_event
from sqlalchemy.exc import OperationalError
from backend.extensions import db
from backend.models.merch_v2 import (MerchRound,MerchOrderV2,MerchOrderItemV2 as Item,
    MerchRoundSupplierInvoice as Invoice,MerchInvoiceLine as Line,MerchRoundAction as Action,
    MerchRoundStatus as Status)
from backend.models.member import Member,Funktion,Role
from backend.models.accounting import MemberClaim,BookingDirection
from backend.services.merch_invoice_classification import MerchInvoiceClassificationService as Service
from backend.services.merch_finance import MerchFinanceService as Finance
from backend.services.merch_rounds import MerchRoundError
from backend.services.billbro_correction import record
from tests.services.test_merch_rounds import seed,login,another
from tests.services.test_merch_finance import setup,invoice,bank,state
from tests.services.test_merch_fulfillment import item_ids,move
from tests.services.test_merch_replacements import incoming


def path(rid,iid):return f'/merch/rounds/{rid}/finance/invoices/{iid}/classify'


def existing(app,rid,**changes):
    with app.app_context():
        values=dict(round_id=rid,drive_file_id='PRIVATE-SYNTHETIC-DRIVE',original_filename='PRIVATE-SYNTHETIC-INVOICE.pdf')
        values.update(changes);inv=Invoice(**values)
        db.session.add(inv);db.session.commit();return inv.id


def data(app,rid,**changes):
    with app.app_context():
        items=Item.query.join(MerchOrderV2).filter(MerchOrderV2.round_id==rid).order_by(Item.id).all()
        result=dict(action='preview',supplier_id=str(items[0].round_item.variant.article.supplier_id),reference='CLASS-1',invoice_date='2026-11-10',
            **{f'invoice_qty_{i.id}':str(i.quantity) for i in items})
    result.update(changes);return result


def preview(app,client,rid,iid,**changes):
    response=client.post(path(rid,iid),data=data(app,rid,**changes))
    assert response.status_code==200,response.text
    return re.search(r'name="classification_token" value="([^"]+)"',response.text).group(1)


def confirm(client,rid,iid,tok,**changes):
    form=dict(action='confirm',classification_token=tok,confirmed='yes');form.update(changes)
    return client.post(path(rid,iid),data=form)


def test_existing_id_drive_reference_and_claims_survive_classification_without_cash(app,client,seed):
    rid=setup(app,client,seed);iid=existing(app,rid)
    with app.app_context():
        original=record(db.session.get(Invoice,iid));claims=[record(c) for c in MemberClaim.query]
    before=state(app),bank(app)
    page=client.get(path(rid,iid));assert page.status_code==200
    tok=preview(app,client,rid,iid)
    assert (state(app),bank(app))==before
    assert confirm(client,rid,iid,tok).status_code==302
    assert confirm(client,rid,iid,tok).status_code==302
    with app.app_context():
        inv=db.session.get(Invoice,iid)
        assert Invoice.query.count()==1 and Line.query.count()==2
        assert (inv.original_total_rappen,inv.total_rappen,inv.member_part_rappen,inv.subsidy_part_rappen)==(5000,5000,3000,2000)
        assert inv.drive_file_id==original['drive_file_id'] and inv.original_filename==original['original_filename'] and record(inv)['created_at']==original['created_at']
        assert inv.version==1 and inv.revision==0
        assert [record(c) for c in MemberClaim.query]==claims
        assert Action.query.filter_by(action='invoice_classify').count()==1
        Finance.validate(MerchRound.query.one())
    assert bank(app)==before[1]
    assert client.get(path(rid,iid)).status_code==302
    assert client.post(path(rid,iid),data=data(app,rid)).status_code==400


@pytest.mark.parametrize('prices,subsidy',[ (('15','35'),'20'),(('15.01','35.02'),'20.01'),(('0','0'),'20'),(('1','2'),'20') ])
def test_partial_invoice_projection_matches_persisted_cumulative_subsidy(app,client,seed,prices,subsidy):
    rid=setup(app,client,seed,prices=prices,subsidy=subsidy);a,b=item_ids(app)
    # Existing document ID precedes the newly assigned invoice; line order is what matters.
    iid=existing(app,rid)
    invoice(app,client,rid,reference='OTHER',quantities={a:1,b:0})
    form=data(app,rid,**{f'invoice_qty_{a}':'0',f'invoice_qty_{b}':'1'})
    with app.app_context():
        view=Service.preview(MerchRound.query.one(),db.session.get(Member,seed[0]),iid,form)
        budget=view['budget'];tok=view['token']
        assert budget['member']+budget['subsidy']==budget['total']
    assert confirm(client,rid,iid,tok).status_code==302
    with app.app_context():
        inv=db.session.get(Invoice,iid)
        assert (inv.total_rappen,inv.member_part_rappen,inv.subsidy_part_rappen)==(budget['total'],budget['member'],budget['subsidy'])
        order=MerchOrderV2.query.one()
        assert sum(i.subsidy_part_rappen for i in Invoice.query)==order.subsidy_amount_rappen
        assert sum(i.member_part_rappen for i in Invoice.query)==order.member_amount_due_rappen


def test_metadata_prefill_and_no_unreadable_file_metadata_in_page_or_token(app,client,seed):
    rid=setup(app,client,seed)
    with app.app_context():supplier=Item.query.first().round_item.variant.article.supplier_id
    iid=existing(app,rid,supplier_id=supplier,reference='KNOWN-REF',invoice_date=date(2026,11,10))
    mid=another(app,function=Funktion.MARKETINGCHEF);login(client,mid)
    page=client.get(path(rid,iid));assert 'value="KNOWN-REF"' in page.text and 'value="2026-11-10"' in page.text
    tok=preview(app,client,rid,iid,reference='KNOWN-REF')
    assert 'PRIVATE-SYNTHETIC' not in page.text
    with app.app_context():
        signed=Service.decode(db.session.get(Member,mid),tok)
        assert 'PRIVATE-SYNTHETIC' not in str(signed)
    assert confirm(client,rid,iid,tok,reference='UNSIGNED-DIFFERENT',supplier_id='9999',invoice_qty_1='0').status_code==302
    with app.app_context():assert db.session.get(Invoice,iid).reference=='KNOWN-REF'


@pytest.mark.parametrize('field,value',[('reference','DIFFERENT'),('supplier_id','9999'),('invoice_date','2026-11-11')])
def test_known_document_header_not_silently_overwritten(app,client,seed,field,value):
    rid=setup(app,client,seed)
    with app.app_context():supplier=Item.query.first().round_item.variant.article.supplier_id
    iid=existing(app,rid,supplier_id=supplier,reference='CLASS-1',invoice_date=date(2026,11,10))
    before=state(app),bank(app)
    response=client.post(path(rid,iid),data=data(app,rid,**{field:value}))
    assert response.status_code==400 and 'unverändert' in response.text
    assert (state(app),bank(app))==before


@pytest.mark.parametrize('field,value',[('original_total_rappen',0),('total_rappen',0),('member_part_rappen',0),('subsidy_part_rappen',0)])
def test_financial_zero_markers_are_usage_and_cannot_be_classified_again(app,client,seed,field,value):
    rid=setup(app,client,seed);iid=existing(app,rid,**{field:value})
    before=state(app),bank(app)
    assert client.post(path(rid,iid),data=data(app,rid)).status_code==400
    assert (state(app),bank(app))==before


@pytest.mark.parametrize('boundary',['assigned','foreign_item','wrong_supplier','zero','negative','decimal','no_reference','bad_date','duplicate'])
def test_invalid_invoice_input_is_atomic_and_raw_values_are_preserved(app,client,seed,boundary):
    rid=setup(app,client,seed);a,b=item_ids(app);iid=existing(app,rid)
    form=data(app,rid)
    if boundary=='assigned':invoice(app,client,rid,reference='OTHER')
    if boundary=='foreign_item':form['invoice_qty_99999']='1'
    if boundary=='wrong_supplier':form['supplier_id']='99999'
    if boundary=='zero':form.update({f'invoice_qty_{a}':'0',f'invoice_qty_{b}':'0'})
    if boundary=='negative':form[f'invoice_qty_{a}']='-1'
    if boundary=='decimal':form[f'invoice_qty_{a}']='1.5'
    if boundary=='no_reference':form['reference']=''
    if boundary=='bad_date':form['invoice_date']='No date'
    if boundary=='duplicate':invoice(app,client,rid,reference='CLASS-1',quantities={a:1,b:0})
    before=state(app),bank(app)
    response=client.post(path(rid,iid),data=form)
    assert response.status_code==400
    assert (state(app),bank(app))==before
    if boundary in ('negative','decimal'):assert f'value="{form[f"invoice_qty_{a}"]}"' in response.text


@pytest.mark.parametrize('boundary',['payment','goods','metadata','other_invoice','two_previews'])
def test_stale_preview_must_be_reprepared(app,client,seed,boundary):
    rid=setup(app,client,seed);iid=existing(app,rid);tok=preview(app,client,rid,iid)
    if boundary=='payment':incoming(app,seed,rid,100)
    if boundary=='goods':move(app,client,seed,rid,item_ids(app)[0],'receipt')
    if boundary=='metadata':
        with app.app_context():db.session.get(Invoice,iid).original_filename='Different private original';db.session.commit()
    if boundary=='other_invoice':invoice(app,client,rid,reference='OTHER',quantities={item_ids(app)[0]:1,item_ids(app)[1]:0})
    if boundary=='two_previews':
        other=preview(app,client,rid,iid);assert confirm(client,rid,iid,other).status_code==302
    before=state(app),bank(app)
    response=confirm(client,rid,iid,tok)
    assert response.status_code==400 and 'geändert' in response.text
    assert (state(app),bank(app))==before


@pytest.mark.parametrize('failure',['invoice','line','history','commit'])
def test_db_failure_keeps_document_original_preview_and_raw_inputs_for_retry(app,client,seed,monkeypatch,failure):
    rid=setup(app,client,seed);iid=existing(app,rid);tok=preview(app,client,rid,iid,reference='  CLASS-<script>  ')
    before=state(app),bank(app)
    def fail(*args):raise OperationalError('synthetic',{},Exception('PRIVATE-CLASSIFICATION-MARKER'))
    if failure=='commit':
        with monkeypatch.context() as patch:
            patch.setattr(db.session,'commit',fail);response=confirm(client,rid,iid,tok)
    else:
        model,event={'invoice':(Invoice,'before_update'),'line':(Line,'before_insert'),'history':(Action,'before_update')}[failure]
        sa_event.listen(model,event,fail)
        try:response=confirm(client,rid,iid,tok)
        finally:sa_event.remove(model,event,fail)
    assert response.status_code==400 and tok in response.text
    assert 'value="  CLASS-&lt;script&gt;  "' in response.text and 'PRIVATE-CLASSIFICATION-MARKER' not in response.text
    assert (state(app),bank(app))==before
    assert confirm(client,rid,iid,tok).status_code==302


@pytest.mark.parametrize('function',[None,Funktion.RECHNUNGSPRUEFER])
def test_members_and_finance_readers_cannot_classify(app,client,seed,function):
    rid=setup(app,client,seed);iid=existing(app,rid);tok=preview(app,client,rid,iid)
    mid=another(app,function=function);login(client,mid)
    assert client.get(path(rid,iid)).status_code==403
    assert confirm(client,rid,iid,tok).status_code==403
    with app.app_context():
        with pytest.raises(MerchRoundError,match='Berechtigung'):Service.confirm(db.session.get(Member,mid),tok,dict(confirmed='yes'))


@pytest.mark.parametrize('boundary',['no_confirm','tamper','expired','generation','foreign_actor','foreign_round','foreign_document','csrf','revoke_replay'])
def test_signed_context_and_live_permissions_are_required(app,client,seed,monkeypatch,boundary):
    rid=setup(app,client,seed);iid=existing(app,rid);tok=preview(app,client,rid,iid)
    post_rid,post_iid=rid,iid;form=dict(action='confirm',classification_token=tok,confirmed='yes')
    expected=400
    if boundary=='no_confirm':form['confirmed']=''
    if boundary=='tamper':form['classification_token']+='bad'
    if boundary=='expired':
        from itsdangerous import TimestampSigner
        from time import time
        monkeypatch.setattr(TimestampSigner,'get_timestamp',lambda self:int(time())+1900)
    if boundary=='generation':
        with app.app_context():db.session.get(Member,seed[0]).auth_generation='f'*32;db.session.commit()
        login(client,seed[0])
    if boundary=='foreign_actor':login(client,another(app,role=Role.ADMIN))
    if boundary=='foreign_document':post_iid=existing(app,rid)
    if boundary=='foreign_round':
        with app.app_context():
            r=MerchRound(title='Foreign round',status=Status.ORDERED_AT_SUPPLIER,marketing_chief_id=seed[0]);db.session.add(r);db.session.commit();post_rid=r.id
        post_iid=existing(app,post_rid)
    if boundary=='csrf':app.config['WTF_CSRF_ENABLED']=True
    if boundary=='revoke_replay':
        assert confirm(client,rid,iid,tok).status_code==302
        with app.app_context():db.session.get(Member,seed[0]).role=Role.MEMBER;db.session.commit()
        login(client,seed[0]);expected=403
    before=state(app),bank(app)
    assert client.post(path(post_rid,post_iid),data=form).status_code==expected
    assert (state(app),bank(app))==before


def test_real_classification_removes_only_its_own_completion_blockade(app,client,seed):
    rid=setup(app,client,seed,prices=('0','0'));iid=existing(app,rid,drive_file_id=None,original_filename=None)
    for item in item_ids(app):move(app,client,seed,rid,item,'receipt');move(app,client,seed,rid,item,'handover')
    with app.app_context():assert MerchRound.query.one().status==Status.DELIVERED
    tok=preview(app,client,rid,iid);assert confirm(client,rid,iid,tok).status_code==302
    with app.app_context():assert MerchRound.query.one().status==Status.CLOSED


def test_prior_classification_history_prevents_reset_to_unclassified(app,client,seed):
    rid=setup(app,client,seed);iid=existing(app,rid);tok=preview(app,client,rid,iid)
    assert confirm(client,rid,iid,tok).status_code==302
    with app.app_context():
        Line.query.filter_by(invoice_id=iid).delete()
        inv=db.session.get(Invoice,iid)
        for field in ('original_total_rappen','total_rappen','member_part_rappen','subsidy_part_rappen'):setattr(inv,field,None)
        db.session.commit()
    before=state(app),bank(app)
    response=client.post(path(rid,iid),data=data(app,rid))
    assert response.status_code==400 and 'Frühere finanzielle Zuordnung' in response.text
    assert (state(app),bank(app))==before


def test_unclassified_known_reference_cannot_be_duplicated_through_new_invoice_route(app,client,seed):
    rid=setup(app,client,seed)
    with app.app_context():sid=Item.query.first().round_item.variant.article.supplier_id
    iid=existing(app,rid,supplier_id=sid,reference='CLASS-1')
    form=data(app,rid);form['action']='invoice'
    with app.app_context():form['finance_token']=Finance.token(MerchRound.query.one(),db.session.get(Member,seed[0]),'invoice')
    before=state(app),bank(app)
    response=client.post(f'/merch/rounds/{rid}/finance',data=form)
    assert response.status_code==400 and 'Vorhandenen Beleg' in response.text
    assert (state(app),bank(app))==before
    tok=preview(app,client,rid,iid);assert confirm(client,rid,iid,tok).status_code==302


def test_only_the_classified_document_leaves_the_completion_check(app,client,seed):
    from backend.services.merch_lifecycle import MerchLifecycleService
    rid=setup(app,client,seed,prices=('0','0'));a,b=item_ids(app)
    first=existing(app,rid);second=existing(app,rid,drive_file_id=None,original_filename=None)
    for item in (a,b):move(app,client,seed,rid,item,'receipt');move(app,client,seed,rid,item,'handover')
    tok=preview(app,client,rid,first,**{f'invoice_qty_{a}':'1',f'invoice_qty_{b}':'0'})
    assert confirm(client,rid,first,tok).status_code==302
    with app.app_context():
        r=MerchRound.query.one();assert r.status==Status.DELIVERED
        assert 'Lieferantenbeleg noch nicht finanziell zugeordnet' in MerchLifecycleService.blockers(r)
        assert db.session.get(Invoice,second).original_total_rappen is None
    tok=preview(app,client,rid,second,reference='CLASS-2',**{f'invoice_qty_{a}':'0',f'invoice_qty_{b}':'1'})
    assert confirm(client,rid,second,tok).status_code==302
    with app.app_context():assert MerchRound.query.one().status==Status.CLOSED


def test_late_completion_failure_rolls_back_the_original_document_and_lines(app,client,seed):
    rid=setup(app,client,seed,prices=('0','0'));iid=existing(app,rid)
    for item in item_ids(app):move(app,client,seed,rid,item,'receipt');move(app,client,seed,rid,item,'handover')
    tok=preview(app,client,rid,iid);before=state(app),bank(app)
    def fail(mapper,connection,target):
        if target.action=='round_complete':raise OperationalError('synthetic',{},Exception('PRIVATE-CLOSE-CLASSIFICATION'))
    sa_event.listen(Action,'before_insert',fail)
    try:response=confirm(client,rid,iid,tok)
    finally:sa_event.remove(Action,'before_insert',fail)
    assert response.status_code==400 and tok in response.text and 'PRIVATE-CLOSE-CLASSIFICATION' not in response.text
    assert (state(app),bank(app))==before
    assert confirm(client,rid,iid,tok).status_code==302


def test_finance_writer_can_classify_without_changing_document_policies(app,client,seed,monkeypatch):
    from backend.models.document_policy import DocumentPolicy,DocumentPolicyChange
    from backend.services.document_permissions import DocumentPermissionService
    rid=setup(app,client,seed);iid=existing(app,rid)
    mid=another(app,function=Funktion.SCHATZMEISTER);login(client,mid)
    def forbidden(*args,**kwargs):raise AssertionError('Financial classification must not grant file access')
    monkeypatch.setattr(DocumentPermissionService,'classify',forbidden)
    tok=preview(app,client,rid,iid);assert confirm(client,rid,iid,tok).status_code==302
    with app.app_context():assert DocumentPolicy.query.count()==DocumentPolicyChange.query.count()==0
