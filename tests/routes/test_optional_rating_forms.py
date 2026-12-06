"""Optional categories can be absent/reset; nonempty invalid values stay errors."""
import pytest

from backend.extensions import db
from backend.models.rating import EventRating
from tests.routes.test_rating_return_target import rating_case
from tests.routes.test_rating_input_preservation import RatingFields


@pytest.mark.parametrize('edit', [False, True])
@pytest.mark.parametrize('blank', ['', '   ', None])
def test_food_only_and_clearing_optional_categories(app, client, rating_case, edit, blank):
    event_id = rating_case('existing' if edit else 'success')
    before = client.get(f'/events/{event_id}?tab=ratings&edit_rating=1')
    fields = RatingFields(before.text)
    assert 'required' in fields.attrs['food_rating']
    assert 'required' not in fields.attrs['drinks_rating']
    assert 'required' not in fields.attrs['service_rating']
    assert '' in fields.options['drinks_rating']
    assert '' in fields.options['service_rating']
    assert 'Getränke (optional)' in before.text and 'Service (optional)' in before.text
    assert fields.selected['drinks_rating'] == ('2' if edit else '')
    data = dict(food_rating='5', highlights='Only food rated')
    if blank is not None:
        data.update(drinks_rating=blank, service_rating=blank)
    path = f'/ratings/event/{event_id}/' + ('rating/edit' if edit else 'rate')
    response = client.post(path, data=data)
    assert response.status_code == 302
    with app.app_context():
        rating = EventRating.query.one()
        assert rating.food_rating == 5
        assert rating.drinks_rating is None and rating.service_rating is None
        assert rating.average_rating == 5
    after = client.get(f'/events/{event_id}?tab=ratings&edit_rating=1')
    assert RatingFields(after.text).selected['drinks_rating'] == ''
    assert 'Getränke · 0 Angaben' in after.text
    assert 'Noch nicht bewertet' in after.text


@pytest.mark.parametrize('field', ['drinks_rating', 'service_rating'])
@pytest.mark.parametrize('bad', ['0', '6', 'text', '1.5', 'NaN', 'inf'])
@pytest.mark.parametrize('edit', [False, True])
def test_nonempty_optional_values_still_validate_and_keep_input(app, client, rating_case, field, bad, edit):
    event_id = rating_case('existing' if edit else 'success')
    data = dict(food_rating='4', drinks_rating='', service_rating='', highlights='Keep this äöü')
    data[field] = bad
    response = client.post(f'/ratings/event/{event_id}/' + ('rating/edit' if edit else 'rate'), data=data)
    assert response.status_code == 422
    fields = RatingFields(response.text)
    assert fields.selected[field] == bad
    assert fields.attrs[field]['aria-invalid'] == 'true'
    assert fields.text == 'Keep this äöü'
    with app.app_context():
        assert EventRating.query.count() == int(edit)
        if edit:
            assert EventRating.query.one().food_rating == 2


def test_optional_values_do_not_remove_food_requirement(app, client, rating_case):
    event_id = rating_case('success')
    response = client.post(f'/ratings/event/{event_id}/rate', data={'drinks_rating': '5', 'service_rating': ''})
    assert response.status_code == 422
    assert RatingFields(response.text).attrs['food_rating']['aria-invalid'] == 'true'
    with app.app_context():
        assert EventRating.query.count() == 0


def test_cleanup_food_only_keeps_return_and_saves_nulls(app, client, rating_case):
    event_id = rating_case('success')
    response = client.post(f'/ratings/event/{event_id}/rate', data={
        'food_rating': '4', 'drinks_rating': '', 'service_rating': '',
        'next': '/events/cleanup',
    })
    assert response.status_code == 302 and response.location == '/events/cleanup'
    with app.app_context():
        assert EventRating.query.one().average_rating == 4
