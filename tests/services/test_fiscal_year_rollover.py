"""Jahreswechsel: ein fehlendes Jahr entsteht nie mehr nackt.

Befund 24.12.2026: Beleg-Upload, Kontoauszug oder Rueckzahlung legten ein
fehlendes Jahr ohne Jahresbeitrag und ohne Budget an; danach bot «Jahr
eröffnen» schon das Folgejahr an und der Beitrag liess sich nirgends setzen.
Jetzt: dieselben Startwerte wie der Knopf, Budget-Vorschlag aus dem Budget des
Vorjahres (Eröffnung meist nach der GV im April) und ein Feld fuer den
Jahresbeitrag offener Jahre.
"""
from datetime import date, datetime

import pytest

from backend.extensions import db
from backend.models.accounting import (
    Account, AccountKind, Booking, BookingDirection, BudgetEntry, ClaimType,
    FiscalYear, FiscalYearStatus, MemberClaim,
)
from backend.models.member import Funktion, Member
from backend.services.accounting import AccountingService, AccountingValidationError
from tests.conftest import auth_id


def _seed(prev_status=FiscalYearStatus.OPEN):
    """Schatzmeister + zwei Mitglieder, Jahr 2026 mit Beitrag CHF 840 und Budget."""
    def make(name, **kw):
        m = Member(vorname=name, nachname='Synthetic', email=f'{name.lower()}@example.test',
                   passwort_hash='unused', password_changed_at=datetime(2026, 1, 1), **kw)
        db.session.add(m)
        return m
    treasurer = make('Treasurer', funktion=Funktion.SCHATZMEISTER)
    member = make('Member')
    make('Inactive', is_active=False)
    accounts = {
        'fee': Account(code='3000', name='Beitraege', kind=AccountKind.INCOME),
        'trip': Account(code='4500', name='Reisen', kind=AccountKind.EXPENSE),
        'food': Account(code='6100', name='Essen', kind=AccountKind.EXPENSE),
        'bank': Account(code='6940', name='Gebuehren', kind=AccountKind.EXPENSE),
        'old': Account(code='6999', name='Alt', kind=AccountKind.EXPENSE, is_active=False),
    }
    prev = FiscalYear(year=2026, start_date=date(2026, 1, 1), end_date=date(2026, 12, 31),
                      status=FiscalYearStatus.OPEN, membership_fee_rappen=84000)
    db.session.add_all([prev, *accounts.values()])
    db.session.flush()
    db.session.add_all([
        BudgetEntry(fiscal_year_id=prev.id, account_id=accounts['fee'].id, amount_rappen=168000),
        BudgetEntry(fiscal_year_id=prev.id, account_id=accounts['trip'].id, amount_rappen=500000),
        BudgetEntry(fiscal_year_id=prev.id, account_id=accounts['old'].id, amount_rappen=10000),
        # Bisheriges Ist (z. B. April) darf ein vorhandenes Budget nicht verdraengen.
        Booking(fiscal_year_id=prev.id, booking_date=date(2026, 3, 1), description='Hotel Anzahlung',
                amount_rappen=12000, direction=BookingDirection.OUT, account_id=accounts['trip'].id,
                created_by=treasurer.id),
        # Konto ohne Budget: Ist gerundet auf CHF 10.
        Booking(fiscal_year_id=prev.id, booking_date=date(2026, 3, 1), description='Essen',
                amount_rappen=123456, direction=BookingDirection.OUT, account_id=accounts['food'].id,
                created_by=treasurer.id),
    ])
    prev.status = prev_status
    db.session.commit()
    return treasurer, member, prev, {k: a.id for k, a in accounts.items()}


def _budget(fy):
    return {e.account_id: (e.amount_rappen, e.created_by)
            for e in BudgetEntry.query.filter_by(fiscal_year_id=fy.id).all()}


EXPECTED = lambda ids, by: {  # noqa: E731
    ids['fee']: (2 * 84000, by),   # zwei aktive Mitglieder x Jahresbeitrag
    ids['trip']: (500000, by),     # Budget des Vorjahres, nicht dessen Ist
    ids['food']: (123000, by),     # ohne Vorjahresbudget: Ist auf CHF 10
    ids['old']: (10000, by),       # inaktiv, aber im Vorjahr budgetiert (A-067)
}                                  # 6940 ohne Budget und Ist: nichts


@pytest.mark.parametrize('commit', [True, False])
def test_auto_created_year_gets_fee_and_budget_like_button(app, commit):
    with app.app_context():
        _treasurer, _member, _prev, ids = _seed()
        fy = AccountingService.get_or_create_fiscal_year(2027, commit=commit)
        db.session.commit()
        assert fy.status == FiscalYearStatus.OPEN and fy.membership_fee_rappen == 84000
        assert _budget(fy) == EXPECTED(ids, None)


def test_button_and_auto_creation_give_the_same_year(app):
    with app.app_context():
        treasurer, _member, _prev, ids = _seed()
        fy = AccountingService.create_fiscal_year(2027, treasurer)
        assert fy.membership_fee_rappen == 84000
        assert _budget(fy) == EXPECTED(ids, treasurer.id)
        with pytest.raises(AccountingValidationError, match='existiert bereits'):
            AccountingService.create_fiscal_year(2027, treasurer)


def test_existing_year_is_never_completed_or_overwritten(app):
    with app.app_context():
        treasurer, _member, prev, ids = _seed()
        bare = FiscalYear(year=2027, start_date=date(2027, 1, 1), end_date=date(2027, 12, 31))
        db.session.add(bare)
        db.session.flush()
        db.session.add(BudgetEntry(fiscal_year_id=bare.id, account_id=ids['trip'], amount_rappen=1))
        db.session.commit()
        before_prev = _budget(prev)
        assert AccountingService.get_or_create_fiscal_year(2027).id == bare.id
        assert AccountingService.get_or_create_fiscal_year(2026).id == prev.id
        assert bare.membership_fee_rappen is None
        assert _budget(bare) == {ids['trip']: (1, None)}
        assert _budget(prev) == before_prev and prev.membership_fee_rappen == 84000


@pytest.mark.parametrize('status', [FiscalYearStatus.IN_REVIEW, FiscalYearStatus.CLOSED])
def test_previous_year_in_review_or_closed_is_only_read(app, status):
    with app.app_context():
        _treasurer, _member, prev, ids = _seed(prev_status=status)
        before = (_budget(prev), prev.membership_fee_rappen, prev.review_version, Booking.query.count())
        fy = AccountingService.get_or_create_fiscal_year(2027)
        assert fy.membership_fee_rappen == 84000 and _budget(fy) == EXPECTED(ids, None)
        db.session.refresh(prev)
        assert prev.status == status
        assert (_budget(prev), prev.membership_fee_rappen, prev.review_version, Booking.query.count()) == before


def test_auto_created_year_can_create_membership_claims(app):
    with app.app_context():
        treasurer, *_ = _seed()
        fy = AccountingService.get_or_create_fiscal_year(2027)
        claims = AccountingService.create_claims_for_fiscal_year(fy.id, treasurer)
        assert [c.expected_rappen for c in claims] == [84000, 84000]


def test_set_membership_fee_only_in_open_year_and_keeps_claims_and_budget(app):
    with app.app_context():
        treasurer, *_ = _seed()
        fy = AccountingService.get_or_create_fiscal_year(2027)
        AccountingService.create_claims_for_fiscal_year(fy.id, treasurer)
        budget = _budget(fy)
        AccountingService.set_membership_fee(fy.id, 90000, treasurer)
        assert db.session.get(FiscalYear, fy.id).membership_fee_rappen == 90000
        assert {c.expected_rappen for c in MemberClaim.query.filter_by(
            fiscal_year_id=fy.id, claim_type=ClaimType.MITGLIEDERBEITRAG)} == {84000}
        assert _budget(fy) == budget
        for bad in (0, -1, 1.5, None):
            with pytest.raises(AccountingValidationError):
                AccountingService.set_membership_fee(fy.id, bad, treasurer)
        for status in (FiscalYearStatus.IN_REVIEW, FiscalYearStatus.CLOSED):
            fy = db.session.get(FiscalYear, fy.id)
            fy.status = status
            db.session.commit()
            with pytest.raises(AccountingValidationError, match='nicht offen'):
                AccountingService.set_membership_fee(fy.id, 95000, treasurer)
            assert db.session.get(FiscalYear, fy.id).membership_fee_rappen == 90000


@pytest.fixture
def web(app, monkeypatch):
    from backend.routes import accounting as accounting_routes
    monkeypatch.setattr(accounting_routes, '_validate_csrf_or_403', lambda: None)
    with app.app_context():
        treasurer, member, _prev, _ids = _seed()
        bare = FiscalYear(year=2027, start_date=date(2027, 1, 1), end_date=date(2027, 12, 31))
        db.session.add(bare)
        db.session.commit()
        return {'treasurer': treasurer.id, 'member': member.id, 'fy': bare.id}


def _client(app, member_id):
    client = app.test_client()
    with client.session_transaction() as state:
        state['_user_id'] = auth_id(client, member_id)
        state['_fresh'] = True
    return client


def test_treasurer_sets_fee_of_bare_year_in_planen(app, web):
    client = _client(app, web['treasurer'])
    page = client.get(f"/accounting/?year={web['fy']}&tab=planen").get_data(as_text=True)
    assert 'Für 2027 ist kein Jahresbeitrag hinterlegt.' in page
    page = client.get(f"/accounting/?year={web['fy']}&tab=planen&budget=bearbeiten").get_data(as_text=True)
    assert 'id="membership-fee-input"' in page and f"/accounting/year/{web['fy']}/fee" in page

    response = client.post(f"/accounting/year/{web['fy']}/fee", data={'amount_chf': '840,00'})
    assert response.status_code == 302 and response.headers['Location'].endswith('#jahresbeitrag')
    with app.app_context():
        assert db.session.get(FiscalYear, web['fy']).membership_fee_rappen == 84000
    page = client.get(f"/accounting/?year={web['fy']}&tab=planen").get_data(as_text=True)
    assert 'Jahresbeitrag 2027: CHF 840.00 pro Mitglied.' in page

    for bad in ('', '0', 'abc', '-5', '1.234'):
        client.post(f"/accounting/year/{web['fy']}/fee", data={'amount_chf': bad})
        with app.app_context():
            assert db.session.get(FiscalYear, web['fy']).membership_fee_rappen == 84000


def test_member_cannot_set_fee(app, web):
    client = _client(app, web['member'])
    assert client.post(f"/accounting/year/{web['fy']}/fee", data={'amount_chf': '1'}).status_code == 403
    with app.app_context():
        assert db.session.get(FiscalYear, web['fy']).membership_fee_rappen is None
