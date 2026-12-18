"""UX-2 Nachbesserung: Befunde der Leitstelle vor dem Release (B1, B5-B8)."""
import json
from datetime import date, datetime, timedelta

import pytest

from backend.extensions import db
from backend.forms.event import parse_place_types
from backend.models.accounting import Booking, BookingDirection, ClaimStatus, FiscalYear, MemberClaim
from backend.models.audit_event import AuditEvent
from backend.models.event import Event
from backend.services.calendar_feed import CalendarFeedService
from tests.routes.test_ux2_beginn_rating_optional import _form, case  # noqa: F401 (Fixture)
from tests.services.test_audit_failure_boundary import seed  # noqa: F401 (Fixture)
from tests.services.test_bank_booking_atomicity import case as bank_case  # noqa: F401 (Fixture)
from tests.services.test_billbro_shares import round_data  # noqa: F401 (Fixture)


# ---------- B1: Bearbeiten mit Google-Restaurant ----------

def test_edit_with_place_types_renders_json_and_saves(app, client, case):
    admin_id, event_id = case
    with app.app_context():
        event = db.session.get(Event, event_id)
        event.place_id = 'synthetic-place'
        event.place_name = 'Synthetic Place'
        event.place_types = ['restaurant', 'food']
        db.session.commit()

    page = client.get(f'/events/{event_id}/edit').get_data(as_text=True)
    assert 'value="[&#34;restaurant&#34;, &#34;food&#34;]"' in page or 'value="[&quot;restaurant&quot;, &quot;food&quot;]"' in page
    assert "['restaurant'" not in page

    # Formular unveraendert zuruecksenden (so wie der Browser es tut)
    response = client.post(f'/events/{event_id}/edit', data=_form(
        event_id, organisator_id=admin_id, beginn='19:30', place_id='synthetic-place',
        place_name='Synthetic Place', place_types=json.dumps(['restaurant', 'food'])))
    assert response.status_code == 302, response.get_data(as_text=True)
    with app.app_context():
        event = db.session.get(Event, event_id)
        assert event.place_types == ['restaurant', 'food']
        assert event.beginn.strftime('%H:%M') == '19:30'


@pytest.mark.parametrize('raw, expected', [
    ('["restaurant", "food"]', ['restaurant', 'food']),
    (['restaurant'], ['restaurant']),
    ('', None),
    (None, None),
    ("['restaurant', 'food']", None),
    ('{"a": 1}', None),
    (json.dumps(['x'] * 51), None),
])
def test_parse_place_types(raw, expected):
    assert parse_place_types(raw) == expected


# ---------- B6: Kalender-Abo zaehlt Aenderung von «Beginn» ----------

def test_beginn_change_bumps_ical_sequence(app, case):
    _, event_id = case
    with app.app_context():
        event = db.session.get(Event, event_id)
        event.ical_sequence = 3
        before = CalendarFeedService.calendar_relevant_state(event)
        event.beginn = datetime(2026, 1, 1, 19, 30).time()
        after = CalendarFeedService.calendar_relevant_state(event)
        CalendarFeedService.bump_sequence_if_changed(event, before, after)
        assert event.ical_sequence == 4


# ---------- B7: Zahlweg im Assistenten wird protokolliert ----------

def test_enter_bill_logs_payment_audit(app, client, round_data):
    admin_id, event_id = round_data
    with app.app_context():
        event = db.session.get(Event, event_id)
        event.rechnungsbetrag_rappen = None
        event.billbro_closed = True
        db.session.commit()
    response = client.post(f'/billbro/{event_id}/enter_bill', data={
        'rechnungsbetrag': '90.00', 'paid_by': 'mitglied', 'payer_member_id': str(admin_id)})
    assert response.status_code == 302
    with app.app_context():
        entries = [a.extra_json for a in AuditEvent.query.filter_by(entity='event', entity_id=event_id).all()]
        payment = [e for e in entries if e and e.get('action') == 'set_payment']
        assert payment == [{'action': 'set_payment', 'paid_by': 'mitglied', 'payer_member_id': admin_id}]


# ---------- B5: Link zur Vereinskorrektur, wenn die einfache Korrektur gesperrt ist ----------

@pytest.fixture
def final_round(app, client, round_data):
    assert client.post(f'/billbro/{round_data[1]}/set_total', data={'gesamtbetrag_manual': '100'}).status_code == 302
    return round_data


DRAFT_LINK = 'Vereinskorrektur als Entwurf vorbereiten'


def test_correction_without_block_has_no_draft_link(app, client, final_round):
    response = client.get(f'/billbro/{final_round[1]}/correction')
    assert response.status_code == 200 and DRAFT_LINK not in response.get_data(as_text=True)


def test_correction_with_event_booking_offers_draft_link(app, client, final_round, bank_case):
    with app.app_context():
        fy = FiscalYear.query.one()
        db.session.add(Booking(fiscal_year_id=fy.id, booking_date=date(2026, 10, 18),
                               description='Synthetic card payment', amount_rappen=10000,
                               direction=BookingDirection.OUT, account_id=bank_case[1],
                               created_by=final_round[0], event_id=final_round[1]))
        db.session.commit()
    response = client.get(f'/billbro/{final_round[1]}/correction')
    assert response.status_code == 200 and DRAFT_LINK in response.get_data(as_text=True)


def test_correction_with_waived_claim_offers_draft_link(app, client, final_round):
    with app.app_context():
        claim = MemberClaim.query.filter_by(event_id=final_round[1]).first()
        claim.status = ClaimStatus.ERLASSEN
        db.session.commit()
    assert DRAFT_LINK in client.get(f'/billbro/{final_round[1]}/correction').get_data(as_text=True)


# ---------- B8: «Jetzt zu tun: zahlen» nur fuer offene Anteile ----------

def _past(app, event_id):
    with app.app_context():
        event = db.session.get(Event, event_id)
        event.datum = datetime.now() - timedelta(days=2)
        event.allow_ratings = True
        db.session.commit()


def _own_claim(app, ids):
    return MemberClaim.query.filter_by(event_id=ids[1], member_id=ids[0]).one()


PAY_TEXT = 'Zahlungsstand ansehen'


def test_open_club_claim_shows_pay(app, client, final_round):
    _past(app, final_round[1])
    page = client.get(f'/events/{final_round[1]}').get_data(as_text=True)
    assert PAY_TEXT in page


def test_waived_claim_shows_no_pay(app, client, final_round):
    _past(app, final_round[1])
    with app.app_context():
        _own_claim(app, final_round).status = ClaimStatus.ERLASSEN
        db.session.commit()
    page = client.get(f'/events/{final_round[1]}').get_data(as_text=True)
    assert PAY_TEXT not in page
    assert 'Bewerten' in page  # die naechste Aufgabe kommt wieder zum Zug


@pytest.mark.parametrize('hidden', [False, True])
def test_private_claim_never_shows_pay(app, client, final_round, hidden):
    """Private Anteile kennt die App nicht als Zahlung (Entscheid 18.12.2026); das
    fruehere Ausblenden der privaten Erinnerung hat keine Wirkung mehr."""
    _past(app, final_round[1])
    with app.app_context():
        claim = _own_claim(app, final_round)
        other = MemberClaim.query.filter(MemberClaim.event_id == final_round[1],
                                         MemberClaim.member_id != final_round[0]).first()
        claim.creditor_member_id = other.member_id
        claim.private_reminder_hidden = hidden
        db.session.commit()
    page = client.get(f'/events/{final_round[1]}').get_data(as_text=True)
    assert PAY_TEXT not in page and 'geht an' not in page
    assert 'Bewerten' in page  # die naechste Aufgabe kommt wieder zum Zug
