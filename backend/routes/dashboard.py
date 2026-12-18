from datetime import datetime, timedelta

from flask import Blueprint, render_template, request
from flask_login import login_required, current_user

from backend.models.event import Event
from backend.models.participation import Participation
from backend.models.merch_order import MerchOrder
from backend.services.accounting import AccountingService
from backend.services.event_today import hero_context, today_bounds
from backend.services.ggl_rules import GGLService
from backend.services.private_reminders import PrivateReminderService
from backend.services.rating_prompt import get_rating_prompt_event_for_member
from backend.services.retro_cleanup import RetroCleanupService

bp = Blueprint('dashboard', __name__)


def _claims_recipient(open_claims) -> str:
    """Wohin der offene Betrag geht: Vereinskonto, eine Person oder beides."""
    club = any(c.is_club_claim for c in open_claims)
    creditors = {c.creditor.id: c.creditor for c in open_claims if not c.is_club_claim and c.creditor}
    if club and creditors:
        return 'Ans Vereinskonto und an Mitglieder'
    if len(creditors) == 1:
        return 'An ' + next(iter(creditors.values())).display_spirit_rufname
    if creditors:
        return 'An Mitglieder'
    return 'Ans Vereinskonto'


@bp.route('/')
@login_required
def index():
    """Startseite (Konzept 2.1, Steckbrief UX-3): Hero am Eventtag, Zu erledigen, Zur Info, Erkunden."""
    now = datetime.utcnow()
    today_start, today_end = today_bounds(now)
    hero = hero_context(current_user, now)

    # Nächstes Event: am Eventtag das nächste nach heute, das heutige steht im Hero.
    next_event = (
        Event.apply_audience_filter(
            Event.query.filter(
                Event.published == True,
                Event.datum >= (today_end if hero['today_events'] else today_start),
            ),
            current_user,
        )
        .order_by(Event.datum.asc())
        .first()
    )

    # GGL: Rang aus der Saisontabelle, auch bei Gleichstand (A-032 / U3-02).
    current_season = GGLService.get_current_season()
    season_ranking = GGLService.get_season_ranking(current_season)
    ggl_row = next((row for row in season_ranking if row['member_id'] == current_user.id), None)
    ggl_info = {
        'season': current_season,
        'rank': GGLService.get_member_rank(current_user.id, current_season, season_ranking)
        if ggl_row and ggl_row['participation_count'] else None,
        'rank_total': len(season_ranking),
        'points': ggl_row['total_points'] if ggl_row else None,
    }

    latest_bill_event = Event.query.join(Participation).filter(
        Participation.member_id == current_user.id,
        Participation.calculated_share_rappen.isnot(None),
        Participation.calculated_share_rappen > 0
    ).order_by(Event.datum.desc()).first()
    latest_bill_participation = None
    if latest_bill_event:
        latest_bill_participation = Participation.query.filter_by(
            member_id=current_user.id, event_id=latest_bill_event.id
        ).first()

    restaurant_due_event = (
        Event.apply_audience_filter(
            Event.query.filter(
                Event.organisator_id == current_user.id,
                Event.published == True,
                Event.datum >= today_start,
                Event.datum <= (today_start + timedelta(days=30)),
                ((Event.restaurant.is_(None)) | (Event.restaurant == ''))
            ),
            current_user,
        )
        .order_by(Event.datum.asc())
        .first()
    )

    merch_last_order = (
        MerchOrder.query.filter_by(member_id=current_user.id)
        .order_by(MerchOrder.created_at.desc())
        .first()
    )

    # Zu-/Absage fuer ein heutiges Event steht schon im Hero.
    rsvp_prompt_event = RetroCleanupService.get_upcoming_rsvp_prompt_event(current_user.id)
    if rsvp_prompt_event and rsvp_prompt_event in hero['today_events']:
        rsvp_prompt_event = None

    # Vereinsposten und private Erinnerungen bleiben getrennt.
    open_claims = AccountingService.get_open_claims_for_member(current_user)
    private_reminders = PrivateReminderService.rows(current_user)
    latest_bill_private_hidden = bool(latest_bill_event and PrivateReminderService.query(current_user).filter_by(
        event_id=latest_bill_event.id, private_reminder_hidden=True).first())
    reminder_undo = PrivateReminderService.undo_row(current_user, request.args.get('hidden_reminder', type=int))

    return render_template(
        'dashboard/index.html',
        **hero,
        next_event=next_event,
        ggl_info=ggl_info,
        latest_bill_event=latest_bill_event,
        latest_bill_participation=latest_bill_participation,
        rsvp_prompt_event=rsvp_prompt_event,
        rating_prompt_event=get_rating_prompt_event_for_member(current_user),
        restaurant_due_event=restaurant_due_event,
        merch_last_order=merch_last_order,
        open_claims=open_claims,
        open_claims_total_rappen=sum(c.open_rappen for c in open_claims),
        open_claims_recipient=_claims_recipient(open_claims) if open_claims else None,
        private_reminders=private_reminders,
        latest_bill_private_hidden=latest_bill_private_hidden,
        reminder_undo=reminder_undo,
    )
