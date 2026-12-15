"""Private payer corrections: hint instead of mandatory clarification (UX-2 Nachbesserung).

The app does not know private payments. By user decision (UX2_NACHBESSERUNG.md) the
correction no longer demands a signed statement; the page points out that a
difference is settled directly with the payer. Recorded payments still block.
"""
import pytest
from backend.extensions import db
from backend.models.accounting import MemberClaim
from backend.models.billbro_correction import BillBroCorrection
from backend.services.billbro_correction import BillBroCorrectionService
from tests.services.test_billbro_correction import final_round, preview, confirm, url
from tests.services.test_billbro_shares import round_data
from tests.services.test_audit_failure_boundary import seed
from tests.routes.test_billbro_finalization_boundary import snapshot


@pytest.fixture
def private_round(app, client, final_round):
    token = preview(client, final_round, dict(total='100', paid_by='mitglied', payer_member_id=str(final_round[0]), reason='Synthetic private payer'))
    assert confirm(client, final_round, token).status_code == 302
    return final_round


def values(ids, **updates):
    result = dict(total='120', paid_by='mitglied', payer_member_id=str(ids[0]), reason='Synthetic correction')
    result.update(updates)
    return result


def test_private_round_shows_hint_instead_of_mandatory_clarification(app, client, private_round):
    response = client.get(url(private_round))
    assert response.status_code == 200
    assert 'Private Zahlungen kennt die App nicht.' in response.text
    assert 'private_unpaid_confirmed' not in response.text and 'private_unpaid_note' not in response.text
    # Die Vorschau wiederholt den Hinweis; gespeichert wird weiterhin nichts.
    before = snapshot(app, private_round[1])
    response = client.post(url(private_round), data=values(private_round))
    assert response.status_code == 200 and 'Private Zahlungen kennt die App nicht.' in response.text
    assert snapshot(app, private_round[1]) == before


@pytest.mark.parametrize('legacy', [{}, {'private_unpaid_confirmed': 'no', 'private_unpaid_note': ''},
                                    {'private_unpaid_confirmed': 'yes', 'private_unpaid_note': 'Synthetic legacy note'}])
def test_private_correction_needs_no_clarification_and_stores_none(app, client, private_round, legacy):
    token = preview(client, private_round, values(private_round, **legacy))
    assert confirm(client, private_round, token).status_code == 302
    after = snapshot(app, private_round[1])
    assert confirm(client, private_round, token).status_code == 302
    assert snapshot(app, private_round[1]) == after
    with app.app_context():
        history = BillBroCorrection.query.order_by(BillBroCorrection.id.desc()).first()
        assert 'private_unpaid_clarification' not in history.after_json
        assert history.after_json['event']['gesamtbetrag_rappen'] == 12000
        assert BillBroCorrection.query.count() == 2
        assert all(c.paid_rappen == 0 for c in MemberClaim.query.all())


def test_stored_clarification_of_older_corrections_stays_readable(app, client, private_round):
    note = 'Synthetic <discussion>: no payments'
    with app.app_context():
        history = BillBroCorrection.query.one()
        after = dict(history.after_json)
        after['private_unpaid_clarification'] = dict(statement='Organisation erklärt nach Klärung: keine privaten Zahlungen erfolgt.', note=note)
        history.after_json = after
        db.session.commit()
    response = client.get(url(private_round))
    assert response.status_code == 200 and '&lt;discussion&gt;' in response.text
    assert 'Erklärung, kein Banknachweis' in response.text


@pytest.mark.parametrize('after_preview', [False, True])
def test_recorded_payment_still_blocks_private_correction(app, client, private_round, after_preview):
    token = preview(client, private_round, values(private_round)) if after_preview else None
    with app.app_context():
        MemberClaim.query.first().register_payment(100)
        db.session.commit()
    before = snapshot(app, private_round[1])
    response = confirm(client, private_round, token) if after_preview else client.post(url(private_round), data=values(private_round))
    assert response.status_code == 400
    assert snapshot(app, private_round[1]) == before


def test_token_with_older_salt_rejected(app, client, private_round):
    from itsdangerous import URLSafeTimedSerializer
    token = preview(client, private_round, values(private_round))
    with app.app_context():
        payload = BillBroCorrectionService.serializer().loads(token)
        old = URLSafeTimedSerializer(app.config['SECRET_KEY'], salt='billbro-correction-v4').dumps(payload)
    before = snapshot(app, private_round[1])
    assert confirm(client, private_round, old).status_code == 400
    assert snapshot(app, private_round[1]) == before
