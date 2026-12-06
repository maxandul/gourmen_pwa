from backend.routes.billbro_guard import before_billbro_finalization
from backend.services.area_permissions import AreaPermissionService
import json
from datetime import datetime, date, timedelta
import calendar
from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify, current_app, session, abort
from flask_login import login_required, current_user
from flask_wtf import FlaskForm
from wtforms import DateField, SelectField, StringField, SubmitField, IntegerField
from wtforms.validators import DataRequired, NumberRange
from sqlalchemy import or_, func, cast, String
from werkzeug.exceptions import HTTPException
from backend.extensions import db
from backend.forms.event_location import EventLocationForm
from backend.services.event_location import EventLocationService
from backend.services.year_planning import YearPlanningService
from backend.models.event import Event, EventType, EventAudience
from backend.models.participation import Participation, Esstyp
from backend.routes.billbro import BillBroForm
from backend.models.member import Member, Role
from backend.services.places import PlacesService, PlacesUnavailable
from backend.services.notifier import NotifierService
from backend.services.push_notifications import PushNotificationService
from backend.services.retro_cleanup import RetroCleanupService
from backend.services.rating_prompt import can_rate_event
from backend.services.ggl_rules import GGLService
from backend.services.monatsessen_stats import get_monatsessen_statistics
from backend.forms.rating import EventRatingForm

bp = Blueprint('events', __name__)

CLEANUP_RSVP_UNDO_SESSION_KEY = 'cleanup_rsvp_undo'

# Hamburg-Jubilaeumsreise (5 Jahre Verein, 29.-31.05.2026):
# Dashboard-Hero und Reise-Tool sind sichtbar bis zur Heimreise + Buffer.
# Nach diesem Zeitpunkt verschwindet der Eintrag automatisch und das Tool
# liefert 404, bis es entweder gepflegt oder entfernt wird.
HAMBURG2026_VISIBLE_UNTIL = datetime(2026, 6, 1, 6, 0)


def hamburg2026_is_visible(now: datetime | None = None) -> bool:
    return (now or datetime.now()) < HAMBURG2026_VISIBLE_UNTIL


def _archive_search_like_needle(term: str) -> str:
    """LIKE-Muster mit Escaping von % und _ (escape='\\')."""
    t = (
        term.strip()
        .lower()
        .replace("\\", "\\\\")
        .replace("%", "\\%")
        .replace("_", "\\_")
    )
    return f"%{t}%"


def _cleanup_rsvp_undo_available() -> bool:
    payload = session.get(CLEANUP_RSVP_UNDO_SESSION_KEY)
    return bool(
        payload
        and payload.get('after')
        and payload.get('member_id') == current_user.id
    )


def _get_visible_event_or_404(event_id: int) -> Event:
    """Load event; 403 if current user may not see board-only events."""
    event = Event.query.get_or_404(event_id)
    if not event.is_visible_to(current_user):
        abort(403)
    return event


def _can_send_participation_reminders(event: Event) -> bool:
    """Shared sender permission after the event visibility check."""
    return current_user.is_admin() or event.organisator_id == current_user.id


# Push Notification API Routes
@bp.route('/api/events/<int:event_id>/participation-stats', methods=['GET'])
@login_required
def get_participation_stats(event_id):
    """Get participation statistics for an event"""
    try:
        event = _get_visible_event_or_404(event_id)
        
        # Nur Organisator oder Admin kann Statistiken sehen
        if current_user.id != event.organisator_id and not current_user.is_admin():
            return jsonify({'error': 'Keine Berechtigung'}), 403
        
        stats = PushNotificationService.get_event_participation_stats(event_id)
        return jsonify(stats)
        
    except HTTPException:
        raise
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@bp.route('/api/events/<int:event_id>/send-reminders', methods=['POST'])
@login_required
def send_participation_reminders(event_id):
    """Send participation reminders to members who haven't responded"""
    try:
        event = _get_visible_event_or_404(event_id)
        
        # Nur Organisator oder Admin kann Erinnerungen senden
        if not _can_send_participation_reminders(event):
            return jsonify({'error': 'Keine Berechtigung'}), 403
        
        result = PushNotificationService.send_participation_reminder_to_members(event_id)
        
        if result['success']:
            return jsonify(result), 200
        else:
            return jsonify(result), 400
            
    except HTTPException:
        raise
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@bp.route('/api/events/<int:event_id>/send-organizer-reminder', methods=['POST'])
@login_required
def send_organizer_reminder(event_id):
    """Send reminder to event organizer"""
    try:
        event = _get_visible_event_or_404(event_id)
        
        # Nur Admin kann Organisator-Erinnerungen senden
        if not current_user.is_admin():
            return jsonify({'error': 'Keine Berechtigung'}), 403
        
        success = PushNotificationService.send_event_reminder_to_organizer(event_id)
        
        if success:
            return jsonify({'success': True, 'message': 'Erinnerung an Organisator gesendet'}), 200
        else:
            return jsonify({'success': False, 'message': 'Erinnerung konnte nicht gesendet werden'}), 400
            
    except HTTPException:
        raise
    except Exception as e:
        return jsonify({'error': str(e)}), 500

class EventForm(EventLocationForm):
    datum = DateField('Datum', validators=[DataRequired()])
    event_typ = SelectField('Event-Typ', choices=[
        (EventType.MONATSESSEN.value, 'Monatsessen'),
        (EventType.AUSFLUG.value, 'Ausflug'),
        (EventType.GENERALVERSAMMLUNG.value, 'Generalversammlung'),
        (EventType.VORSTANDSSITZUNG.value, 'Vorstandssitzung'),
        (EventType.ESSEN_BUCHHALTUNG.value, 'Essen (Buchhaltung)'),
    ], validators=[DataRequired()])
    audience = SelectField('Sichtbarkeit', choices=[
        (EventAudience.ALL.value, 'Alle Mitglieder'),
        (EventAudience.BOARD.value, 'Nur Vorstand'),
    ], validators=[DataRequired()], default=EventAudience.ALL.value)
    organisator_id = SelectField('Organisator', coerce=int, validators=[DataRequired()])
    
    submit = SubmitField('Speichern')

class YearPlanningForm(FlaskForm):
    year = IntegerField('Jahr', validators=[DataRequired(), NumberRange(min=2024, max=2030)])
    submit = SubmitField('Jahresplanung erstellen')

def get_second_friday_of_month(year, month):
    """Compatibility helper for the existing planning date API."""
    return YearPlanningService.second_friday(year, month)


def create_monthly_events(year):
    """Return missing events; the caller owns the transaction and commit."""
    return YearPlanningService.build(year)


@bp.route('/')
@login_required
def index():
    """Events main page with tabs"""
    tab_explicit = request.args.get('tab')
    if tab_explicit == 'overview':
        # Alter Tab entfernt — gleiche Infos wie Dashboard; Bookmarks weiterleiten
        params = request.args.to_dict(flat=True)
        params['tab'] = 'kommend'
        return redirect(url_for('events.index', **params))

    now = datetime.utcnow()
    archiv_search_q = ''

    # Heute-Snapshot: alle veroeffentlichten Events, die am heutigen Kalendertag stattfinden.
    # Bewusst ohne Filter (Jahr/Organisator), weil "Heute" der tagesaktuelle Eventslot ist
    # und nicht von der Filterleiste abhaengen soll.
    today_start = datetime.combine(now.date(), datetime.min.time())
    today_end = today_start + timedelta(days=1)
    today_events = (
        Event.apply_audience_filter(
            Event.query
            .filter(
                Event.published == True,
                Event.datum >= today_start,
                Event.datum < today_end,
            ),
            current_user,
        )
        .order_by(Event.datum.asc())
        .all()
    )

    # Default-Tab: am Event-Tag automatisch auf "heute" springen, sonst "kommend".
    # Expliziter ?tab=... in der URL hat immer Vorrang.
    if tab_explicit in ('heute','kommend','archiv','stats') and (tab_explicit!='heute' or today_events):
        tab = tab_explicit
    else:
        tab = 'heute' if today_events else 'kommend'

    context = {
        'active_tab': tab,
        'archiv_events': None,
        'today_events': today_events,
    }

    # Globale Filter (Jahr / Organisator) — alle Tabs, URL-Parameter identisch wie bisher
    filter_year = request.args.get('year', type=int)
    filter_organizer_id = request.args.get('organisator_id', type=int)

    years_query = (
        db.session.query(Event.season)
        .filter(Event.published == True)
    )
    years_query = Event.apply_audience_filter(years_query, current_user)
    years_query = years_query.distinct().order_by(Event.season.desc()).all()
    filter_years = [row[0] for row in years_query] if years_query else []
    filter_organizers = (
        Member.query.filter_by(is_active=True)
        .order_by(Member.nachname, Member.vorname)
        .all()
    )
    events_filter_args = {}
    if filter_year:
        events_filter_args['year'] = filter_year
    if filter_organizer_id:
        events_filter_args['organisator_id'] = filter_organizer_id
    events_filters_active = bool(filter_year or filter_organizer_id)
    selected_organizer_label = None
    if filter_organizer_id:
        org_member = db.session.get(Member, filter_organizer_id)
        if org_member:
            selected_organizer_label = org_member.display_name_with_spirit

    context.update(
        {
            'years': filter_years,
            'organizers': filter_organizers,
            'selected_year': filter_year,
            'selected_organizer_id': filter_organizer_id,
            'events_filter_args': events_filter_args,
            'events_filters_active': events_filters_active,
            'selected_organizer_label': selected_organizer_label,
            'events_tab_urls': {
                'heute': url_for(
                    'events.index', tab='heute', **events_filter_args, _anchor='gourmen-tabs'
                ),
                'kommend': url_for(
                    'events.index', tab='kommend', **events_filter_args, _anchor='gourmen-tabs'
                ),
                'archiv': url_for(
                    'events.index', tab='archiv', **events_filter_args, _anchor='gourmen-tabs'
                ),
                'stats': url_for(
                    'events.index', tab='stats', **events_filter_args, _anchor='gourmen-tabs'
                ),
            },
            'events_filter_reset_url': url_for('events.index', tab=tab, _anchor='gourmen-tabs'),
        }
    )

    def _apply_event_filters(query):
        if filter_year:
            query = query.filter(Event.season == filter_year)
        if filter_organizer_id:
            query = query.filter(Event.organisator_id == filter_organizer_id)
        return query

    # Tab-specific data
    if tab == 'kommend':
        upcoming_query = Event.query.filter(
            Event.published == True,
            Event.datum > now,
        )
        upcoming_query = Event.apply_audience_filter(upcoming_query, current_user)
        upcoming_query = _apply_event_filters(upcoming_query)
        context['events'] = upcoming_query.order_by(Event.datum.asc()).all()

    elif tab == 'archiv':
        # Past events with pagination (optional Volltext q über alle Seiten)
        page = request.args.get('page', 1, type=int)
        archiv_search_q = request.args.get('q', '').strip()

        query = Event.query.filter(
            Event.published == True,
            Event.datum < now,
        )
        query = Event.apply_audience_filter(query, current_user)
        query = _apply_event_filters(query)

        if archiv_search_q:
            needle = _archive_search_like_needle(archiv_search_q)
            query = query.join(Member, Event.organisator_id == Member.id).filter(
                or_(
                    func.lower(func.coalesce(Event.restaurant, '')).like(needle, escape='\\'),
                    func.lower(func.coalesce(Event.place_name, '')).like(needle, escape='\\'),
                    func.lower(func.coalesce(Member.vorname, '')).like(needle, escape='\\'),
                    func.lower(func.coalesce(Member.nachname, '')).like(needle, escape='\\'),
                    func.lower(
                        func.coalesce(Member.vorname, '')
                        + ' '
                        + func.coalesce(Member.nachname, '')
                    ).like(needle, escape='\\'),
                    func.lower(cast(Event.datum, String)).like(needle, escape='\\'),
                    func.lower(cast(Event.event_typ, String)).like(needle, escape='\\'),
                )
            )

        archiv_page = query.order_by(Event.datum.desc()).paginate(
            page=page, per_page=10, error_out=False
        )

        context['events'] = archiv_page
        context['archiv_events'] = archiv_page

    elif tab == 'stats':
        monatsessen_stats = get_monatsessen_statistics(
            now=now,
            season_year=filter_year,
            organizer_id=filter_organizer_id,
            current_member_id=current_user.id,
        )
        context['monatsessen_stats'] = monatsessen_stats

    archiv_filter_args = dict(events_filter_args)
    if archiv_search_q:
        archiv_filter_args['q'] = archiv_search_q
    context['archiv_search_q'] = archiv_search_q
    context['archiv_filter_args'] = archiv_filter_args

    context['can_create_event'] = AreaPermissionService.has_scope(current_user, 'travel_manage')
    return render_template('events/index.html', **context)

@bp.route('/year-planning')
@login_required
def year_planning():
    """Year planning interface"""
    if not current_user.is_admin():
        flash('Nur Admins können die Jahresplanung erstellen', 'error')
        return redirect(url_for('events.index'))
    
    form = YearPlanningForm()
    current_year = datetime.utcnow().year
    form.year.data = current_year + 1  # Default to next year
    
    return render_template('events/year_planning.html', form=form)

@bp.route('/year-planning', methods=['POST'])
@login_required
def create_year_planning():
    """Create events for the year"""
    if not current_user.is_admin():
        flash('Nur Admins können die Jahresplanung erstellen', 'error')
        return redirect(url_for('events.index'))
    
    form = YearPlanningForm()
    if form.validate_on_submit():
        year = form.year.data
        
        try:
            monthly_events = create_monthly_events(year)
            db.session.add_all(monthly_events)
            db.session.commit()
        except Exception:
            db.session.rollback()
            current_app.logger.error('Jahresplanung %s konnte nicht gespeichert werden', year)
            flash('Die Jahresplanung konnte nicht gespeichert werden. Bitte erneut versuchen.', 'error')
            return render_template('events/year_planning.html', form=form)

        if monthly_events:
            flash(f'Jahresplanung {year} erfolgreich erstellt: {len(monthly_events)} Monatsessen geplant', 'success')
        else:
            flash(f'Keine neuen Events erstellt - Jahresplanung {year} bereits vorhanden', 'info')

        return redirect(url_for('events.index'))
    
    return render_template('events/year_planning.html', form=form)

@bp.route('/archive')
@login_required
def archive():
    """Redirect to archive tab"""
    return redirect(url_for('events.index', tab='archiv', **request.args))


# ============================================================
# Hamburg 2026 Jubilaeumsreise (zeitlich begrenzt, siehe HAMBURG2026_VISIBLE_UNTIL)
# ============================================================

@bp.route('/hamburg2026')
@login_required
def hamburg2026():
    """Standalone Reise-Tool fuer das Jubilaeumswochenende Hamburg 29.-31.05.2026.

    Single-File-Template, das ohne base.html-Wrapper rendert (eigener Theme-Toggle
    und eigenes Layout). Sichtbar bis HAMBURG2026_VISIBLE_UNTIL, danach 404.
    """
    if not hamburg2026_is_visible():
        abort(404)
    return render_template('events/hamburg2026.html')

@bp.route('/cleanup')
@login_required
def cleanup():
    """Nur vergangene Events: fehlende Zu-/Absage und/oder Bewertung; Reihenfolge jüngstes zuerst; Navigation per ?i=."""
    return _render_cleanup()


def _render_cleanup(rating_form=None, rating_event=None, rating_next=None):
    """Shared GET/error rendering; a rejected rating stays on its event."""
    cleanup_state = RetroCleanupService.get_cleanup_state(current_user.id)
    progress = cleanup_state['progress']
    open_events = cleanup_state['open_events']
    focus = request.args.get('focus')

    if rating_event is not None and not any(e.id == rating_event.id for e in open_events):
        return _render_event_detail(rating_event, rating_form, rating_next=rating_next)

    if not open_events:
        return render_template(
            'events/cleanup.html',
            no_events=True,
            progress=progress,
            cleanup_rsvp_undo_available=_cleanup_rsvp_undo_available()
        )

    raw_i = request.args.get('i', default=0, type=int)
    if raw_i is None:
        raw_i = 0
    target_id = rating_event.id if rating_event is not None else request.args.get('event_id', type=int)
    idx = next((i for i, e in enumerate(open_events) if e.id == target_id),
               max(0, min(raw_i, len(open_events) - 1)))
    event = open_events[idx]
    participation = cleanup_state['participations'].get(event.id)
    has_rating = event.id in cleanup_state['rated_event_ids']

    can_rate = (
        can_rate_event(event, current_user.id, participation)
        and not has_rating
    )
    rating_form = rating_form if rating_form is not None else EventRatingForm(formdata=None)

    return render_template(
        'events/cleanup.html',
        rating_next=rating_next,
        event=event,
        participation=participation,
        has_rating=has_rating,
        can_rate=can_rate,
        form=rating_form,
        progress=progress,
        focus=focus,
        cleanup_idx=idx,
        cleanup_open_count=len(open_events),
        cleanup_rsvp_undo_available=_cleanup_rsvp_undo_available()
    )


@bp.route('/cleanup/undo-rsvp', methods=['POST'])
@login_required
def cleanup_undo_rsvp():
    """Stellt die Teilnahme-Zeile vor der letzten Zu-/Absage in der Bereinigung wieder her."""
    from backend.services.cleanup_participation import CleanupParticipationService, CleanupConflict, CleanupFailure
    payload = session.get(CLEANUP_RSVP_UNDO_SESSION_KEY)
    try:
        event_id = CleanupParticipationService.undo(payload, current_user)
    except CleanupConflict as exc:
        session.pop(CLEANUP_RSVP_UNDO_SESSION_KEY, None)
        flash(str(exc), 'error')
        return redirect(url_for('events.cleanup'))
    except CleanupFailure as exc:
        flash(str(exc), 'error')
        return redirect(url_for('events.cleanup'))
    session.pop(CLEANUP_RSVP_UNDO_SESSION_KEY, None)

    flash('Die letzte Zu-/Absage wurde rückgängig gemacht.', 'success')
    open_events = RetroCleanupService.list_open_cleanup_events(current_user.id)
    ids = [e.id for e in open_events]
    i = ids.index(event_id) if event_id in ids else 0
    return redirect(url_for('events.cleanup', i=i))


@bp.route('/<int:event_id>/cleanup/rsvp', methods=['POST'])
@login_required
def cleanup_rsvp(event_id):
    """Setzt Teilnahme explizit im Datenbereinigungs-Flow."""
    status = request.form.get('status')
    if status not in ('yes', 'no'):
        flash('Ungültige Auswahl.', 'error')
        return redirect(url_for('events.cleanup'))

    event = _get_visible_event_or_404(event_id)

    if not RetroCleanupService.allows_cleanup_rsvp(event):
        flash('Dieses Event gehört nicht zur Datenbereinigung.', 'error')
        return redirect(url_for('events.cleanup'))

    from backend.services.cleanup_participation import CleanupParticipationService, CleanupConflict, CleanupFailure
    try:
        payload = CleanupParticipationService.apply(event_id, current_user, status)
    except (CleanupConflict, CleanupFailure) as exc:
        flash(str(exc), 'error')
        return redirect(url_for('events.cleanup'))
    session[CLEANUP_RSVP_UNDO_SESSION_KEY] = payload
    session.modified = True

    focus = (
        'rating'
        if (status == 'yes' and event.allow_ratings)
        else None
    )
    return redirect(url_for('events.cleanup', event_id=event_id, focus=focus))

@bp.route('/<int:event_id>/ratings/enable', methods=['POST'])
@login_required
def enable_event_ratings(event_id):
    """Erlaubt Bewertungen für ein Event."""
    event = _get_visible_event_or_404(event_id)

    if not AreaPermissionService.can_manage_event(current_user, event):
        flash('Keine Berechtigung.', 'error')
        return redirect(url_for('events.detail', event_id=event_id))

    event.allow_ratings = True
    db.session.commit()
    flash('Bewertungen für dieses Event wurden zugelassen.', 'success')
    return redirect(url_for('events.detail', event_id=event_id))

@bp.route('/<int:event_id>/ratings/disable', methods=['POST'])
@login_required
def disable_event_ratings(event_id):
    """Verhindert Bewertungen für ein Event."""
    event = _get_visible_event_or_404(event_id)

    if not AreaPermissionService.can_manage_event(current_user, event):
        flash('Keine Berechtigung.', 'error')
        return redirect(url_for('events.detail', event_id=event_id))

    event.allow_ratings = False
    db.session.commit()
    flash('Bewertungen für dieses Event wurden deaktiviert.', 'success')
    return redirect(url_for('events.detail', event_id=event_id))

@bp.route('/<int:event_id>')
@login_required
def detail(event_id):
    """Event detail"""
    event = _get_visible_event_or_404(event_id)
    return _render_event_detail(event)


def _render_event_detail(event, rating_form=None, rating_edit=False, rating_next=None):
    """Reuse the original page context with a bound rating form on failure."""
    event_id = event.id
    active_tab = 'ratings' if rating_form is not None else request.args.get('tab', 'info')
    if active_tab not in ('info','billbro','ratings') or (not event.allow_ratings and active_tab == 'ratings'):
        active_tab = 'info'
    
    # Get user's participation
    participation = Participation.query.filter_by(
        member_id=current_user.id,
        event_id=event_id
    ).first()
    
    # Get all participations for this event
    participations = Participation.query.filter_by(event_id=event_id).all()
    
    # RSVP-Übersicht: bei board-only nur Vorstandsmitglieder
    all_members = (
        event.eligible_members_query()
        .order_by(Member.nachname, Member.vorname)
        .all()
    )

    is_organizer = AreaPermissionService.can_manage_event(current_user, event)
    billbro_form = None
    if (participation and participation.billbro_attending) or is_organizer:
        billbro_form = BillBroForm()

    ratings = event.get_ratings()
    ratings_sorted = sorted(ratings, key=lambda r: r.created_at or datetime.min, reverse=True)
    user_rating = next((r for r in ratings_sorted if r.participant_id == current_user.id), None)
    average_ratings = event.get_average_ratings()
    # F8: past event and actual attendance, independent of organizer/RSVP.
    can_rate = can_rate_event(event, current_user.id, participation)
    rating_edit_mode = (rating_edit or request.args.get('edit_rating') == '1') if (user_rating and can_rate) else False
    rating_form = rating_form if rating_form is not None else EventRatingForm(formdata=None, obj=user_rating)

    # Navigation: vorheriges/nächstes Event (stabile Sortierung: datum, id)
    prev_event = (
        Event.apply_audience_filter(
            Event.query.filter(
                Event.published == True,
                db.or_(
                    Event.datum < event.datum,
                    db.and_(Event.datum == event.datum, Event.id < event.id),
                ),
            ),
            current_user,
        )
        .order_by(Event.datum.desc(), Event.id.desc())
        .first()
    )
    next_event = (
        Event.apply_audience_filter(
            Event.query.filter(
                Event.published == True,
                db.or_(
                    Event.datum > event.datum,
                    db.and_(Event.datum == event.datum, Event.id > event.id),
                ),
            ),
            current_user,
        )
        .order_by(Event.datum.asc(), Event.id.asc())
        .first()
    )
    
    from backend.models.accounting import MemberClaim
    from backend.services.private_reminders import PrivateReminderService
    private_reminders = PrivateReminderService.rows(current_user,include_hidden=True,event_id=event_id)
    has_own_billbro_claim = MemberClaim.query.filter_by(event_id=event_id,member_id=current_user.id,creditor_member_id=None).first() is not None
    return render_template('events/detail.html', 
                         has_own_billbro_claim=has_own_billbro_claim,
                         private_reminders=private_reminders,
                         can_read_billbro_drafts=AreaPermissionService.has_scope(current_user, 'accounting_read'),
                         is_organizer=is_organizer,
                         event=event, 
                         participation=participation,
                         participations=participations,
                         all_members=all_members,
                         active_tab=active_tab,
                         form=billbro_form,
                         average_ratings=average_ratings,
                         user_rating=user_rating,
                         event_ratings=ratings_sorted,
                         can_rate=can_rate,
                         rating_edit_mode=rating_edit_mode,
                         rating_form=rating_form,
                         rating_next=rating_next,
                         prev_event=prev_event,
                         next_event=next_event)


@bp.route('/<int:event_id>/billbro-sync', methods=['GET'])
@login_required
def billbro_sync(event_id):
    """Kompakter BillBro-Zustand für Polling im Event-Detail (Tab BillBro)."""
    event = _get_visible_event_or_404(event_id)
    participation = Participation.query.filter_by(
        member_id=current_user.id,
        event_id=event_id,
    ).first()
    is_organizer = AreaPermissionService.can_manage_event(current_user, event)
    can_access = (participation and participation.billbro_attending) or is_organizer
    if not can_access:
        return jsonify({'error': 'forbidden'}), 403

    attending = sum(1 for p in event.participations if p.billbro_attending)
    if event.supports_ggl:
        ready = sum(
            1
            for p in event.participations
            if p.billbro_attending and p.guess_bill_amount_rappen is not None
        )
    else:
        ready = sum(
            1
            for p in event.participations
            if p.billbro_attending and p.esstyp is not None
        )
    resp = jsonify(
        billbro_closed=event.billbro_closed,
        rechnungsbetrag_rappen=event.rechnungsbetrag_rappen,
        gesamtbetrag_rappen=event.gesamtbetrag_rappen,
        trinkgeld_rappen=event.trinkgeld_rappen,
        attending=attending,
        guesses=ready,
        esstyp_ready=ready,
        supports_ggl=event.supports_ggl,
        rounding_rule=event.rounding_rule,
        own_share_rappen=next((event.billbro_stored_share(p) for p in event.participations
                              if p.member_id == current_user.id and p.billbro_attending), None),
        betrag_sparsam_rappen=event.betrag_sparsam_rappen,
        betrag_normal_rappen=event.betrag_normal_rappen,
        betrag_allin_rappen=event.betrag_allin_rappen,
    )
    resp.headers['Cache-Control'] = 'no-store'
    return resp


@bp.route('/<int:event_id>/edit', methods=['GET', 'POST'])
@login_required
def edit(event_id):
    """Edit event"""
    event = _get_visible_event_or_404(event_id)
    
    # Check permissions
    if not AreaPermissionService.can_manage_event(current_user, event):
        flash('Keine Berechtigung zum Bearbeiten dieses Events', 'error')
        return redirect(url_for('events.detail', event_id=event_id))
    
    form = EventForm(obj=event)
    if not current_user.is_admin() and event.event_typ == EventType.AUSFLUG and AreaPermissionService.has_scope(current_user, 'travel_manage'):
        form.event_typ.choices = [('AUSFLUG', 'Ausflug')]
        if request.method == 'GET':
            form.event_typ.data = 'AUSFLUG'

    kuechen_suggestions = Event.suggested_kueche_labels()
    
    # Load organizer choices
    active_members = Member.query.filter_by(is_active=True).order_by(Member.nachname, Member.vorname).all()
    form.organisator_id.choices = [(m.id, m.display_name) for m in active_members]
    if request.method == 'GET' and event.audience:
        form.audience.data = event.audience_value
    
    if form.validate_on_submit():
        try:
            from backend.services.calendar_feed import CalendarFeedService

            before_cal = CalendarFeedService.calendar_relevant_state(event)

            old_organizer_id = event.organisator_id
            new_organizer_id = form.organisator_id.data
            
            event.datum = datetime.combine(form.datum.data, event.datum.time())
            event.event_typ = EventType(form.event_typ.data)
            event.audience = Event.resolve_audience_for_type(
                event.event_typ, form.audience.data
            )
            event.organisator_id = new_organizer_id
            event.season = event.datum.year
            
            EventLocationService.apply(event, form.validated_location)

            # Organizational responsibility does not imply an attendance change.
            # Preserve both members' participation, guesses and financial history.

            after_cal = CalendarFeedService.calendar_relevant_state(event)
            CalendarFeedService.bump_sequence_if_changed(event, before_cal, after_cal)
            db.session.commit()
            
            # Log organizer change if it happened
            if old_organizer_id != new_organizer_id:
                from backend.services.security import SecurityService, AuditAction
                old_organizer = Member.query.get(old_organizer_id)
                new_organizer = Member.query.get(new_organizer_id)
                SecurityService.log_audit_event(
                    AuditAction.EVENT_ORGANIZER_CHANGED, 'event', event.id,
                    extra_data={
                        'old_organizer_id': old_organizer_id,
                        'new_organizer_id': new_organizer_id,
                        'old_organizer_name': old_organizer.display_name if old_organizer else 'Unbekannt',
                        'new_organizer_name': new_organizer.display_name if new_organizer else 'Unbekannt'
                    }
                )
                flash(f'Event erfolgreich bearbeitet. Organisator geändert: {old_organizer.display_name if old_organizer else "Unbekannt"} → {new_organizer.display_name if new_organizer else "Unbekannt"}. Bestehende Zu- und Absagen bleiben unverändert; fehlende Teilnahme bitte separat angeben.', 'success')
            else:
                flash('Event erfolgreich bearbeitet', 'success')
            
            return redirect(url_for('events.detail', event_id=event_id))
            
        except Exception as e:
            db.session.rollback()
            current_app.logger.error(f'Error updating event {event_id}: {str(e)}')
            flash(f'Fehler beim Speichern des Events: {str(e)}', 'error')
            return render_template(
                'events/edit.html',
                form=form,
                event=event,
                kuechen_suggestions=kuechen_suggestions,
            )
    
    return render_template(
        'events/edit.html',
        form=form,
        event=event,
        kuechen_suggestions=kuechen_suggestions,
    )

@bp.route('/<int:event_id>/delete', methods=['POST'])
@login_required
def delete(event_id):
    """Delete event"""
    event = _get_visible_event_or_404(event_id)
    
    # Check permissions - only admins can delete events
    if not current_user.is_admin():
        flash('Nur Administratoren können Events löschen', 'error')
        return redirect(url_for('events.detail', event_id=event_id))
    
    # Check if event is in the past
    if event.datum.date() < datetime.utcnow().date():
        flash('Vergangene Events können nicht gelöscht werden', 'error')
        return redirect(url_for('events.detail', event_id=event_id))
    
    from backend.services.event_deletion import EventDeletionService, EventDeletionError
    try:
        EventDeletionService.delete(event_id, current_user)
    except EventDeletionError as exc:
        flash(str(exc), 'error')
        return redirect(url_for('events.detail', event_id=event_id))

    flash('Event erfolgreich gelöscht', 'success')
    return redirect(url_for('events.index'))

@bp.route('/<int:event_id>/rsvp', methods=['POST'])
@login_required
@before_billbro_finalization
def rsvp(event_id):
    """Set the explicit RSVP choice; replaying the same answer is a no-op."""
    event = _get_visible_event_or_404(event_id)
    values = request.form.getlist('teilnahme')
    if len(values) != 1 or values[0] not in ('true', 'false'):
        message = 'Bitte wähle eine gültige Zu- oder Absage.'
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return jsonify(success=False, error=message), 400
        abort(400, description=message)
    desired = values[0] == 'true'
    participation = Participation.query.filter_by(
        member_id=current_user.id, event_id=event_id
    ).first()
    changed = (participation is None or participation.teilnahme is not desired
               or participation.responded_at is None)
    if changed:
        try:
            if participation is None:
                participation = Participation(member_id=current_user.id, event_id=event_id)
                db.session.add(participation)
            participation.teilnahme = desired
            participation.responded_at = datetime.utcnow()
            if event.supports_ggl and event.rechnungsbetrag_rappen is not None:
                GGLService.refresh_event_points(event)
            db.session.commit()
        except Exception:
            db.session.rollback()
            raise

        from backend.services.security import SecurityService, AuditAction
        SecurityService.log_audit_event(
            AuditAction.RSVP_UPDATE, 'participation', participation.id,
            extra_data={'event_id': event_id, 'action': 'set', 'teilnahme': desired},
        )

    message = 'Teilnahme bestätigt' if participation.teilnahme else 'Teilnahme abgesagt'
    
    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        return jsonify({
            'success': True,
            'teilnahme': participation.teilnahme,
            'message': message
        })
    
    flash(message, 'success')
    
    # Prüfe, ob der Request vom Dashboard kommt (Referer-Header)
    referer = request.headers.get('Referer', '')
    if 'dashboard' in referer:
        return redirect(url_for('dashboard.index'))
    else:
        return redirect(url_for('events.detail', event_id=event_id))

@bp.route('/<int:event_id>/send_rsvp_reminder', methods=['POST'])
@login_required
def send_rsvp_reminder(event_id):
    """Send RSVP reminder via Push Notifications to members who haven't responded yet"""
    event = _get_visible_event_or_404(event_id)
    
    # Check if user is organizer or admin
    if not _can_send_participation_reminders(event):
        flash('Nur der Organisator oder ein Admin kann Erinnerungen senden', 'error')
        return redirect(url_for('events.detail', event_id=event_id))
    
    # Use PushNotificationService to send reminders
    from backend.services.push_notifications import PushNotificationService
    result = PushNotificationService.send_participation_reminder_to_members(event_id)
    
    # Log audit event
    from backend.services.security import SecurityService, AuditAction
    SecurityService.log_audit_event(
        AuditAction.EVENT_SEND_REMINDER, 'event', event.id,
        extra_data={
            'event_id': event_id,
            'result': result
        }
    )
    
    if result.get('success'):
        category = 'warning' if result.get('failed_count', 0) else ('success' if result.get('sent_count', 0) else 'info')
        flash(result.get('message', 'Versand verarbeitet.'), category)
    else:
        flash(f'Fehler: {result.get("message", "Unbekannter Fehler")}', 'warning')
    
    return redirect(url_for('events.detail', event_id=event_id))

@bp.route('/places/autocomplete')
@login_required
def places_autocomplete():
    """Google Places autocomplete API endpoint"""
    query = request.args.get('query', '').strip()
    session_token = request.args.get('session_token')
    
    current_app.logger.info('Places autocomplete endpoint called')
    
    if not query:
        current_app.logger.info("Empty query, returning empty results")
        return jsonify([])
    
    try:
        predictions = PlacesService.autocomplete(query, session_token, raise_on_error=True)
    except PlacesUnavailable as error:
        return jsonify({'error': error.code}), 504 if error.code == 'places_timeout' else 503
    current_app.logger.info(f"Returning {len(predictions)} predictions")
    return jsonify(predictions)

@bp.route('/places/details')
@login_required
def places_details():
    """Google Places details API endpoint"""
    place_id = request.args.get('place_id')
    session_token = request.args.get('session_token')
    
    if not place_id:
        return jsonify({'error': 'Place ID is required'}), 400
    
    try:
        details = PlacesService.get_place_details(place_id, session_token, raise_on_error=True)
    except PlacesUnavailable as error:
        return jsonify({'error': error.code}), 504 if error.code == 'places_timeout' else 503
    if not details:
        return jsonify({'error': 'Place not found'}), 404
    
    return jsonify(details)

@bp.route('/places/config')
@login_required
def places_config():
    """Return Google Maps API configuration for frontend"""
    api_key = current_app.config.get('GOOGLE_MAPS_API_KEY_FRONTEND')
    enabled = bool(api_key)
    
    current_app.logger.info(f"Places config endpoint called")
    current_app.logger.info(f"Frontend API key present: {bool(api_key)}")
    current_app.logger.info(f"Places enabled: {enabled}")
    
    return jsonify({
        'api_key': api_key,
        'enabled': enabled
    })

@bp.route('/stats')
@login_required
def stats():
    """Redirect to stats tab"""
    return redirect(url_for('events.index', tab='stats'))

# Import here to avoid circular imports
from datetime import datetime
