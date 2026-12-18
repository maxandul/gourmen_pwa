"""Events von heute fuer den Hero (Konzept 2.3): eine Definition fuer Events und Dashboard."""
from datetime import datetime, timedelta

from backend.models.event import Event


def today_bounds(now: datetime) -> tuple[datetime, datetime]:
    """Ein Termin gilt als Tag (UX-2 F5): heute = ganzer Kalendertag."""
    start = datetime.combine(now.date(), datetime.min.time())
    return start, start + timedelta(days=1)


def billbro_started(event) -> bool:
    """BillBro hat wirklich begonnen: Runde geschlossen, Rechnung erfasst oder jemand
    Anwesendes hat Ess-Typ oder Schaetzung angegeben. Einzige Definition, fuer die
    Eventseite (Karte, Tab, Phase in der Statuszeile) und den Knopf «BillBro» des
    Heute-Heros. Einen offiziellen Start gibt es nicht; darum steht nirgends
    «BillBro läuft»."""
    return bool(
        event.billbro_closed or event.rechnungsbetrag_rappen is not None
        or any(p.billbro_attending and (p.esstyp is not None or p.guess_bill_amount_rappen is not None)
               for p in event.participations)
    )


def today_events(member, now: datetime | None = None) -> list[Event]:
    """Alle fuer das Mitglied sichtbaren, veroeffentlichten Events von heute."""
    start, end = today_bounds(now or datetime.utcnow())
    return (
        Event.apply_audience_filter(
            Event.query.filter(Event.published == True, Event.datum >= start, Event.datum < end),
            member,
        )
        .order_by(Event.datum.asc())
        .all()
    )


def hero_context(member, now: datetime | None = None) -> dict:
    """Kontext fuer das Makro ``today_hero`` (events/_today_hero.html)."""
    events = today_events(member, now)
    return {
        'today_events': events,
        'billbro_started_ids': {e.id for e in events if billbro_started(e)},
    }
