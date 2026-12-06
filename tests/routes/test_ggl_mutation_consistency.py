"""A-022: direct prefinalization mutations cannot leave stale GGL results."""
import pytest
from unittest.mock import patch

from backend.extensions import db
from backend.models.event import Event
from backend.models.event import EventType
from backend.models.participation import Participation
from backend.services.ggl_rules import GGLService
from tests.services.test_audit_failure_boundary import seed
from tests.services.test_billbro_shares import round_data
from tests.routes.test_billbro_finalization_boundary import snapshot


@pytest.fixture
def scored_round(app, round_data):
    with app.app_context():
        for part, guess in zip(Participation.query.order_by(Participation.member_id),
                               (10000, 11000, 9000)):
            part.guess_bill_amount_rappen = guess
        GGLService.calculate_event_points(round_data[1])
    return round_data


@pytest.mark.parametrize('endpoint', ['compute', 'record_guess', 'update_guess', 'reset_bill'])
def test_mutation_updates_entire_event_and_season(app, client, scored_round, endpoint):
    mid, eid = scored_round[:2]
    suffix = f'/{mid}' if endpoint == 'record_guess' else ''
    response = client.post(f'/billbro/{eid}/{endpoint}{suffix}',
                           data={'esstyp': 'NORMAL', 'guess_amount': '120'})
    assert response.status_code == 302
    with app.app_context():
        parts = Participation.query.order_by(Participation.member_id).all()
        if endpoint == 'reset_bill':
            expected = [(None, None, None)] * 3
            assert [p.guess_bill_amount_rappen for p in parts] == [10000, 11000, 9000]
            assert db.session.get(Event, eid).rechnungsbetrag_rappen is None
            assert GGLService.get_season_progression_data(2026)['events'] == []
        elif endpoint == 'update_guess':
            expected = [(None, None, None), (1000, 1.5, 1.5), (1000, 1.5, 1.5)]
            assert parts[0].guess_bill_amount_rappen is None
        else:
            expected = [(2000, 3, 1), (1000, 1.5, 2.5), (1000, 1.5, 2.5)]
            assert parts[0].guess_bill_amount_rappen == 12000
        assert [(p.diff_amount_rappen, p.rank, p.points) for p in parts] == expected
        ranking = {row['member_id']: row for row in GGLService.get_season_ranking(2026)}
        assert [ranking[p.member_id]['total_points'] for p in parts] == [r[2] or 0 for r in expected]
    # Same request is repeatable, with no score accumulation.
    assert client.post(f'/billbro/{eid}/{endpoint}{suffix}',
                       data={'esstyp': 'NORMAL', 'guess_amount': '120'}).status_code == 302
    with app.app_context():
        assert [(p.diff_amount_rappen, p.rank, p.points) for p in Participation.query.order_by(Participation.member_id)] == expected


@pytest.mark.parametrize('endpoint', ['compute', 'record_guess', 'update_guess'])
def test_closed_round_rejects_direct_changes(app, client, scored_round, endpoint):
    mid, eid = scored_round[:2]
    with app.app_context():
        db.session.get(Event, eid).billbro_closed = True
        db.session.commit()
    before = snapshot(app, eid)
    suffix = f'/{mid}' if endpoint == 'record_guess' else ''
    response = client.post(f'/billbro/{eid}/{endpoint}{suffix}',
                           data={'esstyp': 'ALLIN', 'guess_amount': '120'},
                           follow_redirects=True)
    assert response.status_code == 200 and 'BillBro ist geschlossen' in response.text
    assert snapshot(app, eid) == before


@pytest.mark.parametrize('endpoint', ['compute', 'record_guess'])
@pytest.mark.parametrize('amount', ['NaN', '110'])
def test_invalid_or_duplicate_guess_preserves_all_scores(app, client, scored_round, endpoint, amount):
    mid, eid = scored_round[:2]
    before = snapshot(app, eid)
    suffix = f'/{mid}' if endpoint == 'record_guess' else ''
    response = client.post(f'/billbro/{eid}/{endpoint}{suffix}',
                           data={'esstyp': 'ALLIN', 'guess_amount': amount})
    assert response.status_code == (400 if amount == 'NaN' else 302)
    assert snapshot(app, eid) == before


@pytest.mark.parametrize('endpoint', ['compute', 'record_guess', 'update_guess'])
def test_no_invoice_clears_stale_derived_values_on_mutation(app, client, scored_round, endpoint):
    mid, eid = scored_round[:2]
    with app.app_context():
        db.session.get(Event, eid).rechnungsbetrag_rappen = None
        db.session.commit()
    suffix = f'/{mid}' if endpoint == 'record_guess' else ''
    assert client.post(f'/billbro/{eid}/{endpoint}{suffix}',
                       data={'esstyp': 'NORMAL', 'guess_amount': '120'}).status_code == 302
    with app.app_context():
        assert all(p.diff_amount_rappen is None and p.rank is None and p.points is None
                   for p in Participation.query.all())
        assert all(r['total_points'] == 0 for r in GGLService.get_season_ranking(2026))


def test_refresh_has_no_commit_and_only_changes_target_event(app, scored_round):
    _, eid = scored_round[:2]
    with app.app_context():
        original = Participation.query.order_by(Participation.member_id).all()
        member = original[0].member_id
        other = Event(organisator_id=member, datum=original[0].event.datum,
                      season=2026, event_typ=EventType.MONATSESSEN,
                      rechnungsbetrag_rappen=10000)
        db.session.add(other)
        db.session.flush()
        sentinel = Participation(event_id=other.id, member_id=member, teilnahme=True,
                                 guess_bill_amount_rappen=10000, diff_amount_rappen=0,
                                 rank=1, points=1)
        db.session.add(sentinel)
        db.session.commit()
        original[0].guess_bill_amount_rappen = 12000
        GGLService.refresh_event_points(db.session.get(Event, eid))
        db.session.flush()
        assert original[0].rank == 3 and original[0].points == 1
        assert (sentinel.rank, sentinel.points) == (1, 1)
        db.session.rollback()
        assert (original[0].guess_bill_amount_rappen, original[0].rank, original[0].points) == (10000, 1, 3)
        assert (original[1].rank, original[1].points) == (2.5, 1.5)


@pytest.mark.parametrize('actual_attendance', [None, True])
def test_rsvp_refresh_respects_actual_attendance_and_preserves_guess(app, client, scored_round, actual_attendance):
    mid, eid = scored_round[:2]
    with app.app_context():
        Participation.query.filter_by(member_id=mid, event_id=eid).one().billbro_attendance = actual_attendance
        db.session.commit()
    assert client.post(f'/events/{eid}/rsvp',data={'teilnahme':'false'}).status_code == 302
    with app.app_context():
        parts = Participation.query.order_by(Participation.member_id).all()
        assert parts[0].teilnahme is False and parts[0].guess_bill_amount_rappen == 10000
        assert parts[0].points == (3 if actual_attendance else None)
        assert [(p.rank, p.points) for p in parts[1:]] == ([(2.5, 1.5)] * 2 if actual_attendance else [(1.5, 1.5)] * 2)
    before_replay = snapshot(app, eid)
    with patch.object(GGLService, 'refresh_event_points') as refresh:
        assert client.post(f'/events/{eid}/rsvp', data={'teilnahme':'false'}).status_code == 302
        refresh.assert_not_called()
    assert snapshot(app, eid) == before_replay
    assert client.post(f'/events/{eid}/rsvp',data={'teilnahme':'true'}).status_code == 302
    with app.app_context():
        assert [(p.rank, p.points) for p in Participation.query.order_by(Participation.member_id)] == [(1, 3), (2.5, 1.5), (2.5, 1.5)]

    before_replay = snapshot(app, eid)
    with patch.object(GGLService, 'refresh_event_points') as refresh:
        assert client.post(f'/events/{eid}/rsvp', data={'teilnahme':'true'}).status_code == 302
        refresh.assert_not_called()
    assert snapshot(app, eid) == before_replay
