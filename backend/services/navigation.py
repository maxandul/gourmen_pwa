"""Zuordnung jeder Seite zu einem Bereich der Hauptnavigation (UX-Konzept, Regel 5).

Sidebar (Desktop) und Bottom-Nav (Handy/Tablet) markieren denselben Bereich.
Die Zuordnung folgt der Nutzeraufgabe, nicht pauschal dem Blueprint (A-002):
Event erfassen liegt technisch unter ``admin``, gehoert aber zu Events.
Kontoseiten (Profil, Sicherheit, Einstellungen) gehoeren zum Kontomenue und
markieren keinen Bereich.
"""
from __future__ import annotations

NAV_AREAS = ('dashboard', 'events', 'ggl', 'verein')

# Einzelne Endpunkte, die vom Blueprint-Muster abweichen.
_ENDPOINT_AREAS: dict[str, str | None] = {
    # Kontomenue: kein markierter Bereich
    'member.profile': None,
    'member.security': None,
    'member.technical': None,
    # Ebene 2 unter Dashboard
    'member.private_reminders': 'dashboard',
    # Event erfassen gehoert zu Events, obwohl die Route unter /admin liegt
    'admin.create_event': 'events',
    'events.new': 'events',
}

_BLUEPRINT_AREAS: dict[str, str] = {
    'dashboard': 'dashboard',
    'events': 'events',
    'billbro': 'events',
    'ratings': 'events',
    'ggl': 'ggl',
    'member': 'verein',
    'admin': 'verein',
    'accounting': 'verein',
    'docs': 'verein',
}


def nav_area_for(endpoint: str | None) -> str | None:
    """Bereich der Hauptnavigation fuer einen Flask-Endpunkt, sonst ``None``."""
    if not endpoint:
        return None
    if endpoint in _ENDPOINT_AREAS:
        return _ENDPOINT_AREAS[endpoint]
    blueprint = endpoint.split('.', 1)[0] if '.' in endpoint else None
    return _BLUEPRINT_AREAS.get(blueprint)
