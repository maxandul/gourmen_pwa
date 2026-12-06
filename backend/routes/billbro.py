from backend.routes.billbro_guard import before_billbro_finalization
from backend.services.area_permissions import AreaPermissionService
from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify, abort
from flask_login import login_required, current_user
from flask_wtf import FlaskForm
from wtforms import SelectField, StringField, SubmitField
from wtforms.validators import DataRequired, Optional
from backend.extensions import db
from backend.models.event import BillPaidBy, Event
from backend.models.participation import Participation, Esstyp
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


def _amount_error(event, field, message):
    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        return jsonify(error=message, errors={field or 'gesamtbetrag_manual': message}), 400
    return render_template('events/billbro_amount_error.html', event=event, field=field, error=message,
        value=request.form.get(field, '') if field else '', esstyp=request.form.get('esstyp', ''),
        labels={'guess_amount': 'Schätzung (CHF)', 'rechnungsbetrag': 'Rechnungsbetrag (CHF)',
                'gesamtbetrag_manual': 'Gesamtbetrag (CHF)'}), 400


def _flash_notification_result(result):
    status = result.get('status')
    category = 'warning' if status in ('partial', 'failed') else ('success' if result.get('sent_count', 0) else 'info')
    flash(result.get('message', 'Benachrichtigung konnte nicht verarbeitet werden.'), category)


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
    """Keep old event links working through the canonical BillBro tab."""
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
    
    return redirect(url_for('events.detail', event_id=event.id, tab='billbro'))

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
        return redirect(url_for('events.detail', event_id=event_id, tab='billbro'))

    if event.billbro_closed:
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return jsonify({'error': 'BillBro ist geschlossen'}), 400
        flash('BillBro ist geschlossen – keine Änderungen mehr möglich', 'error')
        return redirect(url_for('events.detail', event_id=event_id, tab='billbro'))
    
    form = BillBroForm()
    if not form.validate() or not form.esstyp.data or form.esstyp.data == '':
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return jsonify({'error': 'Bitte wähle einen Ess-Typ.'}), 400
        flash('Bitte wähle einen Ess-Typ.', 'error')
        return redirect(url_for('events.detail', event_id=event_id, tab='billbro'))

    guess_rappen = None
    if event.supports_ggl:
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
            return redirect(url_for('events.detail', event_id=event_id, tab='billbro'))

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
    GGLService.refresh_event_points(event)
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

    success_msg = 'Schätzung gespeichert' if event.supports_ggl else 'Ess-Typ gespeichert'
    
    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        payload = {
            'success': True,
            'message': success_msg,
            'esstyp': form.esstyp.data
        }
        if guess_rappen is not None:
            payload['guess_amount'] = MoneyService.to_franken(guess_rappen)
        return jsonify(payload)
    
    flash(success_msg, 'success')
    anchor = 'billbro-my-guess' if event.supports_ggl else 'billbro-my-esstyp'
    return redirect(url_for('events.detail', event_id=event_id, tab='billbro', _anchor=anchor))


# Ergebnisse-Seite entfernt; Rangliste wird direkt in BillBro angezeigt

# Import here to avoid circular imports

@bp.route('/<int:event_id>/enter_bill', methods=['POST'])
@login_required
@before_billbro_finalization
def enter_bill(event_id):
    """Enter actual bill amount (organizer only)"""
    event = _get_visible_event_or_404(event_id)
    
    # Check if user is organizer or admin
    if not AreaPermissionService.can_manage_event(current_user, event):
        flash('Nur der Organisator kann den Rechnungsbetrag eingeben', 'error')
        return redirect(url_for('events.detail', event_id=event_id, tab='billbro'))
    
    try:
        rechnungsbetrag_rappen = MoneyService.parse_positive_rappen(request.form.get('rechnungsbetrag'))
    except ValueError as exc:
        return _amount_error(event, 'rechnungsbetrag', str(exc))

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
    
    # Log audit event
    SecurityService.log_audit_event(
        AuditAction.BILLBRO_ENTER_BILL, 'event', event.id,
        extra_data={
            'rechnungsbetrag': rechnungsbetrag_rappen,
            'tip': tip_rappen,
            'supports_ggl': event.supports_ggl,
        }
    )
    
    flash('Rechnungsbetrag eingegeben - bitte Gesamtbetrag bestätigen oder anpassen', 'info')
    return redirect(url_for('events.detail', event_id=event_id, tab='billbro', _anchor='billbro-tip-suggestion'))

@bp.route('/<int:event_id>/set_payment', methods=['POST'])
@login_required
@before_billbro_finalization
def set_payment(event_id):
    """Zahlweg der Rechnung festlegen: Vereinskonto oder Mitglied (Organisator)."""
    event = _get_visible_event_or_404(event_id)

    if not AreaPermissionService.can_manage_event(current_user, event):
        flash('Nur der Organisator kann den Zahlweg festlegen', 'error')
        return redirect(url_for('events.detail', event_id=event_id, tab='billbro'))

    paid_by = request.form.get('paid_by')
    if paid_by not in (BillPaidBy.VEREINSKONTO.value, BillPaidBy.MITGLIED.value):
        flash('Ungültiger Zahlweg', 'error')
        return redirect(url_for('events.detail', event_id=event_id, tab='billbro'))

    payer_member_id = request.form.get('payer_member_id', type=int)
    if paid_by == BillPaidBy.MITGLIED.value:
        payer_participates = any(
            p.billbro_attending and p.member_id == payer_member_id
            for p in event.participations
        )
        if not payer_member_id or not payer_participates:
            flash('Bitte ein teilnehmendes Mitglied als Zahler wählen', 'error')
            return redirect(url_for(
                'events.detail', event_id=event_id, tab='billbro',
                _anchor='billbro-payment',
            ))
        event.bill_paid_by = BillPaidBy.MITGLIED
        event.bill_payer_member_id = payer_member_id
    else:
        event.bill_paid_by = BillPaidBy.VEREINSKONTO
        event.bill_payer_member_id = None

    db.session.commit()

    SecurityService.log_audit_event(
        AuditAction.BILLBRO_SET_TOTAL, 'event', event.id,
        extra_data={
            'action': 'set_payment',
            'paid_by': paid_by,
            'payer_member_id': event.bill_payer_member_id,
        }
    )

    if event.is_paid_by_club:
        flash('Zahlweg gespeichert: Die Rechnung geht aufs Vereinskonto.', 'success')
    else:
        flash(
            f'Zahlweg gespeichert: {event.bill_payer.display_name} legt aus, '
            'die Anteile gehen direkt an ihn.',
            'success',
        )
    return redirect(url_for(
        'events.detail', event_id=event_id, tab='billbro', _anchor='billbro-payment',
    ))


@bp.route('/<int:event_id>/start_session', methods=['POST'])
@login_required
def start_session(event_id):
    """Start BillBro session and notify all participants (organizer only)"""
    event = _get_visible_event_or_404(event_id)

    if not event.supports_ggl:
        flash('Schätz-Benachrichtigungen gibt es nur bei Monatsessen (GGL).', 'info')
        return redirect(url_for('events.detail', event_id=event_id, tab='billbro'))
    
    # Check if user is organizer or admin
    if not AreaPermissionService.can_manage_event(current_user, event):
        flash('Nur der Organisator kann BillBro starten', 'error')
        return redirect(url_for('events.detail', event_id=event_id, tab='billbro'))
    
    # Get all participating members (billbro_attending=True)
    participating_members = [p.member_id for p in event.participations if p.billbro_attending]
    
    if not participating_members:
        flash('Keine Teilnehmer gefunden', 'error')
        return redirect(url_for('events.detail', event_id=event_id, tab='billbro'))
    
    # Send push notifications to all participants
    result = NotifierService.send_billbro_start_result(event_id, participating_members)
    
    # Log audit event
    SecurityService.log_audit_event(
        AuditAction.BILLBRO_START_SESSION, 'event', event.id,
        extra_data={
            'event_id': event_id,
            'participants_targeted': len(participating_members),
            'participants_notified': result.get('sent_members_count', 0),
            'notification_success': result.get('sent_count', 0) > 0,
            'notification_status': result.get('status'),
            'devices_sent': result.get('sent_count', 0),
            'devices_failed': result.get('failed_count', 0)
        }
    )
    
    _flash_notification_result(result)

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
    if not AreaPermissionService.can_manage_event(current_user, event):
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
    result = NotifierService.send_billbro_reminder_result(event_id, pending_participants)
    
    # Log audit event
    SecurityService.log_audit_event(
        AuditAction.BILLBRO_SEND_REMINDER, 'event', event.id,
        extra_data={
            'event_id': event_id,
            'pending_participants': len(pending_participants),
            'participants_notified': result.get('sent_members_count', 0),
            'notification_success': result.get('sent_count', 0) > 0,
            'notification_status': result.get('status'),
            'devices_sent': result.get('sent_count', 0),
            'devices_failed': result.get('failed_count', 0)
        }
    )
    
    _flash_notification_result(result)

    return redirect(url_for('events.detail', event_id=event_id, tab='billbro'))

@bp.route('/<int:event_id>/set_total', methods=['POST'])
@login_required
def set_total(event_id):
    """Set final total amount and calculate shares (organizer only)"""
    event = _get_visible_event_or_404(event_id)
    
    # Check if user is organizer or admin
    if not AreaPermissionService.can_manage_event(current_user, event):
        flash('Nur der Organisator kann den Gesamtbetrag festlegen', 'error')
        return redirect(url_for('events.detail', event_id=event_id, tab='billbro'))
    
    if not event.rechnungsbetrag_rappen:
        flash('Rechnungsbetrag muss zuerst eingegeben werden', 'error')
        return redirect(url_for('events.detail', event_id=event_id, tab='billbro'))
    
    gesamtbetrag_manual = request.form.get('gesamtbetrag_manual')
    if not gesamtbetrag_manual:
        # If no manual amount provided, use automatic calculation
        auto_total = event.rechnungsbetrag_rappen + (event.trinkgeld_rappen or 0)
        gesamtbetrag_rappen = ((auto_total + 999) // 1000) * 1000  # Round to next 10 CHF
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
        return _amount_error(event, 'gesamtbetrag_manual' if request.form.get('gesamtbetrag_manual') else None, str(exc))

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
    
    is_manual = gesamtbetrag_manual is not None
    flash(f'Gesamtbetrag {"manuell " if is_manual else "automatisch "}festgelegt und Anteile berechnet', 'success')
    return redirect(url_for('events.detail', event_id=event_id, tab='billbro', _anchor='billbro-share'))

@bp.route('/<int:event_id>/undo_final', methods=['POST'])
@login_required
@before_billbro_finalization
def undo_final(event_id):
    """Reopen finalization to allow adjusting totals again (organizer only)."""
    event = _get_visible_event_or_404(event_id)

    if not AreaPermissionService.can_manage_event(current_user, event):
        flash('Nur der Organisator kann die Finalisierung aufheben', 'error')
        return redirect(url_for('events.detail', event_id=event_id, tab='billbro'))

    if not event.gesamtbetrag_rappen:
        flash('Es gibt keinen finalen Gesamtbetrag zum Aufheben', 'info')
        return redirect(url_for('events.detail', event_id=event_id, tab='billbro'))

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
    return redirect(url_for('events.detail', event_id=event_id, tab='billbro', _anchor='billbro-tip-suggestion'))

@bp.route('/<int:event_id>/accept_suggested_total', methods=['POST'])
@login_required
def accept_suggested_total(event_id):
    """Accept the automatically suggested total amount (organizer only)"""
    event = _get_visible_event_or_404(event_id)
    
    # Check if user is organizer or admin
    if not AreaPermissionService.can_manage_event(current_user, event):
        flash('Nur der Organisator kann den Gesamtbetrag festlegen', 'error')
        return redirect(url_for('events.detail', event_id=event_id, tab='billbro'))
    
    if not event.rechnungsbetrag_rappen:
        flash('Rechnungsbetrag muss zuerst eingegeben werden', 'error')
        return redirect(url_for('events.detail', event_id=event_id, tab='billbro'))
    
    # Calculate suggested total (rounded to next 10 CHF)
    auto_total = event.rechnungsbetrag_rappen + (event.trinkgeld_rappen or 0)
    gesamtbetrag_rappen = ((auto_total + 999) // 1000) * 1000
    
    if not _valid_total(event, gesamtbetrag_rappen):
        return _amount_error(event, None, 'Gesamtbetrag liegt ausserhalb des gültigen Bereichs. Rechnung und Trinkgeld prüfen.')

    try:
        BillBroShareService.finalize(event, gesamtbetrag_rappen, current_user)
    except ShareError as exc:
        return _amount_error(event, 'gesamtbetrag_manual' if request.form.get('gesamtbetrag_manual') else None, str(exc))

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
    
    flash('Vorgeschlagenen Gesamtbetrag akzeptiert und Anteile berechnet', 'success')
    return redirect(url_for('events.detail', event_id=event_id, tab='billbro', _anchor='billbro-share'))

@bp.route('/<int:event_id>/reset_bill', methods=['POST'])
@login_required
@before_billbro_finalization
def reset_bill(event_id):
    """Reset bill and totals to start over (organizer only)."""
    event = _get_visible_event_or_404(event_id)

    if not AreaPermissionService.can_manage_event(current_user, event):
        flash('Nur der Organisator kann den BillBro zurücksetzen', 'error')
        return redirect(url_for('events.detail', event_id=event_id, tab='billbro'))

    # Clear all bill-related fields
    event.rechnungsbetrag_rappen = None
    event.trinkgeld_rappen = None
    event.gesamtbetrag_rappen = None
    event.betrag_sparsam_rappen = None
    event.betrag_normal_rappen = None
    event.betrag_allin_rappen = None

    # Clear per-participation derived values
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
    return redirect(url_for('events.detail', event_id=event_id, tab='billbro', _anchor='billbro-attendance'))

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
                message += f"{participation.rank}. {participation.member.display_name}: "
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
            name = part.member.rufname or part.member.vorname
            if part.member.spirit_animal:
                name = f"{part.member.spirit_animal} {name}"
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
    
    # Clear existing guess / esstyp to allow new one
    participation.guess_bill_amount_rappen = None
    participation.esstyp = None
    participation.diff_amount_rappen = None
    participation.rank = None
    participation.points = None
    GGLService.refresh_event_points(event)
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
    if not AreaPermissionService.can_manage_event(current_user, event):
        flash('Nur der Organisator kann Schätzungen eingeben', 'error')
        return redirect(url_for('billbro.index', event_id=event_id))

    if event.billbro_closed:
        flash('BillBro ist geschlossen – keine Änderungen mehr möglich', 'error')
        return redirect(url_for('events.detail', event_id=event_id, tab='billbro'))
    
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
    
    # Calculate difference if actual bill is known
    if event.rechnungsbetrag_rappen:
        participation.diff_amount_rappen = abs(
            guess_rappen - event.rechnungsbetrag_rappen
        )
    GGLService.refresh_event_points(event)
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
    
    flash(f'Schätzung für {participation.member.display_name} gespeichert', 'success')
    return redirect(url_for('billbro.calculator', event_id=event_id))

@bp.route('/<int:event_id>/calculator')
@login_required
def calculator(event_id):
    """Keep organizer calculator links on the current Event workflow."""
    event = _get_visible_event_or_404(event_id)
    
    # Check if user is organizer or admin
    if not AreaPermissionService.can_manage_event(current_user, event):
        flash('Nur der Organisator kann den Rechner verwenden', 'error')
        return redirect(url_for('events.detail', event_id=event_id))
    
    return redirect(url_for('events.detail', event_id=event.id, tab='billbro'))

@bp.route('/<int:event_id>/export_pdf')
@login_required
def export_pdf(event_id):
    """Export results as PDF"""
    event = _get_visible_event_or_404(event_id)
    
    # Check permissions (organizer or admin)
    if not AreaPermissionService.can_manage_event(current_user, event):
        flash('Keine Berechtigung für PDF-Export', 'error')
        return redirect(url_for('events.detail', event_id=event_id))
    
    # No PDF is generated; return to the existing results in the Event tab.
    flash('PDF-Export noch nicht implementiert', 'info')
    return redirect(url_for('events.detail', event_id=event.id, tab='billbro'))

def _mark_attendance(event_id, member_id, attending):
    from backend.services.billbro_attendance import BillBroAttendanceService, AttendanceError
    try:
        BillBroAttendanceService.mark(event_id, member_id, current_user, attending)
    except AttendanceError as exc:
        flash(str(exc), 'error')
    else:
        flash('Anwesenheit gespeichert. Die ursprüngliche Antwort bleibt erhalten.', 'success')
    return redirect(url_for('events.detail', event_id=event_id, tab='billbro', _anchor='billbro-attendance'))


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
    event = _get_visible_event_or_404(event_id)
    
    # Check if user is organizer or admin
    if not AreaPermissionService.can_manage_event(current_user, event):
        flash('Nur der Organisator kann BillBro-Status ändern', 'error')
        return redirect(url_for('billbro.index', event_id=event_id))
    
    # Toggle status
    if event.billbro_closed:
        # Reopen BillBro
        event.billbro_closed = False
        if event.supports_ggl:
            flash('BillBro wieder geöffnet - Teilnehmer können Schätzungen ändern', 'success')
        else:
            flash('BillBro wieder geöffnet - Teilnehmer können den Ess-Typ ändern', 'success')
    else:
        # Record actual attendance without inventing an RSVP.
        for part in event.participations:
            if part.billbro_attendance is None:
                part.billbro_attendance = part.billbro_attending
        event.billbro_closed = True
        if event.supports_ggl:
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
    return redirect(url_for('events.detail', event_id=event_id, tab='billbro', _anchor=billbro_anchor))

@bp.route('/<int:event_id>/correction', methods=['GET', 'POST'])
@login_required
def correction(event_id):
    """Explicit unpaid correction: prepare, inspect, then confirm."""
    from backend.services.billbro_correction import BillBroCorrectionService, CorrectionError
    from backend.models.billbro_correction import BillBroCorrection
    event = _get_visible_event_or_404(event_id)
    if not AreaPermissionService.can_manage_event(current_user, event):
        abort(403)
    values = request.form if request.method == 'POST' else dict(
        total=f'{(event.gesamtbetrag_rappen or 0) / 100:.2f}',
        invoice=f'{(event.rechnungsbetrag_rappen or 0) / 100:.2f}',
        paid_by=event.bill_paid_by.value if event.bill_paid_by else '',
        payer_member_id=str(event.bill_payer_member_id or ''), reason='')
    preview = None
    error = None
    if request.method == 'POST':
        try:
            if request.form.get('action') == 'confirm':
                _, changed = BillBroCorrectionService.confirm(event_id, current_user, request.form.get('preview_token'))
                flash('Korrektur mit Historie gespeichert.' if changed else 'Diese Korrektur wurde bereits gespeichert.', 'success')
                return redirect(url_for('billbro.correction', event_id=event_id))
            preview = BillBroCorrectionService.preview(event_id, current_user, request.form)
        except CorrectionError as exc:
            db.session.rollback()
            error = str(exc)
    correction_parts = BillBroCorrectionService.candidates(event, list(event.participations))
    members = {p.member_id: p.member.display_name for p in correction_parts}
    history = BillBroCorrection.query.filter_by(event_id=event_id).order_by(BillBroCorrection.id.desc()).all()
    return render_template('events/billbro_correction.html', event=event, values=values,
                           preview=preview, error=error, members=members, history=history, correction_parts=correction_parts), 400 if error else 200


@bp.route('/<int:event_id>/correction-drafts', methods=['GET', 'POST'])
@login_required
def correction_drafts(event_id):
    from backend.services.billbro_drafts import BillBroDraftService
    from backend.services.billbro_correction import CorrectionError, digest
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
    drafts = BillBroCorrectionDraft.query.filter_by(event_id=event_id, workflow='club_amount').order_by(BillBroCorrectionDraft.id.desc()).all()
    state_hash = digest(BillBroDraftService.load(event_id, current_user)[4])
    return render_template('events/billbro_drafts.html', event=event, values=values, preview=preview,
        error=error, can_prepare=can_prepare, can_approve=AreaPermissionService.has_scope(current_user, 'accounting_write'), paid_draft=True, correction_parts=correction_parts,
        members={p.member_id:p.member.display_name for p in correction_parts}, drafts=drafts,
        current={d.id: digest(d.before_json) == state_hash for d in drafts}), 400 if error else 200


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
                flash('Entwurf mit Grund zur Bearbeitung zurueckgegeben. Abrechnung unveraendert.','success')
            elif request.form.get('action')=='approve':
                _,changed=Service.approve(event_id,draft_id,current_user,request.form.get('approval_token'))
                flash('Finanzkorrektur bestaetigt. Keine Ueberweisung ausgeloest.' if changed else 'Bereits bestaetigt; keine zweite Aenderung.','success')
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
    from backend.models.billbro_settlement import BillBroSettlementObligation, BillBroSettlementPayment
    obligations = BillBroSettlementObligation.query.filter_by(event_id=event_id)
    if not can_view_all:
        obligations = obligations.filter_by(payee_member_id=current_user.id)
    obligations = obligations.order_by(BillBroSettlementObligation.id).all()
    settlement_payments = {o.id: BillBroSettlementPayment.query.filter_by(obligation_id=o.id).order_by(BillBroSettlementPayment.id).all() for o in obligations}
    if not can_view_all and not claims and not obligations:
        abort(403)
    receipts={c.id:[] for c in claims}; refunds={c.id:[] for c in claims}
    for row in BankPaymentAllocation.query.filter(BankPaymentAllocation.claim_id.in_(receipts),BankPaymentAllocation.kind=='claim').order_by(BankPaymentAllocation.id):
        receipts[row.claim_id].append(row)
    for row in ClaimRefundPayment.query.filter(ClaimRefundPayment.claim_id.in_(refunds)).order_by(ClaimRefundPayment.id):
        refunds[row.claim_id].append(row)
    return render_template('events/billbro_balances.html',event=event,claims=claims,receipts=receipts,refunds=refunds,obligations=obligations,settlement_payments=settlement_payments,
        can_view_all=can_view_all, can_approve=AreaPermissionService.has_scope(current_user,'accounting_write'),
        can_read_finance=AreaPermissionService.has_scope(current_user,'accounting_read'))


@bp.route('/<int:event_id>/creditor-change', methods=['GET', 'POST'])
@login_required
def creditor_change(event_id):
    from backend.services.billbro_creditor_change import BillBroCreditorChangeService as Service
    from backend.services.billbro_correction import CorrectionError, digest
    from backend.models.billbro_correction_draft import BillBroCorrectionDraft
    event = _get_visible_event_or_404(event_id)
    try:
        Service.require_actor(event, current_user)
    except CorrectionError:
        abort(403)
    can_prepare = AreaPermissionService.can_manage_event(current_user, event)
    if request.method == 'POST' and not can_prepare:
        abort(403)
    values = request.form if request.method == 'POST' else dict(
        paid_by='mitglied' if event.is_paid_by_club else 'vereinskonto', restaurant_paid_by='unknown')
    preview, error = None, None
    if request.method == 'POST':
        try:
            action = request.form.get('action', 'preview')
            if action == 'save':
                _, changed = Service.save(event_id, current_user, request.form.get('preview_token'))
                flash('Ausgleichsentwurf gespeichert. Abrechnung bleibt unverändert.' if changed else 'Entwurf bereits gespeichert.', 'success')
                return redirect(url_for('billbro.creditor_change', event_id=event_id))
            if action == 'withdraw':
                Service.withdraw(event_id, request.form.get('draft_id', type=int), current_user, request.form.get('reason'))
                flash('Entwurf zurückgezogen. Abrechnung bleibt unverändert.', 'success')
                return redirect(url_for('billbro.creditor_change', event_id=event_id))
            if action != 'preview':
                raise CorrectionError('Unbekannte Ausgleichsaktion.')
            preview = Service.preview(event_id, current_user, request.form)
        except CorrectionError as exc:
            db.session.rollback()
            error = str(exc)
            if request.form.get('action') == 'save':
                try:
                    preview = Service.retry_preview(event_id, current_user, request.form.get('preview_token'))
                except CorrectionError:
                    pass
    _, parts, _, _, state = Service.load(event_id, current_user)
    parts = [p for p in parts if p.id > 0]
    plans = BillBroCorrectionDraft.query.filter_by(event_id=event_id, workflow='creditor_change').order_by(BillBroCorrectionDraft.id.desc()).all()
    from backend.services.billbro_creditor_lifecycle import BillBroCreditorLifecycle
    from backend.models.billbro_creditor_reversal import BillBroCreditorReversal
    active = BillBroCreditorLifecycle.active_activations(event_id)
    active_plans = {h.after_json['creditor_activation']['draft_id']:h.id for h in active}
    from backend.models.billbro_correction import BillBroCorrection
    reversed_plan_ids = {r.activation.after_json['creditor_activation']['draft_id'] for r in BillBroCreditorReversal.query.join(
        BillBroCorrection, BillBroCorrection.id == BillBroCreditorReversal.activation_id).filter(BillBroCorrection.event_id == event_id)}
    return render_template('events/creditor_change.html', event=event, values=values, preview=preview,
        error=error, parts=parts, plans=plans, can_prepare=can_prepare,
        activated=bool(active), active_plans=active_plans, reversed_plan_ids=reversed_plan_ids,
        pending_reversal=bool(BillBroCreditorLifecycle.pending_balances(event_id)),
        can_review=AreaPermissionService.has_scope(current_user, 'accounting_write'),
        current={d.id: digest(d.before_json) == digest(state) for d in plans}), 400 if error else 200


@bp.route('/<int:event_id>/creditor-change/<int:draft_id>/review', methods=['GET', 'POST'])
@login_required
def creditor_change_review(event_id, draft_id):
    from backend.services.billbro_creditor_change import BillBroCreditorChangeService as Service
    from backend.services.billbro_correction import CorrectionError
    event = _get_visible_event_or_404(event_id)
    try:
        Service.require_finance(event, current_user)
    except CorrectionError:
        abort(403)
    try:
        plan = Service.get_plan(event_id, draft_id)
    except CorrectionError:
        abort(404)
    error, preview = None, None
    if request.method == 'POST':
        try:
            action = request.form.get('action')
            if action == 'review':
                Service.review(event_id, draft_id, current_user, request.form.get('review_token'), request.form.get('reason'))
                flash('Klärungsstand bestätigt. Der Zahlweg und die Forderungen sind noch unverändert.', 'success')
            elif action == 'return':
                Service.return_plan(event_id, draft_id, current_user, request.form.get('reason'))
                flash('Ausgleichsentwurf mit Grund zurückgegeben.', 'success')
            else:
                raise CorrectionError('Unbekannte Prüfaktion.')
            return redirect(url_for('billbro.creditor_change', event_id=event_id))
        except CorrectionError as exc:
            error = str(exc)
    try:
        preview = Service.review_preview(event_id, draft_id, current_user)
    except CorrectionError as exc:
        error = error or str(exc)
    return render_template('events/creditor_change_review.html', event=event, plan=plan,
        preview=preview, error=error, values=request.form), 400 if error else 200


@bp.route('/<int:event_id>/creditor-change/<int:draft_id>/activate', methods=['GET', 'POST'])
@login_required
def creditor_change_activate(event_id, draft_id):
    from backend.services.billbro_creditor_activation import BillBroCreditorActivationService as Service
    from backend.services.billbro_correction import CorrectionError
    from backend.models.accounting import BookingDirection
    event = _get_visible_event_or_404(event_id)
    try:
        Service.require_finance(event, current_user)
    except CorrectionError:
        abort(403)
    try:
        plan = Service.get_plan(event_id, draft_id)
    except CorrectionError:
        abort(404)
    preview, error, view = None, None, None
    values = request.form
    if request.method == 'POST':
        try:
            if request.form.get('action') == 'activate':
                Service.activate(event_id, draft_id, current_user, request.form.get('activation_token'))
                flash('Zahlwegwechsel aktiviert. Restforderungen und offene Erstattungen sind getrennt erfasst; keine Überweisung ausgelöst.', 'success')
                return redirect(url_for('billbro.creditor_change', event_id=event_id))
            if request.form.get('action') != 'preview':
                raise CorrectionError('Unbekannte Aktivierungsaktion.')
            preview = Service.activation_preview(event_id, draft_id, current_user, request.form)
        except CorrectionError as exc:
            error = str(exc)
            if request.form.get('action') == 'activate':
                try:
                    preview = Service.retry_activation_preview(event_id, draft_id, current_user, request.form.get('activation_token'))
                    from werkzeug.datastructures import MultiDict
                    allocation = preview['allocation']
                    values = MultiDict({'activation_note': allocation['note']})
                    for mid, amount in allocation['retained'].items():
                        values[f'retained_{mid}'] = f'{amount / 100:.2f}'
                    for mid, source in allocation['income'].items():
                        if source is not None:
                            values[f'income_credit_{mid}'] = str(source)
                    values.setlist('restaurant_booking_ids', [str(i) for i in allocation['restaurant_ids']])
                except CorrectionError:
                    pass
    try:
        e, parts, claims, years, state = Service.load(event_id, current_user)
        view = Service.check_plan(e, parts, claims, years, state, plan)
    except CorrectionError as exc:
        error = error or str(exc)
    return render_template('events/creditor_change_activate.html', event=event, plan=plan, view=view,
        preview=preview, error=error, values=values,
        expense_rows=Service.bank_rows(event_id, BookingDirection.OUT, '6100'),
        income_rows=Service.bank_rows(event_id, BookingDirection.IN, '3310')), 400 if error else 200


@bp.route('/<int:event_id>/creditor-change/<int:activation_id>/reverse', methods=['GET', 'POST'])
@login_required
def creditor_change_reverse(event_id, activation_id):
    from backend.services.billbro_creditor_reversal import BillBroCreditorReversalService as Service
    from backend.services.billbro_correction import CorrectionError
    from werkzeug.datastructures import MultiDict
    event = _get_visible_event_or_404(event_id)
    try:
        Service.require_finance(event, current_user)
    except CorrectionError:
        abort(403)
    try:
        context = Service.context(event_id, activation_id, current_user)
    except CorrectionError:
        abort(404)
    values, preview, error, valid = request.form, None, None, False
    if request.method == 'POST':
        try:
            if request.form.get('action') == 'reverse':
                Service.reverse(event_id, activation_id, current_user, request.form.get('reversal_token'))
                flash('Aktivierung zurückgenommen. Ursprüngliche Anteile gelten wieder; tatsächliche Rückzahlungen und Rückforderungen bleiben getrennt offen.', 'success')
                return redirect(url_for('billbro.creditor_change', event_id=event_id))
            if request.form.get('action') != 'preview':
                raise CorrectionError('Unbekannte Rücknahmeaktion.')
            preview = Service.preview(event_id, activation_id, current_user, request.form)
        except CorrectionError as exc:
            error = str(exc)
            if request.form.get('action') == 'reverse':
                try:
                    preview = Service.retry_preview(event_id, activation_id, current_user, request.form.get('reversal_token'))
                    values = MultiDict({'reason': preview['proposal']['reason']})
                    for mid, resolution in preview['proposal']['resolutions'].items():
                        values[f'restored_covered_{mid}'] = f'{resolution["credit"] / 100:.2f}'
                        values[f'resolution_{mid}'] = resolution['note']
                        values[f'clarified_{mid}'] = 'yes'
                except CorrectionError:
                    pass
    try:
        context = Service.context(event_id, activation_id, current_user)
        Service.check(context)
        valid = True
    except CorrectionError as exc:
        error = error or str(exc)
    return render_template('events/creditor_change_reverse.html', event=event, activation=context[4],
        parts=[p for p in context[1] if p.id > 0], original_claims={c.member_id:c for c in context[5]},
        values=values, preview=preview, error=error, valid=valid), 400 if error else 200
