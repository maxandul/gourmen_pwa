"""Wer ein Event organisiert, ist dabei (Entscheid 16.12.2026).

Die App setzt die Zusage der Organisation selbst (Event erfassen, Jahresplanung,
Wechsel der Organisation) und lehnt eine Absage oder «Abwesend» ab. Wer nicht
kommen kann, gibt zuerst die Organisation ab (Feld «Organisation» im Formular).
"""
from datetime import datetime

from backend.extensions import db
from backend.models.participation import Participation
from backend.services.billbro_state import BillBroStateService

ORGANIZER_DECLINE_MESSAGE = (
    'Wer organisiert, ist dabei. Kannst du nicht kommen, gib zuerst die Organisation ab '
    '(«Organisation tauschen»).'
)
ORGANIZER_ABSENT_MESSAGE = (
    'Wer organisiert, ist dabei. War die Person nicht da, zuerst im Event die Organisation ändern.'
)


class EventOrganizerService:
    @staticmethod
    def is_organizer(event, member_id):
        return member_id is not None and event.organisator_id == member_id

    @staticmethod
    def ensure_attending(event):
        """Zusage der Organisation setzen, ohne Commit. True, wenn etwas geaendert wurde.

        Nur solange BillBro offen ist: nach «Runde schliessen» oder mit Abrechnung
        haengen Anteile und Punkte an der Anwesenheit, dort gilt die Korrektur.
        """
        if event.organisator_id is None:
            return False
        if event.id is None:
            db.session.flush()
        if event.billbro_closed or BillBroStateService.requires_correction(event):
            return False
        part = Participation.query.filter_by(
            event_id=event.id, member_id=event.organisator_id,
        ).first()
        if part is None:
            db.session.add(Participation(
                event_id=event.id, member_id=event.organisator_id,
                teilnahme=True, responded_at=datetime.utcnow(),
            ))
            return True
        if part.teilnahme and part.responded_at:
            return False
        part.teilnahme = True
        part.responded_at = datetime.utcnow()
        return True
