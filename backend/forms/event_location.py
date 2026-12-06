"""One location input boundary for event creation and editing."""
import json

from flask_wtf import FlaskForm
from wtforms import StringField, HiddenField

from backend.services.event_location import EventLocationService


class EventLocationForm(FlaskForm):
    restaurant = StringField('Restaurant/Location')
    kueche = StringField('Küche/Beschreibung')
    website = StringField('Website')
    notizen = StringField('Notizen/Reservationsdetails')
    place_id = HiddenField('Orts-ID')
    place_name = HiddenField('Ortsname')
    place_address = HiddenField('Adresse')
    place_lat = HiddenField('Breitengrad')
    place_lng = HiddenField('Längengrad')
    place_types = HiddenField('Ortskategorien')
    place_website = HiddenField('Ortswebsite')
    place_maps_url = HiddenField('Kartenlink')
    place_price_level = HiddenField('Preisniveau')
    place_street_number = HiddenField('Hausnummer')
    place_route = HiddenField('Strasse')
    place_postal_code = HiddenField('Postleitzahl')
    place_locality = HiddenField('Ort')
    place_country = HiddenField('Land')

    def __init__(self, *args, **kwargs):
        obj = kwargs.get('obj')
        self.original_location = ({name: getattr(obj, name, None)
                                   for name in ('restaurant', 'place_id', 'place_name')}
                                  if obj is not None else None)
        super().__init__(*args, **kwargs)
        if not self.place_types.raw_data and isinstance(self.place_types.data, list):
            self.place_types.data = json.dumps(self.place_types.data, ensure_ascii=False)
        if not self.website.raw_data and not self.website.data and self.place_website.data:
            self.website.data = self.place_website.data

    def validate(self, extra_validators=None):
        valid = super().validate(extra_validators=extra_validators)
        self.validated_location, errors = EventLocationService.parse(
            {name: getattr(self, name).data for name in EventLocationService.FIELDS},
            self.original_location)
        for name, message in errors.items():
            getattr(self, name).errors.append(message)
        return valid and not errors
