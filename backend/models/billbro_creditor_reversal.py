"""A retained link between one G1 activation and its financial reversal."""
from backend.extensions import db


class BillBroCreditorReversal(db.Model):
    __tablename__ = 'billbro_creditor_reversals'
    id = db.Column(db.Integer, primary_key=True)
    activation_id = db.Column(db.Integer, db.ForeignKey('billbro_corrections.id', ondelete='RESTRICT'), nullable=False, unique=True)
    correction_id = db.Column(db.Integer, db.ForeignKey('billbro_corrections.id', ondelete='RESTRICT'), nullable=False, unique=True)
    activation = db.relationship('BillBroCorrection', foreign_keys=[activation_id])
    correction = db.relationship('BillBroCorrection', foreign_keys=[correction_id])
