"""GGL-Wertung: gemeinsamer Bestand fuer alle Ansichten (UX-3, Entscheide 18.12.2026).

- A-021: exakter Tipp gewinnt (Regression der Korrektur vom 12.12.2026).
- A-022: «BillBro zuruecksetzen» loescht auch die Punkte; ohne Rechnung zaehlt nichts.
- A-040: Umstellen vom Monatsessen loescht die Punkte; Ausgetretene mit Punkten bleiben in
  Tabelle und Rennen. «2024 bleibt»: abgerechnete Events mit gespeicherten Punkten zaehlen
  unabhaengig vom Typ.
- A-032: Dashboard zeigt denselben Rang wie die Tabelle; Gleichstand = gleiche Punkte
  und gleicher Schnitt, sonst entscheidet der Schnitt.
"""
from datetime import datetime, timedelta
from types import SimpleNamespace

import pytest
from flask import template_rendered

from backend.extensions import db
from backend.forms.event import apply_event_form
from backend.models.event import Event, EventType
from backend.models.member import Member
from backend.models.participation import Esstyp, Participation
from backend.services.ggl_rules import GGLService
from tests.conftest import auth_id

SEASON = 2026


def _member(name, active=True):
    member = Member(vorname=name, nachname='Ggl', email=f'{name.lower()}@example.test',
                    passwort_hash='unused', password_changed_at=datetime(2026, 1, 1),
                    is_active=active)
    db.session.add(member)
    db.session.flush()
    return member


def _scored_event(organizer, guesses, invoice=10000, month=3, typ=EventType.MONATSESSEN):
    """Monatsessen mit Rechnung; guesses = {member: tipp_rappen}. Punkte ueber die Fachregel."""
    event = Event(organisator_id=organizer.id, datum=datetime(SEASON, month, 10, 19, 0),
                  event_typ=typ, season=SEASON, restaurant=f'Test {month}', published=True,
                  rechnungsbetrag_rappen=invoice)
    db.session.add(event)
    db.session.flush()
    for member, guess in guesses.items():
        db.session.add(Participation(member_id=member.id, event_id=event.id, teilnahme=True,
                                     esstyp=Esstyp.NORMAL, guess_bill_amount_rappen=guess))
    db.session.flush()
    GGLService.calculate_event_points(event.id)
    return event


@pytest.fixture
def league(app):
    with app.app_context():
        a, b, c = _member('Anna'), _member('Beat'), _member('Cora')
        db.session.commit()
        yield a, b, c


def _ranking(season=SEASON):
    return {row['member_id']: row for row in GGLService.get_season_ranking(season)}


def test_exact_guess_wins_event(app, league):
    a, b, c = league
    event = _scored_event(a, {a: 10200, b: 10000, c: 10100})
    parts = {p.member_id: p for p in Participation.query.filter_by(event_id=event.id)}
    assert (parts[b.id].rank, parts[b.id].points, parts[b.id].diff_amount_rappen) == (1, 3, 0)
    assert (parts[c.id].rank, parts[c.id].points) == (2, 2)
    assert (parts[a.id].rank, parts[a.id].points) == (3, 1)


def test_reset_bill_clears_points_and_event_stops_counting(app, client, league):
    a, b, c = league
    event = _scored_event(a, {a: 10000, b: 10100, c: 10200})
    event_id, organizer = event.id, a.id
    assert _ranking()[a.id]['total_points'] == 3
    with client.session_transaction() as state:
        state['_user_id'] = auth_id(client, organizer)
        state['_fresh'] = True
    response = client.post(f'/billbro/{event_id}/reset_bill')
    assert response.status_code == 302
    db.session.expire_all()
    assert [p.points for p in Participation.query.filter_by(event_id=event_id)] == [None] * 3
    assert all(row['total_points'] == 0 for row in GGLService.get_season_ranking(SEASON))


def test_stale_points_without_invoice_do_not_count(app, league):
    """Altbestand: Punkte stehen noch, Rechnung fehlt (Zuruecksetzen vor UX-3)."""
    a, b, c = league
    event = _scored_event(a, {a: 10000, b: 10100, c: 10200})
    event.rechnungsbetrag_rappen = None
    db.session.commit()
    assert all(row['total_points'] == 0 for row in GGLService.get_season_ranking(SEASON))
    assert GGLService.get_member_season_stats(a.id, SEASON)['participation_count'] == 0
    assert GGLService.get_season_progression_data(SEASON)['events'] == []


def _edit_type(event, new_type):
    """Typ wie im Formular «Event bearbeiten» umstellen (apply_event_form)."""
    field = lambda value: SimpleNamespace(data=value)
    form = SimpleNamespace(
        datum=field(event.datum.date()), beginn=field(event.beginn), event_typ=field(new_type.value),
        audience=field(None), organisator_id=field(event.organisator_id), allow_ratings=field(True),
        restaurant=field(event.restaurant), kueche=field(None), website=field(None), notizen=field(None),
        place_id=field(None), place_name=field(None), place_address=field(None),
    )
    apply_event_form(event, form, keep_time=event.datum.time())
    db.session.commit()


def test_event_changed_to_other_type_drops_out_of_all_views(app, league):
    a, b, c = league
    _scored_event(a, {a: 10000, b: 10100, c: 10200}, month=2)
    changed = _scored_event(a, {a: 10200, b: 10000, c: 10100}, month=3)
    _edit_type(changed, EventType.AUSFLUG)

    assert all(p.points is None and p.guess_bill_amount_rappen is not None for p in changed.participations)
    ranking = _ranking()
    assert [ranking[m.id]['total_points'] for m in (a, b, c)] == [3, 2, 1]
    assert GGLService.get_member_season_stats(b.id, SEASON)['participation_count'] == 1
    progression = GGLService.get_season_progression_data(SEASON)
    assert [e.id for e in progression['events']] != [] and changed not in progression['events']
    assert progression['progression_data'][a.id]['cumulative_points'] == [3]
    assert GGLService.get_member_rank(b.id, SEASON) == 2

    # Zurueck zum Monatsessen: Ergebnisse werden nach der Fachregel neu berechnet.
    _edit_type(changed, EventType.MONATSESSEN)
    assert sorted(p.points for p in changed.participations) == [1, 2, 3]
    assert [_ranking()[m.id]['total_points'] for m in (a, b, c)] == [4, 5, 3]


def test_settled_non_monatsessen_in_closed_season_still_counts(app, client, league, monkeypatch):
    """«2024 bleibt» (Nutzerentscheid 18.12.2026): ein abgerechneter Ausflug mit
    gespeicherten Punkten (wie Event 63 vom 12.10.2024) zaehlt in Tabelle,
    Performance, Verlauf und Dashboard weiter."""
    a, b, c = league
    old = 2024
    trip = Event(organisator_id=a.id, datum=datetime(old, 10, 12, 12, 0), event_typ=EventType.AUSFLUG,
                 season=old, restaurant='Ausflug alt', published=True, rechnungsbetrag_rappen=10000)
    db.session.add(trip)
    db.session.flush()
    for member, guess in ((a, 10300), (b, 10000), (c, 10100)):
        db.session.add(Participation(member_id=member.id, event_id=trip.id, teilnahme=True,
                                     esstyp=Esstyp.NORMAL, guess_bill_amount_rappen=guess))
    db.session.flush()
    GGLService.calculate_event_points(trip.id)  # damals vergebene Punkte: Beat 3, Cora 2, Anna 1

    ranking = _ranking(old)
    assert [ranking[m.id]['total_points'] for m in (a, b, c)] == [1, 3, 2]
    assert ranking[b.id]['rank'] == 1
    assert GGLService.get_member_performance_view_context(b.id, old)['rank'] == 1
    progression = GGLService.get_season_progression_data(old)
    assert progression['events'] == [trip]
    assert progression['progression_data'][b.id]['cumulative_points'] == [3]

    monkeypatch.setattr(GGLService, 'get_current_season', staticmethod(lambda: old))
    with client.session_transaction() as state:
        state['_user_id'] = auth_id(client, b.id)
        state['_fresh'] = True
    assert 'Rang 1 von' in client.get('/dashboard/').text
    table = client.get(f'/ggl/?tab=tabelle&season={old}').text
    assert 'ranking__row--self' in table
    assert 'Ausflug alt' in client.get(f'/ggl/?tab=verlauf&season={old}').text


def test_inactive_member_with_points_stays_in_table_and_race(app, league):
    a, b, c = league
    _scored_event(a, {a: 10200, b: 10000, c: 10100})
    gone_without_points = _member('Dora', active=False)
    b.is_active = False
    db.session.commit()

    ranking = _ranking()
    assert b.id in ranking and ranking[b.id]['rank'] == 1 and ranking[a.id]['rank'] == 3
    assert gone_without_points.id not in ranking
    race = GGLService.get_season_progression_data(SEASON)
    assert {m['id'] for m in race['members']} == set(ranking) == {a.id, b.id, c.id}


def test_active_member_without_points_is_listed_last(app, league):
    a, b, c = league
    _scored_event(a, {a: 10000, b: 10100})
    ranking = GGLService.get_season_ranking(SEASON)
    assert [(r['member_id'], r['rank']) for r in ranking] == [(a.id, 1), (b.id, 2), (c.id, 3)]
    assert ranking[-1]['total_points'] == 0 and ranking[-1]['participation_count'] == 0


def test_tie_break_by_average_and_shared_rank(app, league):
    a, b, c = league
    # Anna 3+1 = 4 Punkte in 2 Events (Ø 2), Beat 2+2 = 4 (Ø 2): gemeinsamer Rang.
    _scored_event(a, {a: 10000, b: 10100, c: 10200}, month=2)
    _scored_event(a, {a: 10200, b: 10100, c: 10000}, month=3)
    ranking = _ranking()
    assert ranking[a.id]['total_points'] == ranking[b.id]['total_points'] == 4
    assert ranking[c.id]['total_points'] == 4
    assert {ranking[m.id]['rank'] for m in (a, b, c)} == {1}

    # Dora schaetzt nur einmal und holt 4 Punkte (Ø 4): gleiche Punkte, besserer Schnitt.
    d, e, f, g = (_member(name) for name in ('Dora', 'Emil', 'Fritz', 'Gina'))
    _scored_event(d, {d: 10000, e: 10100, f: 10200, g: 10300}, month=4)
    ranking = _ranking()
    assert ranking[d.id]['total_points'] == 4 and ranking[d.id]['rank'] == 1
    assert {ranking[m.id]['rank'] for m in (a, b, c)} == {2}
    assert ranking[e.id]['rank'] == 5


def test_dashboard_rank_matches_table_on_tie(app, client, league, monkeypatch):
    a, b, c = league
    # Dashboard zeigt die laufende Saison; die Testsaison ist fest (sonst ab 1.1.2027 leer).
    monkeypatch.setattr(GGLService, 'get_current_season', staticmethod(lambda: SEASON))
    # Rechnung 105: Tipps 100/110 gleich weit weg (je 2.5 Punkte), 90 letzter.
    _scored_event(a, {a: 10000, b: 11000, c: 9000}, invoice=10500)
    db.session.commit()
    ranking = _ranking()
    assert ranking[a.id]['rank'] == ranking[b.id]['rank'] == 1
    # Die zweite Zeile der Tabelle zeigte im Dashboard frueher Rang 2.
    member_id = GGLService.get_season_ranking(SEASON)[1]['member_id']

    with client.session_transaction() as state:
        state['_user_id'] = auth_id(client, member_id)
        state['_fresh'] = True
    contexts = []

    def capture(sender, template, context, **extra):
        contexts.append(context)

    template_rendered.connect(capture, app)
    try:
        response = client.get('/dashboard/')
    finally:
        template_rendered.disconnect(capture, app)
    assert response.status_code == 200
    assert contexts[0]['ggl_info']['rank'] == 1
    assert 'Rang 1 von' in response.text
    assert GGLService.get_member_performance_view_context(member_id, SEASON)['rank'] == 1


def test_participation_count_only_counts_monatsessen(app, league):
    a, b, c = league
    _scored_event(a, {a: 10000, b: 10100, c: 10200}, month=2)
    db.session.add(Event(organisator_id=a.id, datum=datetime(SEASON, 4, 1, 19, 0),
                         event_typ=EventType.AUSFLUG, season=SEASON, published=True))
    db.session.add(Event(organisator_id=a.id, datum=datetime.now() + timedelta(days=400),
                         event_typ=EventType.MONATSESSEN, season=SEASON + 1, published=True))
    db.session.commit()
    assert GGLService.count_season_ggl_events(SEASON) == 1
    assert GGLService.get_member_season_stats(a.id, SEASON)['total_events_in_season'] == 1


# ---------- Teilnahmepunkte ab Saison 2027 (Entscheid 18.12.2026: 3 Punkte) ----------

def test_participation_points_three_from_2027():
    assert GGLService.participation_points(2026) == 0
    assert GGLService.participation_points(2027) == 3
    assert GGLService.participation_points(2031) == 3
    assert GGLService.participation_points(None) == 0


def test_participation_points_apply_from_start_season(app, league, monkeypatch):
    monkeypatch.setattr(GGLService, 'PARTICIPATION_POINTS_FROM_SEASON', {2027: 5})
    assert [GGLService.participation_points(y) for y in (2026, 2027, 2030)] == [0, 5, 5]
    a, b, c = league
    old = _scored_event(a, {a: 10000, b: 10100, c: 10200}, month=5)
    new = Event(organisator_id=a.id, datum=datetime(2027, 1, 13, 19, 0), event_typ=EventType.MONATSESSEN,
                season=2027, restaurant='Neu', published=True, rechnungsbetrag_rappen=10000)
    db.session.add(new)
    db.session.flush()
    for member, guess in ((a, 10000), (b, 10050), (c, 10050 + 100)):
        db.session.add(Participation(member_id=member.id, event_id=new.id, teilnahme=True,
                                     esstyp=Esstyp.NORMAL, guess_bill_amount_rappen=guess))
    db.session.flush()
    GGLService.calculate_event_points(new.id)

    def points(event):
        return sorted(p.points for p in Participation.query.filter_by(event_id=event.id))
    assert points(old) == [1, 2, 3]          # 2026 bleibt ohne Teilnahmepunkte
    assert points(new) == [6, 7, 8]          # 2027: Platzpunkte 1-3 plus 5
    assert _ranking(2027)[a.id]['total_points'] == 8


def test_participation_points_with_tie(monkeypatch):
    from types import SimpleNamespace
    monkeypatch.setattr(GGLService, 'PARTICIPATION_POINTS_FROM_SEASON', {2027: 3})
    parts = [SimpleNamespace(id=i, member_id=i, teilnahme=True, billbro_attending=True,
                             guess_bill_amount_rappen=g)
             for i, g in enumerate([9900, 10100, 10500, None])]
    projected = GGLService.project_points(parts, 10000, season=2027)
    assert [projected[i]['points'] for i in range(4)] == [5.5, 5.5, 4, None]
