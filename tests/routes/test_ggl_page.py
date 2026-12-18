"""GGL-Seite nach Steckbrief UX-3 (bestaetigt 18.12.2026)."""
from datetime import datetime

import pytest

from backend.extensions import db
from backend.models.member import Member
from backend.services.ggl_rules import GGLService
from tests.conftest import auth_id
from tests.services.test_ggl_scoring_rules import SEASON, _member, _scored_event


@pytest.fixture
def ggl_client(app, client, monkeypatch):
    monkeypatch.setattr(GGLService, 'get_current_season', staticmethod(lambda: SEASON))
    with app.app_context():
        a, b, c = _member('Anna'), _member('Beat'), _member('Cora')
        idle = _member('Ida')  # aktiv, ohne Punkte
        # Rechnung 105: Anna und Beat gleich weit weg (je 2.5 Punkte), Cora 1 Punkt.
        _scored_event(a, {a: 10000, b: 11000, c: 9000}, invoice=10500)
        db.session.commit()
        ids = {m.vorname: m.id for m in (a, b, c, idle)}
    def login(name):
        with client.session_transaction() as state:
            state['_user_id'] = auth_id(client, ids[name])
            state['_fresh'] = True
        return client
    return login


def test_old_tab_rennen_redirects_to_verlauf(ggl_client):
    response = ggl_client('Anna').get('/ggl/?tab=rennen&season=2026')
    assert response.status_code == 302
    assert 'tab=verlauf' in response.headers['Location']


def test_table_formats_points_and_lists_members_without_points_last(ggl_client):
    body = ggl_client('Anna').get(f'/ggl/?tab=tabelle&season={SEASON}').text
    assert '>2.5<' in body and '2.5.0' not in body and '>1<' in body
    rows = body[body.index('<tbody>'):body.index('</tbody>')]
    assert rows.rindex('Ida') > rows.rindex('Cora')
    assert 'data-value="">–</td>' in rows
    assert 'card--filter' not in body and 'Filtern' not in body


def test_performance_without_points_and_tiles_with_points(ggl_client):
    body = ggl_client('Ida').get(f'/ggl/?season={SEASON}').text
    assert f'Du hast in der Saison {SEASON} noch keine Punkte.' in body
    assert 'Zur Spitze fehlen dir' in body
    body = ggl_client('Anna').get(f'/ggl/?season={SEASON}').text
    assert 'metric-tiles' in body and 'von 4' in body  # Rang 1 von 4 (alle in der Tabelle)
    assert 'An der Spitze' in body


def test_verlauf_has_points_line_and_diff_bars_without_fullscreen(ggl_client):
    body = ggl_client('Anna').get(f'/ggl/?tab=verlauf&season={SEASON}').text
    assert 'Punkte im Verlauf' in body and 'Ø daneben je Schätzung' in body
    assert 'Vollbild' not in body and 'datalabels' not in body
    assert 'Werte als Tabelle' in body


def test_season_without_scored_events(ggl_client, monkeypatch):
    monkeypatch.setattr(GGLService, 'get_current_season', staticmethod(lambda: SEASON + 1))
    body = ggl_client('Anna').get('/ggl/').text
    assert f'In der Saison {SEASON + 1} gibt es noch keine gewerteten Monatsessen.' in body
