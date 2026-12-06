"""The public hitlist keeps ratings and visit metadata with the same venue."""
from datetime import datetime, timedelta

from backend.extensions import db
from backend.models.event import Event, EventType
from backend.models.rating import EventRating
from backend.services.monatsessen_stats import get_landing_restaurant_table
from tests.routes.test_event_visibility import visibility_data


NOW = datetime(2026, 11, 18)


def add_visit(member, offset, name, locality, score, **metadata):
    event = Event(organisator_id=member, datum=NOW - timedelta(days=offset),
                  event_typ=EventType.MONATSESSEN, season=2026, restaurant=name,
                  place_locality=locality, published=True, allow_ratings=True, **metadata)
    db.session.add(event)
    db.session.flush()
    db.session.add(EventRating(event_id=event.id, participant_id=member,
                               food_rating=score, drinks_rating=score, service_rating=score))


def test_places_with_the_same_name_remain_distinct_and_renames_share_ratings(app, visibility_data):
    members, _ = visibility_data
    with app.app_context():
        Event.query.update({Event.published: False})
        add_visit(members[0], 8, 'Old Bistro', 'Zürich', 5, place_id='venue-a', website='https://a.example.test')
        add_visit(members[0], 2, 'Bistro', 'Zürich', 3, place_id='venue-a', place_address='Strasse A')
        add_visit(members[0], 1, 'Bistro', 'Winterthur', 1, place_id='venue-b', place_address='Strasse B')
        db.session.commit()

        rows, total, pages, page, baseline = get_landing_restaurant_table(NOW, query='Bistro')
        assert (total, pages, page, baseline) == (2, 1, 1, 2)
        assert {row['restaurant'] for row in rows} == {'Bistro'}
        by_town = {row['ort']: row for row in rows}
        first = by_town['Zürich']
        second = by_town['Winterthur']
        assert (first['count'], first['overall_avg'], first['adresse'], first['homepage']) == (
            2, 4, 'Strasse A', 'https://a.example.test',
        )
        assert (second['count'], second['overall_avg'], second['adresse'], second['homepage']) == (
            1, 1, 'Strasse B', None,
        )


def test_manual_visits_use_address_then_locality_without_merging_with_known_places(app, visibility_data):
    members, _ = visibility_data
    with app.app_context():
        Event.query.update({Event.published: False})
        add_visit(members[0], 8, 'Bistro', 'Zürich', 5, place_address='Strasse A')
        add_visit(members[0], 7, 'BISTRO', 'Zürich', 3, place_address='  strasse   A ')
        add_visit(members[0], 6, 'Bistro', 'Zürich', 1, place_address='Strasse B')
        add_visit(members[0], 6, 'Bistro', 'Winterthur', 5, place_address='Strasse B')
        add_visit(members[0], 5, 'Bistro', 'Zürich', 4)
        add_visit(members[0], 4, 'Bistro', 'Winterthur', 2)
        add_visit(members[0], 3, 'Bistro', None, 4)
        add_visit(members[0], 2, 'Bistro', None, 2)
        add_visit(members[0], 1, 'Bistro', 'Zürich', 1, place_address='Strasse A', place_id='venue-a')
        db.session.commit()

        rows, total, *_ = get_landing_restaurant_table(NOW)
        assert total == 7
        assert sorted((row['count'], row['overall_avg']) for row in rows) == [
            (1, 1), (1, 1), (1, 2), (1, 4), (1, 5), (2, 3), (2, 4),
        ]
