"""Pure parsing and coherent replacement of an Event's optional location fields."""
import json
import math
import re
from urllib.parse import urlsplit


class EventLocationService:
    TEXT_LIMITS = {
        'restaurant': 200, 'kueche': 100, 'website': 200,
        'place_id': 255, 'place_name': 200, 'place_address': 500,
        'place_website': 500, 'place_maps_url': 500,
        'place_street_number': 20, 'place_route': 200,
        'place_postal_code': 20, 'place_locality': 100, 'place_country': 100,
    }
    PLACE_FIELDS = tuple(name for name in TEXT_LIMITS if name.startswith('place_')) + (
        'place_lat', 'place_lng', 'place_types', 'place_price_level')
    FIELDS = ('restaurant', 'kueche', 'website', 'notizen') + PLACE_FIELDS

    @staticmethod
    def text(value):
        if value is None:
            return None
        return str(value).strip() or None

    @staticmethod
    def valid_url(value):
        try:
            url = urlsplit(value)
            return (url.scheme in ('http', 'https') and bool(url.hostname)
                    and not any(c.isspace() or ord(c) < 32 for c in value)
                    and (url.port is None or 0 < url.port <= 65535))
        except ValueError:
            return False

    @classmethod
    def parse(cls, raw, original=None):
        """Return normalized values and field errors; neither mutate nor commit."""
        values = {name: cls.text(raw.get(name)) for name in cls.FIELDS}
        errors = {}
        # A changed manual name must not carry the unchanged old Google identity.
        detached = not values['restaurant']
        if original and values['restaurant'] != cls.text(original.get('restaurant')):
            same_identity = all(values[key] == cls.text(original.get(key))
                                for key in ('place_id', 'place_name'))
            detached = detached or (same_identity and values['restaurant'] != values['place_name'])
        if detached:
            values.update(dict.fromkeys(cls.PLACE_FIELDS))

        for name, limit in cls.TEXT_LIMITS.items():
            value = values[name]
            if value and len(value) > limit:
                errors[name] = f'Höchstens {limit} Zeichen eingeben.'
        for name in ('website', 'place_website', 'place_maps_url'):
            if values[name] and not cls.valid_url(values[name]):
                errors[name] = 'Eine vollständige HTTP- oder HTTPS-Adresse eingeben.'

        has_place = any(values[name] is not None for name in cls.PLACE_FIELDS)
        if has_place:
            for name, label in (('place_id', 'Orts-ID'), ('place_name', 'Ortsname')):
                if not values[name]:
                    errors[name] = f'{label} fehlt. Ort erneut auswählen oder den Namen manuell ändern.'
        for name, bound in (('place_lat', 90), ('place_lng', 180)):
            if values[name] is not None:
                try:
                    number = float(values[name])
                    if not math.isfinite(number) or not -bound <= number <= bound:
                        raise ValueError
                    values[name] = number
                except (TypeError, ValueError, OverflowError):
                    errors[name] = f'Eine endliche Zahl zwischen -{bound} und {bound} eingeben.'
        if (values['place_lat'] is None) != (values['place_lng'] is None):
            missing = 'place_lat' if values['place_lat'] is None else 'place_lng'
            errors[missing] = 'Breiten- und Längengrad gemeinsam angeben oder beide leeren.'
        if values['place_price_level'] is not None:
            if re.fullmatch(r'[0-4]', values['place_price_level']):
                values['place_price_level'] = int(values['place_price_level'])
            else:
                errors['place_price_level'] = 'Eine ganze Zahl von 0 bis 4 eingeben.'
        if values['place_types'] is not None:
            try:
                types = json.loads(values['place_types'])
                if not isinstance(types, list) or any(not isinstance(t, str) for t in types):
                    raise ValueError
                values['place_types'] = types
            except (TypeError, ValueError):
                errors['place_types'] = 'Ortskategorien müssen eine JSON-Liste von Texten sein.'

        # The visible website is authoritative, including an explicit removal.
        if has_place:
            values['place_website'] = values['website']
        return values, errors

    @staticmethod
    def apply(event, values):
        for name, value in values.items():
            setattr(event, name, value)
