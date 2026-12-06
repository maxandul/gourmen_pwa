"""Scheduled resend guards with a simulated provider and isolated SQLite."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta
from threading import Event as ThreadEvent
from unittest.mock import Mock

from flask import Flask
import pytest

from backend.extensions import db
from backend.models.event import Event, EventType
from backend.models.member import Member
from backend.models.push_subscription import PushSubscription
from backend.models.reminder_delivery import ReminderDelivery
from backend.services import push_notifications
from backend.services.push_notifications import PushNotificationService as Push
from backend.services.reminder_delivery import ReminderDeliveryService
from tests.services.test_reminder_batch_outcomes import Clock, outcome_case
from tests.services.test_rsvp_reminder_selection import rsvp_case


SCHEDULED = {
    "3-week": Push.check_and_send_3_week_reminders,
    "weekly": Push.check_and_send_weekly_reminders,
    "rating": Push.check_and_send_rating_reminders,
}


@pytest.mark.parametrize("kind", SCHEDULED)
def test_scheduled_repeat_only_retries_explicitly_refused_device(app, outcome_case, kind):
    _, _, transport = outcome_case(kind)
    requests = []

    def send(subscription, payload):
        requests.append((subscription.id, payload["data"]["type"]))
        return {"success": True} if len(requests) > 1 else {"success": False, "status": 429}

    transport.side_effect = send
    with app.app_context():
        initial = SCHEDULED[kind]()
        assert initial["success"] is False and initial["failed_count"] == 1
        assert initial["unconfirmed_count"] == 0
        initial_requests = list(requests)
        assert len(initial_requests) > 1
        assert ReminderDelivery.query.filter_by(status="retryable").count() == 1
    with app.app_context():
        retry = SCHEDULED[kind]()
        assert retry["success"] and retry["sent_count"] == 1
        assert retry["total_subscriptions"] == 1
        assert retry["skipped_devices"] == len(initial_requests) - 1
        assert requests == [*initial_requests, initial_requests[0]]
        assert ReminderDelivery.query.filter_by(status="accepted").count() == len(initial_requests)
        final = SCHEDULED[kind]()
        assert final["success"] and final["status"] == "skipped"
        assert final["skipped_devices"] == len(initial_requests)
        assert len(requests) == len(initial_requests) + 1


@pytest.mark.parametrize("mode", ["timeout", "provider_unavailable", "finish_failure"])
def test_uncertain_delivery_is_not_repeated_and_stays_visible(app, outcome_case, monkeypatch, mode):
    _, _, transport = outcome_case("weekly")
    if mode == "timeout":
        transport.side_effect = TimeoutError("synthetic")
    elif mode == "provider_unavailable":
        transport.return_value = {"success": False, "status": 503}
    else:
        monkeypatch.setattr(ReminderDeliveryService, "finish", Mock(side_effect=RuntimeError("synthetic")))
    with app.app_context():
        first = Push.check_and_send_weekly_reminders()
        count = transport.call_count
        assert count > 0 and first["unconfirmed_count"] == count and not first["success"]
        expected = "sending" if mode == "finish_failure" else "uncertain"
        assert ReminderDelivery.query.filter_by(status=expected).count() == count
    with app.app_context():
        retry = Push.check_and_send_weekly_reminders()
        assert not retry["success"] and retry["status"] == "failed"
        assert retry["total_subscriptions"] == retry["sent_count"] == 0
        assert retry["unconfirmed_count"] == transport.call_count == count


@pytest.mark.parametrize("kind", SCHEDULED)
def test_following_day_does_not_extend_the_existing_reminder_window(app, outcome_case, monkeypatch, kind):
    _, _, transport = outcome_case(kind)

    class FollowingDay:
        @staticmethod
        def utcnow():
            return Clock.utcnow() + timedelta(days=1)

    monkeypatch.setattr(push_notifications, "datetime", FollowingDay)
    with app.app_context():
        result = SCHEDULED[kind]()
        assert result["success"] and result["processed_events"] == 0
        assert ReminderDelivery.query.count() == 0
    transport.assert_not_called()


def test_manual_participation_reminder_keeps_independent_explicit_dispatch(app, outcome_case):
    event_id, _, transport = outcome_case("3-week")
    with app.app_context():
        Push.check_and_send_3_week_reminders()
        transport.reset_mock()
        assert Push.send_participation_reminder_to_members(event_id)["sent_count"] > 0
        assert transport.called


def test_simultaneous_sends_share_one_durable_reservation(tmp_path, monkeypatch):
    app = Flask(__name__)
    app.config["SQLALCHEMY_DATABASE_URI"] = f"sqlite:///{tmp_path / 'reminders.sqlite'}"
    db.init_app(app)
    with app.app_context():
        db.create_all()
        member = Member(vorname="Race", nachname="Synthetic", email="race@example.test", passwort_hash="unused")
        db.session.add(member)
        db.session.flush()
        event = Event(organisator_id=member.id, datum=Clock.utcnow(), event_typ=EventType.MONATSESSEN,
                      season=2026, published=True)
        subscription = PushSubscription(member_id=member.id, endpoint="https://push.example.test/race",
                                        p256dh_key="unused", auth_key="unused")
        db.session.add_all([event, subscription])
        db.session.commit()
        member_id, event_id = member.id, event.id

    entered = ThreadEvent()
    release = ThreadEvent()

    def send(subscription, payload):
        entered.set()
        assert release.wait(10)
        return {"success": True}

    transport = Mock(side_effect=send)
    monkeypatch.setattr(Push, "_send_with_cleanup", transport)

    def run():
        with app.app_context():
            return Push._send_member_reminders(
                [db.session.get(Member, member_id)],
                {"data": {"event_id": event_id, "type": "synthetic_reminder"}},
                "members_count", scheduled=True,
            )

    with ThreadPoolExecutor(max_workers=2) as pool:
        active = pool.submit(run)
        try:
            assert entered.wait(5)
            overlapping = pool.submit(run).result(timeout=5)
            assert overlapping["total_subscriptions"] == 0 and overlapping["unconfirmed_count"] == 1
        finally:
            release.set()
        assert active.result(timeout=5)["sent_count"] == 1
    transport.assert_called_once()
    with app.app_context():
        assert ReminderDelivery.query.one().status == "accepted"
