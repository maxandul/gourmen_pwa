"""BillBro abrechnen ist nur Sache der Person, die organisiert (Entscheid 17.12.2026).

Vor dem Abschluss: weder Admin noch ``travel_manage``. Ein Admin, der nicht
organisiert, sieht das Event wie ein Mitglied. Ausweg: im Event die Organisation
uebernehmen. Nach dem Abschluss bleibt «Abrechnung korrigieren» wie bisher.

Dazu: kein «BillBro läuft» mehr (es gibt keinen offiziellen Start; die Phase in der
Statuszeile und der Knopf «BillBro» folgen ``billbro_started``) und keine
BillBro-Karte «Jetzt zu tun» ueber dem Tab BillBro.
"""
import re
from datetime import datetime, timedelta
from unittest.mock import Mock

import pytest

from backend.extensions import db
from backend.models.accounting import MemberClaim
from backend.models.event import Event, EventType
from backend.models.member import Funktion, Member, Role
from backend.models.participation import Participation
from backend.services.area_permissions import AreaPermissionService
from backend.services.notifier import NotifierService
from tests.conftest import auth_id
from tests.routes.test_billbro_finalization_boundary import snapshot
from tests.services.test_audit_failure_boundary import seed  # noqa: F401 (Fixture)
from tests.services.test_billbro_shares import round_data  # noqa: F401 (Fixture)

WIZARD = {'return_to': 'abrechnen'}

# Jede Route des Ablaufs vor dem Abschluss: (Pfad, Formulardaten).
SETTLE_ROUTES = [
    ('enter_bill', {'rechnungsbetrag': '150'}),
    ('set_payment', {'paid_by': 'mitglied', 'payer_member_id': '{guest}'}),
    ('set_total', {'gesamtbetrag_manual': '110'}),
    ('accept_suggested_total', {}),
    ('reset_bill', {}),
    ('undo_final', {}),
    ('toggle_status', {}),
    ('mark_absent/{guest}', {}),
    ('mark_present/{absent}', {}),
    ('esstypen', {'then': 'close', 'esstyp_{guest}': 'ALLIN'}),
    ('start_session', {}),
    ('send_reminder', {}),
    ('record_guess/{guest}', {'esstyp': 'SPARSAM', 'guess_amount': '99'}),
]


def login(client, member_id):
    with client.session_transaction() as state:
        state['_user_id'] = auth_id(client, member_id)
        state['_fresh'] = True


def new_member(app, name, role=Role.MEMBER, funktion=None):
    with app.app_context():
        member = Member(vorname='Synthetic', nachname=name, passwort_hash='unused', role=role,
                        password_changed_at=datetime(2026, 1, 1), email=f'{name.lower()}-settle@example.com')
        if funktion:
            member.funktion = funktion
        db.session.add(member)
        db.session.commit()
        return member.id


def change(app, ids, **values):
    with app.app_context():
        event = db.session.get(Event, ids[1])
        for key, value in values.items():
            setattr(event, key, value)
        db.session.commit()


def attend(app, ids, member_id):
    with app.app_context():
        db.session.add(Participation(event_id=ids[1], member_id=member_id, teilnahme=True,
                                     responded_at=datetime(2026, 1, 2)))
        db.session.commit()


def people(app, ids):
    """(anwesende Person ohne Organisation, als abwesend markierte Person)."""
    with app.app_context():
        guest, absent = [p for p in Participation.query.order_by(Participation.member_id)
                         if p.member_id != ids[0]][:2]
        absent.billbro_attendance = False
        db.session.commit()
        return guest.member_id, absent.member_id


def card(page):
    found = re.search(r'<section class="next-step.*?</section>', page, re.S)
    return found.group(0) if found else ''


def fill(text, **names):
    return text.format(**names) if isinstance(text, str) else text


def post_route(client, ids, path, data, guest, absent):
    names = dict(guest=guest, absent=absent)
    form = {fill(key, **names): fill(value, **names) for key, value in data.items()}
    return client.post(f'/billbro/{ids[1]}/{fill(path, **names)}', data={**WIZARD, **form})


@pytest.fixture
def notifier(monkeypatch):
    start, reminder = Mock(return_value=True), Mock(return_value=True)
    monkeypatch.setattr(NotifierService, 'send_billbro_start', start)
    monkeypatch.setattr(NotifierService, 'send_billbro_reminder', reminder)
    return start, reminder


# ---------- Server: jede Route vor dem Abschluss ----------

@pytest.mark.parametrize('path,data', SETTLE_ROUTES)
@pytest.mark.parametrize('attending', [False, True])
def test_admin_who_does_not_organize_is_rejected(app, client, round_data, notifier, path, data, attending):
    guest, absent = people(app, round_data)
    admin = new_member(app, 'Admin', Role.ADMIN)
    if attending:
        attend(app, round_data, admin)
    if path == 'esstypen':
        change(app, round_data, event_typ=EventType.AUSFLUG)  # Ess-Typen fuer andere: nur ohne GGL
    with app.app_context():
        assert AreaPermissionService.can_manage_event(db.session.get(Member, admin), db.session.get(Event, round_data[1]))
    login(client, admin)
    before = snapshot(app, round_data[1])
    response = post_route(client, round_data, path, data, guest, absent)
    assert response.status_code == 302
    assert snapshot(app, round_data[1]) == before
    assert not notifier[0].called and not notifier[1].called


def test_travel_manage_does_not_settle_someone_elses_trip(app, client, round_data, notifier):
    guest, absent = people(app, round_data)
    change(app, round_data, event_typ=EventType.AUSFLUG)
    traveller = new_member(app, 'Traveller', funktion=Funktion.REISEKOMMISSAR)
    with app.app_context():
        member, event = db.session.get(Member, traveller), db.session.get(Event, round_data[1])
        assert AreaPermissionService.can_manage_event(member, event)       # bearbeiten: ja
        assert not AreaPermissionService.can_settle_billbro(member, event)  # abrechnen: nein
    login(client, traveller)
    before = snapshot(app, round_data[1])
    for path, data in SETTLE_ROUTES:
        assert post_route(client, round_data, path, data, guest, absent).status_code == 302
    assert snapshot(app, round_data[1]) == before
    assert client.get(f'/events/{round_data[1]}/edit').status_code == 200


def test_organizer_settles_as_before(app, client, round_data, notifier):
    """Die Organisation kann jede Route nutzen (Ablauf im Detail: test_ux2_billbro_flow.py)."""
    guest, absent = people(app, round_data)
    ids = round_data

    def state():
        with app.app_context():
            event = db.session.get(Event, ids[1])
            return event.billbro_closed, event.rechnungsbetrag_rappen, event.gesamtbetrag_rappen

    assert post_route(client, ids, 'start_session', {}, guest, absent).status_code == 302 and notifier[0].called
    assert post_route(client, ids, 'send_reminder', {}, guest, absent).status_code == 302 and notifier[1].called
    assert post_route(client, ids, 'reset_bill', {}, guest, absent).status_code == 302 and state() == (False, None, None)
    assert post_route(client, ids, 'record_guess/{guest}', {'esstyp': 'SPARSAM', 'guess_amount': '99'}, guest, absent).status_code == 302
    assert post_route(client, ids, 'mark_present/{absent}', {}, guest, absent).status_code == 302
    assert post_route(client, ids, 'mark_absent/{absent}', {}, guest, absent).status_code == 302
    with app.app_context():
        parts = {p.member_id: p for p in Participation.query}
        assert parts[guest].guess_bill_amount_rappen == 9900 and not parts[absent].billbro_attending
        parts[ids[0]].guess_bill_amount_rappen = 9000
        db.session.commit()
    assert post_route(client, ids, 'toggle_status', {}, guest, absent).status_code == 302 and state()[0] is True
    assert post_route(client, ids, 'enter_bill', {'rechnungsbetrag': '100'}, guest, absent).status_code == 302
    assert post_route(client, ids, 'set_payment', {'paid_by': 'mitglied', 'payer_member_id': '{guest}'}, guest, absent).status_code == 302
    assert state() == (True, 10000, None)
    assert post_route(client, ids, 'set_total', {'gesamtbetrag_manual': '110'}, guest, absent).status_code == 302
    assert state() == (True, 10000, 11000)
    with app.app_context():
        assert MemberClaim.query.filter_by(event_id=ids[1]).count() >= 1


def test_organizer_sets_esstyp_for_others_without_ggl(app, client, round_data):
    guest, absent = people(app, round_data)
    change(app, round_data, event_typ=EventType.AUSFLUG, rechnungsbetrag_rappen=None, trinkgeld_rappen=None,
           bill_paid_by=None)
    assert post_route(client, round_data, 'esstypen', {'then': 'save', 'esstyp_{guest}': 'ALLIN'}, guest, absent).status_code == 302
    with app.app_context():
        assert Participation.query.filter_by(member_id=guest).one().esstyp.value == 'ALLIN'


@pytest.mark.parametrize('endpoint', ['set_total', 'accept_suggested_total'])
def test_admin_takes_over_the_organisation_and_settles(app, client, round_data, endpoint):
    admin = new_member(app, 'Admin', Role.ADMIN)
    login(client, admin)
    url = f'/billbro/{round_data[1]}/{endpoint}'
    before = snapshot(app, round_data[1])
    assert client.post(url, data={'gesamtbetrag_manual': '110'}).status_code == 302
    assert snapshot(app, round_data[1]) == before

    # Ausweg: im Event die Organisation uebernehmen (Bearbeiten bleibt fuer Admins).
    with app.app_context():
        event = db.session.get(Event, round_data[1])
        data = {'datum': event.datum.date().isoformat(), 'event_typ': event.event_typ.value, 'audience': 'all',
                'organisator_id': str(admin), 'allow_ratings': 'y', 'restaurant': 'Synthetic'}
    assert client.post(f'/events/{round_data[1]}/edit', data=data).status_code == 302
    with app.app_context():
        part = Participation.query.filter_by(member_id=admin).one()
        assert part.teilnahme is True
        part.esstyp = Participation.query.filter_by(member_id=round_data[0]).one().esstyp
        db.session.commit()
    assert client.post(url, data={'gesamtbetrag_manual': '110'}).status_code == 302
    with app.app_context():
        assert db.session.get(Event, round_data[1]).gesamtbetrag_rappen is not None

    # Wer abgegeben hat, rechnet nicht mehr ab.
    login(client, round_data[0])
    assert 'id="billbro-schritt"' not in client.get(f'/events/{round_data[1]}?tab=billbro').text


# ---------- Oberflaeche: Admin ohne Organisation sieht das Event wie ein Mitglied ----------

def test_admin_who_does_not_organize_sees_the_event_like_a_member(app, client, round_data):
    change(app, round_data, datum=datetime.utcnow(), rechnungsbetrag_rappen=None, trinkgeld_rappen=None)
    admin = new_member(app, 'Admin', Role.ADMIN)
    login(client, admin)

    # Nicht anwesend: kein Tab BillBro, keine BillBro-Aufgabe, Bearbeiten bleibt.
    page = client.get(f'/events/{round_data[1]}').text
    assert f'/events/{round_data[1]}/edit' in page
    assert 'BillBro starten' not in page and 'BillBro abrechnen' not in page and 'Zum Tab BillBro' not in page
    assert f'/events/{round_data[1]}?tab=billbro' not in page
    page = client.get(f'/events/{round_data[1]}?tab=billbro').text
    assert 'id="billbro-schritt"' not in page and 'id="tab-billbro"' not in page
    assert client.get(f'/events/{round_data[1]}/billbro-sync').status_code == 403
    response = client.get(f'/billbro/{round_data[1]}/abrechnen')
    assert response.status_code == 302 and 'schritt' not in response.location
    page = client.get('/events/').text
    assert 'btn--billbro' not in page

    # Anwesend: eigene Angaben wie jedes Mitglied, keine Schritte der Organisation.
    attend(app, round_data, admin)
    task = card(client.get(f'/events/{round_data[1]}').text)
    assert 'Gib deinen Ess-Typ und deine Schätzung an.' in task and '<span>Angaben machen</span>' in task
    page = client.get(f'/events/{round_data[1]}?tab=billbro').text
    assert 'id="billbro-angaben"' in page and 'id="billbro-schritt"' not in page
    assert 'mark_absent' not in page and 'billbro-settle.js' not in page
    assert client.get(f'/events/{round_data[1]}/billbro-sync').status_code == 200
    assert 'btn--billbro' in client.get('/events/').text


def test_after_finalization_the_correction_stays_with_admins(app, client, round_data):
    assert client.post(f'/billbro/{round_data[1]}/accept_suggested_total').status_code == 302
    change(app, round_data, datum=datetime.now() - timedelta(days=2))
    admin = new_member(app, 'Admin', Role.ADMIN)
    login(client, admin)
    page = client.get(f'/events/{round_data[1]}?tab=billbro').text
    assert 'BillBro ist abgeschlossen.' in page and 'Abrechnung korrigieren' in page
    assert client.get(f'/billbro/{round_data[1]}/correction').status_code == 200
    assert client.get(f'/events/{round_data[1]}/billbro-sync').status_code == 200


# ---------- C: keine BillBro-Karte ueber dem Tab BillBro ----------

def test_billbro_tab_shows_the_restaurant_hint_instead_of_a_card(app, client, seed):
    login(client, seed[0])
    client.post(f'/events/{seed[1]}/rsvp', data={'teilnahme': 'true'})
    change(app, seed, datum=datetime.utcnow(), restaurant=None)

    info = client.get(f'/events/{seed[1]}').text
    assert 'Erfasse zuerst das Restaurant. Danach kannst du BillBro starten.' in card(info)

    tab = client.get(f'/events/{seed[1]}?tab=billbro').text
    assert card(tab) == ''
    assert 'Restaurant fehlt' in tab and 'Erfasse zuerst das Restaurant. Danach kannst du BillBro starten.' in tab
    assert f'href="/events/{seed[1]}/edit"' in tab and '<span>Details erfassen</span>' in tab
    assert 'Schritt 1 von 5' not in tab and 'stepper' not in tab and 'name="esstyp"' not in tab
    assert 'billbro-settle.js' not in tab

    # Mit Restaurant: Karte auf «Infos», im Tab die Schritte ohne Karte darueber.
    change(app, seed, restaurant='Synthetic')
    assert 'Nach dem Essen kannst du hier BillBro starten.' in card(client.get(f'/events/{seed[1]}').text)
    tab = client.get(f'/events/{seed[1]}?tab=billbro').text
    assert card(tab) == '' and 'Schritt 1 von 5' in tab and 'Restaurant fehlt' not in tab


def test_started_billbro_shows_the_steps_even_without_restaurant(app, client, round_data):
    client.post(f'/events/{round_data[1]}/rsvp', data={'teilnahme': 'true'})  # Zusage mit Antwortzeit
    change(app, round_data, datum=datetime.utcnow(), restaurant=None, rechnungsbetrag_rappen=None,
           trinkgeld_rappen=None)
    tab = client.get(f'/events/{round_data[1]}?tab=billbro').text
    assert card(tab) == '' and 'Schritt 1 von 5' in tab and 'Restaurant fehlt' not in tab


def test_events_without_ggl_do_not_wait_for_a_restaurant(app, client, seed):
    login(client, seed[0])
    client.post(f'/events/{seed[1]}/rsvp', data={'teilnahme': 'true'})
    change(app, seed, datum=datetime.utcnow(), restaurant=None, event_typ=EventType.AUSFLUG)
    tab = client.get(f'/events/{seed[1]}?tab=billbro').text
    assert 'Restaurant fehlt' not in tab and 'Schritt 1 von 5' in tab


# ---------- A: kein «BillBro läuft»; Phase und Knopf folgen dem echten Start ----------

def test_event_list_never_says_billbro_runs(app, client, seed):
    """Es gibt keinen offiziellen Start: der Satz «BillBro läuft.» ist ganz weg (Entscheid 17.12.2026)."""
    login(client, seed[0])
    client.post(f'/events/{seed[1]}/rsvp', data={'teilnahme': 'true'})
    change(app, seed, datum=datetime.utcnow())
    guest = new_member(app, 'Guest')
    attend(app, seed, guest)

    page = client.get('/events/').text
    assert 'Du organisierst dieses Event.' in page and 'läuft' not in page
    assert 'btn--billbro' in page  # die Organisation kommt von hier in den Tab
    login(client, guest)
    page = client.get('/events/').text
    assert 'Du bist dabei.' in page and 'läuft' not in page
    assert 'btn--billbro' in page  # Monatsessen: eigene Angaben ab dem Eventtag
    assert 'BillBro: Angaben' not in client.get(f'/events/{seed[1]}').text  # Statuszeile der Eventseite

    # Jemand gibt den Ess-Typ an: die Eventseite nennt die Phase, die Liste bleibt ohne «läuft».
    assert client.post(f'/billbro/{seed[1]}/compute', data={'esstyp': 'NORMAL', 'guess_amount': '95'}).status_code == 302
    detail = client.get(f'/events/{seed[1]}').text
    assert 'BillBro: Angaben' in detail and 'läuft' not in detail
    assert 'läuft' not in client.get('/events/').text
    login(client, seed[0])
    assert 'läuft' not in client.get('/events/').text
    assert 'Schritt 1 von 5' in card(client.get(f'/events/{seed[1]}').text)


def test_event_without_ggl_offers_billbro_to_members_only_once_started(app, client, seed):
    change(app, seed, datum=datetime.utcnow(), event_typ=EventType.AUSFLUG)
    guest = new_member(app, 'Guest')
    attend(app, seed, guest)
    login(client, guest)
    assert 'btn--billbro' not in client.get('/events/').text
    with app.app_context():
        from backend.models.participation import Esstyp
        Participation.query.filter_by(member_id=guest).one().esstyp = Esstyp.NORMAL
        db.session.commit()
    page = client.get('/events/').text
    assert 'btn--billbro' in page and 'läuft' not in page


# ---------- Mitglieder: keine BillBro-Karte ueber dem Tab BillBro ----------

def test_member_cards_stay_off_the_billbro_tab(app, client, seed):
    change(app, seed, datum=datetime.utcnow())
    guest = new_member(app, 'Guest')
    attend(app, seed, guest)
    login(client, guest)
    url = f'/events/{seed[1]}'

    # Angaben fehlen: Karte auf «Infos» und «Bewertungen», im Tab BillBro nur das Formular.
    for tab in ('info', 'ratings'):
        task = card(client.get(f'{url}?tab={tab}').text)
        assert 'Gib deinen Ess-Typ und deine Schätzung an.' in task and '<span>Angaben machen</span>' in task
    page = client.get(f'{url}?tab=billbro').text
    assert card(page) == '' and 'id="billbro-angaben"' in page and 'name="guess_amount"' in page

    # Angaben gespeichert: «Warten auf die Abrechnung» ebenfalls nur ausserhalb des Tabs.
    assert client.post(f'/billbro/{seed[1]}/compute', data={'esstyp': 'NORMAL', 'guess_amount': '95'}).status_code == 302
    assert 'Deine Angaben sind gespeichert. Warten auf die Abrechnung.' in card(client.get(url).text)
    page = client.get(f'{url}?tab=billbro').text
    assert card(page) == '' and 'id="billbro-angaben"' in page and 'Angaben ändern' in page


def test_member_card_without_ggl_stays_off_the_billbro_tab(app, client, seed):
    change(app, seed, datum=datetime.utcnow(), event_typ=EventType.AUSFLUG)
    guest, other = new_member(app, 'Guest'), new_member(app, 'Other')
    attend(app, seed, guest)
    attend(app, seed, other)
    with app.app_context():
        from backend.models.participation import Esstyp
        Participation.query.filter_by(member_id=other).one().esstyp = Esstyp.NORMAL  # BillBro hat begonnen
        db.session.commit()
    login(client, guest)
    assert 'Wähle deinen Ess-Typ für BillBro.' in card(client.get(f'/events/{seed[1]}').text)
    page = client.get(f'/events/{seed[1]}?tab=billbro').text
    assert card(page) == '' and 'id="billbro-angaben"' in page


def test_cards_without_billbro_stay_on_the_billbro_tab(app, client, round_data):
    """Bewerten und Zahlen haben keinen BillBro-Bezug im Sinn der Doppelung: sie bleiben ueberall."""
    assert client.post(f'/billbro/{round_data[1]}/accept_suggested_total').status_code == 302
    change(app, round_data, datum=datetime.now() - timedelta(days=2), allow_ratings=True)
    task = card(client.get(f'/events/{round_data[1]}?tab=billbro').text)
    assert 'Wie war es im' in task and '<span>Bewerten</span>' in task
