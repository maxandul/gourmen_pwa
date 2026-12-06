"""Stored date bounds and complete late-failure rollback including payment history."""
from datetime import date

import pytest
from sqlalchemy import event as sa_event

from backend.extensions import db
from backend.models.accounting import (Account, BankStatementImport, BankTransaction,
    Booking, BudgetEntry, FiscalYear, MemberBankAlias, MemberClaim)
from backend.models.bank_payment_allocation import BankPaymentAllocation
from backend.services.accounting import AccountingService, AccountingValidationError
from backend.services.bank_import import BankImportError
from tests.routes.test_booking_values import setup, create
from tests.services.test_bank_booking_atomicity import case, book, rounding_account


@pytest.mark.parametrize('day,valid', [(date(2026,3,31),False), (date(2026,4,1),True),
    (date(2026,9,30),True), (date(2026,10,1),False)])
def test_stored_year_bounds_apply_to_creation_and_edit_without_partial_mutation(app, setup, day, valid):
    with app.app_context():
        fy = db.session.get(FiscalYear, setup[1])
        fy.start_date, fy.end_date = date(2026,4,1), date(2026,9,30)
        db.session.commit()
        original = create(setup)
        if valid:
            candidate = create(setup, booking_date=day, amount_rappen=1)
            assert candidate.booking_date == day and candidate.amount_rappen == 1
            AccountingService.update_booking(original.id, booking_date=day, amount_rappen=1999)
        else:
            with pytest.raises(AccountingValidationError, match='Geschäftsjahr'):
                create(setup, booking_date=day, amount_rappen=1)
            with pytest.raises(AccountingValidationError, match='Geschäftsjahr'):
                AccountingService.update_booking(original.id, description='Must not persist',
                    amount_rappen=1, booking_date=day)
        # Commit rather than roll back: no rejected candidate may have been staged.
        db.session.commit()
        db.session.refresh(original)
        assert original.booking_date == (day if valid else date(2026,6,1))
        assert original.amount_rappen == 1999 and original.description == 'Original'
        assert Booking.query.count() == (2 if valid else 1)


def financial_snapshot():
    models = [Account, BankStatementImport, BankTransaction, Booking, BudgetEntry,
              FiscalYear, MemberBankAlias, MemberClaim, BankPaymentAllocation]
    return [[tuple(getattr(row, col.name) for col in model.__table__.columns)
             for row in model.query.order_by(model.id)] for model in models]


def test_late_real_database_failure_restores_alias_new_year_and_payment_allocations(app, case):
    with app.app_context():
        rounding_account()
        tx = db.session.get(BankTransaction, case[3])
        tx.buchungstext = 'Gutschrift Auftraggeber: Synthetic Confirmed Payer'
        db.session.commit()
        before = financial_snapshot()
        reached = []
        def fail(mapper, connection, target):
            if target.id == case[3] and target.booking_id is not None:
                reached.append(target.id)
                # Same synthetic transaction, genuine SQLite DBAPI error at the final status flush.
                connection.exec_driver_sql('SELECT * FROM synthetic_private_bank_failure')
        sa_event.listen(BankTransaction, 'before_update', fail)
        try:
            with pytest.raises(BankImportError, match='nicht bestätigt') as error:
                book(case)
        finally:
            sa_event.remove(BankTransaction, 'before_update', fail)
        assert reached == [case[3]] and 'synthetic_private_bank_failure' not in str(error.value)
        assert financial_snapshot() == before
        booking = book(case)
        assert booking.amount_rappen == 2000 and booking.fiscal_year.year == 2027
        assert sorted(b.amount_rappen for b in Booking.query.all()) == [500,2000]
        assert MemberBankAlias.query.one().alias_text == 'synthetic confirmed payer'
        assert db.session.get(MemberClaim, case[2]).paid_rappen == 2000
        assert BankPaymentAllocation.query.count() == 2
        complete = financial_snapshot()
        with pytest.raises(BankImportError, match='bereits verarbeitet'):
            book(case)
        assert financial_snapshot() == complete
