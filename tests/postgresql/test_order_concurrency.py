"""Real concurrent transactions: confirm the second backend waits on the first member lock."""
import pytest
from werkzeug.datastructures import MultiDict
from backend.extensions import db
from backend.models.member import Member
from backend.models.merch_article import MerchArticle
from backend.models.merch_variant import MerchVariant
from backend.models.merch_order import MerchOrder
from backend.models.merch_order_attempt import MerchOrderAttempt
from backend.services.merch_order_create import MerchOrderCreateService as Orders, OrderCreateError
from tests.postgresql.race_helpers import run_contended


@pytest.mark.parametrize('mode',['same','different_attempt','changed_selection'])
def test_concurrent_order_attempts_wait_and_preserve_exact_result(pgmodels,mode):
    app=pgmodels
    with app.app_context():
        member=Member(vorname='Synthetic',nachname='Race',email='race@example.test',passwort_hash='unused')
        article=MerchArticle(name='Synthetic race',base_member_price_rappen=100,base_supplier_price_rappen=200)
        db.session.add_all([member,article]);db.session.flush()
        variant=MerchVariant(article_id=article.id,color='Blue',size='M',member_price_rappen=100,supplier_price_rappen=200,is_active=True)
        db.session.add(variant);db.session.commit();uid,aid=member.id,article.id
        first_token=Orders.new_attempt(member)
        second_token=Orders.new_attempt(member) if mode=='different_attempt' else first_token
    def submit(which):
        actor=db.session.get(Member,uid)
        token=first_token if which=='first' else second_token
        quantity='2' if which=='second' and mode=='changed_selection' else '1'
        data=MultiDict({'order_attempt':token,f'color_{aid}[]':'Blue',f'size_{aid}[]':'M',f'quantity_{aid}[]':quantity})
        try:return ('ok',Orders.create(actor,data).id)
        except OrderCreateError:return ('conflict',None)
    left,right=run_contended(app,submit,lambda sql:'for no key update' in sql)
    assert left[0]=='ok'
    if mode=='same':assert right==left
    elif mode=='changed_selection':assert right[0]=='conflict'
    else:assert right[0]=='ok' and right[1]!=left[1]
    with app.app_context():
        expected=2 if mode=='different_attempt' else 1
        assert MerchOrder.query.count()==MerchOrderAttempt.query.count()==expected
