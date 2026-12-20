"""UX-6a Merch-Runden: Schritte, Betraege, Offene Posten, Bestellen (synthetische Daten)."""
from datetime import datetime

import pytest
from werkzeug.datastructures import MultiDict

from backend.extensions import db
from backend.models.accounting import ClaimStatus, ClaimType, MemberClaim
from backend.models.audit_event import AuditAction, AuditEvent
from backend.models.member import Funktion, Member
from backend.models.merch_article import MerchArticle
from backend.models.merch_round import MerchRound, MerchRoundOrder, MerchRoundOrderStatus as OS, MerchRoundStatus as RS
from backend.models.merch_variant import MerchVariant
from backend.services.merch_rounds import MerchRoundError, MerchRoundService as S, amounts_for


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
        reto, luca, nico = _member('Reto'), _member('Luca'), _member('Nico')
        shirt = MerchArticle(name='Shirt', base_supplier_price_rappen=3200, base_member_price_rappen=3200)
        hoodie = MerchArticle(name='Hoodie', base_supplier_price_rappen=5800, base_member_price_rappen=5800)
        db.session.add_all([shirt, hoodie])
        db.session.flush()
        v_shirt = MerchVariant(article_id=shirt.id, color='Navy', size='M', supplier_price_rappen=3200, member_price_rappen=3200)
        v_hoodie = MerchVariant(article_id=hoodie.id, color='Navy', size='L', supplier_price_rappen=5800, member_price_rappen=5800)
        db.session.add_all([v_shirt, v_hoodie])
        db.session.commit()
        yield dict(boss=boss, reto=reto, luca=luca, nico=nico, v_shirt=v_shirt, v_hoodie=v_hoodie)


def _round(c, subsidy='20.00'):
    form = MultiDict([('title', 'Winter 2027'), ('subsidy', subsidy), ('deadline', '2027-01-15'),
                      ('variant_ids', str(c['v_shirt'].id)), ('variant_ids', str(c['v_hoodie'].id))])
    return S.save_round(c['boss'], form)


def _items(rnd):
    return {ri.article_name: ri for ri in rnd.items}


def _order(rnd, member, shirt=0, hoodie=0):
    it = _items(rnd)
    return S.submit(member, rnd.id, MultiDict({f'qty-{it["Shirt"].id}': str(shirt), f'qty-{it["Hoodie"].id}': str(hoodie)}))


def test_rule_subsidy_is_capped_by_goods():
    assert amounts_for(9200, 2000).__dict__ == {'goods': 9200, 'subsidy': 2000, 'due': 7200}
    assert amounts_for(1500, 2000).__dict__ == {'goods': 1500, 'subsidy': 1500, 'due': 0}
    assert amounts_for(0, 2000).__dict__ == {'goods': 0, 'subsidy': 0, 'due': 0}


def test_only_managers_change_rounds(ctx):
    with pytest.raises(MerchRoundError):
        S.save_round(ctx['reto'], MultiDict({'title': 'X', 'subsidy': '0'}))
    assert MerchRound.query.count() == 0


def test_full_round_with_example_from_the_brief(ctx):
    rnd = _round(ctx)
    assert S.step(rnd) == 1 and rnd.subsidy_rappen == 2000
    S.open(ctx['boss'], rnd.id)
    assert S.step(rnd) == 2 and S.visible_to_member(rnd)

    assert _order(rnd, ctx['reto'], shirt=1, hoodie=1) == 'created'
    order = S.order_of(rnd, ctx['reto'])
    assert (order.goods_rappen, order.subsidy_rappen, order.due_rappen) == (9000, 2000, 7000)
    # A-052: gleiche Auswahl nochmals -> unveraendert; andere Auswahl -> geaendert
    assert _order(rnd, ctx['reto'], shirt=1, hoodie=1) == 'unchanged'
    assert _order(rnd, ctx['luca'], shirt=2) == 'created'
    assert _order(rnd, ctx['luca'], shirt=1) == 'changed'
    assert S.order_of(rnd, ctx['luca']).due_rappen == 1200
    assert [m.rufname for m in S.members_without_order(rnd)] == ['Boss', 'Nico']

    S.close(ctx['boss'], rnd.id)
    with pytest.raises(MerchRoundError):
        _order(rnd, ctx['nico'], shirt=1)
    S.mark_ordered(ctx['boss'], rnd.id)
    assert [(ri.article_name, q) for ri, q in S.collect_list(rnd)] == [('Hoodie', 1), ('Shirt', 2)]

    it = _items(rnd)
    prices = MultiDict({f'price-{it["Shirt"].id}': '32.00', f'price-{it["Hoodie"].id}': '60.00', 'invoice': '107.00'})
    preview = S.preview_prices(rnd, prices)
    assert preview.totals == (8200, 8400) and preview.claim_count == 2 and preview.claim_total == 8400
    assert MemberClaim.query.count() == 0  # Vorschau schreibt nichts

    assert S.set_prices(ctx['boss'], rnd.id, prices) == 2
    order = S.order_of(rnd, ctx['reto'])
    assert (order.goods_rappen, order.subsidy_rappen, order.due_rappen, order.status) == (9200, 2000, 7200, OS.VERRECHNET)
    claim = MemberClaim.query.filter_by(merch_round_order_id=order.id).one()
    assert (claim.claim_type, claim.expected_rappen, claim.member_id, claim.merch_order_id) == (ClaimType.MERCH, 7200, ctx['reto'].id, None)
    # Zweites Ausloesen legt keine weiteren Posten an
    with pytest.raises(MerchRoundError):
        S.set_prices(ctx['boss'], rnd.id, prices)
    assert MemberClaim.query.count() == 2
    assert S.split(rnd) == {'goods': 12400, 'members': 8400, 'subsidy': 4000, 'invoice': 10700, 'difference': -1700}

    S.receipt_done(ctx['boss'], rnd.id)
    S.mark_delivered(ctx['boss'], rnd.id)
    assert S.step(rnd) == 7 and S.member_step(order) == 3
    for o in S.active_orders(rnd):
        S.handover(ctx['boss'], rnd.id, o.id)
    assert not S.is_completed(rnd)  # noch nicht bezahlt
    for c in MemberClaim.query.all():
        c.status = ClaimStatus.BEGLICHEN
    db.session.commit()
    assert S.is_completed(rnd) and S.step(rnd) == 8 and S.member_step(order) == 4
    with pytest.raises(MerchRoundError):
        S.handover(ctx['boss'], rnd.id, order.id, undo=True)
    assert AuditEvent.query.filter_by(action=AuditAction.MERCH_ROUND_PRICES_SET).count() == 1


def test_no_claim_when_member_share_is_zero(ctx):
    rnd = _round(ctx, subsidy='40.00')
    S.open(ctx['boss'], rnd.id)
    _order(rnd, ctx['reto'], shirt=1)
    S.close(ctx['boss'], rnd.id)
    S.mark_ordered(ctx['boss'], rnd.id)
    it = _items(rnd)
    assert S.set_prices(ctx['boss'], rnd.id, MultiDict({f'price-{it["Shirt"].id}': '32'})) == 0
    order = S.order_of(rnd, ctx['reto'])
    assert order.due_rappen == 0 and S.is_paid(order)


def test_empty_and_invalid_orders_are_rejected(ctx):
    rnd = _round(ctx)
    S.open(ctx['boss'], rnd.id)
    with pytest.raises(MerchRoundError, match='mindestens einen'):
        _order(rnd, ctx['reto'])
    with pytest.raises(MerchRoundError) as exc:
        _order(rnd, ctx['reto'], shirt=11)
    assert exc.value.field_errors
    with pytest.raises(MerchRoundError):
        S.submit(ctx['reto'], rnd.id, MultiDict({'qty-9999': '1'}))
    assert MerchRoundOrder.query.count() == 0


def test_only_one_open_round_and_reopen_keeps_orders(ctx):
    first, second = _round(ctx), _round(ctx)
    S.open(ctx['boss'], first.id)
    with pytest.raises(MerchRoundError, match='nur eine Runde'):
        S.open(ctx['boss'], second.id)
    _order(first, ctx['reto'], shirt=1)
    S.close(ctx['boss'], first.id)
    S.reopen(ctx['boss'], first.id)
    assert first.status == RS.OFFEN and S.order_of(first, ctx['reto']).status == OS.EINGEREICHT
    S.close(ctx['boss'], first.id)
    S.mark_ordered(ctx['boss'], first.id)
    with pytest.raises(MerchRoundError):
        S.reopen(ctx['boss'], first.id)
    with pytest.raises(MerchRoundError):
        S.cancel(ctx['boss'], first.id, 'Lieferant faellt aus')


def test_cancel_round_needs_reason_and_keeps_orders_as_cancelled(ctx):
    rnd = _round(ctx)
    S.open(ctx['boss'], rnd.id)
    _order(rnd, ctx['reto'], shirt=1)
    with pytest.raises(MerchRoundError):
        S.cancel(ctx['boss'], rnd.id, '')
    assert S.cancel(ctx['boss'], rnd.id, 'Zu wenige Bestellungen') == 1
    order = S.order_of(rnd, ctx['reto'])
    assert rnd.status == RS.ABGEBROCHEN and order.status == OS.STORNIERT and S.step(rnd) is None
    assert S.member_status_text(order) == 'Runde abgebrochen'


def test_member_cancels_and_resubmits_same_row(ctx):
    rnd = _round(ctx)
    S.open(ctx['boss'], rnd.id)
    _order(rnd, ctx['reto'], shirt=1)
    assert S.cancel_order(ctx['reto'], rnd.id) is True
    assert S.order_of(rnd, ctx['reto']).status == OS.STORNIERT
    assert _order(rnd, ctx['reto'], hoodie=1) == 'created'
    assert MerchRoundOrder.query.count() == 1


def test_subsidy_change_recomputes_provisional_shares(ctx):
    rnd = _round(ctx)
    S.open(ctx['boss'], rnd.id)
    _order(rnd, ctx['reto'], shirt=1)
    S.save_round(ctx['boss'], MultiDict({'title': 'Winter 2027', 'subsidy': '10'}), rnd.id)
    assert S.order_of(rnd, ctx['reto']).due_rappen == 2200
    assert len(rnd.items) == 2  # Angebot nach dem Oeffnen unveraendert


def test_delete_only_in_draft(ctx):
    rnd = _round(ctx)
    S.open(ctx['boss'], rnd.id)
    with pytest.raises(MerchRoundError):
        S.delete(ctx['boss'], rnd.id)
    draft = _round(ctx)
    S.delete(ctx['boss'], draft.id)
    assert db.session.get(MerchRound, draft.id) is None


def test_open_takes_price_from_catalogue_at_opening(ctx):
    rnd = _round(ctx)
    ctx['v_shirt'].supplier_price_rappen = 3400
    db.session.commit()
    S.open(ctx['boss'], rnd.id)
    assert _items(rnd)['Shirt'].provisional_price_rappen == 3400
    ctx['v_shirt'].supplier_price_rappen = 3600
    db.session.commit()
    assert _items(rnd)['Shirt'].provisional_price_rappen == 3400


def test_reading_writes_nothing(ctx):
    rnd = _round(ctx)
    S.open(ctx['boss'], rnd.id)
    _order(rnd, ctx['reto'], shirt=1)
    db.session.commit()
    before = (AuditEvent.query.count(), MemberClaim.query.count())
    S.step(rnd), S.is_completed(rnd), S.totals(rnd), S.members_without_order(rnd), S.collect_csv(rnd)
    assert not db.session.dirty and not db.session.new
    assert (AuditEvent.query.count(), MemberClaim.query.count()) == before
