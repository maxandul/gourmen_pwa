"""Member-bound repeated submission, selection conflict and durable atomic result."""
from unittest.mock import patch
import pytest
from sqlalchemy import event as sa_event
from backend.extensions import db
from backend.models.member import Member
from backend.models.merch_order import MerchOrder, OrderStatus
from backend.models.merch_order_attempt import MerchOrderAttempt
from backend.models.merch_variant import MerchVariant
from tests.routes.test_merch_read_only import catalogue
from tests.services.test_audit_failure_boundary import seed
from tests.routes.test_merch_order_creation import form, observed
from tests.merch_attempt_helpers import with_attempt

PATH = '/member/merch/order'


def result(app):
    with app.app_context():
        return [(x.token_hash,x.request_hash,x.order_id) for x in MerchOrderAttempt.query.all()]


def test_same_attempt_replays_original_after_catalogue_and_order_changes(app, client, catalogue):
    data = with_attempt(client, form(catalogue))
    first = client.post(PATH, data=data)
    assert first.status_code == 302
    saved = result(app); assert len(saved) == 1
    with app.app_context():
        order = db.session.get(MerchOrder,saved[0][2]); order.status = OrderStatus.GELIEFERT
        variant = db.session.get(MerchVariant,catalogue[1]); variant.is_active = False
        variant.member_price_rappen = 999
        db.session.commit()
    with observed(app) as statements:
        again = client.post(PATH,data=data)
    assert again.status_code == 302 and again.location == first.location
    assert not any(x.startswith(('INSERT','UPDATE','DELETE')) for x in statements)
    assert result(app) == saved
    with app.app_context():
        assert MerchOrder.query.count() == 2
        assert db.session.get(MerchOrder,saved[0][2]).status == OrderStatus.GELIEFERT


def test_changed_selection_conflicts_but_new_form_is_new_order(app,client,catalogue):
    data = with_attempt(client,form(catalogue))
    assert client.post(PATH,data=data).status_code == 302
    saved=result(app)
    changed=dict(data, **{f'quantity_{catalogue[0]}[]':['3']})
    response=client.post(PATH,data=changed)
    assert response.status_code == 400 and 'anderen Auswahl' in response.text
    assert result(app)==saved
    assert client.post(PATH,data=with_attempt(client,form(catalogue))).status_code==302
    assert len(result(app))==2


@pytest.mark.parametrize('token',['', 'tampered', 'x'*513, 'foreign'])
def test_invalid_or_foreign_attempt_never_writes(app,client,catalogue,seed,token):
    if token=='foreign':
        from backend.services.merch_order_create import MerchOrderCreateService
        with app.app_context():
            token=MerchOrderCreateService.new_attempt(Member(id=seed[0]+999))
    with observed(app) as sql:
        response=client.post(PATH,data=dict(form(catalogue),order_attempt=token))
    assert response.status_code==400 and not result(app)
    assert not any(x.startswith(('INSERT','UPDATE','DELETE')) for x in sql)


@pytest.mark.parametrize('failure',['item','attempt','commit'])
def test_atomic_failure_keeps_attempt_retryable(app,client,catalogue,failure):
    from backend.models.merch_order_item import MerchOrderItem
    data=with_attempt(client,form(catalogue))
    def fail(*args):raise RuntimeError('synthetic private error')
    model=MerchOrderItem if failure=='item' else MerchOrderAttempt
    if failure=='commit':
        with patch.object(db.session,'commit',side_effect=fail):response=client.post(PATH,data=data)
    else:
        sa_event.listen(model,'before_insert',fail)
        try:response=client.post(PATH,data=data)
        finally:sa_event.remove(model,'before_insert',fail)
    assert response.status_code==400 and 'synthetic private error' not in response.text
    assert not result(app)
    with app.app_context():assert MerchOrder.query.count()==1
    assert client.post(PATH,data=data).status_code==302
    assert len(result(app))==1


def test_bad_selection_can_be_corrected_using_same_attempt(app,client,catalogue):
    data=with_attempt(client,form(catalogue,'0'))
    response=client.post(PATH,data=data)
    assert response.status_code==400 and data['order_attempt'] in response.text
    data[f'quantity_{catalogue[0]}[]']=['2']
    assert client.post(PATH,data=data).status_code==302
    assert len(result(app))==1
