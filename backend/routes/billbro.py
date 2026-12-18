from backend.routes.billbro_guard import before_billbro_finalization
from backend.services.area_permissions import AreaPermissionService
from datetime import datetime
from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify, abort, session
from flask_login import login_required, current_user
from flask_wtf import FlaskForm
from wtforms import SelectField, StringField, SubmitField
from wtforms.validators import DataRequired, Optional
from backend.extensions import db
from backend.models.event import BillPaidBy, Event
from backend.models.participation import Participation, Esstyp
from backend.models.member import Member
from backend.services.accounting import AccountingService
from backend.services.money import MoneyService
from backend.services.billbro_shares import BillBroShareService, ShareError
from backend.services.ggl_rules import GGLService
from backend.services.security import SecurityService, AuditAction
from backend.services.notifier import NotifierService


def _get_visible_event_or_404(event_id: int) -> Event:
    event = Event.query.get_or_404(event_id)
    if not event.is_visible_to(current_user):
        abort(403)
    return event


bp = Blueprint('billbro', __name__)

# Rueckweg nach einer Aktion: die Schritte «BillBro abrechnen» im Tab BillBro
# (Organisation) schicken return_to=abrechnen mit. Dann fuehrt der Rueckweg zum
# passenden Schritt im Tab statt zu einem Anker der Mitglieder-Ansicht.
SETTLE_RETURN = 'abrechnen'
SETTLE_ANCHOR = 'billbro-schritt'


# Eigener Gesamtbetrag aus dem Schritt «Rechnung»: bis zum Abschluss nur in der
# Sitzung gemerkt (kein Datenbankfeld). Der Schritt «Pruefen» zeigt ihn an und
# sendet ihn als gesamtbetrag_manual an set_total; dort wird er erneut geprueft.
OWN_TOTAL_SESSION_KEY = 'billbro_own_total'


def _in_settle():
    return request.form.get('return_to') == SETTLE_RETURN


def _billbro_return(event_id, anchor=None, step=None):
    if _in_settle():
        return redirect(_settle_url(event_id, step))
    return redirect(url_for('events.detail', event_id=event_id, tab='billbro', _anchor=anchor))


def _settle_url(event_id, step=None):
    """Adresse eines Schritts von «BillBro abrechnen» im Tab BillBro."""
    return url_for('events.detail', event_id=event_id, tab='billbro', schritt=step, _anchor=SETTLE_ANCHOR)


GUESS_LOCKED_MESSAGE = 'Die Rechnung ist schon erfasst. Deine Schätzung bleibt, wie sie war.'


def guess_locked(event, participation):
    """GGL: Mit gespeicherter Rechnung bleibt eine abgegebene Schaetzung stehen.

    «Zurueck zur Anwesenheit» oeffnet die Runde wieder, waehrend der
    Rechnungsbetrag bekannt ist. Wer schon geschaetzt hat, darf die Schaetzung
    dann nicht mehr aendern (der Ess-Typ bleibt aenderbar). Wer noch keine
    Schaetzung hat, darf sie einmal abgeben, sonst liesse sich die Runde nicht
    schliessen. ``reset_bill`` loescht die Rechnung und hebt die Sperre auf.
    """
    return bool(event.supports_ggl and event.rechnungsbetrag_rappen is not None
                and participation is not None
                and participation.guess_bill_amount_rappen is not None)


def _own_total(event):
    """Im Schritt «Rechnung» gewaehlter eigener Gesamtbetrag in Rappen, sonst None."""
    value = (session.get(OWN_TOTAL_SESSION_KEY) or {}).get(str(event.id))
    return value if _valid_total(event, value) else None


def _remember_own_total(event_id, rappen):
    stored = dict(session.get(OWN_TOTAL_SESSION_KEY) or {})
    if rappen is None:
        if str(event_id) not in stored:
            return
        stored.pop(str(event_id))
    else:
        stored[str(event_id)] = rappen
    if stored:
        session[OWN_TOTAL_SESSION_KEY] = stored
    else:
        session.pop(OWN_TOTAL_SESSION_KEY, None)


def _suggested_total(event):
    """Vorschlag wie accept_suggested_total: Rechnung plus Trinkgeld, auf 10 Franken aufgerundet."""
    auto_total = event.rechnungsbetrag_rappen + (event.trinkgeld_rappen or 0)
    return ((auto_total + 999) // 1000) * 1000


def _close_round(event):
    """Runde schliessen (ohne Commit): tatsaechliche Anwesenheit festhalten.

    Liegt schon eine Rechnung vor (zurueck zur Anwesenheit und wieder vor, B3),
    werden Differenzen und GGL-Punkte mit der bestehenden Regel neu abgeleitet,
    weil Anwesenheit oder Schaetzungen inzwischen geaendert sein koennen.
    """
    for part in event.participations:
        if part.billbro_attendance is None:
            part.billbro_attendance = part.billbro_attending
    event.billbro_closed = True
    if event.supports_ggl and event.rechnungsbetrag_rappen:
        db.session.flush()
        parts = Participation.query.filter_by(event_id=event.id).all()
        projected = GGLService.project_points(parts, event.rechnungsbetrag_rappen, season=event.season)
        for row in parts:
            for field, value in projected[row.id].items():
                setattr(row, field, value)


def _apply_payment(event):
    """Zahlweg aus dem Formular uebernehmen (ohne Commit). Gibt eine Fehlermeldung oder None zurueck."""
    paid_by = request.form.get('paid_by')
    if paid_by not in (BillPaidBy.VEREINSKONTO.value, BillPaidBy.MITGLIED.value):
        return 'Ungültiger Zahlweg'
    payer_member_id = request.form.get('payer_member_id', type=int)
    if paid_by == BillPaidBy.MITGLIED.value:
        payer_participates = any(
            p.billbro_attending and p.member_id == payer_member_id
            for p in event.participations
        )
        if not payer_member_id or not payer_participates:
            return 'Bitte ein teilnehmendes Mitglied als Zahler wählen'
        event.bill_paid_by = BillPaidBy.MITGLIED
        event.bill_payer_member_id = payer_member_id
    else:
        event.bill_paid_by = BillPaidBy.VEREINSKONTO
        event.bill_payer_member_id = None
    return None


def _log_payment_audit(event):
    """Zahlweg-Aenderung protokollieren (gleiches Format wie set_payment)."""
    SecurityService.log_audit_event(
        AuditAction.BILLBRO_SET_TOTAL, 'event', event.id,
        extra_data={
            'action': 'set_payment',
            'paid_by': event.bill_paid_by.value,
            'payer_member_id': event.bill_payer_member_id,
        }
    )


def _amount_error(event, field, message):
    """Ungueltiger Betrag: Fehler direkt am Feld, Eingabe bleibt erhalten (UX-2, Seite E entfaellt)."""
    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        return jsonify(error=message, errors={field or 'gesamtbetrag_manual': message}), 400
    error = dict(field=field, message=message,
                 value=request.form.get(field, '') if field else '',
                 esstyp=request.form.get('esstyp', ''))
    # Alles steht im Tab BillBro: Mitglieder sehen den Fehler an «Deine Angaben»,
    # die Organisation im passenden Schritt (settle_context waehlt ihn aus dem Feld).
    from backend.routes.events import build_event_detail_context
    return render_template('events/detail.html',
                           **build_event_detail_context(event, active_tab='billbro', amount_error=error)), 400


def _valid_total(event, total):
    return (type(event.rechnungsbetrag_rappen) is int and
            0 < event.rechnungsbetrag_rappen <= MoneyService.MAX_RAPPEN and
            type(total) is int and event.rechnungsbetrag_rappen <= total <= MoneyService.MAX_RAPPEN)


class BillBroForm(FlaskForm):
    esstyp = SelectField('Ess-Typ', choices=[
        ('', '-- Bitte wählen --'),
        (Esstyp.SPARSAM.value, 'Sparsam'),
        (Esstyp.NORMAL.value, 'Normal'),
        (Esstyp.ALLIN.value, 'All-In')
    ], validators=[DataRequired()], coerce=str)
    guess_amount = StringField('Schätzung (CHF)', validators=[Optional()])
    submit = SubmitField('Speichern')

@bp.route('/')
@login_required
def index():
    """BillBro main page"""
    event_id = request.args.get('event_id', type=int)
    
    if not event_id:
        flash('Event-ID erforderlich', 'error')
        return redirect(url_for('events.index'))
    
    event = _get_visible_event_or_404(event_id)
    
    # Check if user is participating or is organizer
    participation = Participation.query.filter_by(
        member_id=current_user.id,
        event_id=event_id
    ).first()
    
    # Allow organizer to access BillBro even if not participating
    is_organizer = AreaPermissionService.can_manage_event(current_user, event)
    
    if not participation and not is_organizer:
        flash('Du nimmst nicht an diesem Event teil.', 'error')
        return redirect(url_for('events.detail', event_id=event_id))
    
    # For organizer view, get all active members for attendance check
    all_members = []
    if is_organizer:
        from backend.models.member import Member
        all_members = Member.query.filter_by(is_active=True).order_by(Member.nachname, Member.vorname).all()
    
    form = BillBroForm()
    
    return render_template('billbro/index.html', 
                         event=event, 
                         participation=participation,
                         all_members=all_members,
                         is_organizer=is_organizer,
                         form=form,
                         Esstyp=Esstyp)


def _bill_form(event, amount_error):
    """Werte fuer den Schritt «Rechnung»: nach einem Fehler die Eingabe, sonst der gespeicherte Stand."""
    form = request.form if (amount_error and request.method == 'POST') else {}
    own_total = _own_total(event)
    stored_bill = f'{event.rechnungsbetrag_rappen / 100:.2f}' if event.rechnungsbetrag_rappen else ''
    error_field = amount_error.get('field') if amount_error else None
    if 'payer_member_id' in form:
        try:
            payer = int(form.get('payer_member_id') or 0) or None
        except ValueError:
            payer = None
    else:
        payer = event.bill_payer_member_id
    own_mode = (error_field == 'gesamtbetrag_manual' or form.get('total_mode') == 'own'
                or (not form and own_total is not None))
    return dict(
        bill=form.get('rechnungsbetrag', stored_bill),
        mode='own' if own_mode else 'suggested',
        own=form.get('gesamtbetrag_manual', f'{own_total / 100:.2f}' if own_total is not None else ''),
        paid_by=form.get('paid_by') or (event.bill_paid_by.value if event.bill_paid_by else BillPaidBy.VEREINSKONTO.value),
        payer=payer,
    )


def settle_context(event, amount_error=None, step_override=None):
    """Kontext der Schritte «BillBro abrechnen» im Tab BillBro (5 Schritte, UX-2 Nachbesserung).

    Wird von ``build_event_detail_context`` fuer die Organisation aufgerufen.

    1 Deine Angaben, 2 Anwesenheit, 3 Rechnung, 4 Pruefen, 5 Abschluss. Der Schritt
    folgt dem Zustand des Events (``billbro_phase``); ``?schritt=`` wechselt nur
    zwischen Ansichten, die im selben Zustand erlaubt sind (1/2 bei offener Runde,
    3 statt 4 bei gespeicherter Rechnung).
    """
    from backend.routes.events import billbro_inputs_done, billbro_pending, billbro_phase
    attending, pending = billbro_pending(event)
    pending_ids = {p.member_id for p in pending}
    phase = billbro_phase(event)
    parts = {p.member_id: p for p in event.participations}
    own = parts.get(current_user.id)
    own_attending = bool(own and own.billbro_attending)
    own_done = own_attending and billbro_inputs_done(event, own)
    error_field = amount_error.get('field') if amount_error else None

    step = phase
    if phase == 2 and own_attending and (step_override == 1 or (not own_done and step_override != 2)):
        step = 1
    elif phase == 4 and step_override == 3:
        step = 3
    if error_field == 'guess_amount' and phase == 2 and own_attending:
        step = 1
    elif error_field in ('rechnungsbetrag', 'gesamtbetrag_manual', 'payer_member_id') and phase < 5:
        step = 3

    eligible = event.eligible_members_query().order_by(Member.vorname, Member.nachname).all()
    attending = sorted(attending, key=lambda p: (p.member_id not in pending_ids,
                                                  (p.member.vorname or '').lower(), (p.member.nachname or '').lower()))
    others = [m for m in eligible if not (parts.get(m.id) and parts[m.id].billbro_attending)]

    suggested_total = review = None
    if event.rechnungsbetrag_rappen:
        suggested_total = _suggested_total(event)
        own_total = _own_total(event)
        total = own_total if own_total is not None else suggested_total
        tip = total - event.rechnungsbetrag_rappen
        review = dict(total=total, tip=tip, own=own_total is not None,
                      tip_percent=round(tip * 100 / event.rechnungsbetrag_rappen, 1),
                      manual_value=f'{own_total / 100:.2f}' if own_total is not None else None)
    best = None
    if event.supports_ggl and event.gesamtbetrag_rappen is not None:
        ranked = sorted((p for p in attending if p.diff_amount_rappen is not None), key=lambda p: p.diff_amount_rappen)
        best = ranked[0] if ranked else None
    claims_count = 0
    if event.gesamtbetrag_rappen is not None:
        from backend.models.accounting import ClaimType, MemberClaim
        claims_count = MemberClaim.query.filter_by(event_id=event.id, claim_type=ClaimType.ESSENSANTEIL).count()
    return dict(event=event, step=step, phase=phase, attending=attending, pending=pending,
                pending_ids=pending_ids, others=others, participations_by_member=parts,
                own=own if own_attending else None, own_done=own_done,
                suggested_total=suggested_total, review=review, bill_form=_bill_form(event, amount_error),
                best=best, claims_count=claims_count, amount_error=amount_error,
                return_to=SETTLE_RETURN)


@bp.route('/<int:event_id>/abrechnen')
@login_required
def settle(event_id):
    """Fruehere eigene Seite «BillBro abrechnen»: leitet in den Tab BillBro weiter.

    Seit 16.12.2026 findet das Abrechnen im Tab statt (events/_billbro_wizard.html).
    Die Adresse bleibt fuer alte Links und Lesezeichen bestehen.
    """
    event = _get_visible_event_or_404(event_id)
    if not AreaPermissionService.can_settle_billbro(current_user, event):
        flash('Nur die Organisation kann BillBro abrechnen.', 'error')
        return redirect(url_for('events.detail', event_id=event_id, tab='billbro'))
    return redirect(_settle_url(event_id, request.args.get('schritt', type=int)))

@bp.route('/<int:event_id>/compute', methods=['POST'])
@login_required
@before_billbro_finalization
def compute(event_id):
    """Save Esstyp (and optional GGL guess for Monatsessen)."""
    event = _get_visible_event_or_404(event_id)
    
    participation = Participation.query.filter_by(
        member_id=current_user.id,
        event_id=event_id
    ).first()
    
    if not participation or not participation.billbro_attending:
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return jsonify({'error': 'Keine Teilnahme'}), 400
        flash('Keine Teilnahme', 'error')
        return _billbro_return(event_id, step=1)

    if event.billbro_closed:
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return jsonify({'error': 'BillBro ist geschlossen'}), 400
        flash('BillBro ist geschlossen – keine Änderungen mehr möglich', 'error')
        return _billbro_return(event_id, step=1)
    
    form = BillBroForm()
    if not form.validate() or not form.esstyp.data or form.esstyp.data == '':
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return jsonify({'error': 'Bitte wähle einen Ess-Typ.'}), 400
        flash('Bitte wähle einen Ess-Typ.', 'error')
        return _billbro_return(event_id, step=1)

    guess_rappen = None
    locked = guess_locked(event, participation)
    if locked:
        # Rechnung gespeichert: die Schaetzung bleibt. Das Formular schickt sie in
        # diesem Zustand nicht mit; ein abweichender Wert (altes Formular, eigener
        # Request) wird abgelehnt, derselbe Wert geht durch.
        guess_rappen = participation.guess_bill_amount_rappen
        submitted = (form.guess_amount.data or '').strip()
        if submitted:
            try:
                unchanged = MoneyService.parse_positive_rappen(submitted) == guess_rappen
            except ValueError:
                unchanged = False
            if not unchanged:
                # Das Feld hat hier kein Eingabeelement, das den Fokus bekommt: die
                # Meldung steht darum auch oben auf der Seite (sonst unter dem Falz).
                if request.headers.get('X-Requested-With') != 'XMLHttpRequest':
                    flash(GUESS_LOCKED_MESSAGE, 'error')
                return _amount_error(event, 'guess_amount', GUESS_LOCKED_MESSAGE)
    elif event.supports_ggl:
        try:
            guess_rappen = MoneyService.parse_positive_rappen(form.guess_amount.data)
        except ValueError as exc:
            return _amount_error(event, 'guess_amount', str(exc))

        existing_guess = Participation.query.filter_by(
            event_id=event_id,
            guess_bill_amount_rappen=guess_rappen
        ).filter(Participation.member_id != current_user.id).first()

        if existing_guess:
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return jsonify({'error': 'Diese Schätzung wurde bereits abgegeben. Wähle einen anderen Betrag.'}), 400
            flash('Diese Schätzung wurde bereits abgegeben. Wähle einen anderen Betrag.', 'error')
            return _billbro_return(event_id, step=1)

        participation.guess_bill_amount_rappen = guess_rappen
        if event.rechnungsbetrag_rappen:
            participation.diff_amount_rappen = abs(
                guess_rappen - event.rechnungsbetrag_rappen
            )
    else:
        participation.guess_bill_amount_rappen = None
        participation.diff_amount_rappen = None
        participation.rank = None
        participation.points = None
    
    participation.esstyp = Esstyp(form.esstyp.data)
    participation.responded_at = datetime.utcnow()
    db.session.commit()
    
    SecurityService.log_audit_event(
        AuditAction.BILLBRO_COMPUTE, 'participation', participation.id,
        extra_data={
            'event_id': event_id,
            'guess_amount': guess_rappen,
            'esstyp': form.esstyp.data,
            'supports_ggl': event.supports_ggl,
        }
    )

    success_msg = 'Schätzung gespeichert' if event.supports_ggl and not locked else 'Ess-Typ gespeichert'
    
    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        payload = {
            'success': True,
            'message': success_msg,
            'esstyp': form.esstyp.data
        }
        if guess_rappen is not None:
            payload['guess_amount'] = MoneyService.to_franken(guess_rappen)
        return jsonify(payload)
    
    if _in_settle():
        # Assistent: der naechste Schritt (Anwesenheit) zeigt «Deine Angaben» als erledigt.
        return _billbro_return(event_id, step=2)
    flash(success_msg, 'success')
    return redirect(url_for('events.detail', event_id=event_id, tab='billbro', _anchor='billbro-angaben'))


# Ergebnisse-Seite entfernt; Rangliste wird direkt in BillBro angezeigt

# Import here to avoid circular imports

@bp.route('/<int:event_id>/enter_bill', methods=['POST'])
@login_required
@before_billbro_finalization
def enter_bill(event_id):
    """Enter actual bill amount (organizer only)"""
    event = _get_visible_event_or_404(event_id)
    
    # Check if user is organizer or admin
    if not AreaPermissionService.can_settle_billbro(current_user, event):
        flash('Nur der Organisator kann den Rechnungsbetrag eingeben', 'error')
        return _billbro_return(event_id)
    
    try:
        rechnungsbetrag_rappen = MoneyService.parse_positive_rappen(request.form.get('rechnungsbetrag'))
    except ValueError as exc:
        return _amount_error(event, 'rechnungsbetrag', str(exc))

    # Assistent: «Vorschlag uebernehmen» oder eigener Gesamtbetrag. Der eigene Betrag
    # wird hier nur geprueft und gemerkt; verbindlich wird er erst mit set_total.
    total_mode = request.form.get('total_mode')
    own_total = None
    if total_mode == 'own':
        try:
            own_total = MoneyService.parse_positive_rappen(request.form.get('gesamtbetrag_manual'))
        except ValueError as exc:
            return _amount_error(event, 'gesamtbetrag_manual', str(exc))
        if own_total < rechnungsbetrag_rappen:
            return _amount_error(event, 'gesamtbetrag_manual', 'Gesamtbetrag kann nicht kleiner als Rechnungsbetrag sein.')

    # Assistent: Zahlweg kommt im selben Formular mit (Rechenlogik unveraendert).
    payment_in_form = 'paid_by' in request.form
    if payment_in_form:
        error = _apply_payment(event)
        if error:
            db.session.rollback()
            return _amount_error(event, 'payer_member_id', error)

    # Calculate tip (for display, but don't set gesamtbetrag yet)
    tip_rappen = rechnungsbetrag_rappen * 7 // 100  # 7% tip
    
    # Update event with bill amount and suggested tip
    event.rechnungsbetrag_rappen = rechnungsbetrag_rappen
    event.trinkgeld_rappen = tip_rappen
    # Don't set gesamtbetrag_rappen yet - let user choose manual override

    if event.supports_ggl:
        participations = Participation.query.filter_by(
            event_id=event_id,
            billbro_attending=True
        ).filter(
            Participation.guess_bill_amount_rappen.isnot(None)
        ).all()

        for participation in participations:
            participation.diff_amount_rappen = abs(
                participation.guess_bill_amount_rappen - rechnungsbetrag_rappen
            )

        GGLService.calculate_event_points(event_id)
    else:
        db.session.commit()
    if total_mode is not None:
        _remember_own_total(event_id, own_total)
    
    # Log audit event
    SecurityService.log_audit_event(
        AuditAction.BILLBRO_ENTER_BILL, 'event', event.id,
        extra_data={
            'rechnungsbetrag': rechnungsbetrag_rappen,
            'tip': tip_rappen,
            'supports_ggl': event.supports_ggl,
        }
    )
    if payment_in_form:
        _log_payment_audit(event)  # B7: Zahlweg im Assistenten ebenfalls protokollieren
    
    if _in_settle():
        return _billbro_return(event_id)  # weiter zu «Pruefen», die Seite zeigt den Stand
    flash('Rechnungsbetrag eingegeben - bitte Gesamtbetrag bestätigen oder anpassen', 'info')
    return _billbro_return(event_id, 'billbro-tip-suggestion')

@bp.route('/<int:event_id>/set_payment', methods=['POST'])
@login_required
@before_billbro_finalization
def set_payment(event_id):
    """Zahlweg der Rechnung festlegen: Vereinskonto oder Mitglied (Organisator)."""
    event = _get_visible_event_or_404(event_id)

    if not AreaPermissionService.can_settle_billbro(current_user, event):
        flash('Nur der Organisator kann den Zahlweg festlegen', 'error')
        return redirect(url_for('events.detail', event_id=event_id, tab='billbro'))

    error = _apply_payment(event)
    if error:
        flash(error, 'error')
        return _billbro_return(event_id, 'billbro-payment')

    db.session.commit()
    _log_payment_audit(event)

    if event.is_paid_by_club:
        flash('Zahlweg gespeichert: Die Rechnung geht aufs Vereinskonto.', 'success')
    else:
        flash(
            f'Zahlweg gespeichert: {event.bill_payer.display_spirit_rufname} legt aus, '
            'die Anteile gehen direkt an ihn.',
            'success',
        )
    return _billbro_return(event_id, 'billbro-payment')


@bp.route('/<int:event_id>/start_session', methods=['POST'])
@login_required
def start_session(event_id):
    """Start BillBro session and notify all participants (organizer only)"""
    event = _get_visible_event_or_404(event_id)

    if not event.supports_ggl:
        flash('Schätz-Benachrichtigungen gibt es nur bei Monatsessen (GGL).', 'info')
        return redirect(url_for('events.detail', event_id=event_id, tab='billbro'))
    
    # Check if user is organizer or admin
    if not AreaPermissionService.can_settle_billbro(current_user, event):
        flash('Nur der Organisator kann BillBro starten', 'error')
        return redirect(url_for('events.detail', event_id=event_id, tab='billbro'))
    
    # Get all participating members (billbro_attending=True)
    participating_members = [p.member_id for p in event.participations if p.billbro_attending]
    
    if not participating_members:
        flash('Keine Teilnehmer gefunden', 'error')
        return redirect(url_for('events.detail', event_id=event_id, tab='billbro'))
    
    # Send push notifications to all participants
    success = NotifierService.send_billbro_start(event_id, participating_members)
    
    # Log audit event
    SecurityService.log_audit_event(
        AuditAction.BILLBRO_START_SESSION, 'event', event.id,
        extra_data={
            'event_id': event_id,
            'participants_notified': len(participating_members),
            'notification_success': success
        }
    )
    
    if success:
        flash(f'BillBro gestartet! Push-Nachrichten an {len(participating_members)} Teilnehmer gesendet.', 'success')
    else:
        flash(f'BillBro gestartet, aber Push-Nachrichten konnten nicht gesendet werden.', 'warning')
    
    return redirect(url_for('events.detail', event_id=event_id, tab='billbro'))

@bp.route('/<int:event_id>/send_reminder', methods=['POST'])
@login_required
def send_reminder(event_id):
    """Send reminder to participants who haven't guessed yet (organizer only)"""
    event = _get_visible_event_or_404(event_id)

    if not event.supports_ggl:
        flash('Schätz-Erinnerungen gibt es nur bei Monatsessen (GGL).', 'info')
        return redirect(url_for('events.detail', event_id=event_id, tab='billbro'))
    
    # Check if user is organizer or admin
    if not AreaPermissionService.can_settle_billbro(current_user, event):
        flash('Nur der Organisator kann Erinnerungen senden', 'error')
        return redirect(url_for('events.detail', event_id=event_id, tab='billbro'))
    
    # Get participants who haven't guessed yet
    pending_participants = []
    for participation in event.participations:
        if (participation.billbro_attending and
            participation.guess_bill_amount_rappen is None):
            pending_participants.append(participation.member_id)
    
    if not pending_participants:
        flash('Alle Teilnehmer haben bereits geschätzt', 'info')
        return redirect(url_for('events.detail', event_id=event_id, tab='billbro'))
    
    # Send reminder notifications
    success = NotifierService.send_billbro_reminder(event_id, pending_participants)
    
    # Log audit event
    SecurityService.log_audit_event(
        AuditAction.BILLBRO_SEND_REMINDER, 'event', event.id,
        extra_data={
            'event_id': event_id,
            'pending_participants': len(pending_participants),
            'notification_success': success
        }
    )
    
    if success:
        flash(f'Erinnerung an {len(pending_participants)} Teilnehmer gesendet.', 'success')
    else:
        flash('Erinnerungen konnten nicht gesendet werden.', 'warning')
    
    return redirect(url_for('events.detail', event_id=event_id, tab='billbro'))

@bp.route('/<int:event_id>/set_total', methods=['POST'])
@login_required
def set_total(event_id):
    """Set final total amount and calculate shares (organizer only)"""
    event = _get_visible_event_or_404(event_id)
    
    # Check if user is organizer or admin
    if not AreaPermissionService.can_settle_billbro(current_user, event):
        flash('Nur der Organisator kann den Gesamtbetrag festlegen', 'error')
        return _billbro_return(event_id)
    
    if not event.rechnungsbetrag_rappen:
        flash('Rechnungsbetrag muss zuerst eingegeben werden', 'error')
        return _billbro_return(event_id)
    
    gesamtbetrag_manual = request.form.get('gesamtbetrag_manual')
    if not gesamtbetrag_manual:
        # If no manual amount provided, use automatic calculation
        gesamtbetrag_rappen = _suggested_total(event)  # Round to next 10 CHF
    else:
        # Use manual amount
        try:
            gesamtbetrag_rappen = MoneyService.parse_positive_rappen(gesamtbetrag_manual)
        except ValueError as exc:
            return _amount_error(event, 'gesamtbetrag_manual', str(exc))
        
        if gesamtbetrag_rappen < event.rechnungsbetrag_rappen:
            return _amount_error(event, 'gesamtbetrag_manual', 'Gesamtbetrag kann nicht kleiner als Rechnungsbetrag sein.')
    
    if not _valid_total(event, gesamtbetrag_rappen):
        return _amount_error(event, None, 'Gesamtbetrag liegt ausserhalb des gültigen Bereichs. Rechnung und Trinkgeld prüfen.')

    try:
        BillBroShareService.finalize(event, gesamtbetrag_rappen, current_user)
    except ShareError as exc:
        # Kein Betragsfehler (z. B. fehlender Ess-Typ): als allgemeiner Hinweis im Schritt «Pruefen».
        return _amount_error(event, None, str(exc))

    # Log audit event
    SecurityService.log_audit_event(
        AuditAction.BILLBRO_SET_TOTAL, 'event', event.id,
        extra_data={
            'gesamtbetrag': gesamtbetrag_rappen,
            'manual_override': gesamtbetrag_manual is not None,
            'effective_tip': event.trinkgeld_rappen,
            'tip_percentage': round((event.trinkgeld_rappen / event.rechnungsbetrag_rappen) * 100, 1)
        }
    )
    
    _remember_own_total(event_id, None)
    if _in_settle():
        return _billbro_return(event_id)  # Schritt «Abschluss» bestaetigt selbst
    is_manual = gesamtbetrag_manual is not None
    flash(f'Gesamtbetrag {"manuell " if is_manual else "automatisch "}festgelegt und Anteile berechnet', 'success')
    return _billbro_return(event_id, 'billbro-share')

@bp.route('/<int:event_id>/undo_final', methods=['POST'])
@login_required
@before_billbro_finalization
def undo_final(event_id):
    """Reopen finalization to allow adjusting totals again (organizer only)."""
    event = _get_visible_event_or_404(event_id)

    if not AreaPermissionService.can_settle_billbro(current_user, event):
        flash('Nur der Organisator kann die Finalisierung aufheben', 'error')
        return _billbro_return(event_id)

    if not event.gesamtbetrag_rappen:
        flash('Es gibt keinen finalen Gesamtbetrag zum Aufheben', 'info')
        return _billbro_return(event_id)

    # Clear final totals and shares, keep entered bill for reference/adjustment
    event.gesamtbetrag_rappen = None
    event.betrag_sparsam_rappen = None
    event.betrag_normal_rappen = None
    event.betrag_allin_rappen = None

    for participation in event.participations:
        participation.calculated_share_rappen = None

    db.session.commit()
    deleted = AccountingService.reset_claims_for_event(event)

    SecurityService.log_audit_event(
        AuditAction.BILLBRO_SET_TOTAL, 'event', event.id,
        extra_data={
            'event_id': event.id,
            'action': 'undo_final',
            'claims_deleted': deleted,
        }
    )

    flash('Finalisierung aufgehoben. Gesamtbetrag und Anteile können neu gesetzt werden.', 'info')
    return _billbro_return(event_id, 'billbro-tip-suggestion')

@bp.route('/<int:event_id>/accept_suggested_total', methods=['POST'])
@login_required
def accept_suggested_total(event_id):
    """Accept the automatically suggested total amount (organizer only)"""
    event = _get_visible_event_or_404(event_id)
    
    # Check if user is organizer or admin
    if not AreaPermissionService.can_settle_billbro(current_user, event):
        flash('Nur der Organisator kann den Gesamtbetrag festlegen', 'error')
        return _billbro_return(event_id)
    
    if not event.rechnungsbetrag_rappen:
        flash('Rechnungsbetrag muss zuerst eingegeben werden', 'error')
        return _billbro_return(event_id)
    
    # Calculate suggested total (rounded to next 10 CHF)
    gesamtbetrag_rappen = _suggested_total(event)
    
    if not _valid_total(event, gesamtbetrag_rappen):
        return _amount_error(event, None, 'Gesamtbetrag liegt ausserhalb des gültigen Bereichs. Rechnung und Trinkgeld prüfen.')

    try:
        BillBroShareService.finalize(event, gesamtbetrag_rappen, current_user)
    except ShareError as exc:
        # Kein Betragsfehler (z. B. fehlender Ess-Typ): als allgemeiner Hinweis im Schritt «Pruefen».
        return _amount_error(event, None, str(exc))

    # Log audit event
    SecurityService.log_audit_event(
        AuditAction.BILLBRO_SET_TOTAL, 'event', event.id,
        extra_data={
            'gesamtbetrag': gesamtbetrag_rappen,
            'manual_override': False,
            'effective_tip': event.trinkgeld_rappen,
            'tip_percentage': round((event.trinkgeld_rappen / event.rechnungsbetrag_rappen) * 100, 1),
            'accepted_suggested': True
        }
    )
    
    _remember_own_total(event_id, None)
    if _in_settle():
        return _billbro_return(event_id)  # Schritt «Abschluss» bestaetigt selbst
    flash('Vorgeschlagenen Gesamtbetrag akzeptiert und Anteile berechnet', 'success')
    return _billbro_return(event_id, 'billbro-share')

@bp.route('/<int:event_id>/reset_bill', methods=['POST'])
@login_required
@before_billbro_finalization
def reset_bill(event_id):
    """Reset bill and totals to start over (organizer only)."""
    event = _get_visible_event_or_404(event_id)

    if not AreaPermissionService.can_settle_billbro(current_user, event):
        flash('Nur der Organisator kann den BillBro zurücksetzen', 'error')
        return _billbro_return(event_id)

    # Clear all bill-related fields
    event.rechnungsbetrag_rappen = None
    event.trinkgeld_rappen = None
    event.gesamtbetrag_rappen = None
    event.betrag_sparsam_rappen = None
    event.betrag_normal_rappen = None
    event.betrag_allin_rappen = None

    # Clear per-participation derived values; Punkte gehoeren zur aufgehobenen Auswertung (A-022).
    participations = Participation.query.filter_by(event_id=event_id).all()
    for participation in participations:
        participation.diff_amount_rappen = None
        participation.rank = None
        participation.points = None
        participation.calculated_share_rappen = None

    db.session.commit()
    deleted = AccountingService.reset_claims_for_event(event)

    SecurityService.log_audit_event(
        AuditAction.BILLBRO_ENTER_BILL, 'event', event.id,
        extra_data={
            'event_id': event.id,
            'action': 'reset_bill',
            'claims_deleted': deleted,
        }
    )

    flash('BillBro zurückgesetzt. Bitte Rechnungsbetrag erneut eingeben.', 'info')
    return _billbro_return(event_id, 'billbro-attendance')

@bp.route('/<int:event_id>/share_whatsapp')
@login_required
def share_whatsapp(event_id):
    """Generate WhatsApp share link"""
    event = _get_visible_event_or_404(event_id)
    
    if not event.rechnungsbetrag_rappen:
        flash('Rechnungsbetrag muss zuerst eingegeben werden', 'error')
        return redirect(url_for('billbro.index', event_id=event_id))
    
    # Create WhatsApp message
    # Handle both Enum and string values (migration compatibility)
    event_type = event.event_typ.value if hasattr(event.event_typ, 'value') else str(event.event_typ)
    message = f"🍽️ BillBro Ergebnisse - {event_type}\n"
    message += f"📅 {event.display_date}\n"
    if event.restaurant:
        message += f"🏪 {event.restaurant}\n"
    message += f"\n💰 Rechnungsbetrag: {event.rechnungsbetrag_rappen / 100:.2f} CHF\n"
    message += f"💡 Trinkgeld (7%): {event.trinkgeld_rappen / 100:.2f} CHF\n"
    message += f"💵 Gesamtbetrag: {event.gesamtbetrag_rappen / 100:.2f} CHF\n\n"
    
    if event.supports_ggl:
        participations = Participation.query.filter_by(
            event_id=event_id,
            billbro_attending=True
        ).filter(
            Participation.guess_bill_amount_rappen.isnot(None)
        ).order_by(Participation.rank.asc()).all()

        if participations:
            message += "🏆 Rangliste:\n"
            for participation in participations[:5]:  # Top 5
                message += f"{participation.rank}. {participation.member.display_spirit_rufname}: "
                message += f"{participation.guess_bill_amount_rappen / 100:.2f} CHF "
                message += f"(±{participation.diff_amount_rappen / 100:.2f} CHF)\n"
    
    # Add individual shares with participant details
    message += f"\n💸 Anteile pro Person:\n"

    for kind, key, label in BillBroShareService.GROUPS:
        message += f"{label}:\n"
        participants = sorted((p for p in event.participations if p.billbro_attending and p.esstyp == kind), key=lambda p: p.member_id)
        if not participants:
            message += "  Keine Teilnehmenden\n"
        for part in participants:
            name = part.member.display_spirit_rufname
            share = BillBroShareService.stored_share(event, part)
            amount = f"{share / 100:.2f} CHF" if share is not None else 'Nicht berechnet'
            message += f"  • {name}: {amount}\n"

    # Encode for WhatsApp
    import urllib.parse
    encoded_message = urllib.parse.quote(message)
    whatsapp_url = f"https://wa.me/?text={encoded_message}"
    
    return redirect(whatsapp_url)

@bp.route('/<int:event_id>/update_guess', methods=['POST'])
@login_required
@before_billbro_finalization
def update_guess(event_id):
    """Reset Esstyp / GGL guess so the member can re-enter."""
    event = _get_visible_event_or_404(event_id)
    
    # Check if user is participating
    participation = Participation.query.filter_by(
        member_id=current_user.id,
        event_id=event_id
    ).first()
    
    if not participation or not participation.billbro_attending:
        flash('Du nimmst nicht an diesem Event teil.', 'error')
        return redirect(url_for('events.detail', event_id=event_id, tab='billbro'))

    if event.billbro_closed:
        flash('BillBro ist geschlossen – keine Änderungen mehr möglich', 'error')
        return redirect(url_for('events.detail', event_id=event_id, tab='billbro'))

    if guess_locked(event, participation):
        # Zuruecksetzen und neu schaetzen wuerde die Sperre umgehen.
        flash(GUESS_LOCKED_MESSAGE, 'error')
        return redirect(url_for('events.detail', event_id=event_id, tab='billbro', _anchor='billbro-angaben'))

    # Clear existing guess / esstyp to allow new one
    participation.guess_bill_amount_rappen = None
    participation.esstyp = None
    participation.diff_amount_rappen = None
    participation.rank = None
    participation.points = None
    participation.responded_at = None
    
    db.session.commit()
    
    if event.supports_ggl:
        flash('Schätzung zurückgesetzt - neue Schätzung möglich', 'success')
        anchor = 'billbro-new-guess'
    else:
        flash('Ess-Typ zurückgesetzt - neue Auswahl möglich', 'success')
        anchor = 'billbro-new-esstyp'
    return redirect(url_for('events.detail', event_id=event_id, tab='billbro', _anchor=anchor))

@bp.route('/<int:event_id>/record_guess/<int:member_id>', methods=['POST'])
@login_required
@before_billbro_finalization
def record_guess(event_id, member_id):
    """Record guess for specific member (organizer only)"""
    event = _get_visible_event_or_404(event_id)

    if not event.supports_ggl:
        flash('Schätzungen gibt es nur bei Monatsessen (GGL).', 'info')
        return redirect(url_for('events.detail', event_id=event_id, tab='billbro'))
    
    # Check if user is organizer or admin
    if not AreaPermissionService.can_settle_billbro(current_user, event):
        flash('Nur der Organisator kann Schätzungen eingeben', 'error')
        return redirect(url_for('billbro.index', event_id=event_id))
    
    participation = Participation.query.filter_by(
        member_id=member_id,
        event_id=event_id
    ).first()
    
    if not participation or not participation.billbro_attending:
        flash('Teilnehmer nicht gefunden', 'error')
        return redirect(url_for('billbro.calculator', event_id=event_id))
    
    esstyp = request.form.get('esstyp')
    guess_amount = request.form.get('guess_amount')
    
    if not esstyp:
        flash('Ess-Typ und Schätzung erforderlich', 'error')
        return redirect(url_for('billbro.calculator', event_id=event_id))
    
    # Convert to Rappen
    try:
        guess_rappen = MoneyService.parse_positive_rappen(guess_amount)
    except ValueError as exc:
        return _amount_error(event, 'guess_amount', str(exc))
    if esstyp not in {item.value for item in Esstyp}:
        return _amount_error(event, 'guess_amount', 'Gültigen Ess-Typ auswählen und Schätzung erneut eingeben.')
    if guess_locked(event, participation) and guess_rappen != participation.guess_bill_amount_rappen:
        # Rechnung gespeichert: auch die Organisation aendert keine abgegebene Schaetzung mehr.
        flash(f'Die Rechnung ist schon erfasst. Die Schätzung von {participation.member.display_spirit_rufname} '
              'bleibt, wie sie war.', 'error')
        return redirect(url_for('events.detail', event_id=event_id, tab='billbro'))

    # Check for duplicate guesses (same event, different member)
    existing_guess = Participation.query.filter_by(
        event_id=event_id,
        guess_bill_amount_rappen=guess_rappen
    ).filter(Participation.member_id != member_id).first()
    if existing_guess:
        flash('Diese Schätzung wurde bereits abgegeben. Wähle einen anderen Betrag.', 'error')
        return redirect(url_for('billbro.calculator', event_id=event_id))
    
    # Update participation
    participation.esstyp = Esstyp(esstyp)
    participation.guess_bill_amount_rappen = guess_rappen
    participation.responded_at = datetime.utcnow()
    
    # Calculate difference if actual bill is known
    if event.rechnungsbetrag_rappen:
        participation.diff_amount_rappen = abs(
            guess_rappen - event.rechnungsbetrag_rappen
        )
    
    db.session.commit()
    
    # Log audit event
    SecurityService.log_audit_event(
        AuditAction.BILLBRO_RECORD_GUESS, 'participation', participation.id,
        extra_data={
            'event_id': event_id,
            'member_id': member_id,
            'guess_amount': guess_rappen,
            'esstyp': esstyp
        }
    )
    
    flash(f'Schätzung für {participation.member.display_spirit_rufname} gespeichert', 'success')
    return redirect(url_for('billbro.calculator', event_id=event_id))

@bp.route('/<int:event_id>/calculator')
@login_required
def calculator(event_id):
    """Mobile calculator view for organizers"""
    event = _get_visible_event_or_404(event_id)
    
    # Check if user is organizer or admin
    if not AreaPermissionService.can_settle_billbro(current_user, event):
        flash('Nur der Organisator kann den Rechner verwenden', 'error')
        return redirect(url_for('events.detail', event_id=event_id))
    
    return render_template('billbro/calculator.html', event=event)

@bp.route('/<int:event_id>/export_pdf')
@login_required
def export_pdf(event_id):
    """Export results as PDF"""
    event = _get_visible_event_or_404(event_id)
    
    # Check permissions (organizer or admin)
    if not AreaPermissionService.can_manage_event(current_user, event):
        flash('Keine Berechtigung für PDF-Export', 'error')
        return redirect(url_for('events.detail', event_id=event_id))
    
    # Get all participations with guesses
    participations = Participation.query.filter_by(
        event_id=event_id,
        billbro_attending=True
    ).filter(
        Participation.guess_bill_amount_rappen.isnot(None)
    ).order_by(Participation.diff_amount_rappen.asc()).all()
    
    # For now, redirect to results page
    # TODO: Implement actual PDF generation
    flash('PDF-Export noch nicht implementiert', 'info')
    return redirect(url_for('billbro.results', event_id=event_id))

def _mark_attendance(event_id, member_id, attending):
    from backend.services.billbro_attendance import BillBroAttendanceService, AttendanceError
    try:
        BillBroAttendanceService.mark(event_id, member_id, current_user, attending)
    except AttendanceError as exc:
        flash(str(exc), 'error')
    else:
        flash('Anwesenheit gespeichert. Die ursprüngliche Antwort bleibt erhalten.', 'success')
    return _billbro_return(event_id, 'billbro-attendance', step=2)


@bp.route('/<int:event_id>/mark_absent/<int:member_id>', methods=['POST'])
@login_required
@before_billbro_finalization
def mark_absent(event_id, member_id):
    return _mark_attendance(event_id, member_id, False)


@bp.route('/<int:event_id>/mark_present/<int:member_id>', methods=['POST'])
@login_required
@before_billbro_finalization
def mark_present(event_id, member_id):
    return _mark_attendance(event_id, member_id, True)


@bp.route('/<int:event_id>/toggle_status', methods=['POST'])
@login_required
@before_billbro_finalization
def toggle_billbro_status(event_id):
    """Toggle BillBro status (close/reopen) - organizer only"""
    from backend.routes.events import billbro_pending
    event = _get_visible_event_or_404(event_id)
    
    # Check if user is organizer or admin
    if not AreaPermissionService.can_settle_billbro(current_user, event):
        flash('Nur der Organisator kann BillBro-Status ändern', 'error')
        return redirect(url_for('billbro.index', event_id=event_id))
    
    # Toggle status
    if event.billbro_closed:
        # Reopen BillBro. Eine gespeicherte Rechnung bleibt erhalten (B3).
        event.billbro_closed = False
        if _in_settle():
            if event.rechnungsbetrag_rappen:
                flash('Die Runde ist wieder offen. Die Rechnung bleibt gespeichert.', 'info')
        elif event.supports_ggl:
            flash('BillBro wieder geöffnet - Teilnehmer können Schätzungen ändern', 'success')
        else:
            flash('BillBro wieder geöffnet - Teilnehmer können den Ess-Typ ändern', 'success')
    else:
        if _in_settle():
            # Assistent: erst schliessen, wenn bei niemandem Anwesenden Angaben fehlen.
            attending, pending = billbro_pending(event)
            if not attending or pending:
                db.session.rollback()
                flash('Niemand ist als anwesend erfasst.' if not attending else
                      f'Bei {len(pending)} Anwesenden fehlen noch Angaben. Markiere sie als abwesend oder warte auf ihre Eingabe.',
                      'error')
                return _billbro_return(event_id, step=2)
        try:
            # Record actual attendance without inventing an RSVP.
            _close_round(event)
        except ValueError as exc:
            db.session.rollback()
            flash(str(exc), 'error')
            return _billbro_return(event_id, 'billbro-attendance', step=2)
        if _in_settle():
            pass  # der Schritt «Rechnung» zeigt «Runde geschlossen»
        elif event.supports_ggl:
            flash('BillBro abgeschlossen - Schätzungen können nicht mehr geändert werden', 'success')
        else:
            flash('Ess-Typ-Runde abgeschlossen - Ess-Typen können nicht mehr geändert werden', 'success')
    
    db.session.commit()
    
    # Log audit event
    SecurityService.log_audit_event(
        AuditAction.BILLBRO_TOGGLE_STATUS, 'event', event.id,
        extra_data={
            'event_id': event_id,
            'new_status': 'closed' if event.billbro_closed else 'open'
        }
    )

    billbro_anchor = 'billbro-enter-bill' if event.billbro_closed else 'billbro-attendance'
    # Assistent: nach dem Schliessen immer zur Rechnung (auch wenn schon eine gespeichert ist),
    # nach dem Oeffnen zur Anwesenheit.
    return _billbro_return(event_id, billbro_anchor, step=3 if event.billbro_closed else 2)


@bp.route('/<int:event_id>/esstypen', methods=['POST'])
@login_required
@before_billbro_finalization
def organizer_esstyp(event_id):
    """Organisation setzt Ess-Typen fuer Anwesende: nur Events ohne GGL (B4).

    Ein Formular fuer den ganzen Schritt «Anwesenheit»: Ess-Typen speichern
    (``esstyp_<member_id>``), dazu wahlweise eine Person als abwesend/anwesend
    markieren (``absent`` / ``present``) oder die Runde schliessen (``then=close``).
    Nur der Ess-Typ: keine Schaetzung, die urspruengliche Antwort bleibt unberuehrt.
    Bei GGL-Events gibt jede Person Ess-Typ und Schaetzung selbst ein.
    """
    from backend.routes.events import billbro_pending
    event = _get_visible_event_or_404(event_id)

    if not AreaPermissionService.can_settle_billbro(current_user, event):
        flash('Nur die Organisation kann Ess-Typen für andere setzen.', 'error')
        return redirect(url_for('events.detail', event_id=event_id, tab='billbro'))
    if event.supports_ggl:
        flash('Bei Monatsessen geben alle ihren Ess-Typ und ihre Schätzung selbst ein.', 'error')
        return _billbro_return(event_id, step=2)
    if event.billbro_closed:
        flash('Die Runde ist geschlossen. Gehe zurück zur Anwesenheit, um Ess-Typen zu ändern.', 'error')
        return _billbro_return(event_id)

    valid = {item.value for item in Esstyp}
    changed = []
    absent_ids = []
    for part in event.participations:
        raw = request.form.get(f'esstyp_{part.member_id}')
        if not raw or not part.billbro_attending:
            continue
        if raw == 'absent':
            # Auswahl «Abwesend» in der Liste: nach dem Speichern der Ess-Typen markieren (B2).
            absent_ids.append(part.member_id)
            continue
        if raw not in valid:
            db.session.rollback()
            flash('Bitte einen gültigen Ess-Typ wählen.', 'error')
            return _billbro_return(event_id, step=2)
        if part.esstyp is None or part.esstyp.value != raw:
            part.esstyp = Esstyp(raw)
            changed.append((part.id, part.member_id, raw))
    db.session.commit()
    for part_id, member_id, raw in changed:
        SecurityService.log_audit_event(
            AuditAction.BILLBRO_RECORD_GUESS, 'participation', part_id,
            extra_data={'event_id': event_id, 'member_id': member_id, 'esstyp': raw,
                        'set_by_organizer': True}
        )

    # Gleiche Regel wie mark_absent / mark_present; Ess-Typen sind schon gespeichert.
    from backend.services.billbro_attendance import BillBroAttendanceService, AttendanceError
    present_id = request.form.get('present', type=int)
    marks = [(member_id, False) for member_id in absent_ids]
    if present_id:
        marks.append((present_id, True))
    for member_id, attending in marks:
        try:
            BillBroAttendanceService.mark(event_id, member_id, current_user, attending)
        except AttendanceError as exc:
            flash(str(exc), 'error')
            return _billbro_return(event_id, 'billbro-attendance', step=2)
    if present_id:
        return _billbro_return(event_id, 'billbro-attendance', step=2)

    if request.form.get('then') == 'close':
        event = _get_visible_event_or_404(event_id)
        attending, pending = billbro_pending(event)
        if not attending or pending:
            names = ', '.join(p.member.display_spirit_rufname for p in pending)
            flash('Niemand ist als anwesend erfasst.' if not attending else
                  f'Ess-Typ fehlt noch für: {names}. Wähle ihn oder markiere die Person als abwesend.', 'error')
            return _billbro_return(event_id, step=2)
        _close_round(event)
        db.session.commit()
        SecurityService.log_audit_event(
            AuditAction.BILLBRO_TOGGLE_STATUS, 'event', event.id,
            extra_data={'event_id': event_id, 'new_status': 'closed'}
        )
        return _billbro_return(event_id, 'billbro-enter-bill', step=3)

    if changed and not _in_settle():
        flash('Ess-Typen gespeichert.', 'success')
    return _billbro_return(event_id, 'billbro-attendance', step=2)

def _correction_values(form):
    """Formularwerte der Korrektur als dict fuer Service und Template.

    Der Schritt «Aendern» hat je Person ein einziges Auswahlfeld ``person_<id>``
    (``absent`` oder ein Ess-Typ). Es wird hier in die Felder des Service
    uebersetzt (``attendance_<id>`` / ``esstyp_<id>``); diese werden weiterhin
    auch direkt angenommen (versteckte Felder im Schritt «Pruefen»).
    """
    kinds = {item.value for item in Esstyp}
    values = {key: form.get(key) for key in form}
    for key in [k for k in values if k.startswith('person_')]:
        raw = values.pop(key)
        suffix = key[len('person_'):]
        if raw == 'absent':
            values[f'attendance_{suffix}'] = 'absent'
        elif raw in kinds or not raw:
            values[f'attendance_{suffix}'] = 'present'
            values[f'esstyp_{suffix}'] = raw
        else:
            values[f'attendance_{suffix}'] = raw
    return values


def _correction_people(parts, values):
    """Zeilen fuer «Anwesenheit und Ess-Typ»: gewaehlter Wert je Person, getrennt
    nach oben (anwesend oder neu als anwesend gewaehlt) und «Nicht anwesend»."""
    kinds = {item.value for item in Esstyp}
    present, absent = [], []
    for part in parts:
        stored_kind = part.esstyp.value if part.esstyp else ''
        attendance = values.get(f'attendance_{part.id}', 'present' if part.billbro_attending else 'absent')
        kind = values.get(f'esstyp_{part.id}', stored_kind)
        if attendance == 'absent':
            selected, invalid = 'absent', False
        elif attendance == 'present':
            selected, invalid = kind, bool(kind) and kind not in kinds
        else:
            selected, invalid = attendance, True
        row = dict(part=part, selected=selected or '', invalid=invalid,
                   stored_kind=stored_kind if part.billbro_attending else None)
        (present if part.billbro_attending or selected != 'absent' else absent).append(row)
    return present, absent


@bp.route('/<int:event_id>/correction', methods=['GET', 'POST'])
@login_required
def correction(event_id):
    """Abrechnung korrigieren in 3 Schritten: Aendern, Pruefen, Gespeichert (UX-2 Nachbesserung).

    Fachlogik unveraendert im BillBroCorrectionService: lesende Vorschau mit
    signiertem Token, gespeichert wird erst mit ``action=confirm``. ``action=edit``
    fuehrt von «Pruefen» zurueck zu «Aendern» und behaelt alle Eingaben.
    """
    from backend.services.billbro_correction import BillBroCorrectionService, CorrectionError
    from backend.models.billbro_correction import BillBroCorrection
    event = _get_visible_event_or_404(event_id)
    if not AreaPermissionService.can_manage_event(current_user, event):
        abort(403)
    values = _correction_values(request.form) if request.method == 'POST' else dict(
        total=f'{(event.gesamtbetrag_rappen or 0) / 100:.2f}',
        invoice=f'{(event.rechnungsbetrag_rappen or 0) / 100:.2f}',
        paid_by=event.bill_paid_by.value if event.bill_paid_by else '',
        payer_member_id=str(event.bill_payer_member_id or ''), reason='')
    preview = None
    error = None
    action = request.form.get('action') if request.method == 'POST' else None
    if action == 'confirm':
        try:
            _, changed = BillBroCorrectionService.confirm(event_id, current_user, request.form.get('preview_token'))
        except CorrectionError as exc:
            db.session.rollback()
            error = str(exc)
        else:
            if not changed:
                flash('Diese Korrektur wurde bereits gespeichert.', 'info')
            return redirect(url_for('billbro.correction', event_id=event_id, gespeichert=1))
    elif request.method == 'POST' and action != 'edit':
        try:
            preview = BillBroCorrectionService.preview(event_id, current_user, values)
        except CorrectionError as exc:
            db.session.rollback()
            error = str(exc)
    correction_parts = BillBroCorrectionService.candidates(event, list(event.participations))
    members = {p.member_id: p.member.display_spirit_rufname for p in correction_parts}
    history = BillBroCorrection.query.filter_by(event_id=event_id).order_by(BillBroCorrection.id.desc()).all()
    if preview:
        # Nur Personen zeigen, die vorher oder nachher dabei sind bzw. GGL-Werte haben.
        preview['rows'] = [r for r in preview['rows'] if r['before_attending'] or r['after_attending']]
        preview['ggl_rows'] = [r for r in preview['ggl_rows']
                               if r['before']['rank'] is not None or r['after']['rank'] is not None]
    step = 2 if preview else (3 if request.method == 'GET' and request.args.get('gespeichert') and history else 1)
    people, absent_people = _correction_people(correction_parts, values)
    # UX-2 A2/B5: Vereinskorrektur anbieten, sobald die einfache Korrektur gesperrt ist
    # (Zahlungen, abgeschlossene Posten, Bankzuordnung oder Buchung zum Event).
    has_payments = event.is_paid_by_club and BillBroCorrectionService.needs_finance_path(event)
    return render_template('events/billbro_correction.html', event=event, values=values, step=step,
                           preview=preview, error=error, members=members, history=history,
                           people=people, absent_people=absent_people,
                           has_payments=has_payments), 400 if error else 200


@bp.route('/<int:event_id>/correction-drafts', methods=['GET', 'POST'])
@login_required
def correction_drafts(event_id):
    from backend.services.billbro_drafts import BillBroDraftService
    from backend.services.billbro_correction import CorrectionError, state_digest
    from backend.models.billbro_correction_draft import BillBroCorrectionDraft
    event = _get_visible_event_or_404(event_id)
    try:
        BillBroDraftService.require_actor(event, current_user)
    except CorrectionError:
        abort(403)
    can_prepare = AreaPermissionService.can_manage_event(current_user, event)
    if request.method == 'POST' and not can_prepare:
        abort(403)
    values = request.form if request.method == 'POST' else dict(
        invoice=f'{(event.rechnungsbetrag_rappen or 0)/100:.2f}',
        total=f'{(event.gesamtbetrag_rappen or 0)/100:.2f}', paid_by='vereinskonto', reason='')
    preview, error = None, None
    if request.method == 'POST':
        try:
            action = request.form.get('action', 'preview')
            if action == 'save':
                _, changed = BillBroDraftService.save(event_id, current_user, request.form.get('preview_token'))
                flash('Entwurf gespeichert. Die Abrechnung bleibt unverändert.' if changed else 'Entwurf war bereits gespeichert.', 'success')
                return redirect(url_for('billbro.correction_drafts', event_id=event_id))
            if action == 'withdraw':
                BillBroDraftService.withdraw(event_id, request.form.get('draft_id', type=int), current_user, request.form.get('withdraw_reason'))
                flash('Entwurf zurückgezogen. Die Abrechnung bleibt unverändert.', 'success')
                return redirect(url_for('billbro.correction_drafts', event_id=event_id))
            if action != 'preview':
                raise CorrectionError('Unbekannte Entwurfsaktion.')
            preview = BillBroDraftService.preview(event_id, current_user, request.form)
        except CorrectionError as exc:
            db.session.rollback()
            error = str(exc)
    correction_parts = BillBroDraftService.candidates(event, list(event.participations))
    drafts = BillBroCorrectionDraft.query.filter_by(event_id=event_id).order_by(BillBroCorrectionDraft.id.desc()).all()
    state_hash = state_digest(BillBroDraftService.load(event_id, current_user)[4])
    return render_template('events/billbro_drafts.html', event=event, values=values, preview=preview,
        error=error, can_prepare=can_prepare, can_approve=AreaPermissionService.has_scope(current_user, 'accounting_write'), paid_draft=True, correction_parts=correction_parts,
        members={p.member_id:p.member.display_spirit_rufname for p in correction_parts}, drafts=drafts,
        current={d.id: state_digest(d.before_json) == state_hash for d in drafts}), 400 if error else 200


@bp.route('/<int:event_id>/correction-drafts/<int:draft_id>/approve', methods=['GET','POST'])
@login_required
def correction_approval(event_id,draft_id):
    from backend.services.billbro_finance import BillBroFinanceService as Service
    from backend.services.billbro_correction import CorrectionError
    event=_get_visible_event_or_404(event_id)
    try:
        Service.require_actor(event,current_user)
    except CorrectionError:
        abort(403)
    try:
        draft=Service.get_draft(event_id,draft_id)
    except CorrectionError:
        abort(404)
    error=None
    if request.method=='POST':
        try:
            if request.form.get('action')=='return':
                Service.return_draft(event_id,draft_id,current_user,request.form.get('reason'))
                flash('Entwurf mit Grund zur Bearbeitung zurückgegeben. Die Abrechnung bleibt unverändert.','success')
            elif request.form.get('action')=='approve':
                _,changed=Service.approve(event_id,draft_id,current_user,request.form.get('approval_token'))
                flash('Finanzkorrektur bestätigt. Es wurde nichts überwiesen.' if changed else 'Bereits bestätigt; keine zweite Änderung.','success')
            else:
                raise CorrectionError('Unbekannte Aktion.')
            return redirect(url_for('billbro.correction_drafts',event_id=event_id))
        except CorrectionError as exc:
            error=str(exc)
    preview=None
    try:
        preview=Service.approval_preview(event_id,draft_id,current_user)
    except CorrectionError as exc:
        error=error or str(exc)
    return render_template('events/billbro_approval.html',event=event,draft=draft,preview=preview,
        error=error,values=request.form),400 if error else 200


@bp.route('/<int:event_id>/correction-balances')
@login_required
def correction_balances(event_id):
    from backend.services.billbro_drafts import BillBroDraftService
    from backend.services.billbro_correction import CorrectionError
    from backend.models.accounting import MemberClaim
    from backend.models.bank_payment_allocation import BankPaymentAllocation
    from backend.models.claim_refund_payment import ClaimRefundPayment
    event=_get_visible_event_or_404(event_id)
    can_view_all = (AreaPermissionService.can_manage_event(current_user,event) or
                    AreaPermissionService.has_scope(current_user,'accounting_read'))
    query=MemberClaim.query.filter_by(event_id=event_id,creditor_member_id=None)
    if not can_view_all:
        query=query.filter_by(member_id=current_user.id)
    claims=query.order_by(MemberClaim.member_id).all()
    if not can_view_all and not claims:
        abort(403)
    receipts={c.id:[] for c in claims}; refunds={c.id:[] for c in claims}
    for row in BankPaymentAllocation.query.filter(BankPaymentAllocation.claim_id.in_(receipts),BankPaymentAllocation.kind=='claim').order_by(BankPaymentAllocation.id):
        receipts[row.claim_id].append(row)
    for row in ClaimRefundPayment.query.filter(ClaimRefundPayment.claim_id.in_(refunds)).order_by(ClaimRefundPayment.id):
        refunds[row.claim_id].append(row)
    return render_template('events/billbro_balances.html',event=event,claims=claims,receipts=receipts,refunds=refunds,
        can_view_all=can_view_all, can_approve=AreaPermissionService.has_scope(current_user,'accounting_write'),
        can_read_finance=AreaPermissionService.has_scope(current_user,'accounting_read'))
