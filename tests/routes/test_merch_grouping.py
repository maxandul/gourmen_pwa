"""A-056: grouping changes presentation, never the selected legacy order set."""
from contextlib import contextmanager

from flask import template_rendered
import pytest

from backend.extensions import db
from backend.models.member import Member
from backend.models.merch_order import MerchOrder, OrderStatus
from backend.models.merch_order_item import MerchOrderItem
from tests.routes.test_field_errors import Nodes
from tests.routes.test_merch_read_only import catalogue
from tests.services.test_audit_failure_boundary import seed


@pytest.fixture
def mixed_orders(app, catalogue, seed):
    with app.app_context():
        other = Member(vorname='Other', nachname='Buyer', email='other-grouping@example.test')
        other.set_password('SyntheticBuyer-472!')
        db.session.add(other)
        db.session.flush()
        # Existing BESTELLT: quantity 1, member 1900, supplier 2500.
        for index, status in enumerate([OrderStatus.WIRD_GELIEFERT, OrderStatus.GELIEFERT,
                                      OrderStatus.GELIEFERT], 2):
            quantity = index
            order = MerchOrder(member_id=other.id if index == 4 else seed[0],
                               order_number=f'SYNTHETIC-GROUP-{index}', status=status,
                               total_member_price_rappen=1900*quantity,
                               total_supplier_price_rappen=2500*quantity,
                               total_profit_rappen=-600*quantity)
            db.session.add(order)
            db.session.flush()
            db.session.add(MerchOrderItem(order_id=order.id, article_id=catalogue[0],
                variant_id=catalogue[2], quantity=quantity, unit_member_price_rappen=1900,
                unit_supplier_price_rappen=2500, total_member_price_rappen=1900*quantity,
                total_supplier_price_rappen=2500*quantity, total_profit_rappen=-600*quantity))
        db.session.commit()
        return seed[0], other.id


@contextmanager
def contexts(app):
    rendered = []
    def record(sender, template, context, **extra):
        if template.name != 'admin/merch/index.html':
            return
        if context['sort_by'] == 'member':
            orders = context['orders'] or []
            items = [item for order in orders for item in order.order_items]
            result = dict(count=len(orders), quantity=sum(i.quantity for i in items),
                          member=sum(i.total_member_price_rappen for i in items),
                          supplier=sum(i.total_supplier_price_rappen for i in items))
        else:
            stats = context['orders_total_stats'] or {}
            result = dict(count=context['orders_group_count'] or 0,
                          quantity=stats.get('total_quantity', 0),
                          member=stats.get('total_member_price', 0),
                          supplier=stats.get('total_supplier_price', 0))
        rendered.append(dict(result, status=context['status_filter'],
                             supplier_stats=context['total_stats']))
    template_rendered.connect(record, app)
    try:
        yield rendered
    finally:
        template_rendered.disconnect(record, app)


@pytest.mark.parametrize('status', ['', 'invalid', 'BESTELLT', 'WIRD_GELIEFERT', 'GELIEFERT'])
@pytest.mark.parametrize('member_filter', ['', 'id', 'text', 'missing'])
def test_both_groupings_keep_same_filtered_orders_and_sums(app, client, mixed_orders, status, member_filter):
    query = {'tab': 'orders', 'status': status}
    if member_filter == 'id':
        query['member_id'] = mixed_orders[0]
    elif member_filter == 'text':
        query['member'] = 'Other'
    elif member_filter == 'missing':
        query['member'] = 'No such buyer'
    with contexts(app) as rendered:
        for grouping in ['member', 'article', 'member']:
            response = client.get('/admin/merch', query_string=dict(query, sort=grouping))
            assert response.status_code == 200
            assert 'Sortierung' in response.text
            status_select = response.text.split('id="status"', 1)[1].split('</select>', 1)[0]
            chosen = [attrs['value'] for tag, attrs in Nodes(status_select).nodes
                      if tag == 'option' and 'selected' in attrs]
            assert chosen == ([status] if status in OrderStatus.__members__ else [])
    assert len(rendered) == 3
    assert rendered[0] == rendered[1] == rendered[2]
    assert rendered[0]['status'] == (status if status in OrderStatus.__members__ else None)
    if not status and not member_filter:
        assert rendered[0]['count'] == 4
        assert rendered[0]['quantity'] == 10
        assert rendered[0]['member'] == 19000 and rendered[0]['supplier'] == 25000
    with app.app_context():
        assert MerchOrder.query.count() == 4
        assert [o.status for o in MerchOrder.query.order_by(MerchOrder.id)] == [
            OrderStatus.BESTELLT, OrderStatus.WIRD_GELIEFERT,
            OrderStatus.GELIEFERT, OrderStatus.GELIEFERT]


def test_supplier_tab_still_only_contains_pending_orders(app, client, mixed_orders):
    with contexts(app) as rendered:
        response = client.get('/admin/merch?tab=supplier&sort=article')
    assert response.status_code == 200
    assert 'Ausstehende Bestellungen' in response.text
    assert rendered[0]['supplier_stats']['total_quantity'] == 1
