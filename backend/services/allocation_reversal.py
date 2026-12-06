"""Withdraw a whole allocation version without erasing its payment evidence."""
from collections import defaultdict

from backend.extensions import db
from backend.models.accounting import Booking, BankTransactionStatus, ClaimStatus, MemberClaim, FiscalYear, BookingDirection
from backend.models.bank_allocation_reversal import BankAllocationReversal
from backend.services.accounting import AccountingService, AccountingValidationError
from backend.services.area_permissions import AreaPermissionService
from backend.services.bank_import import BankImportService, BankImportError
from backend.services.payment_allocations import PaymentAllocationService


class AllocationReversalService:
    @classmethod
    def reverse(cls, tx_id, actor, *, expected_version, reason):
        try:
            if not AreaPermissionService.has_scope(actor, 'accounting_write'):
                raise BankImportError('Zuordnungsrücknahme nicht erlaubt.')
            reason = (reason or '').strip()
            if not reason or len(reason) > 2000:
                raise BankImportError('Grund mit 1 bis 2000 Zeichen erforderlich.')
            tx = BankImportService.get_transaction(tx_id, lock=True)
            if type(expected_version) is not int or tx.allocation_version != expected_version:
                raise BankImportError('Zuordnungsstand geändert. Bitte neu laden.')
            if tx.is_collective or tx.status == BankTransactionStatus.IGNORED:
                raise BankImportError('Diese Bankbewegung kann nicht zurückgenommen werden.')
            state = PaymentAllocationService.summary(tx)
            rows = state['active_rows']
            if not rows or state['remaining'] < 0:
                raise BankImportError('Keine eindeutigen aktiven Zuordnungen. Historischen Stand gezielt abgleichen.')
            if tx.status == BankTransactionStatus.BOOKED and (state['remaining'] or state['refund']):
                raise BankImportError('Bankstatus passt nicht zur Zuordnung. Zuerst gezielt abgleichen.')
            bookings = [row.effective_booking for row in rows if row.effective_booking]
            # Refund-only reservations still belong to their payment year.
            fy = FiscalYear.query.filter_by(year=tx.booked_date.year).first()
            if fy is None:
                raise BankImportError('Zahlungsjahr fehlt. Historischen Stand gezielt abgleichen.')
            years = AccountingService.lock_fiscal_years(fy.id, *[b.fiscal_year_id for b in bookings])
            if any(not year.is_open for year in years.values()):
                raise BankImportError('Zahlungsjahr ist nicht offen. Zuerst begründet wiederöffnen.')
            from backend.models.billbro_correction import BillBroCorrection
            from backend.services.billbro_creditor_lifecycle import BillBroCreditorLifecycle
            active_ids = {row.id for row in rows}
            event_ids = {row.effective_booking.event_id for row in rows if row.effective_booking}
            for event_id in event_ids:
                for history in BillBroCreditorLifecycle.active_activations(event_id):
                    sources = history.after_json['creditor_activation']['financial'].get('bank_sources', [])
                    if any(source['id'] in active_ids for source in sources):
                        raise BankImportError('Banknachweis ist in einem G1-Ausgleich verwendet. Zuerst diesen Ausgleich gesondert zurücknehmen.')
            for history in BillBroCorrection.query.filter(BillBroCorrection.event_id.in_(event_ids)):
                protected = history.after_json.get('creditor_reversal', {}).get('protected_allocation_ids', [])
                if active_ids.intersection(protected):
                    raise BankImportError('Auszahlung begründet eine G1-Rückforderung. Tatsächliche Gegenbewegung abgleichen.')
            from backend.services.merch_finance import MerchFinanceService,MerchFinanceError
            try:
                MerchFinanceService.validate_reversal(rows)
            except MerchFinanceError as exc:
                raise BankImportError(str(exc)) from None
            if bookings:
                Booking.query.filter(Booking.id.in_([b.id for b in bookings])).order_by(Booking.id).populate_existing().with_for_update().all()
            from backend.models.bank_refund_confirmation import BankRefundConfirmation
            confirmation_ids = {row.refund_confirmation.id for row in rows if row.refund_confirmation}
            confirmation_ids.update(row.refund_payment.confirmation_id for row in rows if row.refund_payment)
            confirmations = BankRefundConfirmation.query.filter(BankRefundConfirmation.id.in_(confirmation_ids)).order_by(BankRefundConfirmation.id).populate_existing().with_for_update().all()
            source_ids = {row.refund_confirmation.id for row in rows if row.refund_confirmation}
            if any(c.id in source_ids and c.paid_rappen for c in confirmations):
                raise BankImportError('Verknüpfte Rückzahlung zuerst begründet zurücknehmen.')
            totals = defaultdict(int)
            for row in rows:
                booking = row.effective_booking
                if booking and (booking.reversal_id or booking.amount_rappen != row.amount_rappen
                        or booking.direction != tx.direction or booking.payment_ref != tx.line_key
                        or booking.booking_date != tx.booked_date or booking.member_id != row.member_id
                        or booking.fiscal_year.year != tx.booked_date.year):
                    raise BankImportError('Buchungsstand weicht von Zuordnung ab. Zuerst gezielt abgleichen.')
                if row.kind == 'claim':
                    totals[row.claim_id] += row.amount_rappen
            refunded_claim_ids = {row.claim_refund_payment.claim_id for row in rows if row.claim_refund_payment}
            refunded_claim_ids.update(row.merch_finance.claim_id for row in rows if row.merch_finance and row.merch_finance.kind=='member_refund')
            claims = {c.id: c for c in MemberClaim.query.filter(MemberClaim.id.in_(set(totals) | refunded_claim_ids)).order_by(MemberClaim.id).populate_existing().with_for_update().all()}
            for claim_id, amount in totals.items():
                claim = claims.get(claim_id)
                if not claim or not claim.is_club_claim or claim.paid_rappen < amount:
                    raise BankImportError('Forderungsstand passt nicht zur Zuordnung. Zuerst gezielt abgleichen.')
                if any(row.member_id != claim.member_id for row in rows if row.kind == 'claim' and row.claim_id == claim_id):
                    raise BankImportError('Forderungsmitglied wurde geändert. Zuerst gezielt abgleichen.')
                if claim.retained_rappen:
                    raise BankImportError('Eingang ist in einem G1-Ausgleich verwendet. Zuerst diesen Ausgleich gesondert zurücknehmen.')
                if claim.refunded_rappen:
                    raise BankImportError('Verknuepfte Forderungsrueckzahlung zuerst begruendet zuruecknehmen.')
            for row in rows:
                link = row.claim_refund_payment
                if link and (tx.direction != BookingDirection.OUT or row.kind != 'booking' or
                             row.member_id != claims[link.claim_id].member_id or
                             row.booking.event_id != claims[link.claim_id].event_id or
                             row.booking.account.code != '6710' or
                             link.correction.event_id != claims[link.claim_id].event_id):
                    raise BankImportError('Rueckzahlungsnachweis passt nicht zur Forderung. Zuerst klaeren.')
            for row in rows:
                link = row.settlement_payment
                if link and (tx.direction != BookingDirection.OUT or row.kind != 'booking' or
                             row.member_id != link.obligation.payee_member_id or
                             row.booking.event_id != link.obligation.event_id or row.booking.account.code != '6100'):
                    raise BankImportError('G1-Auslagennachweis passt nicht zum Posten.')
            reversal = BankAllocationReversal(bank_transaction_id=tx.id, version=tx.allocation_version+1,
                                               reason=reason, created_by=actor.id)
            db.session.add(reversal)
            db.session.flush()
            for row in rows:
                row.reversal_id = reversal.id
                if row.effective_booking:
                    row.effective_booking.reversal_id = reversal.id
            for claim_id, amount in totals.items():
                claims[claim_id].paid_rappen -= amount
            db.session.flush()  # Net balances must see the withdrawn outgoing rows.
            for claim in claims.values():
                if claim.status != ClaimStatus.ERLASSEN:
                    claim.sync_payment_status()
                elif claim.net_paid_rappen < claim.expected_rappen:
                    claim.settled_at = None
            tx.allocation_version += 1
            tx.status = BankTransactionStatus.PENDING
            tx.booking_id = None
            from backend.services.merch_lifecycle import MerchLifecycleService
            from backend.models.merch_v2 import MerchRound
            round_ids={row.claim.merch_v2_order.round_id for row in rows if row.claim and row.claim.merch_v2_order_id}
            round_ids.update(row.merch_finance.invoice.round_id if row.merch_finance.invoice else row.merch_finance.claim.merch_v2_order.round_id for row in rows if row.merch_finance)
            db.session.flush()
            for rid in sorted(round_ids):
                MerchLifecycleService.sync(db.session.get(MerchRound,rid),actor)
            db.session.commit()
            return reversal
        except AccountingValidationError:
            db.session.rollback()
            raise
        except Exception:
            db.session.rollback()
            raise BankImportError('Rücknahme nicht bestätigt. Aktuellen Stand vor Wiederholung prüfen.') from None
