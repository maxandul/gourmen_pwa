"""UX-6a: Seiten der Merch-Runden, eine ganze Runde ueber die Adressen (synthetische Daten)."""
import io
import re
from datetime import datetime

import pytest

from backend.extensions import db
from backend.models.accounting import ClaimType, MemberClaim, Receipt
from backend.models.member import Funktion, Member
from backend.models.merch_article import MerchArticle
from backend.models.merch_round import MerchRound, MerchRoundOrder, MerchRoundStatus as RS
from backend.models.merch_variant import MerchVariant
from backend.services.accounting import AccountingService
from tests.conftest import auth_id


def _member(name, **kw):
    m = Member(vorname=name, nachname='Synthetic', rufname=name, email=f'{name.lower()}@example.test',
               passwort_hash='unused', password_changed_at=datetime(2026, 1, 1), **kw)
    db.session.add(m)
    db.session.flush()
    return m


@pytest.fixture
def ids(app):
    with app.app_context():
        boss = _member('Boss', funktion=Funktion.MARKETINGCHEF)
        reto, luca = _member('Reto'), _member('Luca')
        shirt = MerchArticle(name='Shirt', base_supplier_price_rappen=3200, base_member_price_rappen=3200)
        db.session.add(shirt)
        db.session.flush()
        navy = MerchVariant(article_id=shirt.id, color='Navy', size='M', supplier_price_rappen=3200, member_price_rappen=3200)
        black = MerchVariant(article_id=shirt.id, color='Black', size='L', supplier_price_rappen=3000, member_price_rappen=3000)
        db.session.add_all([navy, black])
        db.session.commit()
        return dict(boss=boss.id, reto=reto.id, luca=luca.id, navy=navy.id, black=black.id)


def as_(client, member_id):
    with client.session_transaction() as state:
        state['_user_id'] = auth_id(client, member_id)
        state['_fresh'] = True
    return client


def round_items(app, round_id):
    with app.app_context():
        return {ri.color: ri.id for ri in db.session.get(MerchRound, round_id).items}


def test_full_round_through_the_pages(app, ids):
    boss, reto, luca = app.test_client(), app.test_client(), app.test_client()
    as_(boss, ids['boss']); as_(reto, ids['reto']); as_(luca, ids['luca'])

    # Verwaltung: Runde vorbereiten (Entwurf), Mitglieder sehen sie nicht
    page = boss.get('/admin/merch')
    assert page.status_code == 200 and 'Runde vorbereiten' in page.text and 'Gewinn' not in page.text
    assert 'Shirt' in boss.get('/admin/merch/rounds/new').text
    bad = boss.post('/admin/merch/rounds/new', data={'title': '', 'subsidy': 'x'})
    assert bad.status_code == 400 and 'form-field__error' in bad.text
    r = boss.post('/admin/merch/rounds/new', data={'title': 'Winter 2027', 'subsidy': '20.00', 'deadline': '2027-01-15',
                                                     'variant_ids': [str(ids['navy']), str(ids['black'])]})
    rid = int(re.search(r'/rounds/(\d+)', r.headers['Location']).group(1))
    assert 'Schritt 1 von 8' in boss.get(f'/admin/merch/rounds/{rid}').text
    assert reto.get(f'/member/merch/rounds/{rid}').status_code == 404
    assert 'Gerade keine Bestellrunde offen' in reto.get('/member/merch').text
    assert boss.get('/admin/merch/rounds/new').status_code == 302  # ein Entwurf reicht

    # Oeffnen: Hero auf dem Dashboard, Bestellformular mit Minus/Plus
    boss.post(f'/admin/merch/rounds/{rid}/action', data={'do': 'open'})
    assert 'Zum Shop' in reto.get('/dashboard/').text
    form = reto.get(f'/member/merch/rounds/{rid}')
    assert form.status_code == 200 and 'data-qty-step="1"' in form.text and 'Weiter zur Prüfung' in form.text
    it = round_items(app, rid)

    # A-048: leere Bestellung geht nicht; zu viel auch nicht
    empty = reto.post(f'/member/merch/rounds/{rid}/check', data={f'qty-{it["Navy"]}': '0'})
    assert empty.status_code == 400
    assert reto.post(f'/member/merch/rounds/{rid}/check', data={f'qty-{it["Navy"]}': '11'}).status_code == 400

    # Pruefen schreibt nichts, Einreichen speichert einmal (A-052)
    check = reto.post(f'/member/merch/rounds/{rid}/check', data={f'qty-{it["Navy"]}': '2'})
    assert check.status_code == 200 and 'Bestellung verbindlich einreichen' in check.text and '44.00' in check.text
    with app.app_context():
        assert MerchRoundOrder.query.count() == 0
    for _ in range(2):
        reto.post(f'/member/merch/rounds/{rid}/submit', data={f'qty-{it["Navy"]}': '2'})
    luca.post(f'/member/merch/rounds/{rid}/submit', data={f'qty-{it["Black"]}': '1'})
    with app.app_context():
        assert MerchRoundOrder.query.count() == 2
    shown = reto.get(f'/member/merch/rounds/{rid}')
    assert 'Bestellung ändern' in shown.text and 'Bestellung stornieren' in shown.text
    assert 'Zum Shop' not in reto.get('/dashboard/').text
    assert 'Eingereicht, Preise folgen' in reto.get('/member/merch').text
    assert 'Ohne Bestellung' in boss.get(f'/admin/merch/rounds/{rid}').text

    # Schliessen, beim Lieferanten bestellen, Sammelliste
    boss.post(f'/admin/merch/rounds/{rid}/action', data={'do': 'close'})
    detail = boss.get(f'/admin/merch/rounds/{rid}').text
    assert 'Sammelliste' in detail and 'Wieder öffnen' in detail
    csv = boss.get(f'/admin/merch/rounds/{rid}/collect.csv')
    assert csv.status_code == 200 and 'Navy;M;2' in csv.get_data(as_text=True)
    boss.post(f'/admin/merch/rounds/{rid}/action', data={'do': 'ordered'})

    # Preise: Vorschau schreibt nichts, Festlegen erstellt Offene Posten
    prices = {f'price-{it["Navy"]}': '33.00', f'price-{it["Black"]}': '30.00', 'invoice': '100.00'}
    preview = boss.post(f'/admin/merch/rounds/{rid}/prices', data=prices)
    assert preview.status_code == 200 and 'Preise festlegen' in preview.text
    with app.app_context():
        assert MemberClaim.query.count() == 0
    boss.post(f'/admin/merch/rounds/{rid}/prices', data={**prices, 'confirm': '1'})
    with app.app_context():
        claims = MemberClaim.query.filter_by(claim_type=ClaimType.MERCH).all()
        # Reto 66 - 20 = 46; Luca 30 - 20 = 10
        assert sorted(c.expected_rappen for c in claims) == [1000, 4600]
    assert boss.get(f'/admin/merch/rounds/{rid}/prices').status_code == 302
    dash = reto.get('/dashboard/').text
    assert 'Winter 2027' in dash and '46.00' in dash
    assert 'Überweise CHF 46.00' in reto.get(f'/member/merch/rounds/{rid}').text

    # Beleg: Schritt ohne Datei abschliessbar (N5)
    detail = boss.get(f'/admin/merch/rounds/{rid}').text
    assert 'Weiter ohne Beleg' in detail and '6660' in detail and 'Differenz' in detail
    boss.post(f'/admin/merch/rounds/{rid}/action', data={'do': 'receipt_done'})
    boss.post(f'/admin/merch/rounds/{rid}/action', data={'do': 'delivered'})

    # Verteilung: Uebergeben ohne Dialog, mit Rueckgaengig (N7)
    with app.app_context():
        reto_order = MerchRoundOrder.query.filter_by(member_id=ids['reto']).one().id
    boss.post(f'/admin/merch/rounds/{rid}/handover/{reto_order}', data={})
    assert 'Rückgängig' in boss.get(f'/admin/merch/rounds/{rid}').text
    boss.post(f'/admin/merch/rounds/{rid}/handover/{reto_order}', data={'undo': '1'})
    with app.app_context():
        assert db.session.get(MerchRoundOrder, reto_order).handed_over_at is None
        assert db.session.get(MerchRound, rid).status == RS.GELIEFERT


def test_receipt_upload_lands_in_accounting(app, ids, monkeypatch):
    boss = as_(app.test_client(), ids['boss'])
    r = boss.post('/admin/merch/rounds/new', data={'title': 'Beleg', 'subsidy': '0', 'variant_ids': [str(ids['navy'])]})
    rid = int(re.search(r'/rounds/(\d+)', r.headers['Location']).group(1))
    with app.app_context():
        rnd = db.session.get(MerchRound, rid)
        rnd.status = RS.PREISE_FEST
        db.session.commit()
    seen = {}

    def fake_upload(file, uploader, fiscal_year_id, **kw):
        seen.update(kw)
        receipt = Receipt(drive_file_id='synthetic', drive_file_name='beleg.pdf', drive_folder_id='synthetic',
                          uploader_id=uploader.id, display_name=kw.get('display_name'))
        db.session.add(receipt)
        db.session.commit()
        return receipt
    monkeypatch.setattr(AccountingService, 'upload_receipt', staticmethod(fake_upload))
    response = boss.post(f'/admin/merch/rounds/{rid}/receipt',
                         data={'file': (io.BytesIO(b'%PDF-1.4 synthetic'), 'beleg.pdf')},
                         content_type='multipart/form-data')
    assert response.status_code == 302
    with app.app_context():
        receipt = Receipt.query.one()
        assert receipt.merch_round_id == rid and seen['display_name'] == 'Merch Beleg'
    assert 'Beleg erledigt' in boss.get(f'/admin/merch/rounds/{rid}').text


def test_cancel_needs_reason_and_members_see_it(app, ids):
    boss, reto = as_(app.test_client(), ids['boss']), as_(app.test_client(), ids['reto'])
    r = boss.post('/admin/merch/rounds/new', data={'title': 'Kurz', 'subsidy': '0', 'variant_ids': [str(ids['navy'])]})
    rid = int(re.search(r'/rounds/(\d+)', r.headers['Location']).group(1))
    boss.post(f'/admin/merch/rounds/{rid}/action', data={'do': 'open'})
    it = round_items(app, rid)
    reto.post(f'/member/merch/rounds/{rid}/submit', data={f'qty-{it["Navy"]}': '1'})
    boss.post(f'/admin/merch/rounds/{rid}/action', data={'do': 'cancel', 'reason': ''})
    with app.app_context():
        assert db.session.get(MerchRound, rid).status == RS.OFFEN
    boss.post(f'/admin/merch/rounds/{rid}/action', data={'do': 'cancel', 'reason': 'Lieferant liefert nicht.'})
    page = reto.get(f'/member/merch/rounds/{rid}').text
    assert 'Lieferant liefert nicht.' in page and 'Du zahlst nichts.' in page
    assert 'Runde abgebrochen' in reto.get('/member/merch').text


def test_admin_tabs_and_old_tab_names(app, ids):
    boss = as_(app.test_client(), ids['boss'])
    assert 'Shirt' in boss.get('/admin/merch?tab=sortiment').text
    assert 'Shirt' in boss.get('/admin/merch?tab=articles').text
    assert 'Keine früheren Bestellungen' in boss.get('/admin/merch?tab=orders').text
    assert 'Noch keine laufende Bestellrunde' in boss.get('/admin/merch?tab=supplier').text


def test_article_pages_have_no_member_price_or_profit(app, ids):
    boss = as_(app.test_client(), ids['boss'])
    with app.app_context():
        aid = MerchArticle.query.one().id
    for url in (f'/admin/merch/articles/{aid}', f'/admin/merch/articles/{aid}/edit', '/admin/merch/articles/new'):
        text = boss.get(url).text
        assert 'Gewinn' not in text and 'Mitglieder-Preis' not in text and 'Bild-URL' not in text and 'Größe' not in text
