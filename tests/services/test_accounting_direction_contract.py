"""Cross-check the live journal, budget and versioned reads with both directions."""
from copy import deepcopy
import re
from unittest.mock import Mock

import pytest

from backend.extensions import db
from backend.models.accounting import AccountKind, Booking, BookingDirection, BudgetEntry
from backend.models.member import Member
from backend.services.accounting import AccountingService, AccountingValidationError
from backend.services.accounting_pdf import AccountingPdfService
from backend.services.accounting_report import AccountingReportService
from backend.services.accounting_revision import AccountingRevisionService
from tests.routes.test_booking_values import create, form, setup
from tests.services.test_accounting_report_retry import transport


def historical_counterflow(setup, account, direction, amount):
    # Old rows existed before current account/direction validation.
    booking = Booking(
        fiscal_year_id=setup[1], booking_date=AccountingService.get_fiscal_year(setup[1]).start_date,
        description='Historical ' + direction.value, amount_rappen=amount,
        direction=direction, account_id=account.id, created_by=setup[0],
    )
    db.session.add(booking)
    return booking


def test_inactive_accounts_and_both_counterflows_reconcile_to_live_journal(app, client, setup):
    with app.app_context():
        actor = db.session.get(Member, setup[0])
        expense = create(setup, description='Original expense', amount_rappen=801).account
        income = AccountingService.create_account('3620', 'Synthetic income', 'income', None)
        create(setup, account_id=income.id, direction='in', amount_rappen=311)
        for account in (expense, income):
            AccountingService.update_account(account.id, group_name='Same group', is_active=False)
        budget_only = AccountingService.create_account('6789', 'Historical budget only', 'expense', None)
        unused = AccountingService.create_account('6790', 'Inactive unused', 'expense', None)
        active = AccountingService.create_account('6791', 'Active unused', 'expense', None)
        for account in (budget_only, unused):
            AccountingService.update_account(account.id, is_active=False)
        AccountingService.set_budget(setup[1], budget_only.id, 725, actor)
        incoming = historical_counterflow(setup, expense, BookingDirection.IN, 2310)
        outgoing = historical_counterflow(setup, income, BookingDirection.OUT, 108)
        db.session.commit()

        rows = {row['account'].id: row for row in AccountingService.get_budget_vs_actual(setup[1])}
        assert set(rows) == {expense.id, income.id, budget_only.id, active.id}
        assert rows[budget_only.id]['budget_rappen'] == 725
        assert rows[active.id]['actual_rappen'] == rows[budget_only.id]['actual_rappen'] == 0
        groups = {group['kind']: group for group in AccountingService.get_budget_grouped(setup[1])
                  if group['name'] == 'Same group'}
        assert groups[AccountKind.EXPENSE]['actual_rappen'] == -1509
        assert groups[AccountKind.INCOME]['actual_rappen'] == 203
        journal = AccountingService.get_journal(setup[1])
        gross_in = sum(row.amount_rappen for row in journal if row.direction == BookingDirection.IN)
        gross_out = sum(row.amount_rappen for row in journal if row.direction == BookingDirection.OUT)
        summary = AccountingService.get_year_summary(setup[1])
        assert (summary['income_rappen'], summary['expense_rappen'], summary['result_rappen']) == (
            gross_in, gross_out, gross_in - gross_out,
        ) == (2621, 909, 1712)
        assert groups[AccountKind.INCOME]['actual_rappen'] - groups[AccountKind.EXPENSE]['actual_rappen'] == 1712

        following = AccountingService.create_fiscal_year(2027, actor)
        assert AccountingService.propose_budget(following.id)[expense.id] == -2000
        assert BudgetEntry.query.filter_by(fiscal_year_id=following.id, account_id=expense.id).first() is None
        incoming_id, outgoing_id = incoming.id, outgoing.id
        expense_id = expense.id

    page = client.get(f'/accounting/?year={setup[1]}&tab=journal&konto={expense_id}&richtung=in')
    assert page.status_code == 200
    assert re.search(r'Historical in</td>\s*<td>6700 Synthetic expense</td>\s*<td>\+ CHF 23\.10</td>', page.text)
    assert f'/accounting/booking/{incoming_id}' in page.text
    assert f'/accounting/booking/{outgoing_id}' not in page.text
    budget = client.get(f'/accounting/?year={setup[1]}&tab=budget')
    assert budget.status_code == 200
    assert '6789 Historical budget only' in budget.text
    assert re.search(r'6700 Synthetic expense</td>\s*<td>CHF 0\.00</td>\s*<td>CHF -15\.09</td>', budget.text)
    detail = client.get(f'/accounting/booking/{outgoing_id}')
    assert detail.status_code == 200
    assert '3620 Synthetic income' in detail.text and 'Historical out' in detail.text


def test_legacy_report_retry_keeps_bytes_and_new_review_freezes_renamed_account(app, client, setup, transport, monkeypatch):
    with app.app_context():
        actor = db.session.get(Member, setup[0])
        account = create(setup, amount_rappen=2000).account
        historical_counterflow(setup, account, BookingDirection.IN, 509)
        db.session.commit()
        year = AccountingRevisionService.submit(setup[1], actor, expected_version=0)
        legacy = AccountingRevisionService.current(year)
        legacy_snapshot = deepcopy(legacy.snapshot)
        legacy_snapshot.pop('account_actual_mode')
        legacy.snapshot = legacy_snapshot
        db.session.commit()

        assert AccountingService.get_budget_vs_actual(year.id)[0]['actual_rappen'] == 2509
        AccountingRevisionService.approve(year.id, actor, expected_version=1)
        transport['timeout'] = True
        with pytest.raises(AccountingValidationError):
            AccountingReportService.run(legacy.id, actor)
        original_pdf = legacy.report_payload
        assert original_pdf.startswith(b'%PDF')

        AccountingRevisionService.withdraw(year.id, actor, expected_version=1,
                                            reason='Synthetic account correction', closed=True)
        AccountingService.update_account(account.id, name='Renamed during correction', is_active=False)
        AccountingRevisionService.submit(year.id, actor, expected_version=1)
        current = AccountingRevisionService.current(year)
        assert current.snapshot['account_actual_mode'] == 'direction_net'
        AccountingService.update_account(account.id, name='Renamed after submission')
        row, = AccountingService.get_budget_vs_actual(year.id)
        assert (row['account'].name, row['actual_rappen']) == ('Renamed during correction', 1491)
        assert AccountingService.get_year_summary(year.id)['result_rappen'] == -1491

        with monkeypatch.context() as patch:
            render = Mock(side_effect=AssertionError('Retry must use stored PDF bytes'))
            patch.setattr(AccountingPdfService, 'generate_report', render)
            assert AccountingReportService.run(legacy.id, actor) == 'synthetic-reserved'
            render.assert_not_called()
        assert legacy.snapshot == legacy_snapshot
        assert legacy.report_payload == original_pdf
        assert transport['creates'] == 1

    history = client.get(f'/accounting/year/{setup[1]}/revisions')
    assert history.status_code == 200
    assert '6700 Synthetic expense' in history.text
    assert '6700 Renamed during correction' in history.text
    assert 'Renamed after submission' not in history.text


@pytest.mark.parametrize('inactive', [True, False], ids=['inactive-account', 'opposite-direction'])
def test_invalid_account_on_create_and_edit_keeps_historical_record(app, client, setup, inactive):
    with app.app_context():
        original = create(setup, description='Original expense', amount_rappen=1729)
        booking_id = original.id
        if inactive:
            AccountingService.update_account(setup[2], is_active=False)
    data = form(setup, description='Submitted correction', amount_chf='30.07',
                direction='out' if inactive else 'in')
    failure = 'Not a valid choice' if inactive else 'Richtung passt nicht'
    create_response = client.post(f'/accounting/booking/new?year={setup[1]}', data=data)
    edit_response = client.post(f'/accounting/booking/{booking_id}/edit', data=data)
    assert create_response.status_code == 200
    assert edit_response.status_code == 400
    for response in (create_response, edit_response):
        assert 'Submitted correction' in response.text and failure in response.text
    with app.app_context():
        row = Booking.query.one()
        assert (row.id, row.account_id, row.description, row.amount_rappen, row.direction) == (
            booking_id, setup[2], 'Original expense', 1729, BookingDirection.OUT,
        )
