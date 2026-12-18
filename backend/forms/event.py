"""Event-Formular (UX-2): ein Formular fuer Erfassen und Bearbeiten (A-020).

Speichern ueber ``apply_event_form``: leere Felder leeren den gespeicherten Wert
(A-027), Werte aus Google Places werden serverseitig geprueft (A-039).
"""
import json
from datetime import datetime, time
from urllib.parse import urlsplit

from flask_wtf import FlaskForm
from wtforms import BooleanField, DateField, HiddenField, SelectField, StringField, SubmitField, TextAreaField, TimeField
from wtforms.validators import DataRequired, Length, Optional, ValidationError

from backend.models.event import EventAudience, EventType

EVENT_TYPE_CHOICES = [
    (EventType.MONATSESSEN.value, 'Monatsessen'),
    (EventType.AUSFLUG.value, 'Ausflug'),
    (EventType.GENERALVERSAMMLUNG.value, 'Generalversammlung'),
    (EventType.VORSTANDSSITZUNG.value, 'Vorstandssitzung'),
    (EventType.ESSEN_BUCHHALTUNG.value, 'Essen (Buchhaltung)'),
]

PLACE_FIELDS = (
    'place_id', 'place_name', 'place_address', 'place_lat', 'place_lng', 'place_types',
    'place_website', 'place_maps_url', 'place_price_level', 'place_street_number',
    'place_route', 'place_postal_code', 'place_locality', 'place_country',
)


class JsonListHiddenField(HiddenField):
    """Verstecktes Feld fuer eine JSON-Liste (``Event.place_types``).

    Beim Bearbeiten laedt ``EventForm(obj=event)`` die gespeicherte Python-Liste.
    Ein normales HiddenField wuerde sie als Python-repr (``['a', 'b']``) ausgeben,
    das beim Speichern kein gueltiges JSON ist. Darum hier immer JSON ausgeben.
    """

    def _value(self):
        if isinstance(self.data, (list, tuple)):
            return json.dumps(list(self.data))
        return super()._value()


def parse_place_types(raw):
    """Liste aus dem Formularwert lesen; None bei leer oder ungueltig."""
    if raw is None or raw == '':
        return None
    if isinstance(raw, (list, tuple)):
        value = list(raw)
    else:
        try:
            value = json.loads(raw)
        except (TypeError, ValueError):
            return None
    if not isinstance(value, list) or len(value) > 50:
        return None
    if not all(isinstance(v, str) and len(v) <= 100 for v in value):
        return None
    return value


def _http_url(value):
    if not value:
        return True
    try:
        parts = urlsplit(value)
    except ValueError:
        return False
    return parts.scheme in ('http', 'https') and bool(parts.netloc)


def _validate_url(form, field):
    if field.data and not _http_url(field.data.strip()):
        raise ValidationError('Bitte eine Adresse mit http:// oder https:// angeben.')


class EventForm(FlaskForm):
    datum = DateField('Datum', validators=[DataRequired(message='Bitte ein Datum wählen.')])
    beginn = TimeField('Beginn', validators=[Optional()], format='%H:%M')
    event_typ = SelectField('Event-Typ', choices=EVENT_TYPE_CHOICES, validators=[DataRequired()])
    audience = SelectField('Sichtbarkeit', choices=[
        (EventAudience.ALL.value, 'Alle Mitglieder'),
        (EventAudience.BOARD.value, 'Nur Vorstand'),
    ], validators=[DataRequired()], default=EventAudience.ALL.value)
    organisator_id = SelectField('Organisation', coerce=int, validators=[DataRequired(message='Bitte eine Person wählen.')])
    allow_ratings = BooleanField('Bewertungen zulassen', default=True)

    restaurant = StringField('Restaurant oder Ort', validators=[Optional(), Length(max=200)])
    kueche = StringField('Küche', validators=[Optional(), Length(max=100)])
    website = StringField('Website', validators=[Optional(), Length(max=200), _validate_url])

    # Aus Google Places uebernommen (versteckt, vom Skript gefuellt)
    place_id = HiddenField()
    place_name = HiddenField()
    place_address = HiddenField()
    place_lat = HiddenField()
    place_lng = HiddenField()
    place_types = JsonListHiddenField()
    place_website = HiddenField()
    place_maps_url = HiddenField()
    place_price_level = HiddenField()
    place_street_number = HiddenField()
    place_route = HiddenField()
    place_postal_code = HiddenField()
    place_locality = HiddenField()
    place_country = HiddenField()

    notizen = TextAreaField('Notizen', validators=[Optional(), Length(max=5000)])
    submit = SubmitField('Speichern')

    def validate_place_lat(self, field):
        _check_float(field, -90, 90)

    def validate_place_lng(self, field):
        _check_float(field, -180, 180)

    def validate_place_price_level(self, field):
        if field.data in (None, ''):
            return
        try:
            value = int(field.data)
        except (TypeError, ValueError):
            raise ValidationError('Restaurantangaben ungültig. Bitte das Restaurant neu auswählen.') from None
        if not 0 <= value <= 4:
            raise ValidationError('Restaurantangaben ungültig. Bitte das Restaurant neu auswählen.')

    def validate_place_types(self, field):
        if not field.data:
            return
        if parse_place_types(field.data) is None:
            raise ValidationError('Restaurantangaben ungültig. Bitte das Restaurant neu auswählen.')

    def validate_place_website(self, field):
        if not _http_url((field.data or '').strip()):
            raise ValidationError('Restaurantangaben ungültig. Bitte das Restaurant neu auswählen.')

    def validate_place_maps_url(self, field):
        if not _http_url((field.data or '').strip()):
            raise ValidationError('Restaurantangaben ungültig. Bitte das Restaurant neu auswählen.')

    @property
    def place_errors(self):
        return [err for name in PLACE_FIELDS for err in getattr(self, name).errors]


def _check_float(field, low, high):
    if field.data in (None, ''):
        return
    try:
        value = float(field.data)
    except (TypeError, ValueError):
        raise ValidationError('Restaurantangaben ungültig. Bitte das Restaurant neu auswählen.') from None
    if not low <= value <= high:
        raise ValidationError('Restaurantangaben ungültig. Bitte das Restaurant neu auswählen.')


def _text(value, limit):
    value = (value or '').strip()
    return value[:limit] if value else None


def apply_event_form(event, form, *, keep_time=None):
    """Formularwerte uebernehmen. Leere Felder leeren den Wert (A-027).

    keep_time: Uhrzeit des bestehenden Termins (Bearbeiten). Neue Events
    bekommen wie bisher 23:59:59, damit «heute» den ganzen Tag gilt.
    """
    old_type = event.event_typ
    event.datum = datetime.combine(form.datum.data, keep_time or time(23, 59, 59))
    event.beginn = form.beginn.data or None
    event.event_typ = EventType(form.event_typ.data)
    event.season = form.datum.data.year
    if old_type is not None and old_type != event.event_typ:
        # GGL-Ergebnisse folgen dem Typ (Entscheid 18.12.2026): weg vom Monatsessen
        # loescht die Punkte, zurueck berechnet sie neu.
        from backend.services.ggl_rules import GGLService
        GGLService.apply_type_change(event, old_type)
    event.audience = event.resolve_audience_for_type(event.event_typ, form.audience.data)
    event.organisator_id = form.organisator_id.data
    event.season = form.datum.data.year
    event.allow_ratings = bool(form.allow_ratings.data)
    event.restaurant = _text(form.restaurant.data, 200)
    event.kueche = _text(form.kueche.data, 100)
    event.website = _text(form.website.data, 200)
    event.notizen = _text(form.notizen.data, 5000)

    if not (form.place_id.data or form.place_name.data or form.place_address.data):
        # Restaurant entfernt oder nie aus Places gewaehlt: alle Places-Werte leeren.
        for name in PLACE_FIELDS:
            setattr(event, name, None)
        return
    event.place_id = _text(form.place_id.data, 255)
    event.place_name = _text(form.place_name.data, 200)
    event.place_address = _text(form.place_address.data, 500)
    event.place_lat = float(form.place_lat.data) if form.place_lat.data else None
    event.place_lng = float(form.place_lng.data) if form.place_lng.data else None
    event.place_types = parse_place_types(form.place_types.data)
    event.place_website = _text(form.place_website.data, 500)
    event.place_maps_url = _text(form.place_maps_url.data, 500)
    event.place_price_level = int(form.place_price_level.data) if form.place_price_level.data else None
    event.place_street_number = _text(form.place_street_number.data, 20)
    event.place_route = _text(form.place_route.data, 200)
    event.place_postal_code = _text(form.place_postal_code.data, 20)
    event.place_locality = _text(form.place_locality.data, 100)
    event.place_country = _text(form.place_country.data, 100)
