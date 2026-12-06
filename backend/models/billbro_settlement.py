"""G1 outlay obligations and actual bank-payment links; never automatic transfers."""
from datetime import datetime
from backend.extensions import db


class BillBroSettlementObligation(db.Model):
    __tablename__ = 'billbro_settlement_obligations'
    id = db.Column(db.Integer, primary_key=True)
    correction_id = db.Column(db.Integer, db.ForeignKey('billbro_corrections.id', ondelete='RESTRICT'), nullable=False)
    event_id = db.Column(db.Integer, db.ForeignKey('events.id', ondelete='RESTRICT'), nullable=False)
    payee_member_id = db.Column(db.Integer, db.ForeignKey('members.id', ondelete='RESTRICT'), nullable=False)
    amount_rappen = db.Column(db.Integer, nullable=False)
    note = db.Column(db.String(1000), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    correction = db.relationship('BillBroCorrection')
    event = db.relationship('Event')
    payee = db.relationship('Member')
    __table_args__ = (db.CheckConstraint('amount_rappen > 0', name='ck_settlement_obligation_positive'),)

    @property
    def paid_rappen(self):
        from backend.models.bank_payment_allocation import BankPaymentAllocation
        return db.session.query(db.func.coalesce(db.func.sum(BankPaymentAllocation.amount_rappen), 0)).join(
            BillBroSettlementPayment, BillBroSettlementPayment.allocation_id == BankPaymentAllocation.id).filter(
            BillBroSettlementPayment.obligation_id == self.id, BankPaymentAllocation.reversal_id.is_(None)).scalar()

    @property
    def is_current(self):
        from backend.models.billbro_creditor_reversal import BillBroCreditorReversal
        return BillBroCreditorReversal.query.filter_by(activation_id=self.correction_id).first() is None

    @property
    def open_rappen(self):
        if not self.is_current:
            return 0
        return max(self.amount_rappen - self.paid_rappen, 0)


class BillBroSettlementPayment(db.Model):
    __tablename__ = 'billbro_settlement_payments'
    id = db.Column(db.Integer, primary_key=True)
    obligation_id = db.Column(db.Integer, db.ForeignKey('billbro_settlement_obligations.id', ondelete='RESTRICT'), nullable=False)
    allocation_id = db.Column(db.Integer, db.ForeignKey('bank_payment_allocations.id', ondelete='RESTRICT'), nullable=False, unique=True)
    obligation = db.relationship('BillBroSettlementObligation')
    allocation = db.relationship('BankPaymentAllocation', backref=db.backref('settlement_payment', uselist=False))
