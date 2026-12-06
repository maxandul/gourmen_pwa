"""Actual CSV imports through payment, selective reversal and reallocation."""
from copy import deepcopy

import pytest
from sqlalchemy import event as sa_event

from backend.extensions import db
from backend.models.accounting import BankTransaction, Booking, MemberBankAlias, MemberClaim
from backend.models.bank_allocation_reversal import BankAllocationReversal
from backend.models.bank_payment_allocation import BankPaymentAllocation
from backend.models.member import Member
from backend.services.accounting import AccountingService, AccountingValidationError
from backend.services.bank_import import BankImportError
from backend.services.payment_allocations import PaymentAllocationService as Allocations
from backend.services.allocation_reversal import AllocationReversalService as Reversals
from tests.services.test_bank_booking_atomicity import case, rounding_account, book
from tests.services.test_bank_csv_validation import payload
from tests.services.test_bank_import_identity import import_data, unreferenced
from tests.services.test_booking_import_contract import financial_snapshot


def source_rows():
    return deepcopy([(r.id, r.line_key, r.raw_json, r.amount_rappen, r.booked_date, r.direction)
        for r in BankTransaction.query.order_by(BankTransaction.id)])


def test_two_unreferenced_payments_keep_other_payment_during_reversal_and_reimport(app, case):
    data = payload([unreferenced(**{'Gutschrift CHF': '10.00', 'Zahlungszweck': purpose})
                    for purpose in ['Synthetic invoice A', 'Synthetic invoice B']])
    with app.app_context():
        imported = import_data(data, case[0])
        assert imported.new_count == 2
        rows = BankTransaction.query.filter_by(import_id=imported.id).order_by(BankTransaction.id).all()
        assert len(rows) == 2 and len({r.line_key for r in rows}) == 2
        original = source_rows()
        member = db.session.get(Member, case[0])
        allocations = [Allocations.allocate(r.id, expected_version=0, kind='claim', amount_rappen=1000,
            actor=member, claim_id=case[2]) for r in rows]
        assert db.session.get(MemberClaim, case[2]).paid_rappen == 2000
        with pytest.raises(AccountingValidationError, match='Importzuordnung'):
            AccountingService.update_booking(allocations[0].booking_id, amount_rappen=1)
        reversal = Reversals.reverse(rows[0].id, member, expected_version=1, reason='Synthetic correction')
        assert allocations[0].reversal_id == reversal.id
        assert allocations[1].reversal_id is None and allocations[1].booking.reversal_id is None
        assert db.session.get(MemberClaim, case[2]).paid_rappen == 1000
        assert rows[0].is_pending and not rows[1].is_pending
        state = Allocations.summary(rows[0])
        assert (state['booked'], state['refund'], state['remaining']) == (0, 0, 1000)
        assert source_rows() == original
        Allocations.allocate(rows[0].id, expected_version=2, kind='claim', amount_rappen=1000,
            actor=member, claim_id=case[2])
        assert db.session.get(MemberClaim, case[2]).paid_rappen == 2000
        assert Booking.query.count() == 3 and BankPaymentAllocation.query.count() == 3
        assert MemberBankAlias.query.count() == 0
        before = financial_snapshot()
        with pytest.raises(BankImportError, match='nicht zur Teilzuordnung offen'):
            Allocations.allocate(rows[0].id, expected_version=2, kind='claim', amount_rappen=1000,
                actor=member, claim_id=case[2])
        assert financial_snapshot() == before
        repeated = import_data(data, case[0])
        assert repeated.new_count == 0 and repeated.duplicate_count == 2
        assert source_rows() == original
        assert Booking.query.count() == 3 and db.session.get(MemberClaim, case[2]).paid_rappen == 2000
        assert db.session.get(BankTransaction, case[3]).is_pending


def test_late_database_failure_rolls_back_reversal_history_and_payment_then_retry(app, case):
    with app.app_context():
        rounding_account()
        book(case)
        member = db.session.get(Member, case[0])
        before = deepcopy(financial_snapshot())
        original = source_rows()
        reached = []
        def fail(mapper, connection, target):
            reached.append(target.id)
            connection.exec_driver_sql('SELECT * FROM synthetic_private_reversal_failure')
        sa_event.listen(MemberClaim, 'before_update', fail)
        try:
            with pytest.raises(BankImportError, match='nicht bestätigt') as error:
                Reversals.reverse(case[3], member, expected_version=1, reason='Synthetic rollback')
        finally:
            sa_event.remove(MemberClaim, 'before_update', fail)
        assert reached == [case[2]] and 'synthetic_private_reversal_failure' not in str(error.value)
        assert financial_snapshot() == before and BankAllocationReversal.query.count() == 0
        reversal = Reversals.reverse(case[3], member, expected_version=1, reason='Synthetic rollback')
        assert reversal.reason == 'Synthetic rollback' and reversal.created_by == member.id
        assert db.session.get(MemberClaim, case[2]).paid_rappen == 0
        assert Booking.query.count() == 2 and BankPaymentAllocation.query.count() == 2
        assert all(row.reversal_id == reversal.id for row in BankPaymentAllocation.query.all())
        assert source_rows() == original
