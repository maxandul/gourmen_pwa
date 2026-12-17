"""UX-2 Nachbesserung: BillBro abrechnen in 5 Schritten, Korrektur in 3 Schritten.

Je Befund der Leitstelle: A1-A4 (Ablauf), A2 (Angaben aendern), A5 (Korrektur mit
bisherigen Werten), B2 (jede Person abwesend/anwesend markierbar), B3 (zurueck zur
Anwesenheit, Rechnung bleibt), B4 (Events ohne GGL, Organisation nicht anwesend)
und die Rechte (nur Organisation/Berechtigte).
"""
import re
from datetime import datetime, time, timedelta

import pytest

from backend.extensions import db
from backend.models.accounting import MemberClaim
from backend.models.audit_event import AuditEvent
from backend.models.billbro_correction import BillBroCorrection
from backend.models.event import Event, EventType
from backend.models.participation import Esstyp, Participation
from tests.conftest import auth_id
from tests.routes.test_billbro_finalization_boundary import snapshot
from tests.services.test_audit_failure_boundary import seed  # noqa: F401 (Fixture)
from tests.services.test_billbro_correction import confirm, final_round, url  # noqa: F401 (Fixture)
from tests.services.test_billbro_shares import round_data  # noqa: F401 (Fixture)

WIZARD = {'return_to': 'abrechnen'}


def settle_url(ids, step=None):
    """Die Schritte stehen im Tab BillBro des Events (Entscheid 16.12.2026)."""
    return f'/events/{ids[1]}?tab=billbro' + (f'&schritt={step}' if step else '')


def post(client, ids, path, **data):
    return client.post(f'/billbro/{ids[1]}/{path}', data={**WIZARD, **data})


def others(app, ids):
    with app.app_context():
        return [p.member_id for p in Participation.query.filter(Participation.member_id != ids[0]).order_by(Participation.member_id)]


def give_guesses(app, ids, values=(9000, 9500, 11000)):
    with app.app_context():
        for part, guess in zip(Participation.query.order_by(Participation.member_id), values):
            part.guess_bill_amount_rappen = guess
        db.session.commit()


def without_bill(app, ids):
    """Zustand vor der Rechnung: Schaetzungen sind aenderbar (mit Rechnung gesperrt,
    siehe tests/routes/test_billbro_guess_lock.py)."""
    with app.app_context():
        event = db.session.get(Event, ids[1])
        event.rechnungsbetrag_rappen = event.trinkgeld_rappen = None
        db.session.commit()


def login(client, member_id):
    with client.session_transaction() as state:
        state['_user_id'] = auth_id(client, member_id)
        state['_fresh'] = True


def state(app, ids):
    with app.app_context():
        event = db.session.get(Event, ids[1])
        return (event.billbro_closed, event.rechnungsbetrag_rappen, event.gesamtbetrag_rappen)


@pytest.fixture
def no_ggl_round(app, client, round_data):
    """Event ohne GGL; die Organisation hat abgesagt, zwei Anwesende ohne Ess-Typ (B4)."""
    with app.app_context():
        event = db.session.get(Event, round_data[1])
        event.event_typ = EventType.AUSFLUG
        event.rechnungsbetrag_rappen = event.trinkgeld_rappen = event.bill_paid_by = None
        for part in event.participations:
            part.esstyp = None
            if part.member_id == round_data[0]:
                part.teilnahme = False
        db.session.commit()
    return round_data


# ---------- A1-A4: fuenf Schritte, jeder mit benanntem Zurueck ----------

def test_wizard_walks_through_five_steps(app, client, round_data):
    page = client.get(settle_url(round_data)).text
    # Wer organisiert, ist dabei: kein «Ich war nicht dabei» (Entscheid 16.12.2026).
    assert 'Schritt 1 von 5' in page and 'Ich war nicht dabei' not in page
    # Alles im Tab: keine eigene Seite, kein Knopf dorthin, keine zweite Karte «Deine Angaben».
    assert 'id="tab-billbro"' in page and 'id="billbro-schritt"' in page and 'tabs--wizard' in page
    assert '/abrechnen' not in page and 'card__title">Deine Angaben' not in page
    assert 'BillBro abrechnen · Schritt' not in page and 'billbro-settle.js' in page
    for label in ['Deine Angaben', 'Anwesen&shy;heit', 'Rechnung', 'Prüfen', 'Abschluss']:
        assert f'<span class="stepper__label">{label}' in page

    response = post(client, round_data, 'compute', esstyp='ALLIN', guess_amount='95')
    assert response.status_code == 302 and response.location.endswith('?tab=billbro&schritt=2#billbro-schritt')
    page = client.get(settle_url(round_data)).text
    assert 'Schritt 2 von 5' in page and page.count('Angaben fehlen</span>') == 2
    assert 'Zurück zu deinen Angaben' in page
    assert re.search(r'<button type="button" class="btn btn--primary" disabled[^>]*><span>Runde schliessen und weiter', page)

    # Solange Angaben fehlen, schliesst der Assistent die Runde nicht.
    response = post(client, round_data, 'toggle_status')
    assert response.location.endswith('?tab=billbro&schritt=2#billbro-schritt') and state(app, round_data)[0] is False

    give_guesses(app, round_data)
    response = post(client, round_data, 'toggle_status')
    assert response.location.endswith('?tab=billbro&schritt=3#billbro-schritt') and state(app, round_data)[0] is True
    page = client.get(response.location).text
    assert 'Schritt 3 von 5' in page and 'Zurück zur Anwesenheit' in page and 'data-settle-live' in page

    response = post(client, round_data, 'enter_bill', rechnungsbetrag='960', total_mode='suggested', paid_by='vereinskonto')
    assert response.status_code == 302
    page = client.get(settle_url(round_data)).text
    assert 'Schritt 4 von 5' in page and 'Zurück zur Rechnung' in page
    assert 'CHF 1’030.00' in page and 'Vorschlag der App' in page and 'Verbindlich abschliessen' in page
    assert state(app, round_data) == (True, 96000, None)

    assert post(client, round_data, 'accept_suggested_total').status_code == 302
    page = client.get(settle_url(round_data)).text
    # Nach dem Abschluss zeigt der Tab das Ergebnis wie fuer alle, ohne Schritte.
    assert 'BillBro ist abgeschlossen. 3 Anteile sind als Forderungen erfasst.' in page
    assert 'id="billbro-schritt"' not in page and 'id="billbro-anteil"' in page
    assert 'Abrechnung korrigieren' in page and 'billbro-settle.js' not in page
    assert state(app, round_data) == (True, 96000, 103000)


def test_old_settle_address_leads_into_the_tab(app, client, round_data):
    response = client.get(f'/billbro/{round_data[1]}/abrechnen')
    assert response.status_code == 302 and response.location.endswith(f'/events/{round_data[1]}?tab=billbro#billbro-schritt')
    response = client.get(f'/billbro/{round_data[1]}/abrechnen?schritt=2')
    assert response.location.endswith('?tab=billbro&schritt=2#billbro-schritt')
    # Auf dem Tab Infos fuehrt «Jetzt zu tun» in den Tab, nicht auf eine eigene Seite.
    with app.app_context():
        db.session.get(Event, round_data[1]).datum = datetime.now() - timedelta(days=1)
        db.session.commit()
    page = client.get(f'/events/{round_data[1]}').text
    assert 'BillBro abrechnen · Schritt 1 von 5' in page and '/abrechnen' not in page
    assert f'/events/{round_data[1]}?tab=billbro#billbro-schritt' in page


def test_member_sees_own_details_but_no_steps(app, client, round_data):
    login(client, others(app, round_data)[0])
    page = client.get(settle_url(round_data, 2)).text
    assert 'id="billbro-schritt"' not in page and 'tabs--wizard' not in page
    assert 'card__title">Deine Angaben' in page and 'Runde schliessen' not in page
    assert 'mark_absent' not in page and 'billbro-settle.js' not in page


def test_wizard_own_details_show_previous_values(app, client, round_data):
    without_bill(app, round_data)
    assert post(client, round_data, 'compute', esstyp='SPARSAM', guess_amount='95.50').status_code == 302
    page = client.get(settle_url(round_data, 1)).text
    assert 'Schritt 1 von 5' in page and 'value="95.50"' in page
    assert re.search(r'name="esstyp" value="SPARSAM" required checked', page)

    # Ungueltige Schaetzung: Fehler am Feld, Eingabe bleibt, Schritt 1 bleibt.
    response = post(client, round_data, 'compute', esstyp='NORMAL', guess_amount='abc')
    assert response.status_code == 400 and 'Schritt 1 von 5' in response.text
    assert 'aria-invalid="true"' in response.text and 'value="abc"' in response.text
    with app.app_context():
        own = Participation.query.filter_by(member_id=round_data[0]).one()
        assert own.esstyp == Esstyp.SPARSAM and own.guess_bill_amount_rappen == 9550


def test_detail_todo_names_the_open_step(app, client, round_data):
    with app.app_context():
        db.session.get(Event, round_data[1]).datum = datetime.now() - timedelta(days=1)
        db.session.commit()
    assert 'Schritt 1 von 5: Deine Angaben.' in client.get(f'/events/{round_data[1]}').text
    give_guesses(app, round_data)
    assert 'Schritt 2 von 5: Anwesenheit prüfen. 3 von 3 Anwesenden sind fertig.' in client.get(f'/events/{round_data[1]}').text
    post(client, round_data, 'toggle_status')
    assert 'Schritt 4 von 5: Prüfen und abschliessen.' in client.get(f'/events/{round_data[1]}').text


# ---------- A2: «Angaben aendern» zeigt die bisherigen Werte ----------

def test_detail_edit_own_details_is_prefilled_and_keeps_values_until_saved(app, client, round_data):
    # Als Mitglied (nicht Organisation): die Organisation hat ihre Angaben als Schritt 1.
    without_bill(app, round_data)
    member_id = others(app, round_data)[0]
    login(client, member_id)
    client.post(f'/billbro/{round_data[1]}/compute', data={'esstyp': 'ALLIN', 'guess_amount': '95'})
    page = client.get(f'/events/{round_data[1]}?tab=billbro').text
    assert 'angaben=aendern' in page and 'update_guess' not in page and 'name="guess_amount"' not in page

    page = client.get(f'/events/{round_data[1]}?tab=billbro&angaben=aendern').text
    assert 'value="95.00"' in page and 'Abbrechen' in page
    assert re.search(r'name="esstyp" value="ALLIN" required checked', page)
    with app.app_context():  # nur ansehen aendert nichts
        own = Participation.query.filter_by(member_id=member_id).one()
        assert own.esstyp == Esstyp.ALLIN and own.guess_bill_amount_rappen == 9500

    client.post(f'/billbro/{round_data[1]}/compute', data={'esstyp': 'NORMAL', 'guess_amount': '97'})
    with app.app_context():
        own = Participation.query.filter_by(member_id=member_id).one()
        assert own.esstyp == Esstyp.NORMAL and own.guess_bill_amount_rappen == 9700

    # Ungueltige Schaetzung: Fehler am Feld im Tab, Eingabe bleibt.
    response = client.post(f'/billbro/{round_data[1]}/compute', data={'esstyp': 'SPARSAM', 'guess_amount': 'abc'})
    assert response.status_code == 400 and 'id="guess_amount-error"' in response.text and 'value="abc"' in response.text
    assert 'id="billbro-schritt"' not in response.text

    # Nach dem Schliessen der Runde gibt es kein Bearbeiten mehr.
    with app.app_context():
        db.session.get(Event, round_data[1]).billbro_closed = True
        db.session.commit()
    page = client.get(f'/events/{round_data[1]}?tab=billbro&angaben=aendern').text
    assert 'name="guess_amount"' not in page and 'Die Runde ist geschlossen.' in page


# ---------- B2: jede Person bis zum Abschluss abwesend / anwesend markierbar ----------

def test_person_with_inputs_can_be_marked_absent_and_back(app, client, round_data):
    give_guesses(app, round_data)
    member_id = others(app, round_data)[0]
    page = client.get(settle_url(round_data, 2)).text
    assert page.count('Fertig</span>') == 2 and 'Fertig · organisiert</span>' in page
    assert f'/billbro/{round_data[1]}/mark_absent/{member_id}' in page

    response = post(client, round_data, f'mark_absent/{member_id}')
    assert response.location.endswith('?tab=billbro&schritt=2#billbro-schritt')
    page = client.get(response.location).text
    assert 'Anwesend (2)' in page and 'Zugesagt, als abwesend markiert' in page
    assert f'/billbro/{round_data[1]}/mark_present/{member_id}' in page
    with app.app_context():
        part = Participation.query.filter_by(member_id=member_id).one()
        assert part.teilnahme is True and not part.billbro_attending
        assert part.esstyp == Esstyp.NORMAL and part.guess_bill_amount_rappen == 9500

    assert post(client, round_data, f'mark_present/{member_id}').location.endswith('?tab=billbro&schritt=2#billbro-schritt')
    assert 'Anwesend (3)' in client.get(settle_url(round_data, 2)).text


def test_organizer_not_present_skips_own_details(app, client, round_data):
    # Aeltere Daten: die Organisation ist als abwesend erfasst (neu lehnt die App das ab).
    with app.app_context():
        Participation.query.filter_by(member_id=round_data[0]).one().billbro_attendance = False
        db.session.commit()
    for step in (None, 1):
        page = client.get(settle_url(round_data, step)).text
        assert 'Schritt 2 von 5' in page and 'Du bist nicht als anwesend erfasst' in page
        assert 'Zurück zu deinen Angaben' not in page


# ---------- B3: zurueck von der Rechnung zur Anwesenheit, Rechnung bleibt ----------

def test_back_to_attendance_keeps_bill_and_own_total(app, client, round_data):
    give_guesses(app, round_data)
    post(client, round_data, 'toggle_status')
    response = post(client, round_data, 'enter_bill', rechnungsbetrag='200', total_mode='own',
                    gesamtbetrag_manual='230', paid_by='mitglied', payer_member_id=str(round_data[0]))
    assert response.status_code == 302 and state(app, round_data) == (True, 20000, None)
    page = client.get(settle_url(round_data)).text
    assert 'Schritt 4 von 5' in page and 'Eigener Betrag' in page and 'CHF 230.00' in page
    assert 'name="gesamtbetrag_manual" value="230.00"' in page

    # Schritt 4 -> 3: nur Ansicht; Schritt 3 -> 2: Runde wieder offen, Rechnung bleibt.
    page = client.get(settle_url(round_data, 3)).text
    assert 'Schritt 3 von 5' in page and 'value="200.00"' in page and 'value="230.00"' in page
    assert 'Die gespeicherte Rechnung bleibt.' in page
    response = post(client, round_data, 'toggle_status')
    assert response.location.endswith('?tab=billbro&schritt=2#billbro-schritt') and state(app, round_data) == (False, 20000, None)
    assert 'Die Rechnung bleibt gespeichert.' in client.get(response.location).text

    # Anwesenheit aendern, wieder schliessen: GGL-Punkte folgen der neuen Anwesenheit.
    absent = others(app, round_data)[1]
    post(client, round_data, f'mark_absent/{absent}')
    response = post(client, round_data, 'toggle_status')
    assert response.location.endswith('?tab=billbro&schritt=3#billbro-schritt') and state(app, round_data) == (True, 20000, None)
    with app.app_context():
        parts = {p.member_id: p for p in Participation.query}
        assert parts[absent].points is None and parts[absent].rank is None
        assert sorted(p.points for p in parts.values() if p.points is not None) == [1, 2]
    page = client.get(settle_url(round_data)).text
    assert 'Schritt 4 von 5' in page and 'Eigener Betrag' in page

    response = post(client, round_data, 'set_total', gesamtbetrag_manual='230.00')
    assert response.status_code == 302 and state(app, round_data) == (True, 20000, 23000)
    with app.app_context():
        claims = MemberClaim.query.all()
        assert len(claims) == 1 and claims[0].creditor_member_id == round_data[0] and claims[0].expected_rappen == 11500
    assert 'BillBro ist abgeschlossen. 1 Anteil ist als Forderung erfasst.' in client.get(settle_url(round_data)).text


def test_own_total_below_bill_is_rejected_before_any_write(app, client, round_data):
    give_guesses(app, round_data)
    post(client, round_data, 'toggle_status')
    before = snapshot(app, round_data[1])
    response = post(client, round_data, 'enter_bill', rechnungsbetrag='200', total_mode='own',
                    gesamtbetrag_manual='150', paid_by='vereinskonto')
    assert response.status_code == 400 and 'Schritt 3 von 5' in response.text
    assert 'id="gesamtbetrag_manual-error"' in response.text and 'value="150"' in response.text and 'value="200"' in response.text
    assert snapshot(app, round_data[1]) == before


# ---------- B4: Event ohne GGL, Organisation nicht anwesend ----------

def test_no_ggl_event_can_be_settled_without_organizer_attending(app, client, no_ggl_round):
    first, second = others(app, no_ggl_round)
    page = client.get(settle_url(no_ggl_round)).text
    assert 'Schritt 2 von 5' in page and 'Anwesenheit und Ess-Typen' in page
    assert f'name="esstyp_{first}"' in page and page.count('Ess-Typ fehlt</span>') == 2
    assert 'guess_amount' not in page

    # Ohne Ess-Typen schliesst die Runde nicht.
    response = post(client, no_ggl_round, 'esstypen', then='close')
    assert response.location.endswith('?tab=billbro&schritt=2#billbro-schritt') and state(app, no_ggl_round)[0] is False

    # Ess-Typ setzen und eine Person als abwesend waehlen, nur speichern.
    response = post(client, no_ggl_round, 'esstypen', then='save', **{f'esstyp_{first}': 'ALLIN', f'esstyp_{second}': 'absent'})
    assert response.location.endswith('?tab=billbro&schritt=2#billbro-schritt')
    with app.app_context():
        parts = {p.member_id: p for p in Participation.query}
        assert parts[first].esstyp == Esstyp.ALLIN and parts[first].guess_bill_amount_rappen is None
        assert parts[second].teilnahme is True and not parts[second].billbro_attending
        assert parts[no_ggl_round[0]].teilnahme is False and parts[no_ggl_round[0]].esstyp is None
        audit = AuditEvent.query.order_by(AuditEvent.id.desc()).all()
        assert any((row.extra_json or {}).get('set_by_organizer') for row in audit)

    # «Ist da» holt die Person zurueck; danach Ess-Typ setzen und Runde schliessen.
    assert post(client, no_ggl_round, 'esstypen', present=str(second)).location.endswith('?tab=billbro&schritt=2#billbro-schritt')
    response = post(client, no_ggl_round, 'esstypen', then='close', **{f'esstyp_{second}': 'SPARSAM'})
    assert response.location.endswith('?tab=billbro&schritt=3#billbro-schritt') and state(app, no_ggl_round)[0] is True

    assert post(client, no_ggl_round, 'enter_bill', rechnungsbetrag='100', total_mode='suggested', paid_by='vereinskonto').status_code == 302
    assert post(client, no_ggl_round, 'accept_suggested_total').status_code == 302
    with app.app_context():
        event = db.session.get(Event, no_ggl_round[1])
        assert event.gesamtbetrag_rappen == 11000
        claims = MemberClaim.query.all()
        assert {c.member_id for c in claims} == {first, second} and sum(c.expected_rappen for c in claims) == 11000
        assert all(p.guess_bill_amount_rappen is None and p.points is None for p in Participation.query)


def test_organizer_esstyp_rejects_invalid_value_without_partial_write(app, client, no_ggl_round):
    first, second = others(app, no_ggl_round)
    before = snapshot(app, no_ggl_round[1])
    response = post(client, no_ggl_round, 'esstypen', then='save', **{f'esstyp_{first}': 'NORMAL', f'esstyp_{second}': 'RIESIG'})
    assert response.location.endswith('?tab=billbro&schritt=2#billbro-schritt')
    assert snapshot(app, no_ggl_round[1]) == before


# ---------- Rechte: nur Organisation / Berechtigte ----------

def test_organizer_esstyp_only_for_organizer_and_only_without_ggl(app, client, round_data, no_ggl_round):
    first, second = others(app, no_ggl_round)
    login(client, first)
    before = snapshot(app, no_ggl_round[1])
    response = client.post(f'/billbro/{no_ggl_round[1]}/esstypen', data={**WIZARD, 'then': 'close', f'esstyp_{second}': 'ALLIN'})
    assert response.status_code == 302 and 'schritt' not in response.location
    assert snapshot(app, no_ggl_round[1]) == before
    # Die alte Adresse leitet Mitglieder ohne Schritt-Anker in den Tab; dort stehen keine Schritte.
    response = client.get(f'/billbro/{no_ggl_round[1]}/abrechnen')
    assert response.status_code == 302 and response.location.endswith('?tab=billbro')
    assert 'id="billbro-schritt"' not in client.get(settle_url(no_ggl_round, 2)).text
    assert client.post(f'/billbro/{no_ggl_round[1]}/toggle_status', data=WIZARD).status_code == 302
    assert client.post(f'/billbro/{no_ggl_round[1]}/mark_absent/{second}', data=WIZARD).status_code == 302
    assert snapshot(app, no_ggl_round[1]) == before
    assert client.get(url(no_ggl_round)).status_code == 403
    assert client.post(url(no_ggl_round), data={'action': 'edit'}).status_code == 403

    # Monatsessen (GGL): die Organisation setzt keine Ess-Typen fuer andere.
    login(client, no_ggl_round[0])
    with app.app_context():
        db.session.get(Event, no_ggl_round[1]).event_typ = EventType.MONATSESSEN
        db.session.commit()
    before = snapshot(app, no_ggl_round[1])
    assert post(client, no_ggl_round, 'esstypen', then='save', **{f'esstyp_{second}': 'ALLIN'}).status_code == 302
    assert snapshot(app, no_ggl_round[1]) == before


def test_organizer_esstyp_blocked_after_finalization(app, client, final_round):
    member_id = others(app, final_round)[0]
    before = snapshot(app, final_round[1])
    response = post(client, final_round, 'esstypen', then='save', **{f'esstyp_{member_id}': 'ALLIN'})
    assert response.status_code in (302, 400, 409)
    assert snapshot(app, final_round[1]) == before


# ---------- A5: Korrektur in 3 Schritten, bisherige Werte eingetragen ----------

def test_correction_three_steps_prefilled_back_keeps_entries(app, client, final_round):
    with app.app_context():
        # Beginn gesetzt: die Vorschau muss auch die Uhrzeit in den Stand aufnehmen koennen.
        db.session.get(Event, final_round[1]).beginn = time(19, 30)
        db.session.commit()
        parts = Participation.query.order_by(Participation.member_id).all()
        pid, other_pid = parts[0].id, parts[1].id

    page = client.get(url(final_round)).text
    assert 'Schritt 1 von 3' in page and 'Bisher: Normal' in page
    assert 'id="correction-invoice" name="invoice" type="text" inputmode="decimal" value="100.00"' in page
    assert 'id="correction-total" name="total" type="text" inputmode="decimal" value="100.00"' in page
    assert 'name="paid_by" value="vereinskonto" required checked' in page
    assert re.search(rf'name="person_{pid}">\s*<option value="SPARSAM">Sparsam</option>\s*<option value="NORMAL" selected>', page)
    assert 'private_unpaid' not in page

    form = {'invoice': '100.00', 'total': '120', 'paid_by': 'vereinskonto', 'payer_member_id': '',
            'reason': 'Synthetic: war sparsam', f'person_{pid}': 'SPARSAM', f'person_{other_pid}': 'absent'}
    before = snapshot(app, final_round[1])
    response = client.post(url(final_round), data={**form, 'action': 'preview'})
    assert response.status_code == 200 and 'Schritt 2 von 3' in response.text
    assert 'Normal → <strong>Sparsam</strong>' in response.text and 'Normal → <strong>Abwesend</strong>' in response.text
    assert 'CHF 100.00 → <strong>CHF 120.00</strong>' in response.text and 'Zurück zum Ändern' in response.text
    assert snapshot(app, final_round[1]) == before
    token = re.search(r'name="preview_token" value="([^"]+)"', response.text).group(1)
    hidden = dict(re.findall(r'<input type="hidden" name="((?:attendance|esstyp)_-?\d+|invoice|total|paid_by|payer_member_id|reason)" value="([^"]*)">', response.text))
    assert hidden[f'attendance_{other_pid}'] == 'absent' and hidden[f'esstyp_{pid}'] == 'SPARSAM'

    # Zurueck zum Aendern: alle Eingaben bleiben, nichts wird gespeichert.
    response = client.post(url(final_round), data={**hidden, 'preview_token': token, 'action': 'edit'})
    assert response.status_code == 200 and 'Schritt 1 von 3' in response.text
    assert 'value="120"' in response.text and 'Synthetic: war sparsam</textarea>' in response.text
    assert re.search(rf'name="person_{pid}">\s*<option value="SPARSAM" selected>', response.text)
    assert re.search(rf'name="person_{other_pid}">.*?<option value="absent" selected>', response.text, re.S)
    assert snapshot(app, final_round[1]) == before

    response = confirm(client, final_round, token)
    assert response.status_code == 302 and response.location.endswith('correction?gespeichert=1')
    page = client.get(response.location).text
    assert 'Schritt 3 von 3' in page and 'Korrektur gespeichert.' in page and 'Synthetic: war sparsam' in page
    with app.app_context():
        assert db.session.get(Participation, pid).esstyp == Esstyp.SPARSAM
        assert not db.session.get(Participation, other_pid).billbro_attending
        assert db.session.get(Event, final_round[1]).gesamtbetrag_rappen == 12000
        assert BillBroCorrection.query.one().before_json['event']['beginn'] == '19:30:00'
        assert sum(c.expected_rappen for c in MemberClaim.query.all()) == 12000


def test_correction_saved_step_needs_a_saved_correction(app, client, final_round):
    page = client.get(url(final_round) + '?gespeichert=1').text
    assert 'Schritt 1 von 3' in page and 'Korrektur gespeichert.' not in page


def test_correction_empty_person_choice_is_reported_with_entries_kept(app, client, final_round):
    with app.app_context():
        pid = Participation.query.order_by(Participation.member_id).first().id
    before = snapshot(app, final_round[1])
    response = client.post(url(final_round), data={'total': '120', 'paid_by': 'vereinskonto', 'reason': 'Synthetic', f'person_{pid}': ''})
    assert response.status_code == 400 and 'role="alert"' in response.text
    assert 'Für jede anwesende Person einen gültigen Ess-Typ wählen.' in response.text
    assert 'Schritt 1 von 3' in response.text and 'value="120"' in response.text
    assert snapshot(app, final_round[1]) == before
