"""
Musterseite der gemeinsamen Bausteine (UX-Konzept, Abschnitt 8, Schicht 1).

Zeigt die am 13.12.2026 entschiedenen Bausteine (Seitenkopf, Tabs,
Filterleiste, Fehlerzusammenfassung; fuer UX-2 Hero, Listenzeile,
Kennzahlen, Bestaetigungsdialog, Seitenwechsel, Assistent mit Schrittleiste,
Diagramme, Rangliste, breite Tabellen, «Jetzt zu tun», Bewertungseingabe,
Warteschlange, «Weitere Aktionen», Geschichte aus den Zahlen) in allen
Zustaenden. Fuer
alle angemeldeten Mitglieder erreichbar; aendert nie Daten.
"""
from flask import Blueprint, render_template, request
from flask_login import login_required

bp = Blueprint('demo', __name__, url_prefix='/demo')

# Beispielformular fuer die Fehlerzusammenfassung: Feldname -> (Label, Fehlertext)
_DEMO_FIELDS = (
    ('titel', 'Titel', 'Bitte einen Titel angeben.'),
    ('datum', 'Datum', 'Bitte ein Datum angeben.'),
    ('betrag', 'Betrag (CHF)', 'Bitte einen Betrag angeben, z.B. 45.50.'),
)


def _demo_form_state():
    """Werte und Fehler des Beispielformulars, sobald es abgeschickt wurde."""
    values = {name: '' for name, _label, _msg in _DEMO_FIELDS}
    errors = {}
    if request.args.get('beispiel') == 'formular':
        for name, _label, message in _DEMO_FIELDS:
            values[name] = (request.args.get(name) or '').strip()
            if not values[name]:
                errors[name] = message
    return {'values': values, 'errors': errors}


@bp.route('/design-system')
@login_required
def design_system():
    """Musterseite: Bausteine in allen Zustaenden, Handy/Desktop, hell/dunkel."""
    return render_template(
        'demo/design-system.html',
        demo_fields=_DEMO_FIELDS,
        form_state=_demo_form_state(),
    )


@bp.route('/events-entwurf')
@login_required
def events_draft():
    """Entwuerfe UX-2 Events: Schluesselseiten im App-Look, nur Ansicht."""
    return render_template('demo/events-entwurf.html')
