"""Shared logic: when to show the „rate last completed event“ prompt."""

from datetime import datetime

from backend.models.event import Event


def can_rate_event(event, member_id, participation) -> bool:
    """F8: past event and actual attendance; RSVP/organizer is no substitute."""
    return bool(
        event.allow_ratings
        and event.datum < datetime.utcnow()
        and participation
        and participation.member_id == member_id
        and participation.event_id == event.id
        and participation.billbro_attending
    )


def get_rating_prompt_event_for_member(member) -> Event | None:
    """
    Same rules as the former Events-index hint: the single most recent past
    published event, if the member actually attended, ratings allowed,
    and they have not rated yet.
    """
    now = datetime.utcnow()
    last_completed = (
        Event.apply_audience_filter(
            Event.query.filter(Event.published == True, Event.datum < now),
            member,
        )
        .order_by(Event.datum.desc())
        .first()
    )
    if not last_completed:
        return None
    last_completed.participations
    user_p = next(
        (p for p in (last_completed.participations or []) if p.member_id == member.id),
        None,
    )
    if (
        can_rate_event(last_completed, member.id, user_p)
        and not last_completed.has_rating_from_participant(member.id)
    ):
        return last_completed
    return None
