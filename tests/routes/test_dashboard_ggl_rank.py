"""Dashboard must display the computed season rank, including ties."""
import pytest
from flask import template_rendered

from backend.extensions import db
from backend.models.participation import Participation
from backend.services.ggl_rules import GGLService
from tests.conftest import auth_id
from tests.services.test_audit_failure_boundary import seed
from tests.services.test_billbro_shares import round_data


@pytest.mark.parametrize('guesses,invoice,expected_points,expected_ranks', [
    ([10000, 11000, 9000], 10000, [3, 1.5, 1.5], [1, 2, 2]),
    ([10000, 11000, 9000], 10500, [2.5, 2.5, 1], [1, 1, 3]),
    ([10000, 11000, 12000], 10000, [3, 2, 1], [1, 2, 3]),
    ([None, None, None], 10000, [0, 0, 0], [1, 1, 1]),
    ([10000, 11000, 9000], None, [0, 0, 0], [1, 1, 1]),
])
def test_dashboard_matches_season_ranking_without_rewriting_results(
        app, client, round_data, monkeypatch, guesses, invoice,
        expected_points, expected_ranks):
    monkeypatch.setattr(GGLService, 'get_current_season', staticmethod(lambda: 2026))
    with app.app_context():
        parts = Participation.query.order_by(Participation.member_id).all()
        member_ids = [p.member_id for p in parts]
        for part, guess in zip(parts, guesses):
            part.guess_bill_amount_rappen = guess
        parts[0].event.rechnungsbetrag_rappen = invoice
        db.session.commit()
        if invoice is not None:
            GGLService.calculate_event_points(round_data[1])
        snapshot = [(p.id, p.guess_bill_amount_rappen, p.rank, p.points) for p in parts]
        ranking = {r['member_id']: r for r in GGLService.get_season_ranking(2026)}

    contexts = []
    def capture(sender, template, context, **extra):
        if template.name == 'dashboard/index.html':
            contexts.append(context)

    template_rendered.connect(capture, app)
    try:
        for mid, points, rank in zip(member_ids, expected_points, expected_ranks):
            with client.session_transaction() as state:
                state['_user_id'] = auth_id(client, mid)
                state['_fresh'] = True
            response = client.get('/dashboard/')
            assert response.status_code == 200
            stats = contexts[-1]['ggl_stats']
            assert stats['rank'] == ranking[mid]['rank'] == rank
            assert stats['points'] == points
            assert stats['rank_total'] == 3
            assert f'Rang {rank}</' in response.text
    finally:
        template_rendered.disconnect(capture, app)

    with app.app_context():
        assert [(p.id, p.guess_bill_amount_rappen, p.rank, p.points)
                for p in Participation.query.order_by(Participation.member_id)] == snapshot


def test_dashboard_missing_ranking_row_keeps_unknown_rank(
        app, client, round_data, monkeypatch):
    monkeypatch.setattr(GGLService, 'get_season_ranking', staticmethod(lambda season: []))
    response = client.get('/dashboard/')
    assert response.status_code == 200
    assert 'Rang TBD' in response.text
