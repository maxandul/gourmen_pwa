from datetime import datetime
from enum import Enum
from sqlalchemy import func, or_
from backend.extensions import db

class EventType(Enum):
    MONATSESSEN = 'MONATSESSEN'
    AUSFLUG = 'AUSFLUG'
    GENERALVERSAMMLUNG = 'GENERALVERSAMMLUNG'
    VORSTANDSSITZUNG = 'VORSTANDSSITZUNG'
    # Ad-hoc-Essen mit der Vereinskarte (z.B. auf Reisen): BillBro ohne GGL,
    # offen fuer alle — dient der ZKB-Zuordnung (Spec accounting.md 11.10)
    ESSEN_BUCHHALTUNG = 'ESSEN_BUCHHALTUNG'


class EventAudience(Enum):
    """Who may see the event in App UI and (board) personal iCal feeds."""
    ALL = 'all'
    BOARD = 'board'


class BillPaidBy(Enum):
    """Zahlweg der Event-Rechnung (BillBro): Vereinskonto oder auslegendes Mitglied."""
    VEREINSKONTO = 'vereinskonto'
    MITGLIED = 'mitglied'


# Event types that get 3-week RSVP + Monday-before-event push reminders
RSVP_REMINDER_EVENT_TYPES = (
    EventType.MONATSESSEN,
    EventType.GENERALVERSAMMLUNG,
    EventType.VORSTANDSSITZUNG,
)

# GGL-Schätzspiel nur bei Monatsessen (nicht bei Vorstandssitzung / Ausflug / GV)
GGL_EVENT_TYPES = (EventType.MONATSESSEN,)


class Event(db.Model):
    """Event model for association events"""
    __tablename__ = 'events'
    
    id = db.Column(db.Integer, primary_key=True)
    organisator_id = db.Column(db.Integer, db.ForeignKey('members.id', ondelete='RESTRICT'), 
                              nullable=False, index=True)
    
    # Event details
    datum = db.Column(db.DateTime, nullable=False, index=True)
    # UX-2 F5: optionale Uhrzeit; datum bleibt der Tag (23:59:59 fuer neue Events)
    beginn = db.Column(db.Time, nullable=True)
    event_typ = db.Column(db.Enum(EventType), nullable=False)
    audience = db.Column(
        db.Enum(
            EventAudience,
            values_callable=lambda enum_cls: [member.value for member in enum_cls],
            name='eventaudience',
        ),
        nullable=False,
        default=EventAudience.ALL,
        server_default='all',
        index=True,
    )
    restaurant = db.Column(db.String(200))
    kueche = db.Column(db.String(100))
    
    # Google Places data
    place_id = db.Column(db.String(255), index=True)  # Google Place ID
    place_name = db.Column(db.String(200))  # Full restaurant name
    place_address = db.Column(db.String(500))  # Formatted address
    place_lat = db.Column(db.Float)  # Latitude
    place_lng = db.Column(db.Float)  # Longitude
    place_types = db.Column(db.JSON)  # Array of place types
    place_website = db.Column(db.String(500))  # Restaurant website
    place_maps_url = db.Column(db.String(500))  # Google Maps URL
    place_price_level = db.Column(db.Integer)  # Price level (0-4)
    
    # Address components
    place_street_number = db.Column(db.String(20))
    place_route = db.Column(db.String(200))
    place_postal_code = db.Column(db.String(20))
    place_locality = db.Column(db.String(100))
    place_country = db.Column(db.String(100))
    
    # Additional event details
    website = db.Column(db.String(200))
    notizen = db.Column(db.Text)
    
    # Season (year of event date)
    season = db.Column(db.Integer, nullable=False)
    
    # Financial data (in Rappen)
    rechnungsbetrag_rappen = db.Column(db.Integer)
    gesamtbetrag_rappen = db.Column(db.Integer)
    trinkgeld_rappen = db.Column(db.Integer)
    
    # Share amounts (in Rappen)
    betrag_sparsam_rappen = db.Column(db.Integer)
    betrag_normal_rappen = db.Column(db.Integer)
    betrag_allin_rappen = db.Column(db.Integer)
    
    # BillBro configuration
    weights_used_json = db.Column(db.JSON, default={
        "sparsam": 0.7,
        "normal": 1.0,
        "allin": 1.3
    })
    tip_rule = db.Column(db.String(50), default="7pct_round10")
    rounding_rule = db.Column(db.String(50), default="ceil_10")
    billbro_closed = db.Column(db.Boolean, default=False, nullable=False)

    # Zahlweg der Rechnung (Spec accounting.md 11.6): Vereinskonto oder Mitglied
    bill_paid_by = db.Column(
        db.Enum(
            BillPaidBy,
            values_callable=lambda enum_cls: [member.value for member in enum_cls],
            name='billpaidby',
        ),
        nullable=True,
    )
    bill_payer_member_id = db.Column(
        db.Integer, db.ForeignKey('members.id', ondelete='SET NULL'), nullable=True,
    )
    bill_payer = db.relationship('Member', foreign_keys=[bill_payer_member_id])
    
    # Publication status
    published = db.Column(db.Boolean, default=False, nullable=False)
    allow_ratings = db.Column(db.Boolean, default=True, nullable=False)

    # iCal SEQUENCE for subscribed calendars (Phase 5, RFC 5545)
    ical_sequence = db.Column(db.Integer, nullable=False, default=0)
    
    # Timestamps
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    participations = db.relationship('Participation', backref='event', cascade='all, delete-orphan')
    documents = db.relationship('Document', backref='event')
    
    @classmethod
    def suggested_kueche_labels(cls, limit=100):
        """
        Distinct non-empty kueche values from past events, by frequency then A–Z.
        Used for HTML datalist suggestions (not validation).
        """
        rows = (
            db.session.query(cls.kueche, func.count(cls.id))
            .filter(cls.kueche.isnot(None), cls.kueche != '')
            .group_by(cls.kueche)
            .order_by(func.count(cls.id).desc(), cls.kueche.asc())
            .limit(limit)
            .all()
        )
        seen = set()
        out = []
        for raw, _ in rows:
            s = (raw or '').strip()
            if s and s not in seen:
                seen.add(s)
                out.append(s)
        return out
    
    def __repr__(self):
        event_type = self.event_typ.value if hasattr(self.event_typ, 'value') else str(self.event_typ)
        return f'<Event {self.id}: {event_type} am {self.datum.date()}>'

    @property
    def audience_value(self) -> str:
        aud = self.audience
        if aud is None:
            return EventAudience.ALL.value
        return aud.value if hasattr(aud, 'value') else str(aud)

    @property
    def is_board_only(self) -> bool:
        return self.audience_value == EventAudience.BOARD.value

    @property
    def supports_ggl(self) -> bool:
        """True if this event participates in the GGL guessing league."""
        return self.event_typ in GGL_EVENT_TYPES

    @property
    def bill_paid_by_value(self) -> str | None:
        paid_by = self.bill_paid_by
        if paid_by is None:
            return None
        return paid_by.value if hasattr(paid_by, 'value') else str(paid_by)

    @property
    def is_paid_by_club(self) -> bool:
        return self.bill_paid_by_value == BillPaidBy.VEREINSKONTO.value

    @property
    def is_paid_by_member(self) -> bool:
        return self.bill_paid_by_value == BillPaidBy.MITGLIED.value

    def is_visible_to(self, member) -> bool:
        """App-Sichtbarkeit: board-only nur für Vorstand, Admin oder Organisator."""
        if not self.is_board_only:
            return True
        if member is None:
            return False
        if getattr(member, 'vorstandsmitglied', False):
            return True
        if hasattr(member, 'is_admin') and member.is_admin():
            return True
        return getattr(member, 'id', None) == self.organisator_id

    @classmethod
    def apply_audience_filter(cls, query, member, *, for_calendar: bool = False):
        """Filter query to events the member may see.

        Calendar feeds use only ``vorstandsmitglied`` (personal token).
        App UI also includes admins and the event organizer.
        """
        if member is None:
            return query.filter(cls.audience == EventAudience.ALL)
        if getattr(member, 'vorstandsmitglied', False):
            return query
        if for_calendar:
            return query.filter(cls.audience == EventAudience.ALL)
        if hasattr(member, 'is_admin') and member.is_admin():
            return query
        return query.filter(
            or_(
                cls.audience == EventAudience.ALL,
                cls.organisator_id == member.id,
            )
        )

    def eligible_members_query(self):
        """Active members in the RSVP / reminder audience for this event."""
        from backend.models.member import Member

        q = Member.query.filter_by(is_active=True)
        if self.is_board_only:
            q = q.filter_by(vorstandsmitglied=True)
        return q

    @staticmethod
    def resolve_audience_for_type(event_typ: EventType, requested: EventAudience | str | None) -> EventAudience:
        """Vorstandssitzung is always board-only; other types use the requested audience."""
        if event_typ == EventType.VORSTANDSSITZUNG:
            return EventAudience.BOARD
        if requested is None:
            return EventAudience.ALL
        if isinstance(requested, EventAudience):
            return requested
        return EventAudience(requested)

    @property
    def is_past(self):
        """Check if event is in the past"""
        return self.datum < datetime.utcnow()
    
    @property
    def is_today(self):
        """Check if event is today"""
        today = datetime.utcnow().date()
        return self.datum.date() == today
    
    @property
    def is_upcoming(self):
        """Check if event is in the future"""
        return self.datum > datetime.utcnow()
    
    @property
    def display_date(self):
        """Get formatted date for display"""
        return self.datum.strftime('%d.%m.%Y')
    
    @property
    def display_time(self):
        """Get formatted time for display"""
        return self.datum.strftime('%H:%M')
    
    @property
    def beginn_label(self):
        """Uhrzeit «19:00» oder None, wenn kein Beginn erfasst ist."""
        return self.beginn.strftime('%H:%M') if self.beginn else None

    @property
    def display_datetime(self):
        """Get formatted date and time for display"""
        return self.datum.strftime('%d.%m.%Y %H:%M')
    
    def get_participation_count(self):
        """Get number of participants"""
        return sum(1 for p in self.participations if p.teilnahme)
    
    def get_total_participants(self):
        """Get total number of participants (including non-attendees)"""
        return len(self.participations)
    
    def get_total_members_count(self):
        """Get total number of all members in the system"""
        from backend.models.member import Member
        return Member.query.count()
    
    def billbro_stored_share(self, participation):
        from backend.services.billbro_shares import BillBroShareService
        return BillBroShareService.stored_share(self, participation)

    @property
    def billbro_share_groups(self):
        from backend.services.billbro_shares import BillBroShareService
        return BillBroShareService.groups(self)

    @property
    def billbro_sparsam_weight(self):
        """Get sparsam weight for BillBro calculations"""
        return self.weights_used_json.get('sparsam', 0.7)
    
    @property
    def billbro_normal_weight(self):
        """Get normal weight for BillBro calculations"""
        return self.weights_used_json.get('normal', 1.0)
    
    @property
    def billbro_allin_weight(self):
        """Get all-in weight for BillBro calculations"""
        return self.weights_used_json.get('allin', 1.3)
    
    # Rating methods
    def get_ratings(self):
        """Get all ratings for this event"""
        from backend.models.rating import EventRating
        return EventRating.query.filter_by(event_id=self.id).all()
    
    def get_average_ratings(self):
        """Get average ratings for this event"""
        from backend.models.rating import EventRating
        ratings = EventRating.query.filter_by(event_id=self.id).all()
        
        if not ratings:
            return {
                'food': 0,
                'drinks': 0,
                'service': 0,
                'overall': 0,
                'count': 0
            }
        
        def _avg(values):
            # UX-2 F7: «Keine Angabe» zaehlt nicht; ohne Werte None
            values = [v for v in values if v is not None]
            return round(sum(values) / len(values), 1) if values else None

        return {
            'food': _avg(r.food_rating for r in ratings),
            'drinks': _avg(r.drinks_rating for r in ratings),
            'service': _avg(r.service_rating for r in ratings),
            'overall': _avg(r.average_rating for r in ratings),
            'count': len(ratings)
        }
    
    def has_rating_from_participant(self, participant_id):
        """Check if participant has already rated this event"""
        from backend.models.rating import EventRating
        return EventRating.query.filter_by(
            event_id=self.id, 
            participant_id=participant_id
        ).first() is not None 