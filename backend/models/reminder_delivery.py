"""Per-device transport outcome for a scheduled event reminder."""

from backend.extensions import db


class ReminderDelivery(db.Model):
    __tablename__ = "reminder_deliveries"
    __table_args__ = (
        db.CheckConstraint(
            "status IN ('sending', 'accepted', 'retryable', 'rejected', 'uncertain')",
            name="ck_reminder_deliveries_status",
        ),
    )

    event_id = db.Column(db.Integer, db.ForeignKey("events.id", ondelete="CASCADE"), primary_key=True)
    kind = db.Column(db.String(40), primary_key=True)
    member_id = db.Column(db.Integer, db.ForeignKey("members.id", ondelete="CASCADE"), primary_key=True, index=True)
    subscription_id = db.Column(
        db.Integer, db.ForeignKey("push_subscriptions.id", ondelete="CASCADE"), primary_key=True, index=True,
    )
    status = db.Column(db.String(12), nullable=False)
    updated_at = db.Column(db.DateTime, nullable=False)
