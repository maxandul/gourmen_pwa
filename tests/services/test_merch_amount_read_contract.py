from tests.merch_attempt_helpers import with_attempt
"""Cross-route exact amounts, read-only views and atomic financial transitions."""
import pytest
from sqlalchemy import event as sa_event

from backend.extensions import db
from backend.models.merch_article import MerchArticle
from backend.models.merch_variant import MerchVariant
from backend.models.merch_order import MerchOrder, OrderStatus
from backend.models.accounting import MemberClaim
from tests.routes.test_merch_read_only import catalogue
from tests.services.test_audit_failure_boundary import seed
from tests.routes.test_merch_prices import data as article_form
from tests.routes.test_merch_order_creation import snapshot, observed


@pytest.mark.parametrize('endpoint', ['status', 'status-update'])
@pytest.mark.parametrize('member_price,expected', [('9.99', 2997), ('0', 0)])
def test_exact_catalogue_order_read_delivery_and_retry(app, client, catalogue, endpoint, member_price, expected):
    assert client.post('/admin/merch/articles/new', data=article_form(base_member_price_chf=member_price)).status_code == 302
    with app.app_context():
        article = MerchArticle.query.filter_by(name='Synthetic retained article').one()
        aid = article.id
        variant = MerchVariant.query.filter_by(article_id=aid).one()
        assert (variant.member_price_rappen, variant.supplier_price_rappen) == (expected // 3, 1999)
    assert client.post('/member/merch/order', data=with_attempt(client, {f'color_{aid}[]': ['Blue'], f'size_{aid}[]': ['M'], f'quantity_{aid}[]': ['3']})).status_code == 302
    with app.app_context():
        order = MerchOrder.query.filter(MerchOrder.id != catalogue[3]).one()
        oid = order.id
        assert (order.total_member_price_rappen, order.total_supplier_price_rappen) == (expected, 5997)
    before = snapshot(app)
    with observed(app) as sql:
        for path in ['/member/merch', '/member/merch/order', f'/member/merch/order/{oid}/edit']:
            assert client.get(path).status_code == 200
    assert snapshot(app) == before
    assert not any(s.startswith(('INSERT', 'UPDATE', 'DELETE')) for s in sql)
    path = f'/admin/merch/orders/{oid}/{endpoint}'
    assert client.post(path, data={'status': 'WIRD_GELIEFERT'}).status_code == 302
    with app.app_context():
        claims = MemberClaim.query.filter_by(merch_order_id=oid).all()
        if expected:
            assert len(claims) == 1 and claims[0].expected_rappen == expected
            claims[0].register_payment(137)
            db.session.commit()
            claim_id = claims[0].id
        else:
            assert not claims
    assert client.post(path, data={'status': 'GELIEFERT'}).status_code == 302
    with app.app_context():
        order = db.session.get(MerchOrder, oid)
        assert order.status == OrderStatus.GELIEFERT and order.delivered_at is not None
        claims = MemberClaim.query.filter_by(merch_order_id=oid).all()
        if expected:
            assert [(c.id, c.expected_rappen, c.paid_rappen) for c in claims] == [(claim_id, 2997, 137)]
        else:
            assert not claims
        assert db.session.get(MerchOrder, catalogue[3]).status == OrderStatus.BESTELLT
    before = snapshot(app)
    with observed(app) as sql:
        assert client.post(path, data={'status': 'GELIEFERT'}).status_code == 302
    assert snapshot(app) == before
    assert not any(s.startswith(('INSERT', 'UPDATE', 'DELETE')) for s in sql)


@pytest.mark.parametrize('endpoint', ['status', 'status-update'])
def test_actual_database_error_during_claim_flush_rolls_back_and_retry_succeeds(app, client, catalogue, endpoint):
    before = snapshot(app)
    reached = []
    def fail(mapper, connection, claim):
        reached.append(claim.merch_order_id)
        # Execute against the same synthetic transaction: SQLite raises its own DBAPI error.
        connection.exec_driver_sql('SELECT * FROM synthetic_private_claim_failure')
    sa_event.listen(MemberClaim, 'before_insert', fail)
    path = f'/admin/merch/orders/{catalogue[3]}/{endpoint}'
    try:
        response = client.post(path, data={'status': 'GELIEFERT'})
    finally:
        sa_event.remove(MemberClaim, 'before_insert', fail)
    assert reached == [catalogue[3]] and response.status_code == 302
    assert snapshot(app) == before
    with client.session_transaction() as state:
        messages = str(state.get('_flashes'))
        assert 'nicht gespeichert' in messages and 'synthetic_private_claim_failure' not in messages
    assert client.post(path, data={'status': 'GELIEFERT'}).status_code == 302
    with app.app_context():
        order = db.session.get(MerchOrder, catalogue[3])
        assert order.status == OrderStatus.GELIEFERT and order.delivered_at is not None
        claim = MemberClaim.query.one()
        assert claim.merch_order_id == order.id and claim.expected_rappen == 1900
