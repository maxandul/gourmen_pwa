"""Original Jinja helpers plus real rejected submits; synthetic data only."""
from html.parser import HTMLParser
from flask import render_template_string
import pytest
from wtforms import Form, StringField
from werkzeug.datastructures import MultiDict
from backend.extensions import db
from backend.models.accounting import Booking, Account
from tests.routes.test_booking_values import setup, form, create

class Nodes(HTMLParser):
    def __init__(self,text):
        super().__init__();self.nodes=[];self.feed(text)
    def handle_starttag(self,tag,attrs):self.nodes.append((tag,dict(attrs)))

def linked(text,name,*,error=True):
    nodes=Nodes(text).nodes
    control=next(a for tag,a in nodes if tag in ('input','select','textarea') and a.get('name')==name)
    cid=control['id'];refs=control.get('aria-describedby','').split()
    assert len(refs)==len(set(refs))
    for ref in refs:assert len([a for tag,a in nodes if a.get('id')==ref])==1,ref
    if error:
        assert control['aria-invalid']=='true' and cid+'-error' in refs
        target=next(a for tag,a in nodes if a.get('id')==cid+'-error')
        assert target['class']=='form-field__error'
    else:
        assert 'aria-invalid' not in control and cid+'-error' not in refs
    return control,nodes

@pytest.mark.parametrize('invalid',[False,True])
@pytest.mark.parametrize('prefix,custom',[('',''),('profile-','actual-input')])
def test_macro_preserves_prefix_custom_id_help_render_kwargs_and_escapes_errors(app,invalid,prefix,custom):
    class Example(Form):
        name=StringField('Name',render_kw={'aria_describedby':'render-help'})
    f=Example(MultiDict({prefix+'name':'Retained <value>'}),prefix=prefix)
    f.name.errors=['Invalid <img src=x>'] if invalid else []
    attrs={'aria_describedby':'caller-help Caller-help render-help'}
    if custom:attrs['id']=custom
    with app.test_request_context('/'):
        html=render_template_string('''{% from 'partials/_form_macros.html' import field_input,field_errors %}
            {{ field_input(f.name,describedby='local-help',**attrs) }}
            {{ field_errors(f.name,input_id=custom or none) }}
            <span id="render-help">Render help</span><span id="caller-help">Caller help</span><span id="Caller-help">Distinct case help</span><span id="local-help">Help</span>''',f=f,attrs=attrs,custom=custom)
    control,nodes=linked(html,prefix+'name',error=invalid)
    assert control['value']=='Retained <value>' and control['id']==(custom or prefix+'name')
    assert set(control['aria-describedby'].split()) >= {'render-help','caller-help','Caller-help','local-help'}
    assert not any(tag=='img' for tag,a in nodes)
    # No duplicate alias attributes after WTForms normalizes aria_ to aria-.
    assert html.count('aria-describedby=')==1

@pytest.mark.parametrize('changes,field,step',[({'amount_chf':'bad'},'amount_chf','1'),
    ({'account_id':'0'},'account_id','2'),({'amount_chf':'bad','account_id':'0'},'amount_chf','1')])
def test_rejected_booking_keeps_values_links_help_and_opens_first_error_step(app,client,setup,changes,field,step):
    response=client.post(f'/accounting/booking/new?year={setup[1]}',data=form(setup,**changes))
    assert response.status_code==200
    control,nodes=linked(response.text,field)
    if field=='amount_chf':assert control['value']==changes[field]
    assert field+'-help' in control['aria-describedby'].split()
    assert next(a for tag,a in nodes if tag=='input' and a.get('name')=='description')['value']=='Synthetic retained text'
    steps=[a for tag,a in nodes if a.get('data-step')]
    assert [a['data-step'] for a in steps if 'hidden' not in a]==[step]
    assert f'let current = {step};' in response.text
    with app.app_context():assert Booking.query.count()==0


def test_account_create_error_stays_on_bound_current_page_with_open_disclosure_and_retry(app,client,setup):
    path=f'/accounting/accounts?year={setup[1]}'
    response=client.post(path,data={'code':'','name':'Retained account','kind':'expense'})
    assert response.status_code==200
    control,nodes=linked(response.text,'code')
    assert next(a for tag,a in nodes if a.get('name')=='name')['value']=='Retained account'
    details=next(a for tag,a in nodes if a.get('id')=='accounting-kontenplan-create-disclosure')
    assert 'open' in details and 'data-disclosure-key' not in details
    assert any(a.get('data-tab')=='kontenplan' and 'tabs__panel--active' in a.get('class','') for tag,a in nodes)
    with app.app_context():assert Account.query.filter_by(name='Retained account').count()==0
    retry=client.post(path,data={'code':'6788','name':'Retained account','kind':'expense'})
    assert retry.status_code==302 and 'tab=kontenplan' in retry.location and f'year={setup[1]}' in retry.location
    with app.app_context():assert Account.query.filter_by(code='6788',name='Retained account').count()==1


def test_booking_edit_and_receipt_rejection_link_errors_and_retain_text(app,client,setup):
    with app.app_context():booking=create(setup);bid=booking.id
    edit=client.post(f'/accounting/booking/{bid}/edit',data=form(setup,amount_chf='bad'))
    assert edit.status_code==400;linked(edit.text,'amount_chf')
    upload=client.post('/accounting/receipt/upload',data={'display_name':'Retained receipt','comment':'Retained comment'})
    assert upload.status_code==200
    file,nodes=linked(upload.text,'file')
    assert {'file-name-hint','file-picker-help'}<=set(file['aria-describedby'].split())
    assert next(a for tag,a in nodes if a.get('name')=='display_name')['value']=='Retained receipt'
    assert 'Retained comment' in upload.text

@pytest.mark.parametrize('mode',['create','edit'])
def test_admin_member_errors_link_the_actual_numeric_input(app,client,setup,mode):
    path='/admin/members/new' if mode=='create' else f'/admin/members/{setup[0]}/edit'
    response=client.post(path,data={'vorname':'Retained name','nachname':'Retained surname','email':'invalid',
        'koerpergroesse':'bad','funktion':'MEMBER','role':'ADMIN'})
    assert response.status_code==200
    control,nodes=linked(response.text,'koerpergroesse')
    assert control['value']=='bad'
    assert next(a for tag,a in nodes if a.get('name')=='vorname')['value']=='Retained name'


def test_valid_booking_has_only_help_reference_and_account_choices_report_rejection(app,client,setup):
    get=client.get(f'/accounting/booking/new?year={setup[1]}')
    assert get.status_code==200
    linked(get.text,'amount_chf',error=False)
    bad=client.post(f'/accounting/accounts?year={setup[1]}',data={'code':'6787','name':'Retained kind','kind':'invalid'})
    assert bad.status_code==200;linked(bad.text,'kind')
    with app.app_context():assert Account.query.filter_by(code='6787').count()==0


def test_account_edit_invalid_group_links_error_and_retains_original(app,client,setup):
    response=client.post(f'/accounting/accounts/{setup[2]}/edit',data={
        'code':'6700','name':'Retained account edit','kind':'expense','group_name':'x'*101})
    assert response.status_code==200
    control,nodes=linked(response.text,'group_name')
    assert control['value']=='x'*101
    with app.app_context():assert db.session.get(Account,setup[2]).name=='Synthetic expense'


def test_bound_index_reuse_does_not_admit_finance_reader_to_account_mutations(app,client,setup):
    from backend.models.member import Funktion
    from tests.services.test_merch_rounds import another,login
    uid=another(app,function=Funktion.RECHNUNGSPRUEFER);login(client,uid)
    assert client.get(f'/accounting/?year={setup[1]}').status_code==200
    assert client.post(f'/accounting/accounts?year={setup[1]}',data={
        'code':'6787','name':'Forbidden','kind':'expense'}).status_code==403
    assert client.post(f'/accounting/accounts/{setup[2]}/edit',data={'name':'Forbidden'}).status_code==403
