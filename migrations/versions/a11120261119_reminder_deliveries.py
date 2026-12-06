"""Persist reservations and transport outcomes for scheduled reminders."""

import sqlalchemy as sa
from alembic import op

revision = "a11120261119"
down_revision = "a09320261118"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "reminder_deliveries",
        sa.Column("event_id", sa.Integer(), sa.ForeignKey("events.id", ondelete="CASCADE"), primary_key=True),
        sa.Column("kind", sa.String(40), primary_key=True),
        sa.Column("member_id", sa.Integer(), sa.ForeignKey("members.id", ondelete="CASCADE"), primary_key=True),
        sa.Column("subscription_id", sa.Integer(), sa.ForeignKey("push_subscriptions.id", ondelete="CASCADE"), primary_key=True),
        sa.Column("status", sa.String(12), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.CheckConstraint(
            "status IN ('sending', 'accepted', 'retryable', 'rejected', 'uncertain')",
            name="ck_reminder_deliveries_status",
        ),
    )
    op.create_index("ix_reminder_deliveries_subscription_id", "reminder_deliveries", ["subscription_id"])
    op.create_index("ix_reminder_deliveries_member_id", "reminder_deliveries", ["member_id"])


def downgrade():
    op.drop_table("reminder_deliveries")
