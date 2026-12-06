"""A-001: real legacy requests reach current pages with unchanged access gates."""
from datetime import datetime

import pytest

from backend.extensions import db
from backend.models.accounting import MemberClaim
from backend.models.audit_event import AuditEvent
from backend.models.event import Event, EventAudience, EventType
from backend.models.member import Member, Role
from backend.models.participation import Esstyp, Participation
from tests.conftest import auth_id


@pytest.fixture
def legacy_data(app):
    with app.app_context():
        members = {
            name: Member(vorname=name, nachname='Synthetic',
                         email=f'{name}@example.test', passwort_hash='unused',
                         password_changed_at=datetime(2026, 1, 1),
                         role=Role.ADMIN if name == 'admin' else Role.MEMBER,
                         vorstandsmitglied=name == 'board')
            for name in ('organizer', 'participant', 'reader', 'board', 'admin')
        }
        db.session.add_all(members.values())
        db.session.flush()
        event = Event(organisator_id=members['organizer'].id,
                      datum=datetime(2026, 5, 1, 12), season=2026,
                      event_typ=EventType.MONATSESSEN, published=True,
                      restaurant='Legacy route synthetic event')
        db.session.add(event)
        db.session.flush()
        db.session.add(Participation(member_id=members['participant'].id,
                                     event_id=event.id, teilnahme=True,
                                     esstyp=Esstyp.NORMAL,
                                     guess_bill_amount_rappen=12345))
        db.session.commit()
        return {name: member.id for name, member in members.items()}, event.id


def login(client, member_id):
    with client.session_transaction() as state:
        state['_user_id'] = auth_id(client, member_id)
        state['_fresh'] = True


def path(entry, eid):
    return f'/billbro/?event_id={eid}' if entry == 'index' else f'/billbro/{eid}/{entry}'


@pytest.mark.parametrize('entry,actor,tab', [
    ('index', 'organizer', True), ('index', 'participant', True),
    ('index', 'admin', True), ('index', 'reader', False),
    ('calculator', 'organizer', True), ('calculator', 'admin', True),
    ('calculator', 'participant', False), ('calculator', 'board', False),
    ('export_pdf', 'organizer', True), ('export_pdf', 'admin', True),
    ('export_pdf', 'participant', False),
])
def test_legacy_links_reach_current_page_without_writes(app, client, legacy_data, entry, actor, tab):
    members, eid = legacy_data
    login(client, members[actor])
    # Untrusted return/tab parameters cannot replace the fixed destination.
    url = path(entry, eid) + ('&' if entry == 'index' else '?') + 'tab=ratings&next=https://example.test/'
    response = client.get(url, follow_redirects=True)
    assert response.status_code == 200
    assert len(response.history) == 1
    assert response.history[0].location == f'/events/{eid}' + ('?tab=billbro' if tab else '')
    assert 'Legacy route synthetic event' in response.text
    assert f'aria-selected="{str(tab).lower()}"' in response.text.split('id="tabs-event-detail-tab-billbro"', 1)[1].split('</a>', 1)[0]
    if entry == 'export_pdf' and tab:
        assert 'PDF-Export noch nicht implementiert' in response.text
        assert response.mimetype == 'text/html'
    with app.app_context():
        event = db.session.get(Event, eid)
        part = Participation.query.one()
        assert event.gesamtbetrag_rappen is None and not event.billbro_closed
        assert (part.esstyp, part.guess_bill_amount_rappen) == (Esstyp.NORMAL, 12345)
        assert MemberClaim.query.count() == AuditEvent.query.count() == 0


@pytest.mark.parametrize('entry', ['index', 'calculator', 'export_pdf'])
def test_hidden_and_missing_events_are_checked_before_redirect(app, client, legacy_data, entry):
    members, eid = legacy_data
    with app.app_context():
        db.session.get(Event, eid).audience = EventAudience.BOARD
        db.session.commit()
    login(client, members['participant'])
    assert client.get(path(entry, eid)).status_code == 403
    assert client.get(path(entry, eid + 999)).status_code == 404


@pytest.mark.parametrize('entry', ['index', 'calculator', 'export_pdf'])
def test_legacy_entries_still_require_login(client, legacy_data, entry):
    _, eid = legacy_data
    response = client.get(path(entry, eid))
    assert response.status_code == 302 and '/auth/login' in response.location


@pytest.mark.parametrize('query', ['', '?event_id=', '?event_id=nope', '?event_id=0'])
def test_missing_or_invalid_index_id_returns_to_events(client, legacy_data, query):
    members, _ = legacy_data
    login(client, members['organizer'])
    response = client.get('/billbro/' + query, follow_redirects=True)
    assert response.status_code == 200
    assert response.history[0].location == '/events/'
    assert 'Event-ID erforderlich' in response.text


@pytest.mark.parametrize('data,expected', [
    ({'esstyp': 'ALLIN', 'guess_amount': '234.56'}, 23456),
    ({'esstyp': '', 'guess_amount': '234.56'}, 12345),
])
def test_record_guess_success_and_error_return_chain(app, client, legacy_data, data, expected):
    members, eid = legacy_data
    login(client, members['organizer'])
    response = client.post(f'/billbro/{eid}/record_guess/{members["participant"]}',
                           data=data, follow_redirects=True)
    assert response.status_code == 200
    assert [r.location for r in response.history] == [
        f'/billbro/{eid}/calculator', f'/events/{eid}?tab=billbro']
    with app.app_context():
        assert Participation.query.one().guess_bill_amount_rappen == expected
