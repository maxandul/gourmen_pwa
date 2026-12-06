"""A-106: real route query counts, bounded cards and retained filter navigation."""
import re
from urllib.parse import urlsplit,parse_qs
from datetime import datetime
from sqlalchemy import event as sa_event
import pytest
from backend.extensions import db
from backend.models.merch_order import MerchOrder,OrderStatus
from backend.models.merch_order_item import MerchOrderItem
from tests.routes.test_merch_read_only import catalogue
from tests.services.test_audit_failure_boundary import seed
from tests.routes.test_field_errors import Nodes


def populate(app,catalogue,seed,count):
    with app.app_context():
        for i in range(1,count):
            order=MerchOrder(member_id=seed[0],order_number=f'SYNTHETIC-SCALE-{i}',status=OrderStatus.BESTELLT,
                total_member_price_rappen=9500,total_supplier_price_rappen=12500,total_profit_rappen=-3000,
                created_at=datetime(2026,1,1))
            db.session.add(order);db.session.flush()
            for quantity in [2,3]:
                db.session.add(MerchOrderItem(order_id=order.id,article_id=catalogue[0],variant_id=catalogue[2],quantity=quantity,
                    unit_member_price_rappen=1900,unit_supplier_price_rappen=2500,
                    total_member_price_rappen=1900*quantity,total_supplier_price_rappen=2500*quantity,total_profit_rappen=-600*quantity))
        db.session.commit()
        return sorted(order.id for order in MerchOrder.query.all())


def cards(html):return [int(value) for value in re.findall(r'class="card" id="order-(\d+)"',html)]


@pytest.mark.parametrize('count',[5,40])
def test_item_queries_stay_bounded_and_pages_cover_all_orders(app,client,catalogue,seed,count):
    ids=populate(app,catalogue,seed,count)
    with app.app_context():engine=db.engine
    statements=[]
    def record(conn,cursor,statement,parameters,context,executemany):statements.append(statement.lower().lstrip())
    sa_event.listen(engine,'before_cursor_execute',record)
    try:response=client.get('/admin/merch?tab=orders')
    finally:sa_event.remove(engine,'before_cursor_execute',record)
    assert response.status_code==200
    item_queries=[sql for sql in statements if 'from merch_order_items_legacy' in sql]
    assert len(item_queries)==1
    assert not any(sql.startswith(('insert','update','delete')) for sql in statements)
    first=cards(response.text);assert len(first)==min(count,25)
    # Every generated order has two positions and five pieces; initial fixture has one.
    assert response.text.count('5 Stück')==len(first)-int(catalogue[3] in first)
    found=list(first)
    if count>25:
        second=client.get('/admin/merch?tab=orders&page=2');assert second.status_code==200
        found+=cards(second.text)
        assert 'Seite 2 von 2' in second.text and '40 Bestellungen' in second.text
    assert len(found)==len(set(found))==count and sorted(found)==ids
    print(f'orders={count}; first_page_cards={len(first)}; total_sql={len(statements)}; item_selects={len(item_queries)}')


def test_paging_links_and_status_return_keep_filter_context(app,client,catalogue,seed):
    populate(app,catalogue,seed,55)
    query={'tab':'orders','sort':'member','status':'BESTELLT','member_id':seed[0],'member':'Synthetic','page':2}
    response=client.get('/admin/merch',query_string=query);assert response.status_code==200
    nodes=Nodes(response.text).nodes
    links=[a for tag,a in nodes if tag=='a' and a.get('aria-label','').endswith('Bestellliste')]
    assert [parse_qs(urlsplit(a['href']).query)['page'] for a in links]==[['1'],['3']]
    for a in links:
        target=parse_qs(urlsplit(a['href']).query)
        for key in ['tab','sort','status','member_id','member']:assert target[key]==[str(query[key])]
    returns=[a['value'] for tag,a in nodes if tag=='input' and a.get('name')=='next']
    assert len(returns)==25
    for value in returns:
        target=urlsplit(value);params=parse_qs(target.query)
        assert params['page']==['2'] and params['member']==['Synthetic']
        assert target.fragment.startswith('order-')
    # Native status POST returns to the same filtered page even when the row leaves it.
    oid=cards(response.text)[0]
    updated=client.post(f'/admin/merch/orders/{oid}/status',data={'status':'WIRD_GELIEFERT','next':returns[0]})
    assert updated.status_code==302 and updated.location==returns[0]
    assert client.get(updated.location).status_code==200
    # Article grouping continues to aggregate the whole filtered set, not a card page.
    from tests.routes.test_merch_grouping import contexts
    with contexts(app) as rendered:
        aggregate=client.get('/admin/merch?tab=orders&sort=article&page=2')
    assert aggregate.status_code==200
    assert rendered[0]['count']==55 and rendered[0]['quantity']==271
    assert rendered[0]['member']==514900 and rendered[0]['supplier']==677500


@pytest.mark.parametrize('page', ['bad','0','-3','999'])
def test_invalid_or_out_of_range_page_keeps_orders_reachable(app,client,catalogue,seed,page):
    populate(app,catalogue,seed,40)
    response=client.get('/admin/merch',query_string={'tab':'orders','sort':'member','page':page,'member_id':seed[0]})
    if page=='999':
        assert response.status_code==302
        target=parse_qs(urlsplit(response.location).query)
        assert target['page']==['2'] and target['member_id']==[str(seed[0])]
        response=client.get(response.location)
        assert len(cards(response.text))==15
    else:
        assert response.status_code==200 and len(cards(response.text))==25


def test_empty_filtered_page_clamps_once_without_hiding_no_results(app,client,catalogue,seed):
    response=client.get('/admin/merch?tab=orders&sort=member&page=999&member=not-a-buyer')
    assert response.status_code==302
    assert parse_qs(urlsplit(response.location).query)['page']==['1']
    response=client.get(response.location)
    assert response.status_code==200 and cards(response.text)==[]
    assert 'Keine Bestellungen gefunden' in response.text
