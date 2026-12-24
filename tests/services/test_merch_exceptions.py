"""UX-6b Lieferausnahmen: Storno, Ersatz, Teillieferung, Ausfall, Offener Posten (synthetische Daten).

Beispiel wie 10/2026 bestaetigt: Shirt 32.00 + Hoodie 60.00, Zuschuss 20.00 -> Eigenanteil 72.00.
"""
from datetime import date, datetime

import pytest
from werkzeug.datastructures import MultiDict

from backend.extensions import db
from backend.models.accounting import (Account, AccountKind, BankStatementImport, BankTransaction, BookingDirection,
                                       ClaimStatus, FiscalYear, MemberClaim)
from backend.models.audit_event import AuditAction, AuditEvent
from backend.models.claim_refund_payment import ClaimRefundPayment
from backend.models.member import Funktion, Member
from backend.models.merch_article import MerchArticle
from backend.models.merch_round import (MerchOrderChangeKind as CK, MerchOrderChangeState as CS, MerchRound,
                                        MerchRoundOrder, MerchRoundStatus as RS)
from backend.models.merch_variant import MerchVariant
from backend.services.claim_refunds import ClaimRefundService
from backend.services.merch_exceptions import MerchExceptionService as E
from backend.services.merch_rounds import MerchRoundError, MerchRoundService as S
from backend.services.payment_allocations import PaymentAllocationService


def _member(name, **kw):
    m = Member(vorname=name, nachname='Synthetic', rufname=name, email=f'{name.lower()}@example.test',
               passwort_hash='unused', password_changed_at=datetime(2026, 1, 1), **kw)
    db.session.add(m)
    db.session.flush()
    return m


@pytest.fixture
def ctx(app):
    with app.app_context():
        boss = _member('Boss', funktion=Funktion.MARKETINGCHEF)
        cash = _member('Cash', funktion=Funktion.SCHATZMEISTER)
        nina, alex = _member('Nina'), _member('Alex')
        shirt = MerchArticle(name='Shirt', base_supplier_price_rappen=3200, base_member_price_rappen=3200)
        hoodie = MerchArticle(name='Hoodie', base_supplier_price_rappen=5800, base_member_price_rappen=5800)
        db.session.add_all([shirt, hoodie])
        db.session.flush()
        v = dict(
            shirt=MerchVariant(article_id=shirt.id, color='Navy', size='M', supplier_price_rappen=3200, member_price_rappen=3200),
            hoodie=MerchVariant(article_id=hoodie.id, color='Navy', size='L', supplier_price_rappen=5800, member_price_rappen=5800),
            grau=MerchVariant(article_id=hoodie.id, color='Grau', size='L', supplier_price_rappen=6200, member_price_rappen=6200),
        )
        db.session.add_all(v.values())
        db.session.add_all([Account(code='3400', name='Synthetic merch', kind=AccountKind.INCOME),
                            Account(code='6710', name='Synthetic refunds', kind=AccountKind.EXPENSE)])
        db.session.commit()
        yield dict(boss=boss, cash=cash, nina=nina, alex=alex, **v)


def _round(c, upto=RS.PREISE_FEST, hoodie_price='60.00'):
    form = MultiDict([('title', 'Winter 2027'), ('subsidy', '20.00'),
                      ('variant_ids', str(c['shirt'].id)), ('variant_ids', str(c['hoodie'].id))])
    rnd = S.save_round(c['boss'], form)
    S.open(c['boss'], rnd.id)
    it = {ri.article_name: ri.id for ri in rnd.items}
    S.submit(c['nina'], rnd.id, MultiDict({f'qty-{it["Shirt"]}': '1', f'qty-{it["Hoodie"]}': '1'}))
    S.submit(c['alex'], rnd.id, MultiDict({f'qty-{it["Hoodie"]}': '1'}))
    S.close(c['boss'], rnd.id)
    if upto == RS.GESCHLOSSEN:
        return rnd
    S.mark_ordered(c['boss'], rnd.id)
    if upto == RS.BESTELLT:
        return rnd
    S.set_prices(c['boss'], rnd.id, MultiDict({f'price-{it["Shirt"]}': '32.00', f'price-{it["Hoodie"]}': hoodie_price}))
    if upto in (RS.BELEG_ERLEDIGT, RS.GELIEFERT):
        S.receipt_done(c['boss'], rnd.id)
    if upto == RS.GELIEFERT:
        S.mark_delivered(c['boss'], rnd.id)
    return rnd


def _order(rnd, member):
    return MerchRoundOrder.query.filter_by(round_id=rnd.id, member_id=member.id).one()


def _item(order, article):
    return next(i for i in order.items if i.round_item.article_name == article and i.round_item.color == 'Navy')


def _pay(c, order, amount, day=1):
    """Echte Bankzuordnung wie im Kontoauszug (Beleg fuer bezahlte Posten)."""
    fy = FiscalYear.query.filter_by(year=2027).first() or FiscalYear(year=2027, start_date=date(2027, 1, 1),
                                                                      end_date=date(2027, 12, 31))
    db.session.add(fy)
    db.session.flush()
    statement = BankStatementImport(fiscal_year_id=fy.id, filename='synthetic.csv', imported_by=c['cash'].id)
    db.session.add(statement)
    db.session.flush()
    tx = BankTransaction(import_id=statement.id, line_key=f'synthetic-merch-in-{order.id}-{day}',
                         booked_date=date(2027, 2, day), amount_rappen=amount, direction=BookingDirection.IN,
                         buchungstext='Synthetic')
    db.session.add(tx)
    db.session.commit()
    PaymentAllocationService.allocate(tx.id, expected_version=0, kind='claim', amount_rappen=amount,
                                      actor=c['cash'], claim_id=S.claim_for(order).id)
    return tx


def _outgoing(c, amount):
    statement = BankStatementImport.query.first()
    tx = BankTransaction(import_id=statement.id, line_key=f'synthetic-merch-out-{BankTransaction.query.count()}',
                         booked_date=date(2027, 3, 1), amount_rappen=amount, direction=BookingDirection.OUT,
                         buchungstext='Synthetic refund')
    db.session.add(tx)
    db.session.commit()
    return tx


def _cancel(c, rnd, order, article, qty=1, reason='NICHT_LIEFERBAR'):
    return E.cancel_item(c['boss'], rnd.id, order.id, MultiDict(
        {'item_id': str(_item(order, article).id), 'quantity': str(qty), 'reason_kind': reason,
         'reason': 'Beim Lieferanten ausverkauft.'}))


# ------------------------------------------------------------------ Storno
def test_cancel_before_pricing_changes_only_provisional_amounts(ctx):
    rnd = _round(ctx, RS.GESCHLOSSEN)
    nina = _order(rnd, ctx['nina'])
    assert (nina.goods_rappen, nina.due_rappen) == (9000, 7000)  # vorlaeufig 32 + 58
    change = _cancel(ctx, rnd, nina, 'Hoodie')
    assert (nina.goods_rappen, nina.subsidy_rappen, nina.due_rappen) == (3200, 2000, 1200)
    assert change.kind == CK.STORNO and (change.due_before_rappen, change.due_after_rappen) == (7000, 1200)
    assert S.claim_for(nina) is None
    # Preise festlegen rechnet mit der verbleibenden Position
    S.mark_ordered(ctx['boss'], rnd.id)
    it = {ri.article_name: ri.id for ri in rnd.items}
    S.set_prices(ctx['boss'], rnd.id, MultiDict({f'price-{it["Shirt"]}': '32.00', f'price-{it["Hoodie"]}': '60.00'}))
    assert S.claim_for(nina).expected_rappen == 1200
    assert dict((ri.article_name, q) for ri, q in S.collect_list(rnd)) == {'Shirt': 1, 'Hoodie': 1}


def test_cancel_unpaid_claim_sets_new_target(ctx):
    rnd = _round(ctx)
    nina = _order(rnd, ctx['nina'])
    assert S.claim_for(nina).expected_rappen == 7200
    _cancel(ctx, rnd, nina, 'Hoodie')
    claim = S.claim_for(nina)
    assert (claim.expected_rappen, claim.open_rappen, claim.status) == (1200, 1200, ClaimStatus.OFFEN)
    assert AuditEvent.query.filter_by(action=AuditAction.MERCH_ROUND_ORDER_CHANGE).count() == 1


def test_cancel_to_zero_keeps_claim_settled(ctx):
    rnd = _round(ctx)
    alex = _order(rnd, ctx['alex'])
    _cancel(ctx, rnd, alex, 'Hoodie')
    claim = S.claim_for(alex)
    assert alex.item_count == 0 and claim.expected_rappen == 0 and claim.status == ClaimStatus.BEGLICHEN
    assert S.is_paid(alex) and 'alles storniert' in E.flags(alex)


def test_paid_claim_gets_refund_need_and_bank_refund_closes_it(ctx):
    rnd = _round(ctx, RS.GELIEFERT)
    nina = _order(rnd, ctx['nina'])
    _pay(ctx, nina, 7200)
    assert S.is_paid(nina)
    preview, _data = E.preview_cancel(nina, MultiDict({'item_id': str(_item(nina, 'Hoodie').id), 'quantity': '1',
                                                       'reason_kind': 'NICHT_LIEFERBAR'}))
    assert (preview.after.due, preview.refund_after, preview.blocked) == (1200, 6000, None)
    assert 'Rückzahlungsbedarf' in preview.consequence
    change = _cancel(ctx, rnd, nina, 'Hoodie')
    claim = S.claim_for(nina)
    assert (claim.expected_rappen, claim.paid_rappen, claim.refund_due_rappen) == (1200, 7200, 6000)
    assert change.paid_rappen == 7200 and not S.is_paid(nina)
    assert E.flags(nina) == ['CHF 60.00 zurückzahlen'] and S.member_status_text(nina).startswith('Rückzahlung folgt')
    assert E.round_summary(rnd)['refund'] == 6000
    # Schatzmeister: Ausgang der Merch-Forderung zuordnen (L7 = R1)
    options = ClaimRefundService.available(ctx['cash'])
    assert [o['source'] for o in options] == [f'{claim.id}:m{change.id}']
    tx = _outgoing(ctx, 6000)
    with pytest.raises(Exception):
        ClaimRefundService.allocate(tx.id, claim.id, None, ctx['cash'], expected_version=0, amount_rappen=6000,
                                    merch_change_id=change.id + 99)
    payment = ClaimRefundService.allocate(tx.id, claim.id, None, ctx['cash'], expected_version=0,
                                          amount_rappen=6000, merch_change_id=change.id)
    assert payment.merch_change_id == change.id and payment.correction_id is None
    assert claim.refund_due_rappen == 0 and S.is_paid(nina)
    assert ClaimRefundService.available(ctx['cash']) == []


def test_paid_claim_without_bank_evidence_is_blocked(ctx):
    rnd = _round(ctx)
    nina = _order(rnd, ctx['nina'])
    claim = S.claim_for(nina)
    claim.paid_rappen, claim.status = 7200, ClaimStatus.BEGLICHEN  # ohne Bankzuordnung
    db.session.commit()
    with pytest.raises(MerchRoundError, match='Zuerst in der Buchhaltung'):
        _cancel(ctx, rnd, nina, 'Hoodie')
    db.session.refresh(nina)
    assert nina.due_rappen == 7200 and _item(nina, 'Hoodie').quantity == 1 and not nina.changes


def test_waived_claim_blocks_money_changes(ctx):
    rnd = _round(ctx, RS.GELIEFERT)
    nina = _order(rnd, ctx['nina'])
    claim = S.claim_for(nina)
    claim.status = ClaimStatus.ERLASSEN
    db.session.commit()
    with pytest.raises(MerchRoundError, match='erlassen'):
        _cancel(ctx, rnd, nina, 'Hoodie')
    # Teillieferung hat keine Geldfolge und geht
    E.set_missing(ctx['boss'], rnd.id, nina.id, _item(nina, 'Hoodie').id, '1')
    assert E.missing_count(nina) == 1


def test_cancel_validates_input_and_window(ctx):
    rnd = _round(ctx, RS.GESCHLOSSEN)
    nina = _order(rnd, ctx['nina'])
    with pytest.raises(MerchRoundError) as exc:
        E.cancel_item(ctx['boss'], rnd.id, nina.id, MultiDict({'item_id': str(_item(nina, 'Hoodie').id),
                                                                'quantity': '2', 'reason_kind': 'X'}))
    assert set(exc.value.field_errors) == {'quantity', 'reason_kind'}
    with pytest.raises(MerchRoundError, match='Berechtigung'):
        E.cancel_item(ctx['nina'], rnd.id, nina.id, MultiDict())
    S.reopen(ctx['boss'], rnd.id)
    with pytest.raises(MerchRoundError, match='Rundenschluss'):
        _cancel(ctx, rnd, nina, 'Hoodie')


# ------------------------------------------------------------------ Ersatz
def _offer(c, rnd, order, price='65.00', message='Grau ist gleich geschnitten.'):
    return E.offer_replacement(c['boss'], rnd.id, order.id, MultiDict(
        {'item_id': str(_item(order, 'Hoodie').id), 'variant_id': str(c['grau'].id), 'price': price,
         'message': message}))


def test_replacement_offer_accepted_by_member_takes_effect_at_once(ctx):
    rnd = _round(ctx, RS.GELIEFERT)
    nina = _order(rnd, ctx['nina'])
    _pay(ctx, nina, 7200)
    offer = _offer(ctx, rnd, nina)
    assert offer.state == CS.ANGEBOTEN and offer.due_after_rappen == 7700
    assert E.open_offer(nina) is offer and S.member_status_text(nina) == 'Ersatz bestätigen'
    assert E.offers_for_member(ctx['nina']) == [offer] and not S.is_completed(rnd)
    assert E.offer_preview(offer).open_after == 500
    with pytest.raises(MerchRoundError, match='schon ein Angebot'):
        _offer(ctx, rnd, nina)
    with pytest.raises(MerchRoundError, match='Ersatzangebot'):
        _cancel(ctx, rnd, nina, 'Hoodie')
    with pytest.raises(MerchRoundError, match='nicht gefunden'):
        E.accept_offer(ctx['alex'], rnd.id, offer.id)
    E.accept_offer(ctx['nina'], rnd.id, offer.id)
    assert offer.state == CS.ANGENOMMEN and offer.decided_by_id == ctx['nina'].id
    assert (nina.goods_rappen, nina.due_rappen) == (9700, 7700)
    claim = S.claim_for(nina)
    assert (claim.expected_rappen, claim.open_rappen, claim.status) == (7700, 500, ClaimStatus.TEILWEISE)
    assert E.flags(nina) == ['Nachzahlung CHF 5.00 offen']
    grau = next(ri for ri in rnd.items if ri.variant_id == ctx['grau'].id)
    assert grau.final_price_rappen == 6500
    assert ('Hoodie', 'Grau') in {(ri.article_name, ri.color) for ri, _q in S.collect_list(rnd)}
    with pytest.raises(MerchRoundError, match='nicht mehr offen'):
        E.decline_offer(ctx['nina'], rnd.id, offer.id)


def test_replacement_before_pricing_uses_catalogue_price(ctx):
    rnd = _round(ctx, RS.GESCHLOSSEN)
    alex = _order(rnd, ctx['alex'])
    offer = E.offer_replacement(ctx['boss'], rnd.id, alex.id, MultiDict(
        {'item_id': str(_item(alex, 'Hoodie').id), 'variant_id': str(ctx['grau'].id), 'price': '1.00'}))
    assert offer.replacement_price_rappen == 6200  # Einkaufspreis, nicht die Eingabe
    E.accept_offer(ctx['alex'], rnd.id, offer.id)
    assert (alex.goods_rappen, alex.due_rappen) == (6200, 4200) and S.claim_for(alex) is None


def test_declined_and_withdrawn_offers_change_nothing(ctx):
    rnd = _round(ctx)
    nina = _order(rnd, ctx['nina'])
    offer = _offer(ctx, rnd, nina)
    E.decline_offer(ctx['nina'], rnd.id, offer.id)
    assert offer.state == CS.ABGELEHNT and nina.due_rappen == 7200 and E.open_offer(nina) is None
    second = _offer(ctx, rnd, nina, price='62.00')
    E.withdraw_offer(ctx['boss'], rnd.id, nina.id)
    assert second.state == CS.ZURUECKGEZOGEN and S.claim_for(nina).expected_rappen == 7200


def test_offer_needs_effective_price_after_pricing_and_a_new_variant(ctx):
    rnd = _round(ctx)
    nina = _order(rnd, ctx['nina'])
    with pytest.raises(MerchRoundError) as exc:
        E.offer_replacement(ctx['boss'], rnd.id, nina.id, MultiDict(
            {'item_id': str(_item(nina, 'Hoodie').id), 'variant_id': str(ctx['shirt'].id), 'price': 'x'}))
    assert set(exc.value.field_errors) == {'variant_id', 'price'}


# ------------------------------------------------------------- Teillieferung
def test_partial_delivery_blocks_completion_until_redelivered(ctx):
    rnd = _round(ctx, RS.GELIEFERT)
    nina, alex = _order(rnd, ctx['nina']), _order(rnd, ctx['alex'])
    for order in (nina, alex):
        _pay(ctx, order, order.due_rappen, day=order.id)
    with pytest.raises(MerchRoundError):
        E.set_missing(ctx['boss'], rnd.id, nina.id, _item(nina, 'Hoodie').id, '2')
    E.set_missing(ctx['boss'], rnd.id, nina.id, _item(nina, 'Hoodie').id, '1')
    assert nina.due_rappen == 7200  # Teillieferung aendert keinen Betrag
    S.handover(ctx['boss'], rnd.id, nina.id)
    S.handover(ctx['boss'], rnd.id, alex.id)
    assert not S.is_completed(rnd) and S.step(rnd) == 7
    assert S.member_status_text(nina) == 'Bezahlt · übergeben · 1 Artikel fehlt noch'
    change = E.set_missing(ctx['boss'], rnd.id, nina.id, _item(nina, 'Hoodie').id, '0')
    assert change.kind == CK.NACHLIEFERUNG and change.quantity == 1
    assert S.is_completed(rnd) and S.step(rnd) == 8
    with pytest.raises(MerchRoundError, match='abgeschlossen'):
        _cancel(ctx, rnd, nina, 'Shirt')


def test_missing_only_from_goods_receipt(ctx):
    rnd = _round(ctx)
    nina = _order(rnd, ctx['nina'])
    with pytest.raises(MerchRoundError, match='Wareneingang'):
        E.set_missing(ctx['boss'], rnd.id, nina.id, _item(nina, 'Hoodie').id, '1')


def test_cancel_reduces_missing_quantity_first(ctx):
    rnd = _round(ctx, RS.GELIEFERT)
    nina = _order(rnd, ctx['nina'])
    E.set_missing(ctx['boss'], rnd.id, nina.id, _item(nina, 'Hoodie').id, '1')
    _cancel(ctx, rnd, nina, 'Hoodie')
    assert E.missing_count(nina) == 0 and nina.due_rappen == 1200
    assert [r[1] for r in E.cancelled_rows(nina)] == ['storniert: nicht lieferbar']


# ------------------------------------------------------------------ Ausfall
def test_outage_cancels_variant_for_everyone_with_preview(ctx):
    rnd = _round(ctx, RS.BESTELLT)
    hoodie = next(ri for ri in rnd.items if ri.article_name == 'Hoodie')
    rows = E.preview_outage(rnd, hoodie.id)
    assert [(r.order.member.rufname, r.before.due, r.after.due) for r in rows] == [('Alex', 3800, 0), ('Nina', 7000, 1200)]
    with pytest.raises(MerchRoundError, match='Grund'):
        E.outage(ctx['boss'], rnd.id, hoodie.id, '')
    changes = E.outage(ctx['boss'], rnd.id, hoodie.id, 'Lieferant liefert keine Hoodies mehr.')
    assert {c.kind for c in changes} == {CK.AUSFALL} and len(changes) == 2
    assert [ri.article_name for ri, _q in S.collect_list(rnd)] == ['Shirt']
    with pytest.raises(MerchRoundError, match='keiner Bestellung'):
        E.outage(ctx['boss'], rnd.id, hoodie.id, 'Noch einmal.')


def test_outage_not_before_supplier_order(ctx):
    rnd = _round(ctx, RS.GESCHLOSSEN)
    hoodie = next(ri for ri in rnd.items if ri.article_name == 'Hoodie')
    with pytest.raises(MerchRoundError, match='Lieferantenbestellung'):
        E.outage(ctx['boss'], rnd.id, hoodie.id, 'Zu frueh.')


# ------------------------------------------------------- Leitstellen-Befunde
def test_receipt_only_from_supplier_order_until_completion(ctx):
    rnd = _round(ctx, RS.GESCHLOSSEN)
    assert not S.can_attach_receipt(rnd)
    S.mark_ordered(ctx['boss'], rnd.id)
    assert S.can_attach_receipt(rnd)


def test_reopen_locks_other_open_round(ctx, monkeypatch):
    rnd = _round(ctx, RS.GESCHLOSSEN)
    seen = []
    from sqlalchemy.orm import Query
    original = Query.with_for_update

    def spy(self, *a, **kw):
        seen.append(self.column_descriptions[0]['entity'])
        return original(self, *a, **kw)
    monkeypatch.setattr(Query, 'with_for_update', spy)
    S.reopen(ctx['boss'], rnd.id)
    assert seen.count(MerchRound) == 2  # eigene Runde und die andere offene
