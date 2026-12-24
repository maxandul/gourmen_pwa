from backend.services.primary_email import PrimaryEmailService
from datetime import datetime

from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify, current_app, abort
from flask_login import login_required, current_user
from flask_wtf import FlaskForm
from wtforms import StringField, SubmitField, SelectField, TextAreaField, DateField, BooleanField, HiddenField
from wtforms.validators import DataRequired, Email, Optional, ValidationError
from sqlalchemy.exc import IntegrityError
from backend.extensions import db
from backend.services.google_email_verification import GoogleEmailVerificationService
from backend.services.drive_access import DriveAccessService
from backend.forms.member_fields import optional_member_integer, optional_member_float
from backend.models.member import Member, Funktion, NATIONALITAET_CHOICES, ZIMMERWUNSCH_CHOICES
from backend.models.member_sensitive import MemberSensitive
from backend.services.security import SecurityService, SensitiveDataReadError, AuditAction, require_step_up
from backend.services.mail import MailService

bp = Blueprint('member', __name__, url_prefix='/member')

class ProfileForm(FlaskForm):
    def validate_email(self, field):
        # Match normalized login lookup and database uniqueness, including inactive accounts.
        if PrimaryEmailService.query(field.data).filter(Member.id != current_user.id).first():
            raise ValidationError('Diese E-Mail-Adresse wird bereits verwendet.')

    # Personal data
    vorname = StringField(
        'Vorname/n (wie im Pass/ID)',
        validators=[DataRequired()],
        render_kw={'aria-required': 'true'},
    )
    nachname = StringField(
        'Nachname/n (wie im Pass/ID)',
        validators=[DataRequired()],
        render_kw={'aria-required': 'true'},
    )
    rufname = StringField('Rufname')
    email = StringField(
        'E-Mail',
        filters=[PrimaryEmailService.normalize],
        validators=[DataRequired(), Email()],
        render_kw={'aria-required': 'true'},
    )
    telefon = StringField('Telefon')
    geburtsdatum = DateField('Geburtsdatum', validators=[Optional()])
    nationalitaet = SelectField('Nationalität', choices=NATIONALITAET_CHOICES, validators=[Optional()])
    zimmerwunsch = SelectField('Zimmerwunsch', choices=ZIMMERWUNSCH_CHOICES, validators=[Optional()])
    
    # Address data
    strasse = StringField('Strasse')
    hausnummer = StringField('Hausnummer')
    plz = StringField('PLZ')
    ort = StringField('Ort')
    
    # Physical data
    koerpergroesse = optional_member_integer('Körpergrösse (cm)')
    koerpergewicht = optional_member_integer('Körpergewicht (kg)')
    schuhgroesse = optional_member_float('Schuhgrösse (EU)')
    
    # Clothing data
    kleider_oberteil = StringField('Kleidergrösse Oberteil')
    kleider_hosen = StringField('Kleidergrösse Hosen')
    kleider_cap = StringField('Kleidergrösse Cap')
    
    # Preferences
    spirit_animal = StringField('Spirit Animal')
    fuehrerschein = StringField('Führerschein (Kategorien)')
    
    # Hidden field to preserve active tab during form submission
    active_tab = HiddenField('active_tab', default='profile')
    
    submit = SubmitField('Speichern')

class SensitiveDataForm(FlaskForm):
    pass_nummer = StringField('Passnummer')
    pass_ausgestellt = StringField('Pass ausgestellt')
    pass_ablauf = StringField('Pass abläuft')
    id_nummer = StringField('ID-Nummer')
    id_ausgestellt = StringField('ID ausgestellt')
    id_ablauf = StringField('ID abläuft')
    allergien = TextAreaField('Allergien')
    
    # Hidden field to preserve active tab during form submission
    active_tab = HiddenField('active_tab', default='sensitive')
    
    submit = SubmitField('Speichern')

@bp.route('/')
@login_required
def index():
    """Member main overview page (Verein-Hub)."""
    from backend.services.area_permissions import AreaPermissionService
    can_manage_merch = AreaPermissionService.has_scope(current_user, 'merch_manage')
    drive_tasks_count = 0
    if current_user.is_admin():
        from backend.models.drive_access_task import DriveAccessTask
        from backend.services.drive_access import OPEN_STATUSES
        drive_tasks_count = DriveAccessTask.query.filter(DriveAccessTask.status.in_(OPEN_STATUSES)).count()
    from backend.models.merch_round import MerchRound, MerchRoundStatus as RS
    from backend.services.merch_rounds import MerchRoundService
    open_round = MerchRoundService.open_round()
    own = MerchRoundService.order_of(open_round, current_user) if open_round else None
    merch_to_order = open_round is not None and (own is None or not own.is_active)
    # Verwaltung: laufende Runde (geoeffnet bis Verteilung), Anzeige wie Schritt
    running_round = None
    if can_manage_merch:
        running = MerchRound.query.filter(MerchRound.status.notin_([RS.ENTWURF, RS.ABGEBROCHEN])).order_by(MerchRound.created_at.desc()).all()
        running_round = next((r for r in running if not MerchRoundService.is_completed(r)), None)
    return render_template('member/index.html',
                           can_manage_merch=can_manage_merch,
                           can_read_accounting=AreaPermissionService.has_scope(current_user, 'accounting_read'),
                           drive_tasks_count=drive_tasks_count,
                           open_round=open_round, merch_to_order=merch_to_order, running_round=running_round,
                           running_round_step=MerchRoundService.step(running_round) if running_round else None)


@bp.route('/receipts')
@login_required
def receipts():
    """Eigene eingereichte Belege mit Status (Phase 4 Buchhaltung)."""
    from backend.services.accounting import AccountingService

    my_receipts = AccountingService.get_receipts_for_member(current_user)
    return render_template('member/receipts.html', receipts=my_receipts)

@bp.route('/profile', methods=['GET', 'POST'])
@login_required
def profile():
    """User profile page"""
    form = ProfileForm(prefix='profile')
    
    if request.method == 'GET':
        # Personal data
        form.vorname.data = current_user.vorname
        form.nachname.data = current_user.nachname
        form.rufname.data = current_user.rufname
        form.email.data = current_user.email
        form.telefon.data = current_user.telefon
        form.geburtsdatum.data = current_user.geburtsdatum
        form.nationalitaet.data = current_user.nationalitaet
        form.zimmerwunsch.data = current_user.zimmerwunsch
        
        # Address data
        form.strasse.data = current_user.strasse
        form.hausnummer.data = current_user.hausnummer
        form.plz.data = current_user.plz
        form.ort.data = current_user.ort
        
        # Physical data
        form.koerpergroesse.data = current_user.koerpergroesse
        form.koerpergewicht.data = current_user.koerpergewicht
        form.schuhgroesse.data = current_user.schuhgroesse
        
        # Clothing data
        form.kleider_oberteil.data = current_user.kleider_oberteil
        form.kleider_hosen.data = current_user.kleider_hosen
        form.kleider_cap.data = current_user.kleider_cap
        
        # Preferences
        form.spirit_animal.data = current_user.spirit_animal
        form.fuehrerschein.data = current_user.fuehrerschein
        
        # Set active_tab field based on query parameter
        form.active_tab.data = request.args.get('tab', 'profile')
    
    # Determine active tab (prioritize form data for POST, then query params, then default)
    # For POST requests, form data takes precedence to preserve tab state during submission
    if request.method == 'POST':
        active_tab = request.form.get('active_tab') or request.args.get('tab') or 'profile'
    else:
        active_tab = request.args.get('tab') or 'profile'
    
    # Initialize sensitive form (only if needed)
    sensitive_form = None
    sensitive_data_decrypted = None
    
    # Handle Sensitive Tab
    if active_tab == 'sensitive':
        # Check step-up access
        if not SecurityService.check_step_up_access():
            # Redirect to step-up with return to this tab
            return redirect(url_for('auth.step_up', next=url_for('member.profile', tab='sensitive')))
        
        # User has step-up access, initialize sensitive form
        sensitive_form = SensitiveDataForm(prefix='sensitive')
        
        # Read existing data before GET or POST; unreadable data must not be overwritten.
        sensitive_data = MemberSensitive.query.filter_by(member_id=current_user.id).first()
        if sensitive_data:
            try:
                sensitive_data_decrypted = SecurityService.read_member_sensitive(sensitive_data.payload_encrypted)
            except SensitiveDataReadError as error:
                flash(str(error), 'error')
                return render_template('errors/500.html'), 500
        else:
            sensitive_data_decrypted = {}
        
        if request.method == 'GET':
            # Set active_tab field based on query parameter
            sensitive_form.active_tab.data = request.args.get('tab', 'sensitive')
            
            if sensitive_data:
                # Populate form only after a successful read.
                sensitive_form.pass_nummer.data = sensitive_data_decrypted.get('pass_nummer', '')
                sensitive_form.pass_ausgestellt.data = sensitive_data_decrypted.get('pass_ausgestellt', '')
                sensitive_form.pass_ablauf.data = sensitive_data_decrypted.get('pass_ablauf', '')
                sensitive_form.id_nummer.data = sensitive_data_decrypted.get('id_nummer', '')
                sensitive_form.id_ausgestellt.data = sensitive_data_decrypted.get('id_ausgestellt', '')
                sensitive_form.id_ablauf.data = sensitive_data_decrypted.get('id_ablauf', '')
                sensitive_form.allergien.data = sensitive_data_decrypted.get('allergien', '')

                SecurityService.log_audit_event(
                    AuditAction.READ_SENSITIVE_SELF, 'member_sensitive', current_user.id
                )
        
        elif sensitive_form.validate_on_submit():
            # Update sensitive data
            data = {
                'pass_nummer': sensitive_form.pass_nummer.data,
                'pass_ausgestellt': sensitive_form.pass_ausgestellt.data,
                'pass_ablauf': sensitive_form.pass_ablauf.data,
                'id_nummer': sensitive_form.id_nummer.data,
                'id_ausgestellt': sensitive_form.id_ausgestellt.data,
                'id_ablauf': sensitive_form.id_ablauf.data,
                'allergien': sensitive_form.allergien.data
            }
            
            encrypted_data = SecurityService.encrypt_json(data)
            
            if sensitive_data:
                sensitive_data.payload_encrypted = encrypted_data
            else:
                sensitive_data = MemberSensitive(
                    member_id=current_user.id,
                    payload_encrypted=encrypted_data
                )
                db.session.add(sensitive_data)
            
            db.session.commit()
            
            # Log update
            SecurityService.log_audit_event(
                AuditAction.UPDATE_SENSITIVE_SELF, 'member_sensitive', current_user.id
            )
            
            flash('Sensible Daten gespeichert.', 'success')
            return redirect(url_for('member.profile', tab='sensitive'))
    
    # Handle Profile Tab form submission
    if active_tab == 'profile' and request.method == 'POST':
        is_valid = form.validate_on_submit()
        
        if not is_valid:
            # Show validation errors
            # Fehler stehen am Feld; oben nur eine Zusammenfassung (UX-4, Konzept 4).
            flash('Bitte überprüfe deine Eingaben. Es gibt Fehler im Formular.', 'error')
        else:
            locked_member = SecurityService.lock_credential_member(current_user.id)
            if not locked_member or not locked_member.is_active:
                abort(403)
            # Personal data
            current_user.vorname = form.vorname.data
            current_user.nachname = form.nachname.data
            current_user.rufname = form.rufname.data
            SecurityService.update_primary_email(current_user, form.email.data)
            current_user.telefon = form.telefon.data
            current_user.geburtsdatum = form.geburtsdatum.data
            current_user.nationalitaet = form.nationalitaet.data
            current_user.zimmerwunsch = form.zimmerwunsch.data
            
            # Address data
            current_user.strasse = form.strasse.data
            current_user.hausnummer = form.hausnummer.data
            current_user.plz = form.plz.data
            current_user.ort = form.ort.data
            
            # Physical data
            current_user.koerpergroesse = form.koerpergroesse.data
            current_user.koerpergewicht = form.koerpergewicht.data
            current_user.schuhgroesse = form.schuhgroesse.data
            
            # Clothing data
            current_user.kleider_oberteil = form.kleider_oberteil.data
            current_user.kleider_hosen = form.kleider_hosen.data
            current_user.kleider_cap = form.kleider_cap.data
            
            # Preferences
            current_user.spirit_animal = form.spirit_animal.data
            current_user.fuehrerschein = form.fuehrerschein.data
            
            try:
                db.session.commit()
            except IntegrityError:
                db.session.rollback()
                if PrimaryEmailService.query(form.email.data).filter(Member.id != current_user.id).first():
                    form.email.errors.append('Diese E-Mail-Adresse wird bereits verwendet.')
                    flash('Bitte überprüfe die E-Mail-Adresse.', 'error')
                else:
                    flash('Profil konnte nicht gespeichert werden. Bitte versuche es erneut.', 'error')
            else:
                flash('Profil gespeichert.', 'success')
                return redirect(url_for('member.profile', tab='profile'))
    
    return render_template('member/profile.html', 
                         form=form,
                         sensitive_form=sensitive_form,
                         sensitive_data=sensitive_data_decrypted,
                         active_tab=active_tab,
                         has_step_up=SecurityService.check_step_up_access())

@bp.route('/security')
@login_required
def security():
    """Sicherheit (Kontomenue): Statusgruppen 2FA, Passwort, Backup-Codes, Zugriffe."""
    from backend.models.member_area_grant import MemberAreaGrant
    from backend.services.area_permissions import AreaPermissionService
    grants = MemberAreaGrant.query.filter_by(member_id=current_user.id, revoked_at=None).all()
    return render_template(
        'member/security.html',
        grant_labels=[AreaPermissionService.SCOPES.get(g.scope, g.scope) for g in grants],
        unused_backup_codes=sum(1 for code in (current_user.backup_codes or []) if code.is_valid),
    )

@bp.route('/technical')
@login_required
def technical():
    """Technical settings page"""
    ua = (request.headers.get('User-Agent') or '')
    show_apple_calendar_button = any(
        x in ua for x in ('iPhone', 'iPad', 'iPod', 'Macintosh')
    )
    from backend.services.calendar_feed import CalendarFeedService

    cal_url = (
        CalendarFeedService.feed_url_for_token(current_user.ical_token)
        if current_user.ical_token
        else None
    )
    webcal_url = (
        CalendarFeedService.webcal_url_for_token(current_user.ical_token)
        if current_user.ical_token
        else None
    )
    return render_template(
        'member/technical.html',
        calendar_feed_url=cal_url,
        calendar_webcal_url=webcal_url,
        calendar_feed_active=bool(current_user.ical_token),
        show_apple_calendar_button=show_apple_calendar_button,
    )

@bp.route('/merch')
@login_required
def merch():
    """Merch (UX-6a): offene Runde, eigene Rundenbestellungen, fruehere Bestellungen."""
    from backend.models.merch_order import MerchOrder
    from backend.services.merch_rounds import MerchRoundService as S, chf_text

    open_round = S.open_round()
    open_order = S.order_of(open_round, current_user) if open_round else None
    if open_order is not None and not open_order.is_active:
        open_order = None
    rows = []
    for order in S.member_orders(current_user):
        status = S.member_status_text(order)
        if order.is_active:
            meta = f'{order.item_count} Artikel · CHF {chf_text(order.due_rappen)}'
            if order.status.value == 'EINGEREICHT':
                meta += ' vorläufig'
        else:
            meta = 'ohne Betrag'
        rows.append({'order': order, 'meta': meta, 'status': status,
                     'open': order.status.value == 'VERRECHNET' and not S.is_paid(order)})
    legacy_orders = MerchOrder.query.filter_by(member_id=current_user.id).order_by(MerchOrder.created_at.desc()).all()
    return render_template('member/merch/index.html', open_round=open_round, open_order=open_order,
                           round_orders=rows, legacy_orders=legacy_orders)


def _merch_round_or_404(round_id):
    from backend.models.merch_round import MerchRound
    from backend.services.merch_rounds import MerchRoundService as S
    rnd = db.session.get(MerchRound, round_id)
    if rnd is None or not S.visible_to_member(rnd):
        abort(404)
    return rnd


def _render_merch_round(rnd, mode, *, selection=None, field_errors=None, form_error=None, status=200):
    from backend.services.merch_rounds import MEMBER_STEPS, MerchRoundService as S, amounts_for
    order = S.order_of(rnd, current_user)
    selection = S.current_selection(order) if selection is None else selection
    preview = S.selection_amounts(rnd, selection) if selection else amounts_for(0, rnd.subsidy_rappen)
    from backend.services.merch_exceptions import MerchExceptionService as E
    own_rows, struck_rows, order_amounts, paid = [], [], None, False
    offer = offer_preview = claim = None
    if order is not None and order.is_active:
        for item in order.items:
            if not item.quantity:
                continue
            ri = item.round_item
            notes = []
            if item.final_price_rappen is not None and item.final_price_rappen != item.submitted_price_rappen:
                notes.append(f'CHF {item.final_price_rappen / 100:.2f} statt {item.submitted_price_rappen / 100:.2f}')
            if item.missing_quantity:
                notes.append(f'{item.missing_quantity} fehlt noch' if item.missing_quantity == 1
                             else f'{item.missing_quantity} fehlen noch')
            own_rows.append((ri, item.quantity, item.total_rappen, ' · '.join(notes) or None))
        # gestrichene Positionen (UX-6b): Menge aus dem Verlauf, Grund als Text
        for item, why in E.cancelled_rows(order):
            qty = sum(c.quantity for c in order.changes if c.round_item_id == item.round_item_id
                      and c.kind.value in ('STORNO', 'AUSFALL', 'ERSATZ') and c.state.value in ('ERLEDIGT', 'ANGENOMMEN'))
            struck_rows.append((item.round_item, qty, qty * item.price_rappen, why))
        order_amounts = {'goods': order.goods_rappen, 'subsidy': order.subsidy_rappen, 'due': order.due_rappen}
        paid = S.is_paid(order)
        claim = S.claim_for(order)
        offer = E.open_offer(order)
        offer_preview = E.offer_preview(offer) if offer else None
    check_rows = [(ri, qty, qty * ri.provisional_price_rappen, None) for ri, qty in S.selection_rows(rnd, selection)] if mode == 'check' else []
    return render_template('member/merch/round.html', rnd=rnd, mode=mode, order=order, selection=selection,
                           groups=S.items_by_article(rnd), preview_amounts=preview, check_rows=check_rows,
                           own_rows=own_rows, order_amounts=_Amounts(order_amounts) if order_amounts else None,
                           paid=paid, member_steps=MEMBER_STEPS, member_step=S.member_step(order),
                           struck_rows=struck_rows, claim=claim, offer=offer, offer_preview=offer_preview, E=E,
                           history=E.history(order) if order is not None and order.is_active else [],
                           field_errors=field_errors or {}, form_error=form_error), status


class _Amounts(dict):
    __getattr__ = dict.get


@bp.route('/merch/rounds/<int:round_id>')
@login_required
def merch_round(round_id):
    """Runde: bestellen (offen), eigene Bestellung ansehen (UX-6a)."""
    from backend.services.merch_rounds import MerchRoundService as S
    rnd = _merch_round_or_404(round_id)
    order = S.order_of(rnd, current_user)
    has_order = order is not None and order.is_active
    if rnd.status.value == 'OFFEN' and current_user.is_active and (not has_order or request.args.get('change')):
        return _render_merch_round(rnd, 'form')
    return _render_merch_round(rnd, 'show')


@bp.route('/merch/rounds/<int:round_id>/check', methods=['POST'])
@login_required
def merch_round_check(round_id):
    """Pruefen vor dem Einreichen: schreibt nichts."""
    from backend.services.merch_rounds import MerchRoundError, MerchRoundService as S
    rnd = _merch_round_or_404(round_id)
    if rnd.status.value != 'OFFEN':
        flash('Die Runde ist nicht mehr offen.', 'error')
        return redirect(url_for('member.merch_round', round_id=rnd.id))
    try:
        selection = S.parse_selection(rnd, request.form)
    except MerchRoundError as exc:
        raw = {}
        for ri in rnd.items:
            value = (request.form.get(f'qty-{ri.id}') or '').strip()
            if value.isdigit() and int(value) > 0:
                raw[ri.id] = int(value)
        return _render_merch_round(rnd, 'form', selection=raw, field_errors=exc.field_errors,
                                   form_error=str(exc), status=400)
    if request.form.get('back'):
        return _render_merch_round(rnd, 'form', selection=selection)
    return _render_merch_round(rnd, 'check', selection=selection)


@bp.route('/merch/rounds/<int:round_id>/submit', methods=['POST'])
@login_required
def merch_round_submit(round_id):
    from backend.services.merch_rounds import MerchRoundError, MerchRoundService as S
    rnd = _merch_round_or_404(round_id)
    try:
        outcome = S.submit(current_user, rnd.id, request.form)
    except MerchRoundError as exc:
        flash(str(exc), 'error')
        return redirect(url_for('member.merch_round', round_id=rnd.id))
    flash({'created': 'Bestellung eingereicht.', 'changed': 'Änderung eingereicht.',
           'unchanged': 'Bestellung unverändert.'}[outcome], 'success')
    return redirect(url_for('member.merch_round', round_id=rnd.id))


@bp.route('/merch/rounds/<int:round_id>/offers/<int:change_id>/<any(accept, decline):answer>', methods=['POST'])
@login_required
def merch_round_offer(round_id, change_id, answer):
    """Ersatzangebot annehmen (wirkt sofort, L3) oder ablehnen. Nur das Mitglied der Bestellung."""
    from backend.services.merch_exceptions import MerchExceptionService as E
    from backend.services.merch_rounds import MerchRoundError
    rnd = _merch_round_or_404(round_id)
    try:
        if answer == 'accept':
            E.accept_offer(current_user, rnd.id, change_id)
            flash('Ersatz angenommen. Deine Bestellung und dein Betrag sind nachgeführt.', 'success')
        else:
            E.decline_offer(current_user, rnd.id, change_id)
            flash('Ersatz abgelehnt. Die Merch-Verwaltung meldet sich.', 'success')
    except MerchRoundError as exc:
        if str(exc) == 'Angebot nicht gefunden.':
            abort(404)
        flash(str(exc), 'error')
    return redirect(url_for('member.merch_round', round_id=rnd.id))


@bp.route('/merch/rounds/<int:round_id>/cancel', methods=['POST'])
@login_required
def merch_round_cancel(round_id):
    from backend.services.merch_rounds import MerchRoundError, MerchRoundService as S
    rnd = _merch_round_or_404(round_id)
    try:
        done = S.cancel_order(current_user, rnd.id)
        flash('Bestellung storniert.' if done else 'Keine Bestellung zum Stornieren.', 'success' if done else 'info')
    except MerchRoundError as exc:
        flash(str(exc), 'error')
    return redirect(url_for('member.merch_round', round_id=rnd.id))


_MERCH_OLD_PATH = 'Bestellt wird neu in Bestellrunden. Sobald eine Runde offen ist, steht sie hier.'


@bp.route('/merch/order', methods=['GET', 'POST'])
@login_required
def merch_order():
    """Alter Bestellweg, seit UX-6a abgeschaltet (M12): fuehrt zur Merch-Seite."""
    flash(_MERCH_OLD_PATH, 'info')
    return redirect(url_for('member.merch'))


@bp.route('/merch/orders')
@login_required
def merch_orders():
    """Alte Liste: die eigenen Bestellungen stehen auf der Merch-Seite."""
    return redirect(url_for('member.merch'))


@bp.route('/merch/order/<int:order_id>')
@login_required
def merch_order_detail(order_id):
    """Fruehere Bestellung (alter Shop), nur lesen, nur die eigene."""
    from backend.models.merch_order import MerchOrder
    order = MerchOrder.query.filter_by(id=order_id, member_id=current_user.id).first_or_404()
    return render_template('member/merch/order_detail.html', order=order)


@bp.route('/merch/order/<int:order_id>/edit', methods=['GET', 'POST'])
@login_required
def merch_order_edit(order_id):
    """Bearbeiten im alten Shop, seit UX-6a abgeschaltet (M12)."""
    from backend.models.merch_order import MerchOrder
    order = MerchOrder.query.filter_by(id=order_id, member_id=current_user.id).first_or_404()
    flash('Frühere Bestellungen lassen sich nicht mehr ändern.', 'info')
    return redirect(url_for('member.merch_order_detail', order_id=order.id))


# ---------------------------------------------------------------------------
# Drive-Capability (Phase 03): Google-Login-Adresse fuer Drive-Mitgliedschaft
# ---------------------------------------------------------------------------


class GoogleEmailForm(FlaskForm):
    """Setzt die `Member.google_email` und triggert eine Verifikations-Mail."""

    google_email = StringField(
        'Google-Login-Adresse',
        validators=[DataRequired(), Email()],
    )
    submit = SubmitField('Speichern und verifizieren')


@bp.route('/google-email/save', methods=['POST'])
@login_required
def google_email_save():
    """Setze google_email; bei Aenderung Verifikations-Mail an die Adresse."""
    form = GoogleEmailForm()
    if not form.validate_on_submit():
        flash('Bitte gib eine gültige E-Mail-Adresse ein.', 'error')
        return redirect(url_for('member.profile', tab='google'))

    new_email = (form.google_email.data or '').strip().lower()
    if not new_email:
        flash('Bitte gib eine gültige E-Mail-Adresse ein.', 'error')
        return redirect(url_for('member.profile', tab='google'))

    delivery, error = GoogleEmailVerificationService.issue(
        current_user.id, email=new_email, request_ip=request.remote_addr,
    )
    if error:
        flash('Die Google-Login-Adresse ist bereits verifiziert.' if error == 'verified'
              else 'Die Verifikation konnte nicht gestartet werden.', 'info')
        return redirect(url_for('member.profile', tab='google'))

    DriveAccessService.process_member(delivery.id)
    _send_google_email_verification(delivery)
    flash(
        'Wir haben eine Verifikationsmail an «' + new_email + '» geschickt. '
        'Klicke den Link in der Mail, um die Adresse zu bestätigen.',
        'success',
    )
    return redirect(url_for('member.profile', tab='google'))


@bp.route('/google-email/resend', methods=['POST'])
@login_required
def google_email_resend():
    delivery, error = GoogleEmailVerificationService.issue(
        current_user.id, request_ip=request.remote_addr,
    )
    if error:
        flash('Die Adresse ist bereits verifiziert.' if error == 'verified'
              else 'Bitte trage zuerst eine Google-Login-Adresse ein.', 'info')
        return redirect(url_for('member.profile', tab='google'))
    _send_google_email_verification(delivery)
    flash('Verifikationsmail wurde erneut gesendet.', 'success')
    return redirect(url_for('member.profile', tab='google'))


@bp.route('/google-email/verify/<token>')
def google_email_verify(token):
    """Bestaetige die Google-Login-Adresse und richte Drive-Mitgliedschaft ein."""
    user, error = GoogleEmailVerificationService.consume(token)
    if error == 'missing':
        flash('Ungültiger oder abgelaufener Verifikations-Link.', 'error')
        return redirect(url_for('auth.login'))
    if error == 'used':
        flash('Dieser Verifikations-Link wurde bereits verwendet.', 'error')
        return redirect(url_for('auth.login'))
    if error == 'expired':
        flash('Verifikations-Link ist abgelaufen.', 'error')
        return redirect(url_for('auth.login'))

    SecurityService.log_audit_event(
        AuditAction.GOOGLE_EMAIL_VERIFIED,
        entity='member',
        entity_id=user.id,
        actor_id=user.id,
        extra_data={'google_email': user.google_email},
    )

    completed = DriveAccessService.process_member(user.id)
    fresh = db.session.get(Member, user.id)
    if (completed and fresh.is_active and fresh.google_email_verified
            and fresh.google_email == user.google_email):
        invited_message = ' Du hast jetzt Zugriff auf das Vereins-Drive.'
    else:
        invited_message = ' Der Drive-Zugang ist noch nicht bestätigt. Offene Aufgaben sieht die Administration.'

    flash(
        'Deine Google-Login-Adresse wurde verifiziert.' + invited_message,
        'success',
    )
    return redirect(url_for('member.profile', tab='google'))


def _send_google_email_verification(user) -> None:
    """Send only to the immutable address snapshot used for token issuance."""
    token = user.token
    verify_url = url_for(
        'member.google_email_verify', token=token, _external=True
    )

    html = render_template(
        'emails/google_email_verify.html',
        display_name=user.display_name,
        google_email=user.google_email,
        verify_url=verify_url,
    )
    text = (
        f"Hallo {user.display_name}\n\n"
        f"Bitte bestaetige deine Google-Login-Adresse «{user.google_email}» fuer den Zugang "
        "zum Vereins-Drive.\n\n"
        f"Verifikations-Link: {verify_url}\n\n"
        "Der Link ist 7 Tage gueltig."
    )
    MailService.send_async(
        to=user.google_email,
        subject='Gourmen: Google-Login-Adresse bestaetigen',
        html=html,
        text=text,
        tags={'type': 'google_email_verify', 'member_id': str(user.id)},
    )

    SecurityService.log_audit_event(
        AuditAction.GOOGLE_EMAIL_VERIFY_REQUESTED,
        entity='member',
        entity_id=user.id,
        actor_id=user.id,
        extra_data={'google_email': user.google_email},
    )


@bp.route('/settings/calendar/enable', methods=['POST'])
@login_required
def calendar_feed_enable():
    from backend.services.calendar_feed import CalendarFeedService

    if current_user.ical_token:
        return (
            jsonify(
                {
                    'feed_url': CalendarFeedService.feed_url_for_token(
                        current_user.ical_token
                    )
                }
            ),
            200,
        )
    url = CalendarFeedService.enable_feed_for_member(current_user)
    db.session.commit()
    SecurityService.log_audit_event(
        AuditAction.CALENDAR_FEED_ENABLED,
        'member',
        current_user.id,
        extra_data={'enabled': True},
    )
    return jsonify({'feed_url': url}), 201


@bp.route('/settings/calendar/regenerate', methods=['POST'])
@login_required
def calendar_feed_regenerate():
    from backend.services.calendar_feed import CalendarFeedService

    if not current_user.ical_token:
        return jsonify({'error': 'not_active'}), 400
    url = CalendarFeedService.regenerate_token_for_member(current_user)
    db.session.commit()
    SecurityService.log_audit_event(
        AuditAction.CALENDAR_FEED_REGENERATED,
        'member',
        current_user.id,
        extra_data={'regenerated': True},
    )
    return jsonify({'feed_url': url}), 200


@bp.route('/settings/calendar/disable', methods=['POST'])
@login_required
def calendar_feed_disable():
    from backend.services.calendar_feed import CalendarFeedService

    if not current_user.ical_token:
        return jsonify({'error': 'not_active'}), 400
    CalendarFeedService.disable_feed_for_member(current_user)
    db.session.commit()
    SecurityService.log_audit_event(
        AuditAction.CALENDAR_FEED_DISABLED,
        'member',
        current_user.id,
        extra_data={'disabled': True},
    )
    return ('', 204)


# Import here to avoid circular imports
from datetime import datetime  # noqa: E402, F811 – legacy import, vom Profile-Block weiterhin benoetigt


@bp.route('/private-reminders')
@bp.route('/private-reminders/<int:claim_id>', methods=['POST'])
@login_required
def private_reminders_removed(claim_id=None):
    """Private Betragserinnerungen sind entfernt (Nutzerentscheid 18.12.2026).

    Alte Lesezeichen und noch offene Formulare landen ohne Fehler und ohne
    Aenderung auf dem Dashboard; dort steht der letzte eigene Anteil.
    """
    return redirect(url_for('dashboard.index'))
