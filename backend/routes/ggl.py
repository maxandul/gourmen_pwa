from flask import Blueprint, redirect, render_template, request, url_for
from flask_login import login_required, current_user
from backend.services.ggl_rules import GGLService
from backend.models.member import Member

bp = Blueprint('ggl', __name__)

def _attach_member_to_ranking(ranking):
    """Attach Member object to each ranking entry."""
    ids = {row['member_id'] for row in ranking}
    members = {m.id: m for m in Member.query.filter(Member.id.in_(ids)).all()} if ids else {}
    for row in ranking:
        row['member'] = members.get(row['member_id'])
    return members


@bp.route('/')
@login_required
def index():
    """GGL main page with tabs (Performance, Tabelle, Rennen)."""
    if request.args.get('tab') == 'aktuell':
        q = request.args.to_dict()
        q['tab'] = 'performance'
        return redirect(url_for('ggl.index', **q))

    tab = request.args.get('tab', 'performance')
    if tab not in ('performance','tabelle','rennen'):
        tab = 'performance'

    # Get current season
    current_season = GGLService.get_current_season()
    selected_season = request.args.get('season', type=int) or current_season

    # Get available seasons (only past and current, no future seasons)
    available_seasons = GGLService.get_available_seasons()
    available_seasons = [season for season in available_seasons if season <= current_season]

    # Request-local data only: native tab links request their own server view.
    rankings = {}
    season_stats = {}

    def ranking_for(season):
        if season not in rankings:
            rankings[season] = GGLService.get_season_ranking(season)
        return rankings[season]

    def stats_for(season):
        if season not in season_stats:
            stats = GGLService.get_member_season_stats(current_user.id, season)
            if stats is not None:
                stats['rank'] = next((row['rank'] for row in ranking_for(season)
                                      if row['member_id'] == current_user.id), None)
            season_stats[season] = stats
        return season_stats[season]

    current_stats = None
    season_ranking = None
    performance_context = {}
    progression_data = None
    table_selected_season = race_selected_season = selected_season
    if tab == 'tabelle':
        season_ranking = ranking_for(selected_season)
        _attach_member_to_ranking(season_ranking)
    elif tab == 'performance':
        ranking = ranking_for(selected_season)
        members = _attach_member_to_ranking(ranking)
        member_stats = stats_for(selected_season)
        # Preserve the old selected/current-season fallback for non-listed seasons.
        if selected_season in available_seasons:
            current_stats = member_stats
        elif current_season in available_seasons:
            current_stats = stats_for(current_season)
        performance_context = GGLService.get_member_performance_view_context(
            current_user.id, selected_season, ranking=ranking,
            member_stats=member_stats, members_by_id=members
        )
    else:
        progression_data = GGLService.get_season_progression_data(selected_season)

    return render_template(
        'ggl/index.html',
        current_season=current_season,
        selected_season=selected_season,
        available_seasons=available_seasons,
        season_stats=season_stats,
        current_stats=current_stats,
        season_ranking=season_ranking,
        performance_context=performance_context,
        progression_data=progression_data,
        table_selected_season=table_selected_season,
        race_selected_season=race_selected_season,
        active_tab=tab
    )

@bp.route('/season/<int:season_year>')
@login_required
def season(season_year):
    """Redirect legacy season view to new index tabs (canonical query: season=)."""
    tab = request.args.get('tab', 'tabelle')
    if tab not in ('performance', 'tabelle', 'rennen'):
        tab = 'tabelle'
    return redirect(url_for('ggl.index', tab=tab, season=season_year))