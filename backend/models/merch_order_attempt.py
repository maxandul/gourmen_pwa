"""Durable result of a signed, member-bound legacy order submission."""
from datetime import datetime
from backend.extensions import db


class MerchOrderAttempt(db.Model):
    __tablename__ = 'merch_order_attempts'
    token_hash = db.Column(db.String(64), primary_key=True)
    member_id = db.Column(db.Integer, db.ForeignKey('members.id', ondelete='RESTRICT'), nullable=False, index=True)
    request_hash = db.Column(db.String(64), nullable=False)
    order_id = db.Column(db.Integer, db.ForeignKey('merch_orders_legacy.id', ondelete='RESTRICT'), nullable=False, unique=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
