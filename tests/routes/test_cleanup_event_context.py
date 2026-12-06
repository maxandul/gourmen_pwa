"""A-028: RSVP keeps the current event in the visible cleanup queue."""
from datetime import datetime, timedelta
from urllib.parse import parse_qs, urlsplit

import pytest
from flask import template_rendered

from backend.extensions import db
from backend.models.event import Event, EventAudience, EventType
from backend.models.member import Member
from backend.models.participation import Participation
from backend.models.rating import EventRating
from tests.conftest import auth_id
from tests.services.test_audit_failure_boundary import seed


@pytest.fixture
def queue_case(app, client, seed):
    mid, eid = seed
    with app.app_context():
        first = db.session.get(Event, eid)
        first.datum = datetime.utcnow() - timedelta(days=2)
        first.restaurant = 'Queue newest'
        Participation.query.delete()
        events = [first]
        for days in (3, 4):
            event = Event(organisator_id=mid, datum=datetime.utcnow()-timedelta(days=days),
                          event_typ=EventType.MONATSESSEN, season=2026,
                          published=True, allow_ratings=True, restaurant=f'Queue day {days}')
            db.session.add(event)
            events.append(event)
        db.session.commit()
        ids = [e.id for e in events]
    with client.session_transaction() as state:
        state['_user_id'] = auth_id(client, mid)
        state['_fresh'] = True
    return mid, ids


def rendered_context(app, client, url):
    contexts = []
    def capture(sender, template, context, **extra):
        contexts.append(context)
    template_rendered.connect(capture, app)
    try:
        response = client.get(url)
    finally:
        template_rendered.disconnect(capture, app)
    assert response.status_code == 200
    return response, contexts[-1]


@pytest.mark.parametrize('position', [1, 2])
def test_nonfirst_rsvp_stays_on_its_rating_and_retry(app, client, queue_case, position):
    mid, ids = queue_case
    target = ids[position]
    response = client.post(f'/events/{target}/cleanup/rsvp', data={'status': 'yes'})
    assert response.status_code == 302
    query = parse_qs(urlsplit(response.location).query)
    assert query['event_id'] == [str(target)] and query['focus'] == ['rating']
    page, context = rendered_context(app, client, response.location)
    assert context['event'].id == target and context['cleanup_idx'] == position
    assert context['can_rate'] and 'id="rating-card"' in page.text
    assert f'/ratings/event/{target}/rate' in page.text
    # Invalid input stays at that same event; successful save returns to the queue.
    failed = client.post(f'/ratings/event/{target}/rate', data={
        'food_rating': '9', 'highlights': 'Bound text äöü', 'next': response.location})
    assert failed.status_code == 422 and 'Bound text äöü' in failed.text
    assert f'/ratings/event/{target}/rate' in failed.text
    saved = client.post(f'/ratings/event/{target}/rate', data={
        'food_rating': '4', 'next': response.location}, follow_redirects=True)
    assert saved.status_code == 200
    with app.app_context():
        assert EventRating.query.one().event_id == target
        assert Participation.query.one().event_id == target
        assert Participation.query.one().teilnahme is True
    _, context = rendered_context(app, client, response.location)
    assert context['event'].id == ids[0]  # Target completed: existing first-open fallback.


@pytest.mark.parametrize('event_id', ['nope', '0', '999999'])
def test_invalid_event_context_falls_back_to_existing_index(app, client, queue_case, event_id):
    _, ids = queue_case
    _, context = rendered_context(app, client, f'/events/cleanup?event_id={event_id}&i=1')
    assert context['event'].id == ids[1]


def test_context_selects_only_visible_open_events(app, client, queue_case):
    _, ids = queue_case
    with app.app_context():
        member = Member(vorname='Reader', nachname='Synthetic', email='queue-reader@example.test',
                        passwort_hash='unused', password_changed_at=datetime(2026, 1, 1))
        db.session.add(member)
        db.session.get(Event, ids[1]).audience = EventAudience.BOARD
        db.session.commit()
        mid = member.id
    with client.session_transaction() as state:
        state['_user_id'] = auth_id(client, mid)
        state['_fresh'] = True
    page, context = rendered_context(app, client, f'/events/cleanup?event_id={ids[1]}')
    assert context['event'].id == ids[0]
    assert 'Queue day 3' not in page.text
    assert client.post(f'/events/{ids[1]}/cleanup/rsvp', data={'status': 'yes'}).status_code == 403


def test_skip_back_decline_and_undo_keep_existing_navigation(app, client, queue_case):
    _, ids = queue_case
    _, context = rendered_context(app, client, '/events/cleanup?i=1')
    assert context['event'].id == ids[1]
    _, context = rendered_context(app, client, '/events/cleanup?i=0')
    assert context['event'].id == ids[0]
    response = client.post(f'/events/{ids[1]}/cleanup/rsvp', data={'status': 'no'}, follow_redirects=True)
    assert response.status_code == 200
    _, context = rendered_context(app, client, f'/events/cleanup?event_id={ids[1]}')
    assert context['event'].id == ids[0]
    undo = client.post('/events/cleanup/undo-rsvp', follow_redirects=True)
    assert undo.status_code == 200
    _, context = rendered_context(app, client, undo.request.full_path)
    assert context['event'].id == ids[1]
