"""Private Anteile ohne Betragserinnerung (Nutzerentscheid 18.12.2026).

Die Oberflaeche «Private Betragserinnerungen» (U3-01/B02) ist entfernt. Es bleibt:
- Betrag und Empfaenger stehen im Event (Tab BillBro) und auf dem Dashboard
  unter «Letzter Anteil», auch bei frueher ausgeblendeten Eintraegen.
- Die alte Adresse leitet aufs Dashboard weiter und aendert nichts.
- Private Anteile sind keine bestaetigbaren Zahlungen und keine Vereinsposten.
- Die Altfelder ``private_reminder_*`` werden weder gelesen noch geschrieben.
"""
import pytest
from sqlalchemy import event as sa_event

from backend.extensions import db
from backend.models.accounting import Booking, ClaimStatus, MemberClaim
from backend.models.event import Event, EventAudience
from backend.models.member import Member, Role
from backend.models.participation import Participation
from backend.services.accounting import AccountingService, AccountingValidationError
from backend.services.billbro_correction import record
from tests.services.test_billbro_correction import final_round, preview, confirm
from tests.services.test_billbro_shares import round_data
from tests.services.test_audit_failure_boundary import seed

LEGACY_FIELDS = ('private_reminder_hidden', 'private_reminder_changed', 'private_reminder_version')
REMOVED_TEXTS = ('Private Betragserinnerungen', 'Private Erinnerungen', 'Erinnerung ausblenden',
                 'Erinnerung wieder anzeigen', 'Betrag ausgeblendet', 'Alle Erinnerungen')


@pytest.fixture
def private_round(app, client, final_round):
    """Abgeschlossenes Essen, privat bezahlt: eigener Anteil CHF 84.00 an ein anderes Mitglied."""
    with app.app_context():
        payer = Member.query.filter(Member.id != final_round[0]).first().id
    token = preview(client, final_round, private_form(payer))
    assert confirm(client, final_round, token).status_code == 302
    with app.app_context():
        claim_id = MemberClaim.query.filter_by(member_id=final_round[0]).one().id
    return final_round[0], final_round[1], claim_id, payer


def private_form(payer, **updates):
    values = dict(invoice='100', total='252', paid_by='mitglied', payer_member_id=str(payer),
                  reason='Synthetic private')
    values.update(updates)
    return values


def finance(app):
    with app.app_context():
        return ([record(c) for c in MemberClaim.query.order_by(MemberClaim.id)],
                [record(b) for b in Booking.query.order_by(Booking.id)])


def mark_formerly_hidden(app, claim_id):
    """Zustand eines Eintrags, den das Mitglied vor dem Entfernen ausgeblendet hatte."""
    with app.app_context():
        claim = db.session.get(MemberClaim, claim_id)
        claim.private_reminder_hidden = True
        claim.private_reminder_version = 1
        db.session.commit()


@pytest.mark.parametrize('formerly_hidden', [False, True])
def test_dashboard_shows_latest_share_without_reminder(app, client, private_round, formerly_hidden):
    if formerly_hidden:
        mark_formerly_hidden(app, private_round[2])
    body = client.get('/dashboard/').text
    tile = body[body.index('Letzter Anteil'):]
    assert '84.00' in tile[:600]
    for text in REMOVED_TEXTS:
        assert text not in body
    assert 'private-reminders' not in body


@pytest.mark.parametrize('formerly_hidden', [False, True])
def test_event_keeps_amount_and_recipient_without_reminder_or_pay_hint(app, client, private_round, formerly_hidden):
    if formerly_hidden:
        mark_formerly_hidden(app, private_round[2])
    with app.app_context():
        recipient = db.session.get(Member, private_round[3]).display_spirit_rufname
    body = client.get(f'/events/{private_round[1]}?tab=billbro').text
    share = body[body.index('id="billbro-anteil"'):]
    assert '84.00' in share[:1500] and recipient in share[:1500]
    for text in REMOVED_TEXTS + ('private-reminders', 'geht an'):
        assert text not in body


def test_old_address_redirects_to_dashboard_and_changes_nothing(app, client, private_round):
    before = finance(app)
    response = client.get('/member/private-reminders')
    assert response.status_code == 302 and response.location.endswith('/dashboard/')
    # Ein noch offenes altes Formular («Erinnerung ausblenden») endet ebenfalls ohne Fehler.
    response = client.post(f'/member/private-reminders/{private_round[2]}',
                           data={'action': 'hide', 'reminder_token': 'stale', 'return_to': 'event'})
    assert response.status_code == 302 and response.location.endswith('/dashboard/')
    assert finance(app) == before


def test_old_address_requires_login(app, client, private_round):
    with client.session_transaction() as state:
        state.clear()
    response = client.get('/member/private-reminders')
    assert response.status_code == 302 and '/dashboard' not in response.location


def test_private_share_is_no_payment_and_no_club_claim(app, client, private_round):
    with app.app_context():
        claim = db.session.get(MemberClaim, private_round[2])
        claim.paid_rappen = 8400
        claim.status = ClaimStatus.BEGLICHEN
        db.session.commit()
    before = finance(app)
    assert client.post(f'/accounting/claims/{private_round[2]}/confirm').status_code == 410
    assert finance(app) == before
    with app.app_context():
        assert AccountingService.get_open_claims_for_member(db.session.get(Member, private_round[0])) == []
        assert AccountingService.get_claims_overview() == []
        with pytest.raises(AccountingValidationError):
            AccountingService.confirm_private_payment(private_round[2], db.session.get(Member, private_round[3]))
        with pytest.raises(AccountingValidationError):
            AccountingService.settle_claim(private_round[2])
    assert finance(app) == before


@pytest.mark.parametrize('change', ['amount', 'payer', 'same_amount', 'club'])
def test_correction_starts_new_claims_with_default_legacy_fields(app, client, private_round, change):
    mark_formerly_hidden(app, private_round[2])
    values = private_form(private_round[3])
    if change == 'amount':
        values['total'] = '270'
    if change == 'same_amount':
        values['invoice'] = '105'
    if change == 'payer':
        with app.app_context():
            values['payer_member_id'] = str(Member.query.filter(
                Member.id.notin_([private_round[0], private_round[3]])).first().id)
    if change == 'club':
        values.update(paid_by='vereinskonto', payer_member_id='')
    assert confirm(client, private_round, preview(client, private_round, values)).status_code == 302
    with app.app_context():
        claim = MemberClaim.query.filter_by(member_id=private_round[0]).one()
        assert claim.id != private_round[2]
        assert [getattr(claim, field) for field in LEGACY_FIELDS] == [False, False, 0]
        assert claim.paid_rappen == 0 and claim.status == ClaimStatus.OFFEN
        assert claim.is_club_claim is (change == 'club')
    body = client.get('/dashboard/').text
    assert ('90.00' if change == 'amount' else '84.00') in body[body.index('Letzter Anteil'):][:600]
    assert 'Betrag ausgeblendet' not in body


def test_claim_sync_updates_amount_and_leaves_legacy_fields_alone(app, client, private_round):
    mark_formerly_hidden(app, private_round[2])
    with app.app_context():
        event = db.session.get(Event, private_round[1])
        claim = db.session.get(MemberClaim, private_round[2])
        Participation.query.filter_by(member_id=private_round[0], event_id=private_round[1]).one().calculated_share_rappen += 100
        AccountingService.create_claims_for_billbro(event)
        assert claim.expected_rappen == 8500
        assert [getattr(claim, field) for field in LEGACY_FIELDS] == [True, False, 1]
        assert claim.paid_rappen == 0 and claim.status == ClaimStatus.OFFEN
    assert '85.00' in client.get('/dashboard/').text


def test_protected_event_shows_own_amount_with_generic_label(app, client, private_round):
    with app.app_context():
        actor = db.session.get(Member, private_round[0])
        actor.role = Role.MEMBER
        event = db.session.get(Event, private_round[1])
        event.audience = EventAudience.BOARD
        event.organisator_id = private_round[3]
        event.restaurant = 'SECRET-BOARD-TITLE'
        db.session.commit()
    body = client.get('/dashboard/').text
    tile = body[body.index('Letzter Anteil'):][:600]
    assert '84.00' in tile and 'Geschütztes Event' in tile
    assert 'SECRET-BOARD-TITLE' not in body and f'/events/{private_round[1]}' not in body


def test_pages_and_old_address_do_not_write(app, client, private_round):
    mark_formerly_hidden(app, private_round[2])
    with app.app_context():
        engine = db.engine
    writes = []

    def capture(conn, cursor, sql, *args):
        if sql.lstrip().upper().startswith(('INSERT', 'UPDATE', 'DELETE')):
            writes.append(sql)

    sa_event.listen(engine, 'before_cursor_execute', capture)
    try:
        for path in ['/dashboard/', f'/events/{private_round[1]}?tab=billbro']:
            assert client.get(path).status_code == 200
        assert client.get('/member/private-reminders').status_code == 302
        assert client.post(f'/member/private-reminders/{private_round[2]}', data={'action': 'show'}).status_code == 302
    finally:
        sa_event.remove(engine, 'before_cursor_execute', capture)
    assert not writes
