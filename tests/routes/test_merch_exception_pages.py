"""UX-6b: Seiten der Lieferausnahmen ueber die Adressen (synthetische Daten)."""
from datetime import datetime

import pytest
from werkzeug.datastructures import MultiDict

from backend.extensions import db
from backend.models.member import Funktion, Member
from backend.models.merch_article import MerchArticle
from backend.models.merch_round import MerchRound, MerchRoundOrder, MerchRoundStatus as RS
from backend.models.merch_variant import MerchVariant
from backend.services.merch_rounds import MerchRoundService as S
from tests.conftest import auth_id


def _member(name, **kw):
    m = Member(vorname=name, nachname='Synthetic', rufname=name, email=f'{name.lower()}@example.test',
               passwort_hash='unused', password_changed_at=datetime(2026, 1, 1), **kw)
    db.session.add(m)
    db.session.flush()
    return m


@pytest.fixture
def ids(app):
    """Runde Winter 2027 bis «Preise fest»: Nina Shirt + Hoodie (72.00), Alex Hoodie (40.00)."""
    with app.app_context():
        boss = _member('Boss', funktion=Funktion.MARKETINGCHEF)
        nina, alex = _member('Nina'), _member('Alex')
        shirt = MerchArticle(name='Shirt', base_supplier_price_rappen=3200, base_member_price_rappen=3200)
        hoodie = MerchArticle(name='Hoodie', base_supplier_price_rappen=5800, base_member_price_rappen=5800)
        db.session.add_all([shirt, hoodie])
        db.session.flush()
        vs = MerchVariant(article_id=shirt.id, color='Navy', size='M', supplier_price_rappen=3200, member_price_rappen=3200)
        vh = MerchVariant(article_id=hoodie.id, color='Navy', size='L', supplier_price_rappen=5800, member_price_rappen=5800)
        vg = MerchVariant(article_id=hoodie.id, color='Grau', size='L', supplier_price_rappen=6200, member_price_rappen=6200)
        db.session.add_all([vs, vh, vg])
        db.session.commit()
        rnd = S.save_round(boss, MultiDict([('title', 'Winter 2027'), ('subsidy', '20.00'),
                                            ('variant_ids', str(vs.id)), ('variant_ids', str(vh.id))]))
        S.open(boss, rnd.id)
        it = {ri.article_name: ri.id for ri in rnd.items}
        S.submit(nina, rnd.id, MultiDict({f'qty-{it["Shirt"]}': '1', f'qty-{it["Hoodie"]}': '1'}))
        S.submit(alex, rnd.id, MultiDict({f'qty-{it["Hoodie"]}': '1'}))
        S.close(boss, rnd.id)
        S.mark_ordered(boss, rnd.id)
        S.set_prices(boss, rnd.id, MultiDict({f'price-{it["Shirt"]}': '32.00', f'price-{it["Hoodie"]}': '60.00'}))
        orders = {o.member.rufname: o for o in rnd.orders}
        items = {i.round_item.article_name: i.id for i in orders['Nina'].items}
        return dict(boss=boss.id, nina=nina.id, alex=alex.id, round=rnd.id, grau=vg.id, hoodie_ri=it['Hoodie'],
                    nina_order=orders['Nina'].id, alex_order=orders['Alex'].id, nina_hoodie=items['Hoodie'])


def as_(client, member_id):
    with client.session_transaction() as state:
        state['_user_id'] = auth_id(client, member_id)
        state['_fresh'] = True
    return client


def test_cancel_with_preview_and_member_sees_struck_position(app, ids):
    boss, nina = as_(app.test_client(), ids['boss']), as_(app.test_client(), ids['nina'])
    base = f'/admin/merch/rounds/{ids["round"]}/orders/{ids["nina_order"]}'
    page = boss.get(base)
    assert page.status_code == 200 and 'Position stornieren' in page.text and 'Ersatz anbieten' in page.text
    form = {'item_id': ids['nina_hoodie'], 'quantity': '1', 'reason_kind': 'NICHT_LIEFERBAR',
            'reason': 'Beim Lieferanten ausverkauft.'}
    bad = boss.post(base + '/cancel', data={**form, 'quantity': '5'})
    assert bad.status_code == 400 and 'form-field__error' in bad.text
    preview = boss.post(base + '/cancel', data=form)
    assert preview.status_code == 200 and 'Storno bestätigen' in preview.text and '12.00' in preview.text
    with app.app_context():
        assert db.session.get(MerchRoundOrder, ids['nina_order']).due_rappen == 7200  # Vorschau schreibt nichts
    done = boss.post(base + '/cancel', data={**form, 'confirm': '1'})
    assert done.status_code == 302
    with app.app_context():
        order = db.session.get(MerchRoundOrder, ids['nina_order'])
        assert order.due_rappen == 1200 and S.claim_for(order).expected_rappen == 1200
    own = nina.get(f'/member/merch/rounds/{ids["round"]}')
    assert '<del>Hoodie</del>' in own.text and 'storniert: nicht lieferbar' in own.text
    assert 'Änderungen an deiner Bestellung' in own.text and 'Beim Lieferanten ausverkauft.' in own.text
    assert 'CHF 1' in own.text  # neuer Anteil 12.00


def test_offer_flow_member_accepts_from_dashboard(app, ids):
    boss, nina, alex = (as_(app.test_client(), ids[k]) for k in ('boss', 'nina', 'alex'))
    base = f'/admin/merch/rounds/{ids["round"]}/orders/{ids["nina_order"]}'
    form = {'item_id': ids['nina_hoodie'], 'variant_id': ids['grau'], 'price': '65.00', 'message': 'Gleich geschnitten.'}
    preview = boss.post(base + '/offer', data=form)
    assert preview.status_code == 200 and 'Angebot senden' in preview.text and '77.00' in preview.text
    assert boss.post(base + '/offer', data={**form, 'confirm': '1'}).status_code == 302
    assert 'wartet auf Zustimmung' in boss.get(base).text
    assert 'Ersatz angefragt' in boss.get(f'/admin/merch/rounds/{ids["round"]}').text
    dash = nina.get('/dashboard/')
    assert 'Merch: Ersatz bestätigen' in dash.text
    page = nina.get(f'/member/merch/rounds/{ids["round"]}')
    assert 'Ersatz annehmen' in page.text and 'von CHF 72.00 auf 77.00' in page.text
    offer_id = int(page.text.split('/offers/')[1].split('/')[0])
    assert alex.post(f'/member/merch/rounds/{ids["round"]}/offers/{offer_id}/accept').status_code == 404
    assert nina.post(f'/member/merch/rounds/{ids["round"]}/offers/{offer_id}/accept').status_code == 302
    with app.app_context():
        assert db.session.get(MerchRoundOrder, ids['nina_order']).due_rappen == 7700
    assert 'Merch: Ersatz bestätigen' not in nina.get('/dashboard/').text
    assert 'ersetzt durch Hoodie Grau · L' in nina.get(f'/member/merch/rounds/{ids["round"]}').text


def test_outage_page_preview_and_confirm(app, ids):
    boss = as_(app.test_client(), ids['boss'])
    url = f'/admin/merch/rounds/{ids["round"]}/outage'
    assert 'Ausführung fällt aus' in boss.get(f'/admin/merch/rounds/{ids["round"]}').text
    assert boss.get(url).status_code == 200
    missing = boss.post(url, data={'round_item_id': ids['hoodie_ri'], 'reason': ''})
    assert missing.status_code == 400
    preview = boss.post(url, data={'round_item_id': ids['hoodie_ri'], 'reason': 'Keine Hoodies mehr.'})
    assert preview.status_code == 200 and 'Für alle 2 stornieren' in preview.text
    done = boss.post(url, data={'round_item_id': ids['hoodie_ri'], 'reason': 'Keine Hoodies mehr.', 'confirm': '1'})
    assert done.status_code == 302
    with app.app_context():
        assert db.session.get(MerchRoundOrder, ids['alex_order']).due_rappen == 0


def test_missing_and_redelivery_on_handover(app, ids):
    boss = as_(app.test_client(), ids['boss'])
    with app.app_context():
        boss_m = db.session.get(Member, ids['boss'])
        S.receipt_done(boss_m, ids['round'])
        S.mark_delivered(boss_m, ids['round'])
    base = f'/admin/merch/rounds/{ids["round"]}/orders/{ids["nina_order"]}'
    assert 'Fehlt noch (Teillieferung)' in boss.get(base).text
    boss.post(base + '/missing', data={'item_id': ids['nina_hoodie'], 'missing': '1'})
    detail = boss.get(f'/admin/merch/rounds/{ids["round"]}').text
    assert '1 Artikel fehlt' in detail and 'Ausnahmen offen' in detail
    assert 'Nachlieferung übergeben' in boss.get(base).text
    boss.post(base + '/missing', data={'item_id': ids['nina_hoodie'], 'missing': '0'})
    with app.app_context():
        order = db.session.get(MerchRoundOrder, ids['nina_order'])
        assert sum(i.missing_quantity for i in order.items) == 0
        assert [c.kind.value for c in order.changes] == ['FEHLT', 'NACHLIEFERUNG']


def test_receipt_upload_refused_before_supplier_order(app, ids):
    boss = as_(app.test_client(), ids['boss'])
    with app.app_context():
        rnd = db.session.get(MerchRound, ids['round'])
        rnd.status = RS.GESCHLOSSEN
        db.session.commit()
    response = boss.post(f'/admin/merch/rounds/{ids["round"]}/receipt', data={})
    assert response.status_code == 302
    with boss.session_transaction() as state:
        assert any('ab «Beim Lieferanten bestellt»' in m for _c, m in state.get('_flashes', []))
