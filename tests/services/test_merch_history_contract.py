from tests.merch_attempt_helpers import with_attempt
"""Cross-route catalogue/order history and late database rollback contracts."""
import pytest
from sqlalchemy import event as sa_event
from sqlalchemy.exc import OperationalError

from backend.extensions import db
from backend.models.merch_article import MerchArticle
from backend.models.merch_variant import MerchVariant
from backend.models.merch_order import MerchOrder
from backend.models.merch_order_item import MerchOrderItem
from tests.routes.test_merch_read_only import catalogue
from tests.services.test_audit_failure_boundary import seed
from tests.services.test_merch_variant_integrity import form as catalogue_form
from tests.services.test_merch_order_edit import form as edit_form, post
from tests.routes.test_merch_order_creation import snapshot, observed


def test_create_catalogue_reactivation_edit_and_price_change_preserve_history(app, client, catalogue):
    aid, active, historical, old_order, old_item = catalogue
    data = {f'color_{aid}[]': ['ActiveBlue'], f'size_{aid}[]': ['M'], f'quantity_{aid}[]': ['2']}
    assert client.post('/member/merch/order', data=with_attempt(client, data)).status_code == 302
    with app.app_context():
        order = MerchOrder.query.filter(MerchOrder.id != old_order).one()
        item = MerchOrderItem.query.filter_by(order_id=order.id).one()
        oid, iid = order.id, item.id
    path = f'/admin/merch/articles/{aid}/edit'
    assert client.post(path, data=catalogue_form(colors=['Green'], sizes=['L'])).status_code == 302
    assert client.post(path, data=catalogue_form(colors=[' activeblue ', 'Green'], sizes=['M', 'L'])).status_code == 302
    with app.app_context():
        item = db.session.get(MerchOrderItem, iid)
        assert (item.variant_id, item.unit_member_price_rappen, item.description_snapshot_source) == (active, 1500, 'order')
        assert item.description_snapshot == 'Synthetic catalogue ActiveBlue M'
        legacy = db.session.get(MerchOrderItem, old_item)
        assert legacy.variant_id == historical and legacy.description_snapshot_source == 'legacy_catalogue'
        assert legacy.description_snapshot == 'Synthetic catalogue HistoricalRed XL'
        variant = db.session.get(MerchVariant, active)
        assert variant.is_active and variant.member_price_rappen == 1500
        # A later genuine catalogue price represents a separate price-maintenance operation.
        variant.member_price_rappen, variant.supplier_price_rappen = 4500, 5000
        db.session.commit()
    ids = (aid, active, historical, oid, iid)
    data = edit_form(client, ids, quantity='3', color='ActiveBlue', size='M')
    assert post(client, ids, data).status_code == 302
    with app.app_context():
        item = db.session.get(MerchOrderItem, iid)
        assert (item.quantity, item.unit_member_price_rappen, item.total_member_price_rappen) == (3, 1500, 4500)
        assert item.display_name == 'Synthetic catalogue ActiveBlue M'
        order = db.session.get(MerchOrder, oid)
        assert (order.total_member_price_rappen, order.total_supplier_price_rappen) == (4500, 6000)
    before = snapshot(app)
    with observed(app) as sql:
        assert post(client, ids, data).status_code == 302
    assert snapshot(app) == before
    assert not any(s.startswith(('INSERT', 'UPDATE', 'DELETE')) for s in sql)


def test_unicode_equivalent_choices_reactivate_original_ids_and_prices(app, client, catalogue):
    aid = catalogue[0]
    path = f'/admin/merch/articles/{aid}/edit'
    assert client.post(path, data=catalogue_form(colors=['Grün', ' Gru\u0308n ', 'Navy\u00a0 Blue', ' navy blue '], sizes=['M', ' m '])).status_code == 302
    with app.app_context():
        variants = MerchVariant.query.filter_by(article_id=aid, is_active=True).all()
        assert {v.color for v in variants} == {'Grün', 'Navy Blue'}
        retained = {v.color: v.id for v in variants}
        assert MerchVariant.query.count() == 4
    assert client.post(path, data=catalogue_form(colors=['ActiveBlue'])).status_code == 302
    assert client.post(path, data=catalogue_form(colors=[' GRU\u0308N ', 'navy blue'], base_member_price_chf='29')).status_code == 302
    with app.app_context():
        variants = MerchVariant.query.filter_by(article_id=aid, is_active=True).all()
        assert {v.color: v.id for v in variants} == retained
        assert all(v.member_price_rappen == 2500 for v in variants)
        assert MerchVariant.query.count() == 4


@pytest.mark.parametrize('operation', ['catalogue', 'order'])
def test_late_insert_failure_restores_full_history_and_allows_retry(app, client, catalogue, operation):
    aid = catalogue[0]
    if operation == 'catalogue':
        path = f'/admin/merch/articles/{aid}/edit'
        data = catalogue_form(colors=['NewGreen'], sizes=['L'])
        model = MerchVariant
    else:
        with app.app_context():
            db.session.get(MerchVariant, catalogue[2]).is_active = True
            db.session.commit()
        path = f'/member/merch/order/{catalogue[3]}/edit'
        data = edit_form(client, catalogue, quantity='3')
        data.update({f'color_{aid}[]': ['HistoricalRed', 'ActiveBlue'], f'size_{aid}[]': ['XL', 'M'], f'quantity_{aid}[]': ['3', '2']})
        model = MerchOrderItem
    before = snapshot(app)
    reached = []
    def fail(mapper, connection, target):
        reached.append(target)
        raise OperationalError('synthetic-private-insert', {}, Exception('private-marker'))
    sa_event.listen(model, 'before_insert', fail)
    try:
        response = client.post(path, data=data)
    finally:
        sa_event.remove(model, 'before_insert', fail)
    assert reached and response.status_code == 400
    assert 'private-marker' not in response.text and 'synthetic-private-insert' not in response.text
    assert snapshot(app) == before
    assert client.post(path, data=data).status_code == 302
    with app.app_context():
        item = db.session.get(MerchOrderItem, catalogue[4])
        if operation == 'catalogue':
            assert item.description_snapshot_source == 'legacy_catalogue'
            assert not db.session.get(MerchVariant, catalogue[1]).is_active
        else:
            assert item.quantity == 3 and item.unit_member_price_rappen == 1900
            assert db.session.get(MerchOrder, catalogue[3]).total_member_price_rappen == 8700
