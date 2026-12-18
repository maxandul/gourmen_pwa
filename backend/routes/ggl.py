from flask import Blueprint, redirect, render_template, request, url_for
from flask_login import login_required, current_user

from backend.models.member import Member
from backend.services.ggl_rules import GGLService

bp = Blueprint('ggl', __name__)

GGL_TABS = ('performance', 'tabelle', 'verlauf')
# Alte Tab-Namen: «aktuell» (vor UX-1) und «rennen» (Spielverlauf, bis UX-3).
LEGACY_TABS = {'aktuell': 'performance', 'rennen': 'verlauf'}


def _attach_members(ranking):
    members = {m.id: m for m in Member.query.filter(Member.id.in_([r['member_id'] for r in ranking])).all()}
    for row in ranking:
        row['member'] = members.get(row['member_id'])


@bp.route('/')
@login_required
def index():
    """GGL (Steckbrief UX-3): Saison sichtbar ueber den Tabs Performance / Tabelle / Verlauf."""
    tab = request.args.get('tab') or 'performance'
    if tab in LEGACY_TABS:
        params = request.args.to_dict()
        params['tab'] = LEGACY_TABS[tab]
        return redirect(url_for('ggl.index', **params))
    if tab not in GGL_TABS:
        tab = 'performance'

    current_season = GGLService.get_current_season()
    available_seasons = [s for s in GGLService.get_available_seasons() if s <= current_season]
    if current_season not in available_seasons:
        available_seasons.insert(0, current_season)
    selected_season = request.args.get('season', type=int)
    if selected_season not in available_seasons:
        selected_season = current_season

    ranking = GGLService.get_season_ranking(selected_season)
    _attach_members(ranking)
    scored = [row for row in ranking if row['participation_count']]

    context = {
        'active_tab': tab,
        'current_season': current_season,
        'selected_season': selected_season,
        'available_seasons': available_seasons,
        'season_ranking': ranking,
        'has_scored': bool(scored),
        'performance': None,
        'progression_data': None,
        'diff_rows': [],
    }
    if tab == 'performance':
        context['performance'] = GGLService.get_member_performance_view_context(current_user.id, selected_season)
    elif tab == 'verlauf' and scored:
        context['progression_data'] = GGLService.get_season_progression_data(selected_season)
        context['diff_rows'] = sorted(
            ({'id': r['member_id'], 'label': r['member'].display_spirit_rufname if r['member'] else '–',
              'value': r['avg_diff_rappen'] / 100} for r in scored),
            key=lambda row: row['value'],
        )
    return render_template('ggl/index.html', **context)


@bp.route('/season/<int:season_year>')
@login_required
def season(season_year):
    """Alte Saison-Adresse auf die Tabs umleiten (kanonisch: season=)."""
    tab = request.args.get('tab', 'tabelle')
    tab = LEGACY_TABS.get(tab, tab)
    if tab not in GGL_TABS:
        tab = 'tabelle'
    return redirect(url_for('ggl.index', tab=tab, season=season_year))
