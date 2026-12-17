from backend.routes.billbro_guard import before_billbro_finalization
from backend.services.area_permissions import AreaPermissionService
import json
from datetime import datetime, date, timedelta
from dateutil.relativedelta import relativedelta
import calendar
from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify, current_app, session, abort
from flask_login import login_required, current_user
from flask_wtf import FlaskForm
from wtforms import DateField, SelectField, StringField, SubmitField, IntegerField
from wtforms.validators import DataRequired, NumberRange
from sqlalchemy import or_, func, cast, String
from werkzeug.exceptions import HTTPException
from backend.extensions import db
from backend.models.event import Event, EventType, EventAudience
from backend.models.participation import Participation, Esstyp
from backend.routes.billbro import BillBroForm, guess_locked
from backend.models.member import Member, Role
from backend.services.places import PlacesService
from backend.services.notifier import NotifierService
from backend.services.push_notifications import PushNotificationService
from backend.services.retro_cleanup import RetroCleanupService
from backend.services.monatsessen_stats import get_monatsessen_statistics
from backend.forms.rating import EventRatingForm
from backend.forms.event import EventForm, apply_event_form
from backend.services.event_organizer import EventOrganizerService, ORGANIZER_DECLINE_MESSAGE

bp = Blueprint('events', __name__)

CLEANUP_RSVP_UNDO_SESSION_KEY = 'cleanup_rsvp_undo'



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

def get_second_friday_of_month(year, month):
    """Calculate second Friday of the month"""
    # Find first day of month
    first_day = date(year, month, 1)
    
    # Find first Friday (weekday() returns 0-6, where 4 is Friday)
    days_to_friday = (4 - first_day.weekday()) % 7
    first_friday = first_day + relativedelta(days=days_to_friday)
    
    # Second Friday is one week later
    second_friday = first_friday + relativedelta(days=7)
    
    return second_friday

MONTH_NAMES = ['Januar', 'Februar', 'März', 'April', 'Mai', 'Juni', 'Juli',
               'August', 'September', 'Oktober', 'November', 'Dezember']


def plan_monthly_events(year):
    """Vorschau Jahresplanung (UX-2, F12): je Monat der zweite Freitag.

    Bestehende Monatsessen werden nach Tag erkannt, nicht nach Zeitpunkt (A-034).
    Organisation rotiert wie bisher durch die aktiven Mitglieder.
    """
    active_members = Member.query.filter_by(is_active=True).order_by(Member.id).all()
    rows = []
    organizer_index = 0
    for month in range(1, 13):
        day = get_second_friday_of_month(year, month)
        start = datetime.combine(day, datetime.min.time())
        existing = Event.query.filter(
            Event.event_typ == EventType.MONATSESSEN,
            Event.datum >= start,
            Event.datum < start + timedelta(days=1),
        ).first()
        organizer = None
        if not existing and active_members:
            organizer = active_members[organizer_index % len(active_members)]
            organizer_index += 1
        rows.append(dict(month=month, month_name=MONTH_NAMES[month - 1], day=day,
                         existing=existing, organizer=organizer))
    return rows, active_members


def _planning_years():
    current = datetime.utcnow().year
    return list(range(current, current + 3))


EVENT_TYPE_FILTER_CHOICES = [
    (EventType.MONATSESSEN.value, 'Monatsessen'),
    (EventType.AUSFLUG.value, 'Ausflug'),
    (EventType.GENERALVERSAMMLUNG.value, 'Generalversammlung'),
    (EventType.VORSTANDSSITZUNG.value, 'Vorstandssitzung'),
    (EventType.ESSEN_BUCHHALTUNG.value, 'Essen (Buchhaltung)'),
]
EVENTS_TABS = ('kommend', 'archiv', 'stats')


def _today_bounds(now: datetime) -> tuple[datetime, datetime]:
    """Ein Termin gilt als Tag (UX-2 F5): heute = ganzer Kalendertag."""
    start = datetime.combine(now.date(), datetime.min.time())
    return start, start + timedelta(days=1)


@bp.route('/')
@login_required
def index():
    """Events: Hero am Eventtag, Tabs Kommend / Archiv / Statistik (UX-2)."""
    tab = request.args.get('tab') or 'kommend'
    if tab not in EVENTS_TABS:
        # Alte Tabs «heute» und «overview»: Bookmarks auf Kommend umleiten
        params = request.args.to_dict(flat=True)
        params['tab'] = 'kommend'
        return redirect(url_for('events.index', **params))

    now = datetime.utcnow()
    today_start, today_end = _today_bounds(now)

    # Hero: alle sichtbaren Events von heute, unabhaengig von Tab und Filtern
    today_events = (
        Event.apply_audience_filter(
            Event.query.filter(
                Event.published == True,
                Event.datum >= today_start,
                Event.datum < today_end,
            ),
            current_user,
        )
        .order_by(Event.datum.asc())
        .all()
    )

    context = {
        'active_tab': tab,
        'today_events': today_events,
        'billbro_started_ids': {e.id for e in today_events if billbro_started(e)},
        'can_create_event': AreaPermissionService.has_scope(current_user, 'travel_manage'),
        'event_type_choices': EVENT_TYPE_FILTER_CHOICES,
    }

    years_query = Event.apply_audience_filter(
        db.session.query(Event.season).filter(Event.published == True), current_user
    )
    context['years'] = [row[0] for row in years_query.distinct().order_by(Event.season.desc()).all()]
    context['organizers'] = (
        Member.query.filter_by(is_active=True).order_by(Member.vorname, Member.nachname).all()
    )

    if tab == 'kommend':
        upcoming_query = Event.apply_audience_filter(
            Event.query.filter(Event.published == True, Event.datum >= today_start),
            current_user,
        )
        context['events'] = upcoming_query.order_by(Event.datum.asc()).all()

    elif tab == 'archiv':
        page = request.args.get('page', 1, type=int)
        search_q = request.args.get('q', '').strip()
        filter_year = request.args.get('year', type=int)
        filter_organizer_id = request.args.get('organisator_id', type=int)
        filter_type = request.args.get('typ', '').strip()
        valid_types = {value for value, _ in EVENT_TYPE_FILTER_CHOICES}
        if filter_type not in valid_types:
            filter_type = ''

        query = Event.apply_audience_filter(
            Event.query.filter(Event.published == True, Event.datum < today_start),
            current_user,
        )
        if filter_year:
            query = query.filter(Event.season == filter_year)
        if filter_organizer_id:
            query = query.filter(Event.organisator_id == filter_organizer_id)
        if filter_type:
            query = query.filter(Event.event_typ == EventType(filter_type))
        if search_q:
            needle = _archive_search_like_needle(search_q)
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

        archive_page = query.order_by(Event.datum.desc()).paginate(
            page=page, per_page=10, error_out=False
        )
        filter_args = {}
        if search_q:
            filter_args['q'] = search_q
        if filter_year:
            filter_args['year'] = filter_year
        if filter_organizer_id:
            filter_args['organisator_id'] = filter_organizer_id
        if filter_type:
            filter_args['typ'] = filter_type

        active_chips = []
        if search_q:
            active_chips.append((f'Suche: {search_q}', 'q'))
        if filter_year:
            active_chips.append((str(filter_year), 'year'))
        if filter_organizer_id:
            org = db.session.get(Member, filter_organizer_id)
            if org:
                active_chips.append((org.display_spirit_rufname, 'organisator_id'))
        if filter_type:
            active_chips.append((dict(EVENT_TYPE_FILTER_CHOICES)[filter_type], 'typ'))
        context.update(
            archive_page=archive_page,
            search_q=search_q,
            selected_year=filter_year,
            selected_organizer_id=filter_organizer_id,
            selected_type=filter_type,
            filter_args=filter_args,
            active_filter_chips=[
                (label, url_for('events.index', tab='archiv',
                                **{k: v for k, v in filter_args.items() if k != key}))
                for label, key in active_chips
            ],
            panel_filter_count=len([c for c in active_chips if c[1] != 'q']),
        )

    elif tab == 'stats':
        year_raw = request.args.get('year', '')
        if year_raw == 'alle':
            stats_year = None
        else:
            try:
                stats_year = int(year_raw) if year_raw else now.year
            except ValueError:
                stats_year = now.year
        stats_organizer_id = request.args.get('organisator_id', type=int)
        context.update(
            stats_year=stats_year,
            stats_organizer_id=stats_organizer_id,
            monatsessen_stats=get_monatsessen_statistics(
                now=now,
                season_year=stats_year,
                organizer_id=stats_organizer_id,
                current_member_id=current_user.id,
            ),
        )

    return render_template('events/index.html', **context)

@bp.route('/year-planning')
@login_required
def year_planning():
    """Jahresplanung: Jahr waehlen, dann Vorschau mit aenderbarer Organisation."""
    if not current_user.is_admin():
        abort(403)
    years = _planning_years()
    year = request.args.get('year', type=int)
    if year is None:
        return render_template('events/year_planning.html', years=years, year=years[0] + 1, rows=None)
    if year not in years:
        flash(f'Bitte ein Jahr zwischen {years[0]} und {years[-1]} wählen.', 'error')
        return redirect(url_for('events.year_planning'))
    rows, members = plan_monthly_events(year)
    return render_template('events/year_planning.html', years=years, year=year, rows=rows, members=members)


@bp.route('/year-planning', methods=['POST'])
@login_required
def create_year_planning():
    """Neue Monatsessen aus der Vorschau anlegen; bestehende Tage bleiben unberuehrt."""
    if not current_user.is_admin():
        abort(403)
    year = request.form.get('year', type=int)
    if year not in _planning_years():
        flash('Ungültiges Jahr.', 'error')
        return redirect(url_for('events.year_planning'))
    rows, members = plan_monthly_events(year)
    active_ids = {m.id for m in members}
    created = 0
    for row in rows:
        if row['existing'] or row['organizer'] is None:
            continue
        chosen = request.form.get(f"organisator_{row['month']}", type=int)
        organizer_id = chosen if chosen in active_ids else row['organizer'].id
        event = Event(
            datum=datetime.combine(row['day'], datetime.max.time().replace(microsecond=0)),
            event_typ=EventType.MONATSESSEN,
            organisator_id=organizer_id,
            season=year,
            published=True,
        )
        db.session.add(event)
        # Wer organisiert, ist dabei: die Zusage steht von Anfang an.
        EventOrganizerService.ensure_attending(event)
        created += 1
    if not created:
        flash(f'Für {year} sind alle Monatsessen bereits angelegt.', 'info')
        return redirect(url_for('events.index', tab='kommend'))
    db.session.commit()
    flash(f'{created} Monatsessen für {year} angelegt.', 'success')
    return redirect(url_for('events.index', tab='kommend'))


@bp.route('/archive')
@login_required
def archive():
    """Redirect to archive tab"""
    return redirect(url_for('events.index', tab='archiv', **request.args))



CLEANUP_SKIPPED_SESSION_KEY = 'cleanup_skipped'


@bp.route('/cleanup')
@login_required
def cleanup():
    """Bereinigung als Warteschlange (UX-2): nur vergangene Events mit fehlender
    Teilnahme oder Bewertung, juengstes zuerst. Navigation ueber die Event-ID
    (?event=), Ueberspringen merkt sich die Sitzung (?skip=), nicht die Datenbank."""
    open_events = RetroCleanupService.list_open_cleanup_events(current_user.id)
    open_ids = [e.id for e in open_events]
    skipped = [i for i in session.get(CLEANUP_SKIPPED_SESSION_KEY, []) if i in open_ids]

    skip_id = request.args.get('skip', type=int)
    if skip_id in open_ids:
        if skip_id not in skipped:
            skipped.append(skip_id)
        session[CLEANUP_SKIPPED_SESSION_KEY] = skipped
        remaining = [i for i in open_ids if i not in skipped]
        position = open_ids.index(skip_id)
        following = [i for i in open_ids[position + 1:] if i not in skipped] or remaining
        if following:
            return redirect(url_for('events.cleanup', event=following[0]))
        return redirect(url_for('events.cleanup'))
    if request.args.get('nochmals') == '1':
        skipped = []
    session[CLEANUP_SKIPPED_SESSION_KEY] = skipped

    progress = RetroCleanupService.get_progress(current_user.id)
    common = dict(
        progress=progress,
        skipped_count=len(skipped),
        cleanup_rsvp_undo_available=_cleanup_rsvp_undo_available(),
    )
    if not open_events:
        return render_template('events/cleanup.html', no_events=True, **common)

    requested = request.args.get('event', type=int)
    if requested in open_ids:
        event_id = requested
    else:
        remaining = [i for i in open_ids if i not in skipped]
        if not remaining:
            # Durchgang beendet, nur noch uebersprungene offen
            return render_template('events/cleanup.html', no_events=False, pass_done=True,
                                   open_count=len(open_ids), **common)
        event_id = remaining[0]
    idx = open_ids.index(event_id)
    event = open_events[idx]
    participation = Participation.query.filter_by(member_id=current_user.id, event_id=event.id).first()
    has_rating = RetroCleanupService._has_rating(event.id, current_user.id)
    can_rate = (
        event.allow_ratings
        and ((participation and participation.billbro_attending) or event.organisator_id == current_user.id)
        and not has_rating
    )
    return render_template(
        'events/cleanup.html',
        event=event,
        participation=participation,
        has_rating=has_rating,
        can_rate=can_rate,
        cleanup_idx=idx,
        cleanup_open_count=len(open_ids),
        prev_event_id=open_ids[idx - 1] if idx > 0 else None,
        is_skipped=event.id in skipped,
        **common,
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
    return redirect(url_for('events.cleanup', event=event_id) if event_id in ids else url_for('events.cleanup'))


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

    # A-028: nach «War dabei» auf demselben Event bleiben (Bewertung folgt dort).
    return redirect(url_for('events.cleanup', event=event_id))

DETAIL_TABS = ('info', 'billbro', 'ratings')


def billbro_phase(event) -> int:
    """BillBro-Schritt aus dem Zustand des Events (Assistent mit 5 Schritten).

    2 Anwesenheit (Runde offen), 3 Rechnung, 4 Pruefen, 5 Abschluss. Schritt 1
    («Deine Angaben») ist persoenlich und haengt nicht am Event, siehe
    ``billbro_inputs_done``. Eine gespeicherte Rechnung bleibt erhalten, wenn die
    Runde wieder geoeffnet wird (B3); dann gilt wieder Schritt 2.
    """
    if event.gesamtbetrag_rappen is not None:
        return 5
    if not event.billbro_closed:
        return 2
    if event.rechnungsbetrag_rappen is not None:
        return 4
    return 3


def billbro_started(event) -> bool:
    """BillBro hat wirklich begonnen: Runde geschlossen, Rechnung erfasst oder jemand
    Anwesendes hat Ess-Typ oder Schaetzung angegeben. Einzige Definition, fuer die
    Eventseite (Karte, Tab, Phase in der Statuszeile) und den Knopf «BillBro» der
    «Heute»-Karte. Einen offiziellen Start gibt es nicht; darum steht nirgends
    «BillBro läuft»."""
    return bool(
        event.billbro_closed or event.rechnungsbetrag_rappen is not None
        or any(p.billbro_attending and (p.esstyp is not None or p.guess_bill_amount_rappen is not None)
               for p in event.participations)
    )


def billbro_inputs_done(event, participation) -> bool:
    """Angaben einer Person vollstaendig: Ess-Typ, bei GGL auch die Schaetzung."""
    return bool(participation and participation.esstyp is not None and
                (not event.supports_ggl or participation.guess_bill_amount_rappen is not None))


def billbro_pending(event):
    """Anwesende, bei denen Angaben fehlen (Ess-Typ, bei GGL auch die Schaetzung)."""
    attending = [p for p in event.participations if p.billbro_attending]
    return attending, [p for p in attending if not billbro_inputs_done(event, p)]


def _claim_needs_payment(claim) -> bool:
    """«Jetzt zu tun: zahlen» nur fuer wirklich offene Anteile (B8).

    Vereinsanteil: offen und Restbetrag > 0 (erlassen/beglichen zaehlt nicht).
    Privater Anteil: wird nie als bezahlt markiert; zeigen, bis das Mitglied die
    private Erinnerung ausblendet (wie im Bereich «Private Erinnerungen»).
    """
    from backend.models.accounting import ClaimStatus

    if claim is None or claim.status == ClaimStatus.ERLASSEN:
        return False
    if claim.creditor_member_id is None:
        return claim.is_open and claim.open_rappen > 0
    if claim.creditor_member_id == claim.member_id:
        return False
    return claim.expected_rappen > 0 and not claim.private_reminder_hidden


def build_event_detail_context(event, active_tab=None, amount_error=None):
    """Kontext der Event-Detailseite (UX-2). Auch fuer Feldfehler aus BillBro genutzt."""
    from backend.models.accounting import ClaimType, MemberClaim
    from backend.services.private_reminders import PrivateReminderService

    now = datetime.utcnow()
    today = now.date()
    event_day = event.datum.date()
    event_day_reached = event_day <= today

    participation = Participation.query.filter_by(member_id=current_user.id, event_id=event.id).first()
    participations = Participation.query.filter_by(event_id=event.id).all()
    all_members = event.eligible_members_query().order_by(Member.vorname, Member.nachname).all()
    is_organizer = AreaPermissionService.can_manage_event(current_user, event)
    beitritt_ok = (not current_user.beitritt) or (event_day >= current_user.beitritt)

    # Teilnehmende gruppiert (Zugesagt / Offen / Abgesagt), nur ab Beitritt
    by_member = {p.member_id: p for p in participations}
    groups = {'yes': [], 'open': [], 'no': []}
    for member in all_members:
        if member.beitritt and member.beitritt > event_day:
            continue
        part = by_member.get(member.id)
        if part and part.responded_at and part.teilnahme:
            groups['yes'].append(member)
        elif part and part.responded_at:
            groups['no'].append(member)
        else:
            groups['open'].append(member)

    # BillBro
    attending, pending = billbro_pending(event)
    has_final = event.gesamtbetrag_rappen is not None
    is_attending = bool(participation and participation.billbro_attending)
    started = billbro_started(event)
    billbro_optional = not event.supports_ggl
    # BillBro abrechnen ist nur Sache der Person, die organisiert (Entscheid 17.12.2026):
    # Admins und travel_manage sehen das Event bis zum Abschluss wie ein Mitglied.
    can_settle = AreaPermissionService.can_settle_billbro(current_user, event)
    # F2/F4: Organisation immer; Teilnehmende bei Monatsessen bzw. sobald begonnen;
    # nach Abschluss das Ergebnis fuer alle.
    show_billbro_tab = (
        can_settle or has_final
        or (is_attending and (not billbro_optional or started))
    )
    can_access_billbro = is_attending or can_settle
    own_claim = None
    if has_final:
        own_claim = MemberClaim.query.filter_by(
            event_id=event.id, member_id=current_user.id, claim_type=ClaimType.ESSENSANTEIL,
        ).first()
    has_own_billbro_claim = own_claim is not None and own_claim.creditor_member_id is None
    billbro_form = BillBroForm() if can_access_billbro else None
    # «Weitere Aktionen»: Korrektur-Entwuerfe nur, wenn es welche gibt oder die
    # einfache Korrektur gesperrt ist (sonst fuehrt der Eintrag ins Leere).
    can_read_drafts = AreaPermissionService.has_scope(current_user, 'accounting_read')
    drafts_relevant = False
    if has_final and event.is_paid_by_club and can_read_drafts:
        from backend.models.billbro_correction_draft import BillBroCorrectionDraft
        from backend.services.billbro_correction import BillBroCorrectionService
        drafts_relevant = (
            BillBroCorrectionDraft.query.filter_by(event_id=event.id).first() is not None
            or BillBroCorrectionService.needs_finance_path(event)
        )

    # Bewertungen (F6: ab dem Eventtag, nur Anwesende und Organisation)
    ratings = event.get_ratings()
    ratings_sorted = sorted(ratings, key=lambda r: r.created_at or datetime.min, reverse=True)
    user_rating = next((r for r in ratings_sorted if r.participant_id == current_user.id), None)
    average_ratings = event.get_average_ratings()
    may_rate = event.allow_ratings and (is_attending or event.organisator_id == current_user.id)
    can_rate = may_rate and event_day_reached
    rating_edit_mode = request.args.get('edit_rating') == '1' if (user_rating and can_rate) else False

    # Jetzt zu tun: genau eine Aufgabe (EVENTDETAIL Abschnitt 2)
    phase = billbro_phase(event)
    my_billbro_done = is_attending and billbro_inputs_done(event, participation)
    # A2: «Angaben aendern» zeigt das Formular mit den bisherigen Werten.
    billbro_edit_mode = (request.args.get('angaben') == 'aendern' and my_billbro_done
                         and not event.billbro_closed and not has_final)
    answered = bool(participation and participation.responded_at)
    # Wer organisiert, wird nicht nach Zu- oder Absage gefragt (Entscheid 16.12.2026):
    # bis zum Event Details erfassen oder die Organisation tauschen, am Event BillBro
    # starten (Restaurant zuerst), nach dem Abschluss bewerten.
    organizes = event.organisator_id == current_user.id
    has_restaurant = bool(event.restaurant or event.place_name)
    # Monatsessen (GGL): ohne Restaurant startet BillBro nicht. Solange es fehlt und
    # noch niemand begonnen hat, zeigt der Tab den Hinweis statt der Schritte.
    needs_restaurant = (can_settle and event.supports_ggl and not has_final
                        and not started and not has_restaurant)
    todo = None
    if not beitritt_ok:
        todo = {'kind': 'before_join'}
    elif organizes and (not event_day_reached or (event_day == today and not answered)):
        todo = {'kind': 'organize', 'confirmed': bool(answered and participation.teilnahme),
                'has_restaurant': has_restaurant}
    elif not event_day_reached or (event_day == today and not answered):
        if not answered:
            todo = {'kind': 'rsvp', 'open_count': len(groups['open'])}
    if todo is None and beitritt_ok and event_day_reached:
        billbro_relevant = not billbro_optional or started
        if needs_restaurant:
            todo = {'kind': 'restaurant_first'}
        elif can_settle and billbro_relevant and not has_final:
            step = 1 if (phase == 2 and is_attending and not my_billbro_done) else phase
            todo = {'kind': 'settle', 'phase': phase, 'step': step, 'started': started,
                    'pending': len(pending), 'attending': len(attending)}
        elif is_attending and billbro_relevant and phase == 2 and participation in pending:
            todo = {'kind': 'billbro_input'}
        elif is_attending and billbro_relevant and not has_final:
            todo = {'kind': 'billbro_wait', 'phase': phase}
        elif can_rate and not user_rating:
            # Bewerten geht direkt nach dem Abschluss; ein offener Anteil steht dabei.
            todo = {'kind': 'rate', 'claim': own_claim if _claim_needs_payment(own_claim) else None}
        elif _claim_needs_payment(own_claim):
            todo = {'kind': 'pay', 'claim': own_claim}
    if todo is None and beitritt_ok and answered and not event_day_reached:
        todo = {'kind': 'answered', 'yes': bool(participation.teilnahme)}

    tab = active_tab or request.args.get('tab', 'info')
    if tab not in DETAIL_TABS or (tab == 'ratings' and not event.allow_ratings) or (tab == 'billbro' and not show_billbro_tab):
        tab = 'info'

    # BillBro abrechnen findet im Tab BillBro statt (Entscheid 16.12.2026): die
    # Organisation bekommt dort den Kontext der fuenf Schritte. ``?schritt=``
    # blaettert nur innerhalb desselben Zustands (siehe settle_context).
    # Nach dem Abschluss bleibt die Ansicht «Abschluss» fuer alle mit Bearbeitungsrecht
    # (dort beginnt «Abrechnung korrigieren»); vorher nur fuer die Organisation.
    settle = None
    if tab == 'billbro' and not needs_restaurant and (can_settle or (is_organizer and has_final)):
        from backend.routes.billbro import settle_context
        settle = settle_context(event, amount_error=amount_error,
                                step_override=request.args.get('schritt', type=int))

    # Navigation: vorheriges/naechstes Event (stabile Sortierung: datum, id)
    def neighbour(direction):
        if direction < 0:
            cond = db.or_(Event.datum < event.datum, db.and_(Event.datum == event.datum, Event.id < event.id))
            order = (Event.datum.desc(), Event.id.desc())
        else:
            cond = db.or_(Event.datum > event.datum, db.and_(Event.datum == event.datum, Event.id > event.id))
            order = (Event.datum.asc(), Event.id.asc())
        query = Event.apply_audience_filter(Event.query.filter(Event.published == True, cond), current_user)
        return query.order_by(*order).first()

    private_reminders = PrivateReminderService.rows(current_user, include_hidden=True, event_id=event.id)
    return dict(
        event=event,
        participation=participation,
        participations=participations,
        all_members=all_members,
        participant_groups=groups,
        beitritt_ok=beitritt_ok,
        event_day_reached=event_day_reached,
        today_date=today,
        is_organizer=is_organizer,
        active_tab=tab,
        form=billbro_form,
        billbro_phase=phase,
        my_billbro_done=my_billbro_done,
        billbro_edit_mode=billbro_edit_mode,
        billbro_attending_list=attending,
        billbro_pending_list=pending,
        billbro_optional=billbro_optional,
        billbro_started=started,
        can_settle_billbro=can_settle,
        billbro_needs_restaurant=needs_restaurant,
        show_billbro_tab=show_billbro_tab,
        can_access_billbro=can_access_billbro,
        own_claim=own_claim,
        has_own_billbro_claim=has_own_billbro_claim,
        private_reminders=private_reminders,
        can_read_billbro_drafts=can_read_drafts,
        billbro_drafts_relevant=drafts_relevant,
        average_ratings=average_ratings,
        user_rating=user_rating,
        event_ratings=ratings_sorted,
        may_rate=may_rate,
        can_rate=can_rate,
        rating_edit_mode=rating_edit_mode,
        # GGL: Mit gespeicherter Rechnung bleibt die eigene Schaetzung stehen (nur lesbar).
        billbro_guess_locked=guess_locked(event, participation),
        todo=todo,
        prev_event=neighbour(-1),
        next_event=neighbour(1),
        amount_error=amount_error,
        settle=settle,
    )


@bp.route('/<int:event_id>')
@login_required
def detail(event_id):
    """Event detail"""
    event = _get_visible_event_or_404(event_id)
    return render_template('events/detail.html', **build_event_detail_context(event))


@bp.route('/<int:event_id>/billbro-sync', methods=['GET'])
@login_required
def billbro_sync(event_id):
    """Kompakter BillBro-Zustand für Polling im Event-Detail (Tab BillBro)."""
    event = _get_visible_event_or_404(event_id)
    participation = Participation.query.filter_by(
        member_id=current_user.id,
        event_id=event_id,
    ).first()
    # Vor dem Abschluss: Anwesende und die Organisation. Danach wie bisher auch,
    # wer das Event bearbeiten darf (Ansicht «Abschluss»).
    can_access = ((participation and participation.billbro_attending)
                  or AreaPermissionService.can_settle_billbro(current_user, event)
                  or (event.gesamtbetrag_rappen is not None
                      and AreaPermissionService.can_manage_event(current_user, event)))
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


def _event_form_choices(form, *, restrict_to_travel):
    """Auswahl fuer Organisation (aktive Mitglieder) und Typ (Reisen: nur Ausflug)."""
    active = Member.query.filter_by(is_active=True).order_by(Member.vorname, Member.nachname).all()
    form.organisator_id.choices = [(m.id, m.display_spirit_rufname) for m in active]
    if restrict_to_travel:
        form.event_typ.choices = [(EventType.AUSFLUG.value, 'Ausflug')]
        if request.method == 'GET':
            form.event_typ.data = EventType.AUSFLUG.value


def _render_event_form(form, event=None):
    return render_template(
        'events/form.html',
        form=form,
        event=event,
        kuechen_suggestions=Event.suggested_kueche_labels(),
    )


@bp.route('/new', methods=['GET', 'POST'])
@login_required
def new():
    """Event erfassen (UX-2 F15: frueher /admin/events/new)."""
    if not AreaPermissionService.has_scope(current_user, 'travel_manage'):
        abort(403)
    form = EventForm()
    _event_form_choices(form, restrict_to_travel=not current_user.is_admin())
    if request.method == 'GET':
        form.organisator_id.data = current_user.id

    if form.validate_on_submit():
        event = Event(published=True)
        apply_event_form(event, form)
        db.session.add(event)
        # Organisation nimmt automatisch teil
        EventOrganizerService.ensure_attending(event)
        db.session.commit()
        from backend.services.security import SecurityService, AuditAction
        SecurityService.log_audit_event(AuditAction.ADMIN_CREATE_EVENT, 'event', event.id)
        flash('Event erstellt. Wer organisiert, ist bereits angemeldet.', 'success')
        return redirect(url_for('events.detail', event_id=event.id))
    return _render_event_form(form)


@bp.route('/<int:event_id>/edit', methods=['GET', 'POST'])
@login_required
def edit(event_id):
    """Event bearbeiten (gleiches Formular wie Erfassen)."""
    event = _get_visible_event_or_404(event_id)
    if not AreaPermissionService.can_manage_event(current_user, event):
        flash('Keine Berechtigung zum Bearbeiten dieses Events', 'error')
        return redirect(url_for('events.detail', event_id=event_id))

    form = EventForm(obj=event)
    restrict = (not current_user.is_admin() and event.event_typ == EventType.AUSFLUG
                and AreaPermissionService.has_scope(current_user, 'travel_manage'))
    _event_form_choices(form, restrict_to_travel=restrict)
    if request.method == 'GET':
        form.audience.data = event.audience_value
        form.event_typ.data = event.event_typ.value

    if form.validate_on_submit():
        from backend.services.calendar_feed import CalendarFeedService
        try:
            before_cal = CalendarFeedService.calendar_relevant_state(event)
            old_organizer_id = event.organisator_id
            apply_event_form(event, form, keep_time=event.datum.time())
            # Wer neu organisiert, ist dabei (Zusage gesetzt, solange BillBro offen ist);
            # die Antwort der bisherigen Organisation bleibt, wie sie war.
            organizer_joined = (old_organizer_id != event.organisator_id
                                and EventOrganizerService.ensure_attending(event))
            after_cal = CalendarFeedService.calendar_relevant_state(event)
            CalendarFeedService.bump_sequence_if_changed(event, before_cal, after_cal)
            db.session.commit()
        except Exception:
            db.session.rollback()
            current_app.logger.exception('Event %s konnte nicht gespeichert werden', event_id)
            flash('Das Event konnte nicht gespeichert werden. Deine Eingaben sind erhalten, bitte erneut versuchen.', 'error')
            return _render_event_form(form, event)

        new_organizer_id = event.organisator_id
        if old_organizer_id != new_organizer_id:
            from backend.services.security import SecurityService, AuditAction
            old_organizer = db.session.get(Member, old_organizer_id)
            new_organizer = db.session.get(Member, new_organizer_id)
            old_name = old_organizer.display_spirit_rufname if old_organizer else 'Unbekannt'
            new_name = new_organizer.display_spirit_rufname if new_organizer else 'Unbekannt'
            # Audit-Protokoll: buergerlicher Name (DOMAIN.md, Ausnahme Audit).
            SecurityService.log_audit_event(
                AuditAction.EVENT_ORGANIZER_CHANGED, 'event', event.id,
                extra_data={
                    'old_organizer_id': old_organizer_id,
                    'new_organizer_id': new_organizer_id,
                    'old_organizer_name': old_organizer.full_name if old_organizer else 'Unbekannt',
                    'new_organizer_name': new_organizer.full_name if new_organizer else 'Unbekannt',
                }
            )
            if organizer_joined:
                note = f'{new_name} ist jetzt angemeldet. Die Antwort von {old_name} bleibt, wie sie war.'
            else:
                # Zusage war schon da, oder BillBro ist geschlossen bzw. abgerechnet (A-033).
                note = 'Bestehende Zu- und Absagen bleiben unverändert.'
            flash(f'Event gespeichert. Organisation geändert: {old_name} → {new_name}. {note}', 'success')
        else:
            flash('Event gespeichert', 'success')
        return redirect(url_for('events.detail', event_id=event_id))
    return _render_event_form(form, event)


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
    """RSVP for event - simple toggle"""
    event = _get_visible_event_or_404(event_id)
    
    # Get or create participation
    participation = Participation.query.filter_by(
        member_id=current_user.id,
        event_id=event_id
    ).first()

    # Knoepfe «Zusagen»/«Absagen» senden den Wert; ohne Wert wie bisher umschalten
    requested = request.form.get('teilnahme')
    if requested in ('true', 'false'):
        wants_to_attend = requested == 'true'
    else:
        wants_to_attend = not (participation and participation.teilnahme)

    # Wer organisiert, ist dabei: keine Absage, zuerst die Organisation abgeben.
    if not wants_to_attend and EventOrganizerService.is_organizer(event, current_user.id):
        db.session.rollback()
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return jsonify({'success': False, 'message': ORGANIZER_DECLINE_MESSAGE}), 409
        flash(ORGANIZER_DECLINE_MESSAGE, 'error')
        return redirect(url_for('events.detail', event_id=event_id))

    if not participation:
        participation = Participation(
            member_id=current_user.id,
            event_id=event_id,
            teilnahme=False
        )
        db.session.add(participation)

    participation.teilnahme = wants_to_attend
    participation.responded_at = datetime.utcnow()
    
    db.session.commit()
    
    # Log audit event
    from backend.services.security import SecurityService, AuditAction
    SecurityService.log_audit_event(
        AuditAction.RSVP_UPDATE, 'participation', participation.id,
        extra_data={
            'event_id': event_id,
            'action': 'toggle'
        }
    )
    
    message = 'Teilnahme bestätigt' if participation.teilnahme else 'Teilnahme abgesagt'
    
    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        return jsonify({
            'success': True,
            'teilnahme': participation.teilnahme,
            'message': message
        })
    
    flash(message, 'success')

    from backend.services.security import SecurityService
    next_url = SecurityService.local_return_target(request.form.get('next'))
    if next_url:
        return redirect(next_url)

    # Prüfe, ob der Request vom Dashboard kommt (Referer-Header)
    referer = request.headers.get('Referer', '')
    if 'dashboard' in referer:
        return redirect(url_for('dashboard.index'))
    else:
        return redirect(url_for('events.detail', event_id=event_id))

@bp.route('/places/autocomplete')
@login_required
def places_autocomplete():
    """Google Places autocomplete API endpoint"""
    query = request.args.get('query', '').strip()
    session_token = request.args.get('session_token')
    
    current_app.logger.info(f"Places autocomplete endpoint called with query: '{query}'")
    current_app.logger.info(f"Session token: {session_token}")
    
    if not query:
        current_app.logger.info("Empty query, returning empty results")
        return jsonify([])
    
    predictions = PlacesService.autocomplete(query, session_token)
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
    
    details = PlacesService.get_place_details(place_id, session_token)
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
