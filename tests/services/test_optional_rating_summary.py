"""F8: missing categories and equal rating weights across restaurant visits."""
from datetime import datetime

import pytest

from backend.extensions import db
from backend.models.event import Event, EventType
from backend.models.member import Member
from backend.models.rating import EventRating
from backend.services.rating_summary import RatingSummaryService as Summary
from backend.services.monatsessen_stats import get_landing_restaurant_table, get_monatsessen_statistics
from tests.conftest import auth_id


def test_individual_mean_and_summary_exclude_missing_categories():
    rows = [EventRating(food_rating=5), EventRating(food_rating=3, drinks_rating=3, service_rating=3)]
    assert rows[0].average_rating == 5
    result = Summary.summarize(rows)
    assert result == dict(food=4, drinks=3, service=3, overall=4, count=2,
                          category_counts=dict(food=2, drinks=1, service=1))
    assert rows[0].to_dict()['drinks_rating'] is None


def test_empty_and_missing_category_have_no_invented_zero():
    result = Summary.summarize([])
    assert result['count'] == 0 and result['overall'] is None
    assert result['category_counts'] == dict(food=0, drinks=0, service=0)
    row = Summary.summarize([EventRating(food_rating=4)])
    assert row['drinks'] is None and row['service'] is None
    assert row['category_counts']['drinks'] == 0


def test_no_premature_rounding_of_individual_means():
    rows = [EventRating(food_rating=1, drinks_rating=1, service_rating=2),
            EventRating(food_rating=2, drinks_rating=2, service_rating=2)]
    assert rows[0].average_rating == 1.3
    assert Summary.summarize(rows)['overall'] == 1.7


@pytest.fixture
def restaurants(app, client):
    with app.app_context():
        members = [Member(vorname=f'Rating{i}', nachname='Synthetic', email=f'rating{i}@example.test',
                          passwort_hash='unused', password_changed_at=datetime(2020, 1, 1)) for i in range(4)]
        db.session.add_all(members)
        db.session.flush()
        events = [Event(organisator_id=members[0].id, datum=datetime(2020, 1, i + 1),
                        season=2020, event_typ=EventType.MONATSESSEN, published=True,
                        restaurant='Equal Weight Bistro') for i in range(2)]
        db.session.add_all(events)
        db.session.flush()
        ratings = [EventRating(event_id=events[0].id, participant_id=m.id, food_rating=5,
                               highlights='PRIVATE COMMENT') for m in members[:3]]
        ratings.append(EventRating(event_id=events[1].id, participant_id=members[3].id,
                                   food_rating=3, drinks_rating=3, service_rating=3))
        db.session.add_all(ratings)
        db.session.commit()
        ids = [e.id for e in events]
        mid = members[0].id
    with client.session_transaction() as state:
        state['_user_id'] = auth_id(client, mid)
        state['_fresh'] = True
    return ids, mid


def test_equal_weights_across_visits_public_internal_and_api(app, client, restaurants):
    ids, mid = restaurants
    with app.app_context():
        rows = get_landing_restaurant_table(datetime(2026, 1, 1))[0]
        assert len(rows) == 1
        row = rows[0]
        assert row['overall_avg'] == 4.5  # Four ratings, not mean of two visits (=4).
        assert row['food_avg'] == 4.5 and row['drinks_avg'] == 3
        assert row['count'] == 4
        assert row['category_counts'] == dict(food=4, drinks=1, service=1)
        ctx = get_monatsessen_statistics(now=datetime(2026, 1, 1), season_year=2020,
                                        organizer_id=None, current_member_id=mid)
        internal = ctx['charts_json']['restaurantRatings'][0]
        assert internal['overall_avg'] == 4.5
        assert internal['category_counts'] == row['category_counts']
        before = [(r.id, r.food_rating, r.drinks_rating, r.service_rating) for r in EventRating.query.order_by(EventRating.id)]
    api = client.get(f'/ratings/event/{ids[0]}/ratings/api')
    assert api.status_code == 200
    summary = api.json['average_ratings']
    assert summary['drinks'] is None and summary['service'] is None
    assert summary['count'] == 3 and summary['overall'] == 5
    assert summary['category_counts'] == dict(food=3, drinks=0, service=0)
    public = app.test_client().get('/restaurants')
    assert public.status_code == 200
    assert 'Equal Weight Bistro' in public.text
    assert 'PRIVATE COMMENT' not in public.text
    assert '4 Bewertungen' in public.text
    assert 'Getränke: 3,0/5' in public.text
    assert '1 Angabe' in public.text
    landing = app.test_client().get('/')
    assert landing.status_code == 200 and 'PRIVATE COMMENT' not in landing.text
    assert '4 Bewertungen' in landing.text
    detail = client.get(f'/events/{ids[0]}?tab=ratings')
    assert detail.status_code == 200
    assert 'None/5' not in detail.text
    assert '>None<' not in detail.text
    assert client.get('/events/?tab=stats&season=2020').status_code == 200
    with app.app_context():
        assert [(r.id, r.food_rating, r.drinks_rating, r.service_rating) for r in EventRating.query.order_by(EventRating.id)] == before
