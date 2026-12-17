"""UX-2: Wer ein Event organisiert, ist dabei (Entscheid 16.12.2026).

Reine Datenkorrektur, kein Schema. Neue Events bekommen die Zusage der
Organisation vom Code (EventOrganizerService.ensure_attending). Diese Migration
traegt sie einmalig fuer bestehende Events nach:

- nur Events ab heute (vergangene bleiben, wie sie sind),
- nur solange BillBro offen ist (nicht geschlossen, keine Rechnung, kein
  Gesamtbetrag): dort haengen Anteile und Punkte an der Anwesenheit,
- nur wenn die Organisation noch nicht geantwortet hat (keine Teilnahme oder
  ``responded_at`` leer). Eine ausdrueckliche Absage bleibt stehen.

Mehrfaches Ausfuehren aendert nichts mehr. Downgrade laesst die Daten stehen:
eine nachgetragene Zusage ist von einer selbst gegebenen nicht zu unterscheiden.
"""
from datetime import datetime, time

from alembic import op
import sqlalchemy as sa

revision = 'u40320261216'
down_revision = 'u40220261213'
branch_labels = None
depends_on = None

events = sa.table(
    'events',
    sa.column('id', sa.Integer),
    sa.column('datum', sa.DateTime),
    sa.column('organisator_id', sa.Integer),
    sa.column('billbro_closed', sa.Boolean),
    sa.column('rechnungsbetrag_rappen', sa.Integer),
    sa.column('gesamtbetrag_rappen', sa.Integer),
)
participations = sa.table(
    'participations',
    sa.column('id', sa.Integer),
    sa.column('member_id', sa.Integer),
    sa.column('event_id', sa.Integer),
    sa.column('teilnahme', sa.Boolean),
    sa.column('responded_at', sa.DateTime),
    sa.column('created_at', sa.DateTime),
    sa.column('updated_at', sa.DateTime),
)


def upgrade():
    bind = op.get_bind()
    now = datetime.utcnow()
    today = datetime.combine(now.date(), time.min)
    open_events = bind.execute(
        sa.select(events.c.id, events.c.organisator_id).where(
            events.c.datum >= today,
            events.c.organisator_id.isnot(None),
            events.c.billbro_closed.is_(False),
            events.c.rechnungsbetrag_rappen.is_(None),
            events.c.gesamtbetrag_rappen.is_(None),
        )
    ).fetchall()
    for event_id, organizer_id in open_events:
        row = bind.execute(
            sa.select(participations.c.id, participations.c.responded_at).where(
                participations.c.event_id == event_id,
                participations.c.member_id == organizer_id,
            )
        ).first()
        if row is None:
            bind.execute(participations.insert().values(
                member_id=organizer_id, event_id=event_id, teilnahme=True,
                responded_at=now, created_at=now, updated_at=now,
            ))
        elif row.responded_at is None:
            bind.execute(participations.update().where(participations.c.id == row.id).values(
                teilnahme=True, responded_at=now, updated_at=now,
            ))


def downgrade():
    pass
