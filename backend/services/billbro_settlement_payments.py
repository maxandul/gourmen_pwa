"""Link existing bank outflows to G1 food outlays on 6100, never initiate payments."""
from backend.extensions import db
from backend.models.accounting import Account, AccountKind, BookingDirection
from backend.models.billbro_settlement import BillBroSettlementObligation, BillBroSettlementPayment
from backend.services.area_permissions import AreaPermissionService
from backend.services.accounting import AccountingService, AccountingValidationError
from backend.services.bank_import import BankImportService, BankImportError
from backend.services.payment_allocations import PaymentAllocationService


class BillBroSettlementPaymentService:
    @staticmethod
    def validate_evidence(obligation):
        activation = obligation.correction.after_json.get('creditor_activation', {}).get('financial', {})
        if (obligation.correction.event_id != obligation.event_id or
                activation.get('payee') != obligation.payee_member_id or
                activation.get('obligation') != obligation.amount_rappen):
            raise BankImportError('G1-Auslagenposten passt nicht zur bestätigten Aktivierung.')
        total = 0
        for link in BillBroSettlementPayment.query.filter_by(obligation_id=obligation.id):
            row = link.allocation
            if row.reversal_id:
                continue
            booking, tx = row.booking, row.transaction
            if (row.kind != 'booking' or not booking or booking.reversal_id or
                    tx.direction != BookingDirection.OUT or booking.direction != BookingDirection.OUT or
                    booking.event_id != obligation.event_id or booking.member_id != obligation.payee_member_id or
                    row.member_id != obligation.payee_member_id or booking.account.code != '6100' or
                    booking.amount_rappen != row.amount_rappen or booking.payment_ref != tx.line_key or
                    booking.booking_date != tx.booked_date or booking.fiscal_year.year != tx.booked_date.year):
                raise BankImportError('G1-Auslagennachweis weicht vom Posten ab. Zuerst gezielt abgleichen.')
            total += row.amount_rappen
        if total > obligation.amount_rappen:
            raise BankImportError('G1-Auslagennachweis überschreitet den Posten. Zuerst gezielt abgleichen.')

    @staticmethod
    def available(actor):
        if not AreaPermissionService.has_scope(actor, 'accounting_read'):
            return []
        return [o for o in BillBroSettlementObligation.query.order_by(BillBroSettlementObligation.id)
                if o.event.is_visible_to(actor) and o.open_rappen > 0]

    @classmethod
    def allocate(cls, tx_id, obligation_id, actor, *, expected_version, amount_rappen):
        try:
            if not AreaPermissionService.has_scope(actor, 'accounting_write'):
                raise BankImportError('Keine Berechtigung zum Auslagenabgleich.')
            tx = BankImportService.get_transaction(tx_id, lock=True)
            if tx.is_income or not tx.is_pending or tx.is_collective or tx.allocation_version != expected_version:
                raise BankImportError('Aktueller offener Bankausgang mit passender Version erforderlich.')
            AccountingService.validate_booking_amount(amount_rappen)
            year = AccountingService.get_or_create_fiscal_year(tx.booked_date.year, commit=False)
            year = AccountingService.lock_fiscal_years(year.id)[year.id]
            if not year.is_open:
                raise BankImportError('Ausgangsjahr ist nicht offen.')
            obligation = BillBroSettlementObligation.query.filter_by(id=obligation_id).populate_existing().with_for_update().first()
            if not obligation or not obligation.event.is_visible_to(actor):
                raise BankImportError('Berechtigter G1-Auslagenposten nicht gefunden.')
            if not obligation.is_current:
                raise BankImportError('Auslagenverpflichtung wurde mit der Aktivierung zurückgenommen.')
            cls.validate_evidence(obligation)
            if amount_rappen > obligation.open_rappen or tx.booked_date < obligation.event.datum.date():
                raise BankImportError('Betrag überschreitet Rest oder Ausgang liegt vor dem Anlass.')
            account = Account.query.filter_by(code='6100', is_active=True, kind=AccountKind.EXPENSE).first()
            if not account:
                raise BankImportError('Aktives Ausgabenkonto 6100 fehlt.')
            row = PaymentAllocationService.allocate(tx.id, expected_version=expected_version, kind='booking',
                amount_rappen=amount_rappen, actor=actor, account_id=account.id,
                member_id=obligation.payee_member_id, event_id=obligation.event_id, commit=False)
            link = BillBroSettlementPayment(obligation_id=obligation.id, allocation=row)
            db.session.add(link); db.session.commit()
            return link
        except AccountingValidationError:
            db.session.rollback(); raise
        except Exception:
            db.session.rollback()
            raise BankImportError('G1-Auslagenabgleich nicht gespeichert. Aktuellen Stand prüfen.') from None
