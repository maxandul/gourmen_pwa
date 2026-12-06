"""Retained review history across correction, late report retry and SQL errors."""
from copy import deepcopy

import pytest
from sqlalchemy import event as sa_event

from backend.extensions import db
from backend.models.accounting import (Account, Booking, BudgetEntry, FiscalYear,
    Receipt, RevisionApproval, RevisionComment)
from backend.models.accounting_revision import AccountingRevision
from backend.services.accounting import AccountingService as Accounting, AccountingValidationError
from backend.services.accounting_revision import AccountingRevisionService as Revisions
from backend.services.accounting_report import AccountingReportService as Reports
from tests.routes.test_booking_values import setup
from tests.services.test_accounting_revisions import actor
from tests.services.test_accounting_year_guards import linked_receipt
from tests.services.test_accounting_frozen_reports import previous_year
from tests.services.test_accounting_report_retry import transport


def snapshot():
    return deepcopy([[tuple(getattr(row, col.name) for col in model.__table__.columns)
        for row in model.query.order_by(model.id)] for model in [Account, Booking,
        BudgetEntry, FiscalYear, Receipt, RevisionApproval, RevisionComment, AccountingRevision]])


def test_two_review_versions_keep_receipt_budget_approval_opening_and_late_report(app, client, setup, transport):
    with app.app_context():
        prior = previous_year(setup)
        booking, target, receipt = linked_receipt(setup)
        member = actor(setup)
        Accounting.set_budget(setup[1], setup[2], 1999, member)
        fy = Revisions.submit(setup[1], member, expected_version=0)
        first = AccountingRevision.query.one()
        first_id = first.id
        frozen = deepcopy(first.snapshot)
        assert frozen['opening_balance_rappen'] == -2000
        assert frozen['receipts'][0]['id'] == receipt.id
        for action in [lambda: Accounting.set_budget(fy.id, setup[2], 1, member),
                       lambda: Accounting.attach_receipt_to_booking(receipt.id, target.id, member)]:
            before = snapshot()
            with pytest.raises(AccountingValidationError):
                action()
            db.session.rollback()
            assert snapshot() == before
        comment = Revisions.comment(fy.id, member, 'Synthetic blocking objection', expected_version=1, blocking=True)
        with pytest.raises(AccountingValidationError, match='Beanstandungen'):
            Revisions.approve(fy.id, member, expected_version=1)
        Revisions.resolve(comment.id, member, expected_version=1)
        Revisions.approve(fy.id, member, expected_version=1)
        approved_at = first.approved_at
        transport['timeout'] = True
        with pytest.raises(AccountingValidationError):
            Reports.run(first_id, member)
        first = db.session.get(AccountingRevision, first_id)
        payload = first.report_payload
        assert payload.startswith(b'%PDF') and first.approved_at == approved_at
        Accounting.update_booking(prior.id, amount_rappen=3000)
        assert Accounting.get_opening_balance(fy.id) == -2000
        Revisions.withdraw(fy.id, member, expected_version=1, reason='Synthetic second review', closed=True)
        Accounting.update_booking(booking.id, amount_rappen=2001)
        Accounting.set_budget(fy.id, setup[2], 2501, member)
        Accounting.attach_receipt_to_booking(receipt.id, target.id, member)
        Revisions.submit(fy.id, member, expected_version=1)
        second = AccountingRevision.query.filter_by(version=2).one()
        assert second.snapshot['opening_balance_rappen'] == -3000
        assert second.snapshot['bookings'][0]['amount_rappen'] == 2001
        assert second.snapshot['budget'][0]['amount_rappen'] == 2501
        assert second.snapshot['receipts'] == []
        assert Reports.run(first_id, member) == 'synthetic-reserved'
        first = db.session.get(AccountingRevision, first_id)
        assert first.snapshot == frozen and first.report_payload == payload
        assert first.approved_at == approved_at and first.withdrawn_at is not None
        assert first.state == 'withdrawn' and first.report_state == 'complete'
        assert transport['creates'] == 1
        assert fy.is_in_review and second.report_drive_id is None
        assert comment.revision_id == first_id and comment.resolved_by == member.id
        with pytest.raises(AccountingValidationError, match='Prüffassung'):
            Revisions.approve(fy.id, member, expected_version=1)
        Revisions.approve(fy.id, member, expected_version=2)
        assert fy.revision_approval.id == second.id
        assert AccountingRevision.query.count() == 2
    response = client.get(f'/accounting/year/{setup[1]}/revisions')
    assert response.status_code == 200 and 'Synthetic second review' in response.text
    assert 'synthetic-reserved' in response.text


@pytest.mark.parametrize('operation', ['resolve', 'reopen'])
def test_real_database_error_preserves_resolution_or_closed_review_then_retry(app, setup, operation):
    with app.app_context():
        member = actor(setup)
        Revisions.submit(setup[1], member, expected_version=0)
        if operation == 'resolve':
            comment = Revisions.comment(setup[1], member, 'Synthetic objection', expected_version=1, blocking=True)
            model = RevisionComment
            action = lambda: Revisions.resolve(comment.id, member, expected_version=1)
        else:
            Revisions.approve(setup[1], member, expected_version=1)
            model = AccountingRevision
            action = lambda: Revisions.withdraw(setup[1], member, expected_version=1, reason='Synthetic correction', closed=True)
        before = snapshot()
        reached = []
        def fail(mapper, connection, target):
            reached.append(target.id)
            connection.exec_driver_sql('SELECT * FROM synthetic_private_revision_failure')
        sa_event.listen(model, 'before_update', fail)
        try:
            with pytest.raises(AccountingValidationError, match='nicht bestätigt') as error:
                action()
        finally:
            sa_event.remove(model, 'before_update', fail)
        assert reached and 'synthetic_private_revision_failure' not in str(error.value)
        assert snapshot() == before
        action()
        if operation == 'resolve':
            assert comment.resolved and comment.resolved_by == member.id and comment.resolved_at is not None
        else:
            fy = db.session.get(FiscalYear, setup[1])
            assert fy.is_open and AccountingRevision.query.one().approved_at is not None
