"""UX-6: Rechte der Merch-Seiten bleiben unveraendert.

BEFORE haelt den Stand vor UX-6 fest (master 412265d, mit diesem Test
aufgenommen): jede Merch-Adresse der Blueprints ``member`` und ``admin``, je
Rolle Gast, Mitglied (Besitzer der Testbestellung), anderes Mitglied,
Schatzmeister, Marketingchef, Bereichsfreigabe ``merch_manage``, widerrufene
Freigabe und Admin. AFTER beschreibt den Stand nach UX-6. Fuer
Formular-Adressen (POST) zaehlt nur, ob die Rolle an der Rechtepruefung
vorbeikommt; was die Aktion danach fachlich tut, ist nicht Gegenstand dieses
Tests.
"""
import re
from datetime import datetime

import pytest

from backend.extensions import db
from backend.models.member import Funktion, Member, Role
from backend.models.member_area_grant import MemberAreaGrant
from backend.models.merch_article import MerchArticle
from backend.models.merch_order import MerchOrder, OrderStatus
from backend.models.merch_order_item import MerchOrderItem
from backend.models.merch_round import (MerchOrderChangeKind, MerchOrderChangeState, MerchRound, MerchRoundItem,
                                        MerchRoundOrder, MerchRoundOrderChange, MerchRoundOrderItem, MerchRoundStatus)
from backend.models.merch_variant import MerchVariant
from tests.conftest import auth_id

ROLES = ('guest', 'owner', 'member', 'treasurer', 'marketing', 'grant', 'revoked', 'admin')
LOGIN = '302>/auth/login'


@pytest.fixture
def data(app):
    with app.app_context():
        def make(name, **kw):
            m = Member(vorname=name, nachname='Synthetic', email=f'{name.lower()}@example.test',
                       passwort_hash='unused', password_changed_at=datetime(2026, 1, 1), **kw)
            db.session.add(m)
            return m
        people = {
            'owner': make('Owner'),
            'member': make('Other'),
            'treasurer': make('Treasurer', funktion=Funktion.SCHATZMEISTER),
            'marketing': make('Marketing', funktion=Funktion.MARKETINGCHEF),
            'grant': make('Grant'),
            'revoked': make('Revoked'),
            'admin': make('Admin', role=Role.ADMIN),
        }
        db.session.flush()
        db.session.add(MemberAreaGrant(member_id=people['grant'].id, scope='merch_manage',
                                       granted_by=people['admin'].id))
        db.session.add(MemberAreaGrant(member_id=people['revoked'].id, scope='merch_manage',
                                       granted_by=people['admin'].id, revoked_at=datetime(2026, 1, 2)))
        article = MerchArticle(name='Synthetic Shirt', base_supplier_price_rappen=3000,
                               base_member_price_rappen=3000)
        db.session.add(article)
        db.session.flush()
        variant = MerchVariant(article_id=article.id, color='Navy', size='M',
                               supplier_price_rappen=3000, member_price_rappen=3000)
        db.session.add(variant)
        db.session.flush()
        order = MerchOrder(member_id=people['owner'].id, order_number='SYNTH-ORDER',
                           status=OrderStatus.BESTELLT, total_member_price_rappen=3000,
                           total_supplier_price_rappen=3000, total_profit_rappen=0)
        db.session.add(order)
        db.session.flush()
        db.session.add(MerchOrderItem(order_id=order.id, article_id=article.id, variant_id=variant.id,
                                      quantity=1, unit_member_price_rappen=3000,
                                      unit_supplier_price_rappen=3000, total_member_price_rappen=3000,
                                      total_supplier_price_rappen=3000, total_profit_rappen=0))
        # UX-6a: eine offene Runde mit einer Bestellung des Besitzers
        rnd = MerchRound(title='Synthetic Round', status=MerchRoundStatus.OFFEN, subsidy_rappen=1000,
                         created_by_id=people['admin'].id)
        db.session.add(rnd)
        db.session.flush()
        ri = MerchRoundItem(round_id=rnd.id, variant_id=variant.id, article_name='Synthetic Shirt',
                            color='Navy', size='M', provisional_price_rappen=3000)
        db.session.add(ri)
        db.session.flush()
        ro = MerchRoundOrder(round_id=rnd.id, member_id=people['owner'].id, goods_rappen=3000,
                             subsidy_rappen=1000, due_rappen=2000)
        db.session.add(ro)
        db.session.flush()
        db.session.add(MerchRoundOrderItem(order_id=ro.id, round_item_id=ri.id, quantity=1,
                                           submitted_price_rappen=3000))
        # UX-6b: ein offenes Ersatzangebot an den Besitzer
        offer = MerchRoundOrderChange(order_id=ro.id, kind=MerchOrderChangeKind.ERSATZ,
                                      state=MerchOrderChangeState.ANGEBOTEN, round_item_id=ri.id,
                                      item_label='Synthetic Shirt Navy · M', quantity=1, replacement_variant_id=variant.id,
                                      replacement_label='Synthetic Shirt Navy · M', replacement_price_rappen=3000,
                                      goods_before_rappen=3000, goods_after_rappen=3000, due_before_rappen=2000,
                                      due_after_rappen=2000, paid_rappen=0)
        db.session.add(offer)
        db.session.commit()
        ids = {key: m.id for key, m in people.items()}
        ids.update(article=article.id, variant=variant.id, order=order.id, round=rnd.id, round_order=ro.id,
                   offer=offer.id)
        return ids


def login_as(client, ids, role):
    if role == 'guest':
        return
    with client.session_transaction() as state:
        state['_user_id'] = auth_id(client, ids[role])
        state['_fresh'] = True


def get_urls(ids):
    o, a, v, r = ids['order'], ids['article'], ids['variant'], ids['round']
    return {
        'shop': '/member/merch',
        'shop_orders_tab': f'/member/merch?tab=orders&order_id={o}',
        'order_form': '/member/merch/order',
        'my_orders': '/member/merch/orders',
        'order_detail': f'/member/merch/order/{o}',
        'order_edit': f'/member/merch/order/{o}/edit',
        'admin_merch': '/admin/merch',
        'admin_tab_orders': '/admin/merch?tab=orders',
        'admin_tab_by_article': '/admin/merch?tab=orders&sort=article',
        'admin_tab_supplier': '/admin/merch?tab=supplier',
        'admin_tab_articles': '/admin/merch?tab=articles',
        'admin_orders': '/admin/merch/orders',
        'admin_order_detail': f'/admin/merch/orders/{o}',
        'admin_order_status_get': f'/admin/merch/orders/{o}/status',
        'admin_article_detail': f'/admin/merch/articles/{a}',
        'admin_article_new': '/admin/merch/articles/new',
        'admin_article_edit': f'/admin/merch/articles/{a}/edit',
        'admin_variant_new': f'/admin/merch/articles/{a}/variants/new',
        'admin_variant_edit': f'/admin/merch/variants/{v}/edit',
        # neu mit UX-6a
        'round': f'/member/merch/rounds/{r}',
        'admin_tab_runden': '/admin/merch?tab=runden',
        'admin_tab_sortiment': '/admin/merch?tab=sortiment',
        'admin_tab_frueher': '/admin/merch?tab=frueher',
        'admin_round_new': '/admin/merch/rounds/new',
        'admin_round_detail': f'/admin/merch/rounds/{r}',
        'admin_round_edit': f'/admin/merch/rounds/{r}/edit',
        'admin_round_prices': f'/admin/merch/rounds/{r}/prices',
        'admin_round_csv': f'/admin/merch/rounds/{r}/collect.csv',
        # neu mit UX-6b
        'admin_round_order': f'/admin/merch/rounds/{r}/orders/{ids["round_order"]}',
        'admin_round_outage': f'/admin/merch/rounds/{r}/outage',
    }


def post_urls(ids):
    o, a, v, r, ro = ids['order'], ids['article'], ids['variant'], ids['round'], ids['round_order']
    return {
        'order_create': '/member/merch/order',
        'order_edit': f'/member/merch/order/{o}/edit',
        'admin_order_status': f'/admin/merch/orders/{o}/status',
        'admin_order_status_alt': f'/admin/merch/orders/{o}/status-update',
        'admin_article_create': '/admin/merch/articles/new',
        'admin_article_edit': f'/admin/merch/articles/{a}/edit',
        'admin_variant_new': f'/admin/merch/articles/{a}/variants/new',
        'admin_variant_edit': f'/admin/merch/variants/{v}/edit',
        # neu mit UX-6a
        'round_check': f'/member/merch/rounds/{r}/check',
        'round_submit': f'/member/merch/rounds/{r}/submit',
        'round_cancel': f'/member/merch/rounds/{r}/cancel',
        'admin_round_create': '/admin/merch/rounds/new',
        'admin_round_save': f'/admin/merch/rounds/{r}/edit',
        'admin_round_action': f'/admin/merch/rounds/{r}/action',
        'admin_round_prices': f'/admin/merch/rounds/{r}/prices',
        'admin_round_receipt': f'/admin/merch/rounds/{r}/receipt',
        'admin_round_handover': f'/admin/merch/rounds/{r}/handover/{ro}',
        # neu mit UX-6b
        'round_offer_accept': f'/member/merch/rounds/{r}/offers/{ids["offer"]}/accept',
        'round_offer_decline': f'/member/merch/rounds/{r}/offers/{ids["offer"]}/decline',
        'admin_round_order_cancel': f'/admin/merch/rounds/{r}/orders/{ro}/cancel',
        'admin_round_order_offer': f'/admin/merch/rounds/{r}/orders/{ro}/offer',
        'admin_round_order_withdraw': f'/admin/merch/rounds/{r}/orders/{ro}/withdraw',
        'admin_round_order_missing': f'/admin/merch/rounds/{r}/orders/{ro}/missing',
        'admin_round_outage': f'/admin/merch/rounds/{r}/outage',
    }


def outcome(response, ids):
    """Kurzform: Statuscode, bei Weiterleitung mit Ziel ohne Query und Anker."""
    if response.status_code in (301, 302, 303, 307, 308):
        target = response.headers['Location'].split('?')[0].split('#')[0].replace('http://localhost', '')
        for key, segment in (('order', 'orders'), ('order', 'order'), ('article', 'articles'),
                             ('variant', 'variants'), ('round', 'rounds')):
            target = re.sub(r'/%s/%d(?=/|$)' % (segment, ids[key]), '/%s/{%s}' % (segment, key), target)
        return f'{response.status_code}>{target}'
    return str(response.status_code)


def get_matrix(app, ids):
    result = {}
    for key, path in get_urls(ids).items():
        result[key] = {}
        for role in ROLES:
            client = app.test_client()
            login_as(client, ids, role)
            result[key][role] = outcome(client.get(path), ids)
    return result


def passes_guard(app, ids, role, path):
    """True, wenn die Rolle an der Rechtepruefung vorbeikommt (weder 403/404 noch Anmeldung)."""
    client = app.test_client()
    login_as(client, ids, role)
    try:
        response = client.post(path, data={})
    except Exception:  # fachlicher Fehler nach der Rechtepruefung
        db.session.rollback()
        return True
    return outcome(response, ids) not in ('403', '404', LOGIN)


def hub_shows_merch_admin(app, ids, role):
    client = app.test_client()
    login_as(client, ids, role)
    return '/admin/merch' in client.get('/member/').get_data(as_text=True)


# Stand vor UX-6 (master 412265d). {order}, {article} = Testobjekte.
_ALL = {'guest': LOGIN, 'owner': '200', 'member': '200', 'treasurer': '200', 'marketing': '200',
        'grant': '200', 'revoked': '200', 'admin': '200'}
_MANAGE = {'guest': LOGIN, 'owner': '403', 'member': '403', 'treasurer': '403', 'marketing': '200',
           'grant': '200', 'revoked': '403', 'admin': '200'}
_OWNER_ONLY = {**{r: '404' for r in ROLES}, 'guest': LOGIN}


def _manage_redirect(target):
    return {**_MANAGE, **{r: f'302>{target}' for r in ('marketing', 'grant', 'admin')}}


BEFORE_GET = {
    'shop': _ALL,
    'shop_orders_tab': _ALL,
    'order_form': _ALL,
    'my_orders': _ALL,
    'order_detail': {**_OWNER_ONLY, 'owner': '302>/member/merch'},
    'order_edit': {**_OWNER_ONLY, 'owner': '200'},
    'admin_merch': _MANAGE,
    'admin_tab_orders': _MANAGE,
    'admin_tab_by_article': _MANAGE,
    'admin_tab_supplier': _MANAGE,
    'admin_tab_articles': _MANAGE,
    'admin_orders': _manage_redirect('/admin/merch'),
    'admin_order_detail': _MANAGE,
    'admin_order_status_get': _manage_redirect('/admin/merch/orders/{order}'),
    'admin_article_detail': _MANAGE,
    'admin_article_new': _MANAGE,
    'admin_article_edit': _MANAGE,
    'admin_variant_new': _manage_redirect('/admin/merch/articles/{article}/edit'),
    'admin_variant_edit': _manage_redirect('/admin/merch/articles/{article}/edit'),
}

_P_ALL = {'owner', 'member', 'treasurer', 'marketing', 'grant', 'revoked', 'admin'}
_P_MANAGE = {'marketing', 'grant', 'admin'}
BEFORE_POST = {
    'order_create': _P_ALL,
    'order_edit': {'owner'},
    'admin_order_status': _P_MANAGE,
    'admin_order_status_alt': _P_MANAGE,
    'admin_article_create': _P_MANAGE,
    'admin_article_edit': _P_MANAGE,
    'admin_variant_new': _P_MANAGE,
    'admin_variant_edit': _P_MANAGE,
}
BEFORE_HUB = {'guest': False, 'owner': False, 'member': False, 'treasurer': False,
              'marketing': True, 'grant': True, 'revoked': False, 'admin': True}

# Stand nach UX-6a: gleiche Rollen mit Zugriff; einzelne Ziele aendern sich, weil der alte
# Bestellweg abgeschaltet ist (M12) und fruehere Bestellungen nur noch gelesen werden.
def _all_redirect(target):
    return {**{r: f'302>{target}' for r in ROLES}, 'guest': LOGIN}


AFTER_GET = {
    **BEFORE_GET,
    'order_form': _all_redirect('/member/merch'),
    'my_orders': _all_redirect('/member/merch'),
    'order_detail': {**_OWNER_ONLY, 'owner': '200'},
    'order_edit': {**_OWNER_ONLY, 'owner': '302>/member/merch/order/{order}'},
    'admin_orders': _manage_redirect('/admin/merch'),
    # neu mit UX-6a: Runden fuer alle Mitglieder, Verwaltung nur mit merch_manage
    'round': _ALL,
    'admin_tab_runden': _MANAGE,
    'admin_tab_sortiment': _MANAGE,
    'admin_tab_frueher': _MANAGE,
    'admin_round_new': _MANAGE,
    'admin_round_detail': _MANAGE,
    'admin_round_edit': _MANAGE,
    'admin_round_prices': _manage_redirect('/admin/merch/rounds/{round}'),
    'admin_round_csv': _MANAGE,
}
AFTER_POST = {
    **BEFORE_POST,
    'round_check': _P_ALL,
    'round_submit': _P_ALL,
    'round_cancel': _P_ALL,
    'admin_round_create': _P_MANAGE,
    'admin_round_save': _P_MANAGE,
    'admin_round_action': _P_MANAGE,
    'admin_round_prices': _P_MANAGE,
    'admin_round_receipt': _P_MANAGE,
    'admin_round_handover': _P_MANAGE,
}
AFTER_HUB = dict(BEFORE_HUB)

# Stand nach UX-6a (master f0e4cc5) fuer UX-6b festgehalten: diese Adressen bleiben unveraendert.
UX6A_GET = dict(AFTER_GET)
UX6A_POST = dict(AFTER_POST)

# Neu mit UX-6b: Verwaltung wie die Runde (merch_manage); Ersatz annehmen/ablehnen nur das
# Mitglied der Bestellung (andere: 404).
AFTER_GET.update({
    'admin_round_order': _MANAGE,
    'admin_round_outage': _manage_redirect('/admin/merch/rounds/{round}'),
})
AFTER_POST.update({
    'round_offer_accept': {'owner'},
    'round_offer_decline': {'owner'},
    'admin_round_order_cancel': _P_MANAGE,
    'admin_round_order_offer': _P_MANAGE,
    'admin_round_order_withdraw': _P_MANAGE,
    'admin_round_order_missing': _P_MANAGE,
    'admin_round_outage': _P_MANAGE,
})
OWNER_ONLY_POST = {'round_offer_accept', 'round_offer_decline'}


def test_get_matrix_matches_after(app, data):
    assert get_matrix(app, data) == AFTER_GET


@pytest.mark.parametrize('key', list(AFTER_POST))
def test_post_guards_match_after(app, data, key):
    path = post_urls(data)[key]
    allowed = {role for role in ROLES if passes_guard(app, data, role, path)}
    assert allowed == AFTER_POST[key], key


def test_hub_link_matches_after(app, data):
    assert {r: hub_shows_merch_admin(app, data, r) for r in ROLES} == AFTER_HUB


def has_access(result):
    return result not in ('403', '404', LOGIN)


def test_same_roles_have_access_as_before():
    for key in BEFORE_GET:
        before = {r for r in ROLES if has_access(BEFORE_GET[key][r])}
        after = {r for r in ROLES if has_access(AFTER_GET[key][r])}
        assert before == after, key
    assert {k: AFTER_POST[k] for k in BEFORE_POST} == BEFORE_POST
    assert AFTER_HUB == BEFORE_HUB


def test_ux6a_addresses_unchanged_by_ux6b():
    assert {k: AFTER_GET[k] for k in UX6A_GET} == UX6A_GET
    assert {k: AFTER_POST[k] for k in UX6A_POST} == UX6A_POST


def test_new_round_pages_follow_existing_guards():
    """Neue Adressen: Mitgliederseiten wie der Shop, Verwaltung wie /admin/merch."""
    shop = {r for r in ROLES if has_access(BEFORE_GET['shop'][r])}
    manage = {r for r in ROLES if has_access(BEFORE_GET['admin_merch'][r])}
    for key, result in AFTER_GET.items():
        if key in BEFORE_GET:
            continue
        assert {r for r in ROLES if has_access(result[r])} == (shop if key == 'round' else manage), key
    for key, allowed in AFTER_POST.items():
        if key in BEFORE_POST:
            continue
        if key in OWNER_ONLY_POST:
            assert allowed == BEFORE_POST['order_edit'], key
            continue
        assert allowed == (BEFORE_POST['order_create'] if key.startswith('round_') else BEFORE_POST['admin_article_edit']), key
