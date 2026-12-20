"""A-055 bis UX-6a: Bearbeiten alter Bestellungen.

Seit UX-6a (M12) ist der alte Bestellweg abgeschaltet: eine fruehere Bestellung laesst sich
nur noch lesen. Die frueheren Tests des Bearbeitungsformulars entfallen; hier bleibt
belegt, dass die alte Adresse nichts mehr schreibt und fremde Bestellungen verborgen bleiben.
"""
from datetime import datetime
from sqlalchemy import event as sa_event
from backend.extensions import db
from backend.models.member import Member
from backend.models.merch_order import MerchOrder
from backend.models.merch_order_item import MerchOrderItem
from tests.conftest import auth_id
from tests.routes.test_merch_read_only import catalogue
from tests.services.test_audit_failure_boundary import seed


def test_old_edit_route_redirects_and_writes_nothing(app,client,catalogue):
    with app.app_context():engine=db.engine
    statements=[]
    def record(conn,cursor,sql,*args):statements.append(sql.lstrip().upper())
    sa_event.listen(engine,'before_cursor_execute',record)
    try:
        url=f'/member/merch/order/{catalogue[3]}/edit'
        for response in (client.get(url),client.post(url,data={'order_edit_version':'x'})):
            assert response.status_code==302 and response.headers['Location'].endswith(f'/member/merch/order/{catalogue[3]}')
    finally:sa_event.remove(engine,'before_cursor_execute',record)
    assert not any(sql.startswith(('INSERT','UPDATE','DELETE')) for sql in statements)
    with app.app_context():
        item=db.session.get(MerchOrderItem,catalogue[4]);assert item.quantity==1 and item.total_member_price_rappen==1900
        assert db.session.get(MerchOrder,catalogue[3]).total_member_price_rappen==1900


def test_foreign_order_stays_hidden(app,client,catalogue):
    with app.app_context():
        other=Member(vorname='Other',nachname='Synthetic',email='other-merch@example.test',passwort_hash='unused',password_changed_at=datetime(2026,1,1))
        db.session.add(other);db.session.commit();other_id=other.id
    with client.session_transaction() as state:state['_user_id']=auth_id(client,other_id);state['_fresh']=True
    assert client.get(f'/member/merch/order/{catalogue[3]}').status_code==404
    assert client.get(f'/member/merch/order/{catalogue[3]}/edit').status_code==404
