"""F8/A-041: actual attendance and past event for create/edit and form display."""
from datetime import datetime, timedelta

import pytest
from flask import template_rendered

from backend.extensions import db
from backend.models.event import Event
from backend.models.participation import Participation
from backend.models.rating import EventRating
from backend.services.rating_prompt import get_rating_prompt_event_for_member
from backend.models.member import Member
from tests.conftest import auth_id
from tests.routes.test_rating_return_target import rating_case


@pytest.mark.parametrize('edit', [False, True])
@pytest.mark.parametrize('case,expected', [
    ('future', False), ('absent', False), ('organizer_absent', False),
    ('rsvp_yes_but_absent', False), ('rsvp_no_but_present', True),
    ('rsvp_unknown_but_present', True), ('old_attendee', True),
    ('disabled', False),
])
def test_create_edit_and_form_share_eligibility(
        app, client, rating_case, edit, case, expected):
    event_id = rating_case('success')
    with app.app_context():
        event = db.session.get(Event, event_id)
        part = Participation.query.filter_by(event_id=event_id).one()
        mid = part.member_id
        event.datum = datetime.utcnow() + timedelta(days=30) if case == 'future' else datetime(2020, 1, 1)
        event.allow_ratings = case != 'disabled'
        if case in ('absent', 'organizer_absent'):
            part.teilnahme = False
        if case == 'organizer_absent':
            event.organisator_id = mid
        if case == 'rsvp_yes_but_absent':
            part.teilnahme, part.billbro_attendance = True, False
        if case in ('rsvp_no_but_present', 'rsvp_unknown_but_present'):
            part.teilnahme = False if case == 'rsvp_no_but_present' else None
            part.billbro_attendance = True
        if edit:
            db.session.add(EventRating(event_id=event_id, participant_id=mid,
                                       food_rating=2, drinks_rating=2, service_rating=2,
                                       highlights='Original feedback'))
        db.session.commit()
        prompt = get_rating_prompt_event_for_member(db.session.get(Member, mid))
        assert (prompt is not None) == (expected and not edit)

    contexts = []
    def capture(sender, template, context, **extra):
        if template.name == 'events/detail.html':
            contexts.append(context)
    template_rendered.connect(capture, app)
    try:
        response = client.get(f'/events/{event_id}?tab=ratings&edit_rating=1')
    finally:
        template_rendered.disconnect(capture, app)
    assert response.status_code == 200
    assert contexts[-1]['can_rate'] == expected
    form_target = f'/ratings/event/{event_id}/' + ('rating/edit' if edit else 'rate')
    assert (f'action="{form_target}"' in response.text) == expected

    response = client.post(form_target, data={
        'food_rating': '5', 'drinks_rating': '4', 'service_rating': '3',
        'highlights': 'New feedback',
    })
    assert response.status_code == 302
    with app.app_context():
        ratings = EventRating.query.filter_by(event_id=event_id).all()
        assert len(ratings) == (1 if edit or expected else 0)
        if ratings:
            assert ratings[0].food_rating == (5 if expected else 2)
            assert ratings[0].highlights == ('New feedback' if expected else 'Original feedback')
    if edit and case != 'disabled':
        api = client.get(f'/ratings/event/{event_id}/ratings/api')
        assert api.status_code == 200
        assert len(api.json['ratings']) == 1


def test_later_attendance_correction_blocks_edit_but_preserves_rating(app, client, rating_case):
    event_id = rating_case('existing')
    with app.app_context():
        part = Participation.query.filter_by(event_id=event_id).one()
        part.billbro_attendance = False
        db.session.commit()
    response = client.post(f'/ratings/event/{event_id}/rating/edit', data={
        'food_rating': '5', 'drinks_rating': '5', 'service_rating': '5',
    })
    assert response.status_code == 302
    with app.app_context():
        assert EventRating.query.one().food_rating == 2


def test_missing_participation_does_not_grant_organizer_rating(app, client, rating_case):
    event_id = rating_case('success')
    with app.app_context():
        event = db.session.get(Event, event_id)
        organizer_id = event.organisator_id
    with client.session_transaction() as state:
        state['_user_id'] = auth_id(client, organizer_id)
        state['_fresh'] = True
    response = client.post(f'/ratings/event/{event_id}/rate', data={
        'food_rating': '5', 'drinks_rating': '5', 'service_rating': '5',
    })
    assert response.status_code == 302
    with app.app_context():
        assert EventRating.query.count() == 0


def test_eligibility_time_boundary_and_participation_binding(monkeypatch):
    from types import SimpleNamespace
    from backend.services import rating_prompt
    now = datetime(2026, 11, 10, 12)
    monkeypatch.setattr(rating_prompt, 'datetime', SimpleNamespace(utcnow=lambda: now))
    event = SimpleNamespace(id=7, datum=now, allow_ratings=True)
    part = SimpleNamespace(event_id=7, member_id=4, billbro_attending=True)
    assert not rating_prompt.can_rate_event(event, 4, part)
    event.datum -= timedelta(microseconds=1)
    assert rating_prompt.can_rate_event(event, 4, part)
    assert not rating_prompt.can_rate_event(event, 5, part)
    part.event_id = 8
    assert not rating_prompt.can_rate_event(event, 4, part)


@pytest.mark.parametrize('attending', [False, True])
def test_cleanup_form_uses_actual_attendance_without_organizer_override(
        app, client, rating_case, attending):
    event_id = rating_case('success')
    with app.app_context():
        event = db.session.get(Event, event_id)
        part = Participation.query.filter_by(event_id=event_id).one()
        event.datum = datetime(2020, 1, 1)
        event.organisator_id = part.member_id
        part.teilnahme = None
        part.responded_at = None
        part.billbro_attendance = attending
        db.session.commit()
    contexts = []
    def capture(sender, template, context, **extra):
        if template.name == 'events/cleanup.html':
            contexts.append(context)
    template_rendered.connect(capture, app)
    try:
        response = client.get('/events/cleanup?focus=rating')
    finally:
        template_rendered.disconnect(capture, app)
    assert response.status_code == 200
    assert contexts[-1]['event'].id == event_id
    assert contexts[-1]['can_rate'] == attending
    assert (f'action="/ratings/event/{event_id}/rate"' in response.text) == attending
