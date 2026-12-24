"""Immutable link between a corrected claim and a real bank outflow.

Quelle ist genau eines von beiden: eine BillBro-Korrektur (Essensanteil) oder eine
Aenderung an einer Merch-Rundenbestellung (UX-6b, L7 = R1).
"""
from backend.extensions import db


class ClaimRefundPayment(db.Model):
    __tablename__ = 'claim_refund_payments'
    __table_args__ = (db.CheckConstraint('(correction_id IS NULL) <> (merch_change_id IS NULL)',
                                         name='ck_claim_refund_payments_one_source'),)
    id = db.Column(db.Integer, primary_key=True)
    claim_id = db.Column(db.Integer, db.ForeignKey('member_claims.id', ondelete='RESTRICT'), nullable=False, index=True)
    correction_id = db.Column(db.Integer, db.ForeignKey('billbro_corrections.id', ondelete='RESTRICT'), nullable=True)
    merch_change_id = db.Column(db.Integer, db.ForeignKey('merch_round_order_changes.id', ondelete='RESTRICT'), nullable=True)
    allocation_id = db.Column(db.Integer, db.ForeignKey('bank_payment_allocations.id', ondelete='RESTRICT'), nullable=False, unique=True)
    claim = db.relationship('MemberClaim')
    correction = db.relationship('BillBroCorrection')
    merch_change = db.relationship('MerchRoundOrderChange')
    allocation = db.relationship('BankPaymentAllocation', backref=db.backref('claim_refund_payment', uselist=False))

    def matches_claim(self, claim):
        """Die Quelle gehoert zur Forderung (gleiches Event bzw. gleiche Rundenbestellung)."""
        if self.correction_id is not None:
            return self.correction is not None and self.correction.event_id == claim.event_id
        return (self.merch_change is not None and claim.merch_round_order_id is not None
                and self.merch_change.order_id == claim.merch_round_order_id)
