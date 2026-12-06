"""Reserve a scheduled delivery before calling the external transport."""

from datetime import datetime

from sqlalchemy import select, update
from sqlalchemy.dialects.postgresql import insert as postgres_insert
from sqlalchemy.dialects.sqlite import insert as sqlite_insert

from backend.extensions import db
from backend.models.reminder_delivery import ReminderDelivery


class ReminderDeliveryService:
    @staticmethod
    def reserve(key):
        """Return None if acquired, otherwise the current reservation status."""
        table = ReminderDelivery.__table__
        insert = sqlite_insert if db.session.get_bind().dialect.name == "sqlite" else postgres_insert
        now = datetime.utcnow()
        statement = insert(table).values(**key, status="sending", updated_at=now)
        statement = statement.on_conflict_do_update(
            index_elements=list(table.primary_key.columns),
            set_={"status": "sending", "updated_at": now},
            where=table.c.status == "retryable",
        ).returning(table.c.status)
        try:
            reserved = db.session.execute(statement).scalar_one_or_none()
            current = None if reserved else db.session.execute(
                select(table.c.status).filter_by(**key)
            ).scalar_one()
            db.session.commit()
        except Exception:
            db.session.rollback()
            raise
        return current

    @staticmethod
    def finish(key, result):
        """Record acceptance, explicit rejection or an ambiguous transport outcome."""
        http_status = result.get("status") if result is not None else None
        if result is None:
            status = "retryable"  # No transport call was made.
        elif result.get("success"):
            status = "accepted"
        elif http_status in (404, 410):
            status = "rejected"
        elif isinstance(http_status, int) and 400 <= http_status < 500 and http_status != 408:
            status = "retryable"
        else:
            status = "uncertain"

        table = ReminderDelivery.__table__
        statement = (
            update(table).filter_by(**key, status="sending")
            .values(status=status, updated_at=datetime.utcnow())
        )
        try:
            if db.session.execute(statement).rowcount != 1:
                raise RuntimeError("Reminder reservation disappeared before completion")
            db.session.commit()
        except Exception:
            db.session.rollback()
            raise
        return status
