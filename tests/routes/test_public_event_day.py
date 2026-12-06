"""The public and dashboard event day follows the Zurich calendar."""
from datetime import datetime, timedelta, timezone
from unittest.mock import patch

from flask import template_rendered
import pytest

from backend.extensions import db
from backend.models.event import Event, EventType, event_day_start
from tests.routes.test_event_visibility import login, visibility_data


@pytest.mark.parametrize("now,local_midnight", [
    (datetime(2026, 7, 15, 21, 59, tzinfo=timezone.utc), datetime(2026, 7, 15)),
    (datetime(2026, 7, 15, 22, 0, tzinfo=timezone.utc), datetime(2026, 7, 16)),
    (datetime(2026, 11, 18, 22, 59, tzinfo=timezone.utc), datetime(2026, 11, 18)),
    (datetime(2026, 11, 18, 23, 0, tzinfo=timezone.utc), datetime(2026, 11, 19)),
])
def test_landing_dashboard_and_hitlist_switch_at_local_midnight(app, client, visibility_data, now, local_midnight):
    members, _ = visibility_data
    assert event_day_start(now) == local_midnight
    with app.app_context():
        Event.query.update({Event.published: False})
        db.session.add_all([
            Event(organisator_id=members[0], datum=local_midnight - timedelta(minutes=10),
                  season=2026, event_typ=EventType.MONATSESSEN, restaurant="Synthetic previous restaurant",
                  published=True, allow_ratings=True),
            Event(organisator_id=members[0], datum=local_midnight,
                  season=2026, event_typ=EventType.MONATSESSEN, restaurant="Synthetic date-only restaurant",
                  published=True, allow_ratings=True),
        ])
        db.session.commit()

    class Clock(datetime):
        @classmethod
        def now(cls, tz=None):
            return now.astimezone(tz)

    rendered = []

    def capture(_sender, template, context, **_extra):
        rendered.append((template.name, context))

    with template_rendered.connected_to(capture, app):
        with patch("backend.models.event.datetime", Clock), patch("backend.routes.public.datetime", Clock):
            assert client.get("/").status_code == 200
            assert client.get("/restaurants").status_code == 200
            login(client, members[1])
            assert client.get("/dashboard/").status_code == 200

    contexts = dict(rendered)
    landing = contexts["public/landing.html"]
    assert landing["next_essen_restaurant"] == "Synthetic date-only restaurant"
    restaurants = contexts["public/restaurants.html"]
    assert [row["restaurant"] for row in restaurants["table_rows"]] == ["Synthetic previous restaurant"]
    assert [row["restaurant"] for row in landing["hitlist_teaser_rows"]] == ["Synthetic previous restaurant"]
    assert contexts["dashboard/index.html"]["next_event"].restaurant == landing["next_essen_restaurant"]
