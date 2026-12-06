"""A-036: invalid rating POSTs retain bound input without a storage round-trip."""
from datetime import datetime
from html.parser import HTMLParser

import pytest
from flask import template_rendered

from backend.extensions import db
from backend.models.event import Event, EventType
from backend.models.participation import Participation
from backend.models.rating import EventRating
from tests.routes.test_rating_return_target import rating_case


class RatingFields(HTMLParser):
    def __init__(self, html):
        super().__init__(convert_charrefs=True)
        self.selected = {}
        self.options = {}
        self.attrs = {}
        self.text = ''
        self.select = None
        self.in_text = False
        self.feed(html)

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == 'select':
            self.select = attrs.get('name') if attrs.get('name') in {'food_rating', 'drinks_rating', 'service_rating'} else None
            if self.select:
                self.attrs[self.select] = attrs
        if tag == 'option' and self.select:
            self.options.setdefault(self.select, []).append(attrs.get('value'))
        if tag == 'option' and self.select and 'selected' in attrs:
            self.selected[self.select] = attrs.get('value')
        if tag == 'textarea' and attrs.get('name') == 'highlights':
            self.in_text = True

    def handle_endtag(self, tag):
        if tag == 'select':
            self.select = None
        if tag == 'textarea':
            self.in_text = False

    def handle_data(self, value):
        if self.in_text:
            self.text += value


@pytest.mark.parametrize('surface,edit', [('detail', False), ('detail', True), ('cleanup', False)])
@pytest.mark.parametrize('bad_value', ['9', 'not-a-number', '', None, '"><script>bad()</script>'])
def test_bound_values_errors_and_retry(app, client, rating_case, surface, edit, bad_value):
    event_id = rating_case('existing' if edit else 'success')
    with app.app_context():
        event = db.session.get(Event, event_id)
        event.datum = datetime(2020, 1, 1)
        if edit:
            EventRating.query.one().highlights = 'Stored original'
        db.session.commit()
    url = f'/ratings/event/{event_id}/' + ('rating/edit' if edit else 'rate')
    text = 'Eigene Notiz äöü\n</textarea><script>bad()</script> & "Detail"'
    data = dict(drinks_rating='4', service_rating='2', highlights=text)
    if bad_value is not None:
        data['food_rating'] = bad_value
    if surface == 'cleanup':
        data['next'] = '/events/cleanup?i=99&focus=rating#rating-card'
    client.get(f'/events/{event_id}?tab=ratings')  # Normal CSRF/session initialization.
    with client.session_transaction() as state:
        before = dict(state)
    contexts = []
    def capture(sender, template, context, **extra):
        contexts.append((template.name, context))
    template_rendered.connect(capture, app)
    try:
        response = client.post(url, data=data)
    finally:
        template_rendered.disconnect(capture, app)
    assert response.status_code == 422
    assert response.location is None
    assert response.headers['Cache-Control'] == 'no-store'
    assert response.text.count(' autofocus') == 1
    assert 'sidebar__item sidebar__item--active' in response.text
    assert 'nav-item nav-item--active' in response.text
    assert contexts[-1][0] == f'events/{"cleanup" if surface == "cleanup" else "detail"}.html'
    assert contexts[-1][1]['event'].id == event_id
    fields = RatingFields(response.text)
    assert fields.selected == dict(food_rating=bad_value or '', drinks_rating='4', service_rating='2')
    assert fields.text == text
    assert fields.attrs['food_rating']['aria-invalid'] == 'true'
    assert fields.attrs['food_rating']['aria-describedby'] + '"' in response.text
    assert '<script>bad()</script>' not in response.text
    with client.session_transaction() as state:
        assert dict(state) == before
    with app.app_context():
        assert EventRating.query.count() == int(edit)
        if edit:
            rating = EventRating.query.one()
            original_id = rating.id
            assert rating.food_rating == 2 and rating.highlights == 'Stored original'
    # Cancelling / ordinary GET does not accidentally retain the rejected POST.
    cancel = client.get(f'/events/{event_id}?tab=ratings&edit_rating=1')
    assert cancel.status_code == 200
    assert 'aria-invalid="true"' not in cancel.text
    if edit:
        assert RatingFields(cancel.text).text == 'Stored original'
    data['food_rating'] = '3'
    retry = client.post(url, data=data)
    assert retry.status_code == 302
    assert retry.location == (data['next'] if surface == 'cleanup' else f'/events/{event_id}?tab=ratings#event-ratings-all')
    with app.app_context():
        rating = EventRating.query.one()
        assert (rating.food_rating, rating.drinks_rating, rating.service_rating, rating.highlights) == (3, 4, 2, text)
        if edit:
            assert rating.id == original_id


def test_cleanup_failure_pins_event_instead_of_switching_to_first_open(app, client, rating_case):
    event_id = rating_case('success')
    with app.app_context():
        event = db.session.get(Event, event_id)
        event.datum = datetime(2020, 1, 1)
        part = Participation.query.filter_by(event_id=event_id).one()
        newer = Event(organisator_id=event.organisator_id, datum=datetime(2021, 1, 1),
                      event_typ=EventType.MONATSESSEN, season=2021, published=True)
        db.session.add(newer)
        db.session.flush()
        db.session.add(Participation(event_id=newer.id, member_id=part.member_id, teilnahme=True))
        db.session.commit()
    contexts = []
    def capture(sender, template, context, **extra):
        contexts.append(context)
    template_rendered.connect(capture, app)
    try:
        response = client.post(f'/ratings/event/{event_id}/rate', data={
            'food_rating': '9', 'drinks_rating': '4', 'service_rating': '3',
            'highlights': 'Keep on older event', 'next': '/events/cleanup',
        })
    finally:
        template_rendered.disconnect(capture, app)
    assert response.status_code == 422
    assert contexts[-1]['event'].id == event_id
    assert contexts[-1]['cleanup_idx'] == 1
    assert contexts[-1]['progress']['pending'] == 2
    assert f'action="/ratings/event/{event_id}/rate"' in response.text


def test_cleanup_error_falls_back_to_same_event_when_queue_no_longer_contains_it(
        app, client, rating_case, monkeypatch):
    from backend.services.retro_cleanup import RetroCleanupService
    event_id = rating_case('success')
    monkeypatch.setattr(RetroCleanupService, 'get_cleanup_state',
                        lambda mid: {'open_events': [], 'progress': {'total': 0, 'completed': 0, 'pending': 0}})
    response = client.post(f'/ratings/event/{event_id}/rate', data={
        'food_rating': '9', 'drinks_rating': '4', 'service_rating': '2',
        'highlights': 'Preserved fallback', 'next': '/events/cleanup',
    })
    assert response.status_code == 422
    assert f'action="/ratings/event/{event_id}/rate"' in response.text
    assert RatingFields(response.text).text == 'Preserved fallback'
    assert 'Alles erledigt' not in response.text


def test_multiple_field_errors_keep_each_value_and_focus_only_first(client, rating_case):
    event_id = rating_case('success')
    response = client.post(f'/ratings/event/{event_id}/rate', data={
        'food_rating': '9', 'drinks_rating': '0', 'service_rating': 'bad',
        'highlights': 'All fields preserved',
    })
    assert response.status_code == 422
    fields = RatingFields(response.text)
    assert fields.selected == dict(food_rating='9', drinks_rating='0', service_rating='bad')
    assert all(field['aria-invalid'] == 'true' for field in fields.attrs.values())
    assert response.text.count(' autofocus') == 1
