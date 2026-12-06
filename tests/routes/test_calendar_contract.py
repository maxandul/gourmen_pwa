"""A-124/A-125: original HTTP/edit/profile paths with synthetic persisted events."""
from datetime import datetime, timedelta, timezone

from icalendar import Calendar
import pytest
from sqlalchemy import event as sa_event
from sqlalchemy.exc import IntegrityError

from backend.extensions import db
from backend.models.event import Event, EventType, EventAudience
from backend.models.member import Member
from backend.services.calendar_feed import CalendarFeedService as Feed
from tests.services.test_calendar_feed import app_ctx
from tests.routes.test_event_location_edit import location_case, form_data
from tests.routes.test_member_numeric_validation import numeric_case
from tests.services.test_audit_failure_boundary import seed


def vevents(body):
    return [component for component in Calendar.from_ical(body).walk() if component.name == 'VEVENT']


@pytest.fixture
def feed_case(app):
    with app.app_context():
        member = Member(vorname='Calendar', nachname='Contract', email='contract@example.test',
                        passwort_hash='unused', ical_token='synthetic-contract-token')
        db.session.add(member)
        db.session.flush()
        event = Event(organisator_id=member.id, datum=datetime.now()+timedelta(days=30),
                      season=2026, event_typ=EventType.MONATSESSEN, published=True)
        db.session.add(event)
        db.session.commit()
        return app, member.id, event.id, '/calendar/synthetic-contract-token.ics'


@pytest.mark.parametrize('header', ['strong', 'weak', 'list', 'wildcard', 'different'])
def test_later_http_request_uses_stable_content_and_parsed_etags(client, monkeypatch, feed_case, header):
    app, mid, eid, path = feed_case
    import backend.services.calendar_feed as module
    class ClockType(type):
        def __instancecheck__(cls, obj):
            return isinstance(obj, datetime)
    class Clock(datetime, metaclass=ClockType):
        instant = datetime.now(timezone.utc)
        @classmethod
        def now(cls, tz=None):
            return cls.instant.astimezone(tz) if tz else cls.instant.replace(tzinfo=None)
    monkeypatch.setattr(module, 'datetime', Clock)
    first = client.get(path)
    assert first.status_code == 200 and len(vevents(first.data)) == 1
    tag = first.headers['ETag']
    values = {'strong': tag, 'weak': 'W/' + tag, 'list': '"other", W/' + tag,
              'wildcard': '*', 'different': '"other"'}
    Clock.instant += timedelta(minutes=5)
    again = client.get(path, headers={'If-None-Match': values[header]})
    assert again.status_code == (200 if header == 'different' else 304)
    assert again.headers['ETag'] == tag
    assert again.headers['Cache-Control'] == 'private, max-age=300'
    if header == 'different':
        assert again.data == first.data
    else:
        assert again.data == b''
    # Real content change defeats the old validator even at the later clock time.
    with app.app_context():
        db.session.get(Event, eid).notizen = 'Changed notes'
        db.session.commit()
    changed = client.get(path, headers={'If-None-Match': tag})
    assert changed.status_code == 200 and changed.headers['ETag'] != tag
    assert 'Changed notes' in str(vevents(changed.data)[0]['DESCRIPTION'])


def test_metadata_uses_stored_utc_time_and_stable_fallback(app_ctx):
    app, mid, eid = app_ctx
    with app.app_context():
        event = db.session.get(Event, eid)
        now = datetime(2030, 1, 1, tzinfo=timezone.utc)
        event.updated_at = datetime(2026, 1, 2, 12, 0)
        first = Feed._build_vevent(event, now)
        second = Feed._build_vevent(event, now + timedelta(minutes=5))
        assert first.to_ical() == second.to_ical()
        assert first['DTSTAMP'].dt == first['LAST-MODIFIED'].dt == event.updated_at.replace(tzinfo=timezone.utc)
        event.updated_at = None
        event.created_at = None
        first = Feed._build_vevent(event, now)
        assert first['DTSTAMP'].dt == datetime(1970, 1, 1, tzinfo=timezone.utc)
        assert first.to_ical() == Feed._build_vevent(event, now + timedelta(days=1)).to_ical()
        db.session.rollback()


@pytest.mark.parametrize('changes,expected', [
    ({'notizen': 'New reservation'}, 5),
    ({'audience': 'board'}, 5),
    ({'restaurant': 'Changed restaurant'}, 5),
    ({'datum': '2026-11-13'}, 5),
    ({'event_typ': 'AUSFLUG'}, 5),
    ({'notizen': 'New reservation', 'audience': 'board', 'restaurant': 'Changed restaurant'}, 5),
    ({}, 4), ({'kueche': 'French'}, 4), ({'website': 'https://changed.example.test'}, 4),
])
def test_original_event_edit_versions_relevant_changes_once(app, client, location_case, changes, expected):
    response = client.post(f'/events/{location_case[1]}/edit', data=form_data(client, location_case, **changes))
    assert response.status_code == 302
    with app.app_context():
        event = db.session.get(Event, location_case[1])
        assert event.ical_sequence == expected
        ve = Feed._build_vevent(event, datetime.now(timezone.utc))
        assert str(ve['UID']) == f'event-{event.id}@gourmen.ch'
        assert int(ve['SEQUENCE']) == expected
        assert event.datum.time().microsecond == 123456
        if 'notizen' in changes:
            assert changes['notizen'] in str(ve['DESCRIPTION'])


@pytest.fixture
def profile_events(app, numeric_case):
    mid = numeric_case[0]
    with app.app_context():
        member = db.session.get(Member, mid)
        member.rufname = 'Nick'
        member.spirit_animal = 'Wolf'
        other = Member(vorname='Other', nachname='Organizer', email='other-cal@example.test', passwort_hash='unused')
        db.session.add(other)
        db.session.flush()
        events = []
        for owner, published in [(mid, True), (mid, False), (other.id, True)]:
            event = Event(organisator_id=owner, datum=datetime(2030, 1, 1), season=2030,
                          event_typ=EventType.MONATSESSEN, published=published,
                          ical_sequence=7, updated_at=datetime(2020, 1, 1))
            db.session.add(event)
            events.append(event)
        db.session.commit()
        return mid, [event.id for event in events]


def profile_submit(client, mid, entry, **changes):
    values = dict(vorname='Original', nachname='Test', rufname='Nick', spirit_animal='Wolf',
                  email='numeric@example.com', funktion='MEMBER', role='ADMIN', is_active='y',
                  beitritt='2020-01-01')
    values.update(changes)
    if entry == 'profile':
        return client.post('/member/profile?tab=profile', data={'profile-'+key: value for key,value in values.items()})
    return client.post(f'/admin/members/{mid}/edit', data=values)


@pytest.mark.parametrize('entry', ['profile', 'admin'])
@pytest.mark.parametrize('changes,bump', [
    ({'rufname': 'NewNick'}, True), ({'spirit_animal': 'Bear'}, True),
    ({'rufname': '', 'vorname': 'NewFirst'}, True),
    ({'vorname': 'NewFirst'}, False), ({'nachname': 'NewLast'}, False),
    ({'telefon': '1234'}, False), ({}, False),
])
def test_profile_and_admin_update_only_dependent_event_versions(app, client, profile_events, entry, changes, bump):
    mid, ids = profile_events
    response = profile_submit(client, mid, entry, **changes)
    assert response.status_code == 302
    with app.app_context():
        for eid in ids[:2]:
            event = db.session.get(Event, eid)
            assert event.ical_sequence == 7 + int(bump)
            if bump:
                assert event.updated_at > datetime(2020, 1, 1)
                ve = Feed._build_vevent(event, datetime.now(timezone.utc))
                assert ve['ORGANIZER'].params['CN'] == db.session.get(Member, mid).display_spirit_rufname
        assert db.session.get(Event, ids[2]).ical_sequence == 7
    # Repeating the exact submit is a no-op for dependent versions.
    assert profile_submit(client, mid, entry, **changes).status_code == 302
    with app.app_context():
        assert [db.session.get(Event, eid).ical_sequence for eid in ids] == [7+int(bump)]*2 + [7]


@pytest.mark.parametrize('entry', ['profile', 'admin'])
def test_failed_profile_version_write_rolls_back_both_and_retry(app, client, profile_events, entry):
    mid, ids = profile_events
    def fail(*args):
        raise IntegrityError('synthetic event update', {}, Exception('synthetic'))
    sa_event.listen(Event, 'before_update', fail)
    try:
        response = profile_submit(client, mid, entry, rufname='NewNick')
        assert response.status_code == 200
    finally:
        sa_event.remove(Event, 'before_update', fail)
    with app.app_context():
        assert db.session.get(Member, mid).rufname == 'Nick'
        assert [db.session.get(Event, eid).ical_sequence for eid in ids] == [7,7,7]
    assert profile_submit(client, mid, entry, rufname='NewNick').status_code == 302
    with app.app_context():
        assert [db.session.get(Event, eid).ical_sequence for eid in ids] == [8,8,7]


@pytest.mark.parametrize('changes,bump', [
    ({'notizen':'Meaningful change'}, True), ({'notizen':'  Reservierung 19:30  '}, False),
    ({'audience':EventAudience.BOARD}, True), ({'published':False}, True),
    ({'place_address':'Changed address'}, True), ({'place_name':'Changed place'}, True),
    ({'kueche':'Changed cuisine'}, False), ({'betrag_normal_rappen':12345}, False),
])
def test_snapshot_covers_output_and_visibility_fields(app_ctx, changes, bump):
    app, mid, eid = app_ctx
    with app.app_context():
        event = db.session.get(Event, eid)
        before = Feed.calendar_relevant_state(event)
        assert set(before) == Feed.RELEVANT_FIELDS
        for key, value in changes.items():
            setattr(event, key, value)
        Feed.bump_sequence_if_changed(event, before, Feed.calendar_relevant_state(event))
        assert event.ical_sequence == 2+int(bump)
        db.session.rollback()


@pytest.mark.parametrize('invalidate', ['disable', 'rotate', 'inactive'])
def test_validator_never_bypasses_revocation_or_inactivity(app, client, feed_case, invalidate):
    _, mid, eid, path = feed_case
    first = client.get(path)
    assert first.status_code == 200
    with app.app_context():
        member = db.session.get(Member, mid)
        if invalidate == 'inactive':
            member.is_active = False
        elif invalidate == 'disable':
            Feed.disable_feed_for_member(member)
        else:
            Feed.regenerate_token_for_member(member)
        db.session.commit()
    response = client.get(path, headers={'If-None-Match':'*'})
    assert response.status_code == 404 and response.data == b''


def test_midnight_and_visibility_changes_invalidate_feed(app, client, feed_case, monkeypatch):
    _, mid, eid, path = feed_case
    with app.app_context():
        day = db.session.get(Event, eid).datum.date()
    monkeypatch.setattr(Feed, '_today_zurich', classmethod(lambda cls: day))
    first = client.get(path)
    assert len(vevents(first.data)) == 1
    with app.app_context():
        db.session.get(Event, eid).audience = EventAudience.BOARD
        db.session.commit()
    hidden = client.get(path, headers={'If-None-Match':first.headers['ETag']})
    assert hidden.status_code == 200 and vevents(hidden.data) == []
    with app.app_context():
        db.session.get(Event, eid).audience = EventAudience.ALL
        db.session.commit()
    visible = client.get(path)
    monkeypatch.setattr(Feed, '_today_zurich', classmethod(lambda cls: day + timedelta(days=1)))
    past = client.get(path, headers={'If-None-Match':visible.headers['ETag']})
    assert past.status_code == 200 and vevents(past.data) == []
