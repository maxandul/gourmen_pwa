"""A-039: the same strict location boundary precedes create and edit mutations."""
import pytest

from backend.extensions import db
from backend.models.event import Event
from backend.models.participation import Participation
from tests.services.test_audit_failure_boundary import seed
from tests.routes.test_event_location_edit import location_case, form_data, snapshot, Inputs


@pytest.mark.parametrize('surface', ['create', 'edit'])
@pytest.mark.parametrize('field,bad', [
    ('place_lat', 'not-a-number'), ('place_lat', 'NaN'), ('place_lat', 'Infinity'),
    ('place_lat', '90.001'), ('place_lng', '-180.001'), ('place_lng', ''),
    ('place_price_level', '2.5'), ('place_price_level', '-1'), ('place_price_level', '5'),
    ('place_types', "['restaurant']"), ('place_types', '{}'), ('place_types', '[42]'),
    ('place_id', ''), ('place_name', ''),
    ('place_address', 'x' * 501), ('restaurant', 'x' * 201), ('kueche', 'x' * 101),
    ('website', 'javascript:alert(1)'), ('place_maps_url', 'https://bad.example.test:invalid/'),
])
def test_invalid_data_preserves_form_and_database_then_retry(app, client, location_case, surface, field, bad):
    eid = location_case[1]
    good = form_data(client, location_case, notizen='Preserved äöü <text>')
    data = {**good, field: bad}
    url = '/admin/events/new' if surface == 'create' else f'/events/{eid}/edit'
    before = snapshot(app, eid)
    with app.app_context():
        counts = (Event.query.count(), Participation.query.count())
    response = client.post(url, data=data)
    assert response.status_code == 200 and response.location is None
    assert Inputs(response.text).values[field] == bad
    assert Inputs(response.text).values['notizen'] == 'Preserved äöü <text>'
    assert 'form-field__error' in response.text
    if field.startswith('place_'):
        assert 'id="event-location-errors"' in response.text
        assert 'Bitte das Restaurant erneut auswählen' in response.text
    assert snapshot(app, eid) == before
    with app.app_context():
        assert (Event.query.count(), Participation.query.count()) == counts
    assert client.post(url, data=good).status_code == 302
    with app.app_context():
        assert Event.query.count() == counts[0] + (surface == 'create')


@pytest.mark.parametrize('surface', ['create', 'edit'])
@pytest.mark.parametrize('latitude,longitude,price', [('0', '0', '0'), ('-90', '-180', '4'), ('90', '180', '1'), ('', '', '')])
def test_valid_bounds_and_optional_empty_values(app, client, location_case, surface, latitude, longitude, price):
    eid = location_case[1]
    data = form_data(client, location_case, place_lat=latitude, place_lng=longitude,
                     place_price_level=price, place_types='[]')
    url = '/admin/events/new' if surface == 'create' else f'/events/{eid}/edit'
    assert client.post(url, data=data).status_code == 302
    with app.app_context():
        event = Event.query.order_by(Event.id.desc()).first() if surface == 'create' else db.session.get(Event, eid)
        assert event.place_lat == (float(latitude) if latitude else None)
        assert event.place_lng == (float(longitude) if longitude else None)
        assert event.place_price_level == (int(price) if price else None)
        assert event.place_types == []
        if surface == 'create':
            assert (event.datum.hour, event.datum.minute, event.datum.second) == (23, 59, 59)


@pytest.mark.parametrize('surface', ['create', 'edit'])
def test_manual_place_without_google_data_is_valid(app, client, location_case, surface):
    from backend.services.event_location import EventLocationService
    data = form_data(client, location_case, restaurant='Manual place', kueche='', website='')
    data.update(dict.fromkeys(EventLocationService.PLACE_FIELDS, ''))
    url = '/admin/events/new' if surface == 'create' else f'/events/{location_case[1]}/edit'
    assert client.post(url, data=data).status_code == 302
    with app.app_context():
        event = Event.query.order_by(Event.id.desc()).first() if surface == 'create' else db.session.get(Event, location_case[1])
        assert event.restaurant == 'Manual place' and event.place_id is None


def test_explicit_location_removal_can_discard_malformed_stale_hidden_data(app, client, location_case):
    data = form_data(client, location_case, restaurant='', place_lat='NaN', place_types='broken')
    assert client.post(f'/events/{location_case[1]}/edit', data=data).status_code == 302
    with app.app_context():
        event = db.session.get(Event, location_case[1])
        assert event.restaurant is event.place_lat is event.place_types is None
