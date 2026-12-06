"""Event edits preserve time and accept explicit removal of optional location data."""
from datetime import datetime
from html.parser import HTMLParser

import pytest
from unittest.mock import Mock

from backend.extensions import db
from backend.models.event import Event
from backend.models.participation import Participation
from tests.conftest import auth_id
from tests.services.test_audit_failure_boundary import seed


class Inputs(HTMLParser):
    def __init__(self, html):
        super().__init__(convert_charrefs=True)
        self.values = {}
        self.feed(html)

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == 'input' and attrs.get('name'):
            self.values[attrs['name']] = attrs.get('value', '')


@pytest.fixture
def location_case(app, client, seed):
    with app.app_context():
        event = db.session.get(Event, seed[1])
        event.datum = datetime(2026, 11, 11, 23, 59, 59, 123456)
        event.restaurant = 'Old restaurant'
        event.kueche = 'Italian'
        event.website = event.place_website = 'https://old.example.test/'
        event.notizen = 'Old reservation'
        event.place_id = 'synthetic-old-place'
        event.place_name = 'Old restaurant'
        event.place_address = 'Old address'
        event.place_lat, event.place_lng = 47.4, 8.5
        event.place_types = ['restaurant', 'food']
        event.place_maps_url = 'https://maps.example.test/old'
        event.place_price_level = 0
        event.ical_sequence = 4
        db.session.commit()
    with client.session_transaction() as state:
        state['_user_id'] = auth_id(client, seed[0])
        state['_fresh'] = True
    return seed


def form_data(client, case, **updates):
    response = client.get(f'/events/{case[1]}/edit')
    assert response.status_code == 200
    data = Inputs(response.text).values
    data.update(datum='2026-11-11', event_typ='MONATSESSEN', audience='all',
                organisator_id=case[0], notizen='Old reservation')
    data.update(updates)
    return data


def snapshot(app, eid):
    with app.app_context():
        event = db.session.get(Event, eid)
        return tuple(getattr(event, col.name) for col in Event.__table__.columns)


def test_clear_optional_fields_detaches_place_and_bumps_calendar(app, client, location_case):
    data = form_data(client, location_case, restaurant='', kueche='', website='', notizen='')
    assert client.post(f'/events/{location_case[1]}/edit', data=data).status_code == 302
    with app.app_context():
        event = db.session.get(Event, location_case[1])
        assert event.restaurant is event.kueche is event.website is event.notizen is None
        for name in Event.__table__.columns.keys():
            if name.startswith('place_'):
                assert getattr(event, name) is None, name
        assert event.ical_sequence == 5
        assert Participation.query.count() == 1
    page = client.get(f'/events/{location_case[1]}').text
    assert 'https://old.example.test/' not in page and 'Old address' not in page


def test_remove_website_does_not_restore_hidden_google_link(app, client, location_case):
    data = form_data(client, location_case, website='')
    assert client.post(f'/events/{location_case[1]}/edit', data=data).status_code == 302
    with app.app_context():
        event = db.session.get(Event, location_case[1])
        assert event.website is event.place_website is None
        assert event.place_id == 'synthetic-old-place'
        assert event.place_types == ['restaurant', 'food']


def test_existing_google_only_website_is_shown_and_preserved_until_explicit_removal(app, client, location_case):
    with app.app_context():
        db.session.get(Event, location_case[1]).website = None
        db.session.commit()
    data = form_data(client, location_case)
    assert data['website'] == 'https://old.example.test/'
    assert client.post(f'/events/{location_case[1]}/edit', data=data).status_code == 302
    with app.app_context():
        event = db.session.get(Event, location_case[1])
        assert event.website == event.place_website == 'https://old.example.test/'
    data['website'] = ''
    assert client.post(f'/events/{location_case[1]}/edit', data=data).status_code == 302
    with app.app_context():
        event = db.session.get(Event, location_case[1])
        assert event.website is event.place_website is None


@pytest.mark.parametrize('name,new_id', [('Manually changed', None), ('New selected restaurant', 'synthetic-new-place')])
def test_manual_name_detaches_old_metadata_and_new_selection_replaces_it(app, client, location_case, name, new_id):
    data = form_data(client, location_case, restaurant=name)
    if new_id:
        data.update(place_id=new_id, place_name=name, place_address='New address',
                    place_types='["restaurant"]', place_lat='0', place_lng='0', place_price_level='0')
    assert client.post(f'/events/{location_case[1]}/edit', data=data).status_code == 302
    with app.app_context():
        event = db.session.get(Event, location_case[1])
        assert event.restaurant == name
        assert event.place_id == new_id
        assert event.place_name == (name if new_id else None)
        assert event.place_address == ('New address' if new_id else None)
        if new_id:
            assert (event.place_lat, event.place_lng, event.place_price_level) == (0, 0, 0)


@pytest.mark.parametrize('original', [datetime(2026, 11, 11, 23, 59, 59, 123456),
                                       datetime(2026, 3, 29, 18, 30), datetime(2026, 10, 25, 0, 0)])
@pytest.mark.parametrize('changed_day', [False, True])
def test_text_and_date_changes_preserve_time_and_calendar_contract(app, client, location_case, original, changed_day):
    with app.app_context():
        db.session.get(Event, location_case[1]).datum = original
        db.session.commit()
    day = original.replace(day=original.day-1) if changed_day else original
    data = form_data(client, location_case, datum=day.date().isoformat(), notizen='Changed text')
    assert client.post(f'/events/{location_case[1]}/edit', data=data).status_code == 302
    with app.app_context():
        event = db.session.get(Event, location_case[1])
        assert event.datum == day
        # A-125: notes are emitted in DESCRIPTION; combined date/text edits bump once.
        assert event.ical_sequence == 5
        assert event.place_types == ['restaurant', 'food']


def test_failed_commit_keeps_original_and_raw_form_for_retry(app, client, location_case, monkeypatch):
    data = form_data(client, location_case, restaurant='', website='', notizen='Keep this äöü')
    before = snapshot(app, location_case[1])
    with monkeypatch.context() as patch:
        patch.setattr(db.session, 'commit', Mock(side_effect=RuntimeError('synthetic')))
        response = client.post(f'/events/{location_case[1]}/edit', data=data)
    assert response.status_code == 200 and 'Keep this äöü' in response.text
    assert snapshot(app, location_case[1]) == before
    assert client.post(f'/events/{location_case[1]}/edit', data=data).status_code == 302
