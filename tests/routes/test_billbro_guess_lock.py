"""GGL: Mit gespeicherter Rechnung bleibt eine abgegebene Schaetzung stehen.

Nutzerentscheid 16.12.2026: «Zurueck zur Anwesenheit» oeffnet die Runde wieder,
waehrend der Rechnungsbetrag bekannt ist. Eine bestehende Schaetzung darf dann
niemand mehr aendern (auch nicht die Organisation); der Ess-Typ bleibt aenderbar.
Wer noch keine Schaetzung hat, darf sie einmal abgeben. ``round_data`` ist genau
dieser Zustand: Runde offen, Rechnung CHF 100.00 gespeichert.
"""
from backend.extensions import db
from backend.models.audit_event import AuditEvent
from backend.models.event import Event, EventType
from backend.models.participation import Esstyp, Participation
from tests.routes.test_ux2_billbro_flow import give_guesses, login, others, without_bill
from tests.services.test_audit_failure_boundary import seed  # noqa: F401 (Fixture)
from tests.services.test_billbro_shares import round_data  # noqa: F401 (Fixture)

LOCKED = 'Die Rechnung ist schon erfasst. Deine Schätzung bleibt, wie sie war.'
HINT = 'Die Rechnung ist schon erfasst, darum bleibt deine Schätzung stehen.'


def own(app, member_id):
    with app.app_context():
        part = Participation.query.filter_by(member_id=member_id).one()
        return part.esstyp, part.guess_bill_amount_rappen


def compute(client, ids, **data):
    return client.post(f'/billbro/{ids[1]}/compute', data=data)


def as_member(app, client, ids):
    """Ein anwesendes Mitglied (nicht Organisation) mit Schaetzung CHF 95.00."""
    give_guesses(app, ids)
    member_id = others(app, ids)[0]
    login(client, member_id)
    return member_id


# ---------- Schaetzung aendern mit Rechnung: abgelehnt, Wert unveraendert ----------

def test_changed_guess_with_saved_bill_is_rejected_at_the_field(app, client, round_data):
    member_id = as_member(app, client, round_data)
    with app.app_context():
        audits = AuditEvent.query.count()

    response = compute(client, round_data, esstyp='ALLIN', guess_amount='99')
    assert response.status_code == 400
    # Meldung am Feld und oben auf der Seite (das Feld hat kein Eingabeelement fuer den Fokus).
    assert f'id="guess_amount-error" role="alert">{LOCKED}' in response.text
    assert response.text.count(LOCKED) == 2
    # Kein Eingabefeld, die bisherige Schaetzung steht lesbar da; der gewaehlte Ess-Typ bleibt angekreuzt.
    assert 'name="guess_amount"' not in response.text and 'CHF 95.00' in response.text
    assert 'name="esstyp" value="ALLIN" required checked' in response.text
    assert own(app, member_id) == (Esstyp.NORMAL, 9500)

    # Auch ein unlesbarer Wert aendert nichts, ebenso wenig ein Request ohne Seite.
    assert compute(client, round_data, esstyp='ALLIN', guess_amount='abc').status_code == 400
    response = client.post(f'/billbro/{round_data[1]}/compute', data={'esstyp': 'ALLIN', 'guess_amount': '99'},
                           headers={'X-Requested-With': 'XMLHttpRequest'})
    assert response.status_code == 400 and response.json['errors'] == {'guess_amount': LOCKED}
    assert own(app, member_id) == (Esstyp.NORMAL, 9500)
    with app.app_context():
        assert AuditEvent.query.count() == audits


def test_reset_route_cannot_clear_a_locked_guess(app, client, round_data):
    member_id = as_member(app, client, round_data)
    response = client.post(f'/billbro/{round_data[1]}/update_guess')
    assert response.status_code == 302 and response.location.endswith('?tab=billbro#billbro-angaben')
    assert own(app, member_id) == (Esstyp.NORMAL, 9500)
    assert LOCKED in client.get(response.location).text


def test_organizer_cannot_change_a_members_locked_guess(app, client, round_data):
    give_guesses(app, round_data)
    member_id = others(app, round_data)[0]
    url = f'/billbro/{round_data[1]}/record_guess/{member_id}'
    response = client.post(url, data={'esstyp': 'ALLIN', 'guess_amount': '99'})
    assert response.status_code == 302 and own(app, member_id) == (Esstyp.NORMAL, 9500)
    assert 'Die Rechnung ist schon erfasst. Die Schätzung von' in client.get(response.location).text

    # Dieselbe Schaetzung mit anderem Ess-Typ geht durch.
    client.post(url, data={'esstyp': 'ALLIN', 'guess_amount': '95.00'})
    assert own(app, member_id) == (Esstyp.ALLIN, 9500)


# ---------- Nur der Ess-Typ: gespeichert, Schaetzung bleibt ----------

def test_esstyp_change_is_saved_and_guess_stays(app, client, round_data):
    member_id = as_member(app, client, round_data)

    # So schickt es die Seite: ohne Schaetzung.
    response = compute(client, round_data, esstyp='ALLIN')
    assert response.status_code == 302 and own(app, member_id) == (Esstyp.ALLIN, 9500)
    page = client.get(response.location).text
    assert 'Ess-Typ gespeichert' in page and 'Schätzung gespeichert' not in page

    # Dieselbe Schaetzung mitgeschickt (altes Formular) ist keine Aenderung.
    assert compute(client, round_data, esstyp='SPARSAM', guess_amount='95.00').status_code == 302
    assert own(app, member_id) == (Esstyp.SPARSAM, 9500)
    with app.app_context():
        part = Participation.query.filter_by(member_id=member_id).one()
        assert part.diff_amount_rappen in (None, 500)  # Abstand zur Rechnung bleibt unberuehrt


def test_own_details_show_the_guess_read_only(app, client, round_data):
    as_member(app, client, round_data)
    page = client.get(f'/events/{round_data[1]}?tab=billbro&angaben=aendern').text
    assert 'id="billbro-angaben"' in page and 'name="esstyp" value="NORMAL" required checked' in page
    assert 'name="guess_amount"' not in page and 'id="guess_amount-error"' not in page
    assert HINT in page and 'Den Ess-Typ kannst du noch ändern.' in page and 'CHF 95.00' in page

    # Organisation: Schritt 1 «Deine Angaben» im Tab zeigt dasselbe.
    login(client, round_data[0])
    page = client.get(f'/events/{round_data[1]}?tab=billbro&schritt=1').text
    assert 'Schritt 1 von 5' in page and 'name="esstyp" value="NORMAL" required checked' in page
    assert 'name="guess_amount"' not in page and HINT in page and 'CHF 90.00' in page
    response = client.post(f'/billbro/{round_data[1]}/compute',
                           data={'return_to': 'abrechnen', 'esstyp': 'ALLIN', 'guess_amount': '99.90'})
    assert response.status_code == 400 and 'Schritt 1 von 5' in response.text and LOCKED in response.text
    assert own(app, round_data[0]) == (Esstyp.NORMAL, 9000)


# ---------- Erste Schaetzung mit Rechnung: erlaubt (sonst schliesst die Runde nie) ----------

def test_first_guess_with_saved_bill_is_allowed_once(app, client, round_data):
    member_id = others(app, round_data)[0]
    login(client, member_id)
    page = client.get(f'/events/{round_data[1]}?tab=billbro').text
    assert 'name="guess_amount"' in page and HINT not in page

    assert compute(client, round_data, esstyp='ALLIN', guess_amount='97').status_code == 302
    assert own(app, member_id) == (Esstyp.ALLIN, 9700)
    with app.app_context():
        assert Participation.query.filter_by(member_id=member_id).one().diff_amount_rappen == 300

    # Danach ist sie gesperrt wie jede andere.
    assert compute(client, round_data, esstyp='ALLIN', guess_amount='100').status_code == 400
    assert own(app, member_id) == (Esstyp.ALLIN, 9700)


# ---------- Ohne Rechnung: alles wie bisher ----------

def test_without_bill_the_guess_can_still_be_changed(app, client, round_data):
    without_bill(app, round_data)
    member_id = as_member(app, client, round_data)
    page = client.get(f'/events/{round_data[1]}?tab=billbro&angaben=aendern').text
    assert 'name="guess_amount"' in page and 'value="95.00"' in page and HINT not in page
    assert compute(client, round_data, esstyp='ALLIN', guess_amount='97').status_code == 302
    assert own(app, member_id) == (Esstyp.ALLIN, 9700)


def test_reset_bill_lifts_the_lock(app, client, round_data):
    give_guesses(app, round_data)
    member_id = others(app, round_data)[0]
    assert client.post(f'/billbro/{round_data[1]}/reset_bill').status_code == 302  # Organisation
    with app.app_context():
        assert db.session.get(Event, round_data[1]).rechnungsbetrag_rappen is None
    login(client, member_id)
    assert compute(client, round_data, esstyp='NORMAL', guess_amount='97').status_code == 302
    assert own(app, member_id) == (Esstyp.NORMAL, 9700)


# ---------- Event ohne GGL: unberuehrt ----------

def test_event_without_ggl_is_untouched(app, client, round_data):
    with app.app_context():
        db.session.get(Event, round_data[1]).event_typ = EventType.AUSFLUG
        db.session.commit()
    member_id = others(app, round_data)[0]
    login(client, member_id)
    page = client.get(f'/events/{round_data[1]}?tab=billbro&angaben=aendern').text
    assert 'name="esstyp"' in page and 'name="guess_amount"' not in page
    assert HINT not in page and 'Deine Schätzung' not in page
    assert compute(client, round_data, esstyp='SPARSAM').status_code == 302
    assert compute(client, round_data, esstyp='ALLIN').status_code == 302
    assert own(app, member_id) == (Esstyp.ALLIN, None)
