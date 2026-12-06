"""A-048: complete creation validation, retained rows and atomic existing models."""
import json
from contextlib import contextmanager
from unittest.mock import patch
import pytest
from sqlalchemy import event as sa_event
from sqlalchemy.exc import OperationalError
from backend.extensions import db
from backend.models.merch_article import MerchArticle
from backend.models.merch_variant import MerchVariant
from backend.models.merch_order import MerchOrder
from backend.models.merch_order_item import MerchOrderItem
from backend.models.accounting import MemberClaim
from backend.services.money import MoneyService
from tests.routes.test_merch_read_only import catalogue
from tests.services.test_audit_failure_boundary import seed
from tests.routes.test_field_errors import Nodes

from tests.merch_attempt_helpers import with_attempt
PATH='/member/merch/order'


def post_order(client, data):
    return client.post(PATH, data=with_attempt(client, data))



def form(case, quantity='2', color='ActiveBlue', size='M'):
    return {f'color_{case[0]}[]':[color],f'size_{case[0]}[]':[size],f'quantity_{case[0]}[]':[quantity]}


def snapshot(app):
    with app.app_context():
        return [tuple(getattr(row,col.name) for col in row.__table__.columns)
            for model in [MerchArticle,MerchVariant,MerchOrder,MerchOrderItem,MemberClaim]
            for row in model.query.order_by(model.id)]


@contextmanager
def observed(app):
    with app.app_context():engine=db.engine
    sql=[]
    def record(conn,cursor,statement,*args):sql.append(statement.lstrip().upper())
    sa_event.listen(engine,'before_cursor_execute',record)
    try:yield sql
    finally:sa_event.remove(engine,'before_cursor_execute',record)


def new_order(app,case):
    with app.app_context():
        order=MerchOrder.query.filter(MerchOrder.id!=case[3]).one()
        return order.id,order.member_id,order.total_member_price_rappen,order.total_supplier_price_rappen,order.total_profit_rappen


@pytest.mark.parametrize('failure',['empty','blank','zero','negative','fraction','exponent','huge','overflow','short_array',
    'extra_array','unknown_article','noncanonical_id','giant_id','inactive_article','inactive_variant','unknown_variant','mixed'])
def test_invalid_order_never_writes_header_or_partial_items(app,client,catalogue,failure):
    c=catalogue;data=form(c)
    if failure=='empty':data={}
    if failure=='blank':data={f'color_{c[0]}[]':['']}
    if failure=='zero':data=form(c,'0')
    if failure in ['negative','fraction','exponent','huge','overflow']:
        data=form(c,{'negative':'-1','fraction':'1.5','exponent':'1e2','huge':'9'*5000,'overflow':str(MoneyService.MAX_RAPPEN+1)}[failure])
    if failure=='short_array':data.pop(f'quantity_{c[0]}[]')
    if failure=='extra_array':data[f'quantity_{c[0]}[]']=['2','1']
    if failure in ['unknown_article','noncanonical_id','giant_id']:
        aid={'unknown_article':'999999','noncanonical_id':'0'+str(c[0]),'giant_id':'9'*5000}[failure]
        data={f'color_{aid}[]':['ActiveBlue'],f'size_{aid}[]':['M'],f'quantity_{aid}[]':['2']}
    if failure=='inactive_article':
        with app.app_context():db.session.get(MerchArticle,c[0]).is_active=False;db.session.commit()
    if failure=='inactive_variant':data=form(c,color='HistoricalRed',size='XL')
    if failure=='unknown_variant':data=form(c,color='Unknown')
    if failure=='mixed':
        data={f'color_{c[0]}[]':['ActiveBlue','Unknown'],f'size_{c[0]}[]':['M','M'],f'quantity_{c[0]}[]':['2','1']}
    before=snapshot(app)
    with observed(app) as sql:response=post_order(client,data)
    assert response.status_code==400 and 'role="alert"' in response.text
    assert not any(s.startswith(('INSERT','UPDATE','DELETE')) for s in sql)
    assert snapshot(app)==before


def test_valid_order_ignores_client_prices_and_owner_and_captures_snapshot(app,client,catalogue,seed):
    c=catalogue;data=form(c);data.update(member_id='99999',unit_member_price_rappen='1',total_member_price_rappen='0')
    response=post_order(client,data)
    assert response.status_code==302 and '/member/merch?tab=orders&order_id=' in response.location
    row=new_order(app,c);assert row[1:]==(seed[0],3000,4000,-1000)
    with app.app_context():
        item=MerchOrderItem.query.filter_by(order_id=row[0]).one()
        assert (item.variant_id,item.quantity,item.unit_member_price_rappen,item.unit_supplier_price_rappen)==(c[1],2,1500,2000)
        assert item.description_snapshot=='Synthetic catalogue ActiveBlue M'
        assert item.description_snapshot_source=='order'
        assert MemberClaim.query.count()==0
        assert db.session.get(MerchOrderItem,c[4]).description_snapshot is None


def test_duplicate_rows_aggregate_and_normal_disabled_blank_article_is_allowed(app,client,catalogue):
    c=catalogue
    with app.app_context():
        other=MerchArticle(name='Unselected',base_member_price_rappen=0,base_supplier_price_rappen=0)
        db.session.add(other);db.session.commit();aid=other.id
    data={f'color_{c[0]}[]':['','ActiveBlue','ActiveBlue',''],f'size_{c[0]}[]':['','M','M',''],
        f'quantity_{c[0]}[]':['0','2','3',''],f'color_{aid}[]':['']}
    assert post_order(client,data).status_code==302
    row=new_order(app,c);assert row[2:]==(7500,10000,-2500)
    with app.app_context():assert MerchOrderItem.query.filter_by(order_id=row[0]).one().quantity==5


@pytest.mark.parametrize('failure',['price','negative_price','margin','quantity_sum'])
def test_aggregate_and_catalogue_bounds_before_write(app,client,catalogue,failure):
    c=catalogue;data=form(c)
    with app.app_context():
        variant=db.session.get(MerchVariant,c[1])
        if failure=='price':variant.member_price_rappen=variant.supplier_price_rappen=MoneyService.MAX_RAPPEN
        if failure=='negative_price':variant.member_price_rappen=-1
        if failure=='margin':variant.member_price_rappen=variant.supplier_price_rappen+1
        if failure=='quantity_sum':
            variant.member_price_rappen=variant.supplier_price_rappen=0
            data={f'color_{c[0]}[]':['ActiveBlue','ActiveBlue'],f'size_{c[0]}[]':['M','M'],f'quantity_{c[0]}[]':[str(MoneyService.MAX_RAPPEN),'1']}
        db.session.commit()
    before=snapshot(app)
    with observed(app) as sql:response=post_order(client,data)
    assert response.status_code==400 and snapshot(app)==before
    assert not any(s.startswith(('INSERT','UPDATE','DELETE')) for s in sql)


def test_fully_subsidized_order_remains_possible_at_quantity_bound(app,client,catalogue):
    c=catalogue
    with app.app_context():
        v=db.session.get(MerchVariant,c[1]);v.member_price_rappen=v.supplier_price_rappen=0;db.session.commit()
    assert post_order(client,form(c,str(MoneyService.MAX_RAPPEN))).status_code==302
    row=new_order(app,c);assert row[2:]==(0,0,0)


@pytest.mark.parametrize('failure',['insert','commit'])
def test_database_failure_rolls_back_whole_new_order(app,client,catalogue,failure):
    c=catalogue;before=snapshot(app)
    def fail(*args):raise OperationalError('synthetic-private-database-detail',{},Exception('private-marker'))
    if failure=='insert':
        sa_event.listen(MerchOrderItem,'before_insert',fail)
        try:response=post_order(client,form(c))
        finally:sa_event.remove(MerchOrderItem,'before_insert',fail)
    else:
        with patch.object(db.session,'commit',side_effect=fail):response=post_order(client,form(c))
    assert response.status_code==400 and snapshot(app)==before
    assert 'private-marker' not in response.text and 'synthetic-private-database-detail' not in response.text
    assert post_order(client,form(c)).status_code==302


def test_error_values_json_and_unavailable_selection_are_safe_and_retained(app,client,catalogue):
    c=catalogue;raw='<script>bad & "input"</script>'
    response=post_order(client,form(c,raw,color='Unknown <b>',size='Bad "size"'))
    assert response.status_code==400
    nodes=Nodes(response.text).nodes
    values=[a['value'] for tag,a in nodes if tag=='input' and a.get('name')==f'quantity_{c[0]}[]']
    assert values==[raw] and raw not in response.text
    payload=response.text.split('<script id="merch-order-edit-data" type="application/json">',1)[1].split('</script>',1)[0]
    assert json.loads(payload)['articles'][0]['existing_items'][0]['quantity']==raw
    assert 'Unknown &lt;b&gt;' in response.text
    with app.app_context():
        article=db.session.get(MerchArticle,c[0]);article.is_active=False;article.name='PRIVATE_INACTIVE_METADATA';db.session.commit()
    response=post_order(client,form(c,'2'))
    assert response.status_code==400 and 'PRIVATE_INACTIVE_METADATA' not in response.text
    assert 'Diese übermittelte Auswahl' in response.text and 'ActiveBlue' in response.text


def test_get_uses_shared_controller_and_real_csrf_gate(app,client,catalogue):
    import re
    app.config['WTF_CSRF_ENABLED']=True
    response=client.get(PATH)
    assert response.status_code==200 and 'data-create-order="true"' in response.text
    assert 'order_edit_version' not in response.text
    assert 'js/v2/merch-order-edit.js' in response.text
    assert 'function addVariantRow(' not in response.text
    before=snapshot(app)
    assert post_order(client,form(catalogue)).status_code==400 and snapshot(app)==before
    data=form(catalogue);data['csrf_token']=re.search(r'name="csrf_token" value="([^"]+)"',response.text)[1]
    assert post_order(client,data).status_code==302
