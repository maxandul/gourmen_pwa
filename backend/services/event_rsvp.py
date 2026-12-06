"""One read-only RSVP population for reminders, counts and missing-answer prompts."""
from sqlalchemy import and_

from backend.models.member import Member
from backend.models.participation import Participation


class EventRsvpService:
    @staticmethod
    def has_response(participation):
        return (participation is not None and participation.teilnahme is not None
                and participation.responded_at is not None)

    @classmethod
    def snapshot(cls, event):
        rows = (event.eligible_members_query()
                .outerjoin(Participation, and_(Participation.member_id == Member.id,
                                              Participation.event_id == event.id))
                .with_entities(Member, Participation).order_by(Member.id).all())
        groups = {'accepted': [], 'declined': [], 'pending': []}
        for member, participation in rows:
            group = ('accepted' if participation.teilnahme else 'declined') if cls.has_response(participation) else 'pending'
            groups[group].append(member)
        return groups
