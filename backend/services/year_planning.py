"""Build only missing monthly dinners in the caller's planning transaction."""
from datetime import date, datetime, time, timedelta

from backend.models.event import Event, EventType
from backend.models.member import Member


class YearPlanningService:
    @staticmethod
    def second_friday(year, month):
        first = date(year, month, 1)
        return first + timedelta(days=(4 - first.weekday()) % 7 + 7)

    @classmethod
    def build(cls, year):
        # Shared active rows serialize concurrent planning requests in PostgreSQL.
        # Keep the locks until the caller commits all new events together.
        members = (Member.query.filter_by(is_active=True).order_by(Member.id)
                   .populate_existing().with_for_update().all())
        if not members:
            return []
        events = []
        for month in range(1, 13):
            day = cls.second_friday(year, month)
            start = datetime.combine(day, time.min)
            existing = Event.query.filter(
                Event.datum >= start,
                Event.datum < start + timedelta(days=1),
                Event.event_typ == EventType.MONATSESSEN,
            ).first()
            if existing is not None:
                continue
            events.append(Event(
                datum=datetime.combine(day, time(23, 59, 59)),
                event_typ=EventType.MONATSESSEN,
                organisator_id=members[len(events) % len(members)].id,
                season=year, published=True,
            ))
        return events
