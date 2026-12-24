from backend.services.primary_email import PrimaryEmailService
from backend.services.area_permissions import AreaPermissionService
import json
from datetime import datetime, timedelta
from flask import Blueprint, render_template, request, redirect, url_for, flash, session, current_app, abort, Response
from flask_login import login_required, current_user
from flask_wtf import FlaskForm
from flask_wtf.csrf import generate_csrf

from wtforms import StringField, SelectField, BooleanField, DateField, SubmitField, PasswordField, FieldList
from wtforms.validators import DataRequired, Email, Length, Optional, ValidationError
from sqlalchemy.exc import IntegrityError
from backend.extensions import db
from backend.forms.member_fields import optional_member_integer, optional_member_float
from backend.models.member import Member, Role, Funktion, NATIONALITAET_CHOICES, ZIMMERWUNSCH_CHOICES
from backend.models.event import Event, EventType, EventAudience
from backend.models.member_mfa import MemberMFA
from backend.models.mfa_backup_code import MFABackupCode
from backend.models.auth_token import AuthToken, AuthTokenPurpose
from backend.models.audit_event import AuditEvent
from backend.services.security import SecurityService, SensitiveDataReadError, AuditAction, require_step_up
from backend.services.mail import MailService
from backend.services.action_confirmation import ActionConfirmationService
from backend.services.onboarding import OnboardingService
from backend.services.member_sensitive import MemberSensitiveService
from backend.models.drive_access_task import DriveAccessTask
from backend.services.drive_access import DriveAccessService, OPEN_STATUSES

bp = Blueprint('admin', __name__)


def merch_manager_required(f):
    from functools import wraps

    @wraps(f)
    def guarded(*args, **kwargs):
        if not current_user.is_authenticated or not AreaPermissionService.has_scope(current_user, 'merch_manage'):
            abort(403)
        return f(*args, **kwargs)
    return guarded


@bp.context_processor
def merch_permissions():
    return {'can_manage_merch': current_user.is_authenticated and
            AreaPermissionService.has_scope(current_user, 'merch_manage')}


def normalize_to_month_start(value):
    """Stellt auf den Monatsbeginn (01.) ein, wenn ein Datum vorhanden ist."""
    if not value:
        return None
    return value.replace(day=1)


def _select_choices_with_legacy(base_choices, stored_value):
    """Erweitert Select-Choices um einen gespeicherten Wert, der nicht in der Standardliste steht (Legacy-Freitext)."""
    choices = list(base_choices)
    keys = {c[0] for c in choices}
    if stored_value and stored_value not in keys:
        choices.append((stored_value, stored_value))
    return choices

def admin_required(f):
    """Decorator to require admin access"""
    from functools import wraps
    from flask import abort
    
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not current_user.is_authenticated or not current_user.is_admin():
            abort(403)
        return f(*args, **kwargs)
    
    return decorated_function


def verein_member_required(f):
    """
    Lesender Zugriff auf ausgewaehlte Admin-Oberflaechen fuer alle aktiven Mitglieder.
    Schreibende/sensitive Routen bleiben mit admin_required geschuetzt.
    """
    from functools import wraps
    from flask import abort

    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not current_user.is_authenticated or not current_user.is_active:
            abort(403)
        return f(*args, **kwargs)

    return decorated_function


@bp.route('/')
@login_required
@verein_member_required
def index():
    """Frueherer Admin-Bereich (UX-4): leitet zum Verein-Hub; Rechte wie bisher."""
    return redirect(url_for('member.index'))


@bp.route('/drive-access/<int:member_id>/retry', methods=['POST'])
@login_required
@admin_required
def retry_drive_access(member_id):
    """Retry stored work only; the browser cannot supply an address or operation."""
    if not current_user.is_active:
        abort(403)
    Member.query.get_or_404(member_id)
    success = DriveAccessService.process_member(
        member_id, bind_missing_drive=request.form.get('bind_missing_drive') == 'yes',
        actor_id=current_user.id,
    )
    flash('Drive-Aufgaben abgeschlossen.' if success else
          'Drive-Aufgaben bleiben offen. Bitte prüfe die Konfiguration und versuche es erneut.',
          'success' if success else 'warning')
    return redirect(url_for('admin.member_detail', member_id=member_id))


@bp.route('/mail/test')
@login_required
@admin_required
def mail_test():
    """Sendet eine Test-Mail an den aktuell eingeloggten Admin."""
    html = render_template(
        'emails/test.html',
        display_name=current_user.anrede_name,
        actor_email=current_user.email,
    )
    text = (
        "Test-Mail von Gourmen\n\n"
        f"Hallo {current_user.anrede_name}\n"
        "Diese E-Mail wurde als Smoke-Test aus dem Admin-Bereich versendet."
    )
    result = MailService.send(
        to=current_user.email,
        subject='Gourmen Mail-Test',
        html=html,
        text=text,
        tags={'type': 'mail_test', 'actor_id': str(current_user.id)},
    )

    SecurityService.log_audit_event(
        AuditAction.EVENT_SEND_REMINDER,
        'mail',
        extra_data={
            'to': current_user.email,
            'success': result.get('success', False),
            'message_id': result.get('message_id'),
            'error': result.get('error'),
        },
    )

    if result.get('success'):
        if result.get('message_id'):
            flash('Test-Mail erfolgreich versendet.', 'success')
        else:
            flash('Test-Mail im Log ausgegeben (SMTP-Zugang nicht konfiguriert).', 'warning')
    else:
        flash(f"Test-Mail fehlgeschlagen: {result.get('error', 'Unbekannter Fehler')}", 'error')
        current_app.logger.error("Admin Mail-Test fehlgeschlagen: %s", result.get('error'))

    return redirect(url_for('member.index'))

class MemberForm(FlaskForm):
    editing_member_id = None  # Set only by the edit route, never from submitted fields.

    def validate_email(self, field):
        query = PrimaryEmailService.query(field.data)
        if self.editing_member_id is not None:
            query = query.filter(Member.id != self.editing_member_id)
        if query.first():
            raise ValidationError('Diese E-Mail-Adresse wird bereits verwendet.')

    # Basic info
    vorname = StringField(
        'Vorname',
        validators=[DataRequired()],
        render_kw={'aria-required': 'true'},
    )
    nachname = StringField(
        'Nachname',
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
    
    # Personal data
    geburtsdatum = DateField('Geburtsdatum')
    nationalitaet = SelectField(
        'Nationalität',
        choices=NATIONALITAET_CHOICES,
        validators=[Optional()],
    )
    
    # Address
    strasse = StringField('Strasse')
    hausnummer = StringField('Hausnummer')
    plz = StringField('PLZ')
    ort = StringField('Ort')
    
    # Association data
    funktion = SelectField('Funktion', choices=[
        (Funktion.MEMBER.value, 'Member'),
        (Funktion.VEREINSPRAESIDENT.value, 'Vereinspräsident'),
        (Funktion.KOMMISSIONSPRAESIDENT.value, 'Kommissionspräsident'),
        (Funktion.SCHATZMEISTER.value, 'Schatzmeister'),
        (Funktion.MARKETINGCHEF.value, 'Marketingchef'),
        (Funktion.REISEKOMMISSAR.value, 'Reisekommissar'),
        (Funktion.RECHNUNGSPRUEFER.value, 'Rechnungsprüfer')
    ])
    beitritt = DateField('Beitritt', format='%Y-%m-%d')
    vorstandsmitglied = BooleanField('Vorstandsmitglied')
    
    # Physical data
    koerpergroesse = optional_member_integer('Körpergrösse (cm)', text_input=True)
    koerpergewicht = optional_member_integer('Körpergewicht (kg)', text_input=True)
    schuhgroesse = optional_member_float('Schuhgrösse', text_input=True)
    
    # Clothing
    kleider_oberteil = StringField('Kleider Oberteil')
    kleider_hosen = StringField('Kleider Hosen')
    kleider_cap = StringField('Kleider Cap')
    
    # Preferences
    zimmerwunsch = SelectField(
        'Zimmerwunsch',
        choices=ZIMMERWUNSCH_CHOICES,
        validators=[Optional()],
    )
    spirit_animal = StringField('Spirit Animal')
    fuehrerschein = StringField('Führerschein-Kategorien (z.B. A, B, C)')
    
    # System
    role = SelectField(
        'Rolle',
        choices=[
            (Role.MEMBER.value, 'Mitglied'),
            (Role.ADMIN.value, 'Admin'),
        ],
        validators=[DataRequired()],
        render_kw={'aria-required': 'true'},
    )
    is_active = BooleanField('Aktiv')
    submit = SubmitField('Speichern')

class MemberCreateForm(MemberForm):
    password = PasswordField(
        'Passwort',
        validators=[DataRequired(), Length(min=12)],
        render_kw={'aria-required': 'true', 'autocomplete': 'new-password'},
    )


def _validate_admin_continuity(member, form):
    """Keep an active admin; serialize member edits before checking the fresh count."""
    # Lock admins in a stable order, then use a new READ COMMITTED snapshot.
    # Counting alone would allow two admins to remove each other concurrently.
    Member.query.filter_by(role=Role.ADMIN).order_by(Member.id).with_for_update().all()
    Member.query.filter_by(id=member.id).with_for_update().first()
    actor = current_user._get_current_object()
    db.session.refresh(actor)
    if member is not actor:
        db.session.refresh(member)
    if not actor.is_active or not actor.is_admin():
        db.session.rollback()
        abort(403)
    removes_admin = form.role.data != Role.ADMIN.value or not form.is_active.data
    if member.is_active and member.is_admin() and removes_admin:
        active_count = Member.query.filter_by(role=Role.ADMIN, is_active=True).count()
        if active_count <= 1:
            message = 'Mindestens ein aktiver Admin muss erhalten bleiben.'
            if form.role.data != Role.ADMIN.value:
                form.role.errors.append(message)
            if not form.is_active.data:
                form.is_active.errors.append(message)
            db.session.rollback()
            flash(message + ' Bitte übertrage die Adminrolle zuerst an ein anderes aktives Mitglied.', 'error')
            return False
    return True


def _commit_member_form(form):
    """Keep member conflicts recoverable before any onboarding or audit follow-up."""
    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        query = PrimaryEmailService.query(form.email.data)
        if form.editing_member_id is not None:
            query = query.filter(Member.id != form.editing_member_id)
        if query.first():
            form.email.errors.append('Diese E-Mail-Adresse wird bereits verwendet.')
            flash('Bitte überprüfe die E-Mail-Adresse.', 'error')
        else:
            flash('Mitglied konnte nicht gespeichert werden. Bitte versuche es erneut.', 'error')
        return False
    return True

@bp.route('/members')
@login_required
@verein_member_required
def members():
    """Admin members list"""
    members = Member.query.order_by(Member.nachname, Member.vorname).all()
    drive_tasks = []
    if current_user.is_admin():
        drive_tasks = (DriveAccessTask.query.filter(DriveAccessTask.status.in_(OPEN_STATUSES))
                       .order_by(DriveAccessTask.created_at, DriveAccessTask.id).all())
    by_id = {m.id: m for m in members}
    return render_template('admin/members.html',
                           active_members=[m for m in members if m.is_active],
                           former_members=[m for m in members if not m.is_active],
                           drive_task_members=[by_id[i] for i in dict.fromkeys(t.member_id for t in drive_tasks)
                                               if i in by_id])


DRIVE_ACTION_LABELS = {'invite': 'Zugang einrichten', 'revoke': 'Zugang entziehen'}
DRIVE_STATUS_LABELS = {'pending': 'ausstehend', 'failed': 'fehlgeschlagen, weiterhin offen'}


@bp.route('/members/<int:member_id>')
@login_required
@verein_member_required
def member_detail(member_id):
    """Mitglied (UX-4): Angaben fuer alle aktiven Mitglieder, Zugang und Sicherheit nur fuer Admins."""
    from flask import after_this_request

    member = Member.query.get_or_404(member_id)
    context = {
        'member': member,
        'can_read_travel': MemberSensitiveService.can_read_travel(current_user),
    }
    if current_user.is_admin():
        from backend.models.member_area_grant import MemberAreaGrant
        from backend.models.member_sensitive import MemberSensitive

        @after_this_request
        def private_response(response):
            response.headers['Cache-Control'] = 'no-store'
            return response

        mfa = MemberMFA.query.filter_by(member_id=member.id).first()
        events = (AuditEvent.query.filter_by(actor_id=member.id)
                  .order_by(AuditEvent.at.desc()).limit(10).all())
        admin_ids = {e.extra_json.get('admin_id') for e in events
                     if isinstance(e.extra_json, dict) and e.extra_json.get('admin_id')}
        admins = {m.id: m for m in Member.query.filter(Member.id.in_(admin_ids)).all()} if admin_ids else {}
        calendar_audit = (AuditEvent.query.filter_by(entity='member', entity_id=member.id,
                                                     action=AuditAction.CALENDAR_FEED_ENABLED)
                          .order_by(AuditEvent.at.desc()).first())
        grants = MemberAreaGrant.query.filter_by(member_id=member.id, revoked_at=None).all()
        context.update(
            mfa_active=bool(mfa and mfa.is_totp_enabled),
            mfa=mfa,
            unused_backup_codes=sum(1 for code in MFABackupCode.query.filter_by(member_id=member.id)
                                    if code.is_valid),
            calendar_active_since=(calendar_audit.at.date() if member.ical_token and calendar_audit else None),
            sensitive_stored=MemberSensitive.query.filter_by(member_id=member.id).first() is not None,
            grant_labels=[AreaPermissionService.SCOPES.get(g.scope, g.scope) for g in grants],
            invitation=OnboardingService.latest(member.id),
            recovery_count=AuthToken.query.filter(
                AuthToken.member_id == member.id,
                AuthToken.purpose.in_([AuthTokenPurpose.PASSWORD_RESET, AuthTokenPurpose.MFA_RESET])).count(),
            recent_events=events,
            event_admins=admins,
            drive_tasks=(DriveAccessTask.query.filter(DriveAccessTask.member_id == member.id,
                                                      DriveAccessTask.status.in_(OPEN_STATUSES))
                         .order_by(DriveAccessTask.created_at, DriveAccessTask.id).all()),
            drive_action_labels=DRIVE_ACTION_LABELS,
            drive_status_labels=DRIVE_STATUS_LABELS,
        )
    return render_template('admin/member_detail.html', **context)



@bp.route('/members/new', methods=['GET', 'POST'])
@login_required
@admin_required
def create_member():
    """Create new member"""
    form = MemberCreateForm()
    
    if form.validate_on_submit():
        if not ActionConfirmationService.check(
                'member_create', None, request.form.get('action_password'), admin=True):
            return render_template('admin/create_member.html', form=form)
        member = Member(
            # Basic info
            vorname=form.vorname.data,
            nachname=form.nachname.data,
            rufname=form.rufname.data or None,
            email=form.email.data,
            telefon=form.telefon.data or None,
            
            # Personal data
            geburtsdatum=form.geburtsdatum.data if form.geburtsdatum.data else None,
            nationalitaet=form.nationalitaet.data or None,
            
            # Address
            strasse=form.strasse.data or None,
            hausnummer=form.hausnummer.data or None,
            plz=form.plz.data or None,
            ort=form.ort.data or None,
            
            # Association data
            funktion=form.funktion.data if form.funktion.data else None,
            beitritt=normalize_to_month_start(form.beitritt.data),
            vorstandsmitglied=form.vorstandsmitglied.data,
            
            # Physical data
            koerpergroesse=form.koerpergroesse.data,
            koerpergewicht=form.koerpergewicht.data,
            schuhgroesse=form.schuhgroesse.data,
            
            # Clothing
            kleider_oberteil=form.kleider_oberteil.data or None,
            kleider_hosen=form.kleider_hosen.data or None,
            kleider_cap=form.kleider_cap.data or None,
            
            # Preferences
            zimmerwunsch=form.zimmerwunsch.data or None,
            spirit_animal=form.spirit_animal.data or None,
            fuehrerschein=form.fuehrerschein.data or None,
            
            # System
            role=Role(form.role.data),
            is_active=form.is_active.data
        )
        # Fallback-Passwort bleibt bestehen; Onboarding-Flow setzt danach das echte Passwort.
        initial_password = form.password.data or SecurityService.generate_secure_password()
        member.set_password(initial_password)
        
        db.session.add(member)
        onboarding_token, onboarding_row = OnboardingService.prepare(member)
        if not _commit_member_form(form):
            return render_template('admin/create_member.html', form=form)

        # Save sensitive data from request (encrypted)
        try:
            sensitive_payload = {
                'pass_nummer': request.form.get('pass_nummer') or None,
                'pass_ausgestellt': request.form.get('pass_ausgestellt') or None,
                'pass_ablauf': request.form.get('pass_ablauf') or None,
                'id_nummer': request.form.get('id_nummer') or None,
                'id_ausgestellt': request.form.get('id_ausgestellt') or None,
                'id_ablauf': request.form.get('id_ablauf') or None,
                'allergien': request.form.get('allergien') or None,
            }
            if any(sensitive_payload.values()):
                from backend.models.member_sensitive import MemberSensitive
                encrypted = SecurityService.encrypt_json(sensitive_payload)
                sensitive = MemberSensitive(member_id=member.id, payload_encrypted=encrypted)
                db.session.add(sensitive)
                db.session.commit()
        except Exception:
            db.session.rollback()
            current_app.logger.warning('Sensitive data could not be saved during member creation')
            flash('Mitglied erstellt; geschützte Angaben konnten nicht gespeichert werden.', 'warning')
        
        status = OnboardingService.deliver(onboarding_row.id, onboarding_token, current_user.id, created=True)
        if status == 'accepted':
            flash('Mitglied erstellt. Die Einladung wurde vom Maildienst angenommen.', 'success')
        else:
            flash('Mitglied erstellt. Einladungsversand nicht bestätigt; bitte den Einladungsstatus prüfen.', 'warning')
        return redirect(url_for('admin.member_detail', member_id=member.id))
    
    return render_template('admin/create_member.html', form=form)

@bp.route('/members/<int:member_id>/onboarding', methods=['GET', 'POST'])
@login_required
@admin_required
def onboarding(member_id):
    member = Member.query.get_or_404(member_id)
    form = FlaskForm()
    if form.validate_on_submit():
        if ActionConfirmationService.check('onboarding_resend', member,
                                           request.form.get('action_password'), admin=True):
            member = SecurityService.lock_credential_member(member_id)
            if not OnboardingService.eligible(member, OnboardingService.latest(member_id)):
                db.session.rollback()
                flash('Erneute Einladung ist für diesen Kontostand nicht möglich. '
                      'Bitte nutze bei Bedarf die Wiederherstellung.', 'error')
            else:
                try:
                    raw, row = OnboardingService.prepare(member, replace=True)
                    db.session.commit()
                except Exception:
                    db.session.rollback()
                    current_app.logger.warning('Onboarding replacement could not be persisted')
                    flash('Einladung konnte nicht vorbereitet werden. Es wurde keine Mail versendet.', 'error')
                else:
                    status = OnboardingService.deliver(row.id, raw, current_user.id)
                    flash('Einladung vom Maildienst angenommen.' if status == 'accepted'
                          else 'Einladungsversand nicht bestätigt. Bitte prüfe den Status.',
                          'success' if status == 'accepted' else 'warning')
                    return redirect(url_for('admin.onboarding', member_id=member_id))
    row = OnboardingService.latest(member_id)
    return render_template('admin/onboarding.html', member=member, form=form, invitation=row,
                           eligible=OnboardingService.eligible(member, row))


@bp.route('/members/<int:member_id>/edit', methods=['GET', 'POST'])
@login_required
@admin_required
def edit_member(member_id):
    """Edit member"""
    member = Member.query.get_or_404(member_id)
    form = MemberForm()
    form.editing_member_id = member.id

    if request.method == 'POST':
        zw_for_choices = request.form.get('zimmerwunsch')
        if zw_for_choices is None:
            zw_for_choices = member.zimmerwunsch
        nat_for_choices = request.form.get('nationalitaet')
        if nat_for_choices is None:
            nat_for_choices = member.nationalitaet
    else:
        zw_for_choices = member.zimmerwunsch
        nat_for_choices = member.nationalitaet
    form.zimmerwunsch.choices = _select_choices_with_legacy(ZIMMERWUNSCH_CHOICES, zw_for_choices)
    form.nationalitaet.choices = _select_choices_with_legacy(NATIONALITAET_CHOICES, nat_for_choices)
    
    # Populate form with existing data
    if request.method == 'GET':
        form.vorname.data = member.vorname
        form.nachname.data = member.nachname
        form.rufname.data = member.rufname
        form.email.data = member.email
        form.telefon.data = member.telefon
        form.geburtsdatum.data = member.geburtsdatum
        form.nationalitaet.data = member.nationalitaet
        form.strasse.data = member.strasse
        form.hausnummer.data = member.hausnummer
        form.plz.data = member.plz
        form.ort.data = member.ort
        form.funktion.data = member.funktion if member.funktion else Funktion.MEMBER.value
        form.beitritt.data = member.beitritt
        form.vorstandsmitglied.data = member.vorstandsmitglied
        form.koerpergroesse.data = member.koerpergroesse
        form.koerpergewicht.data = member.koerpergewicht
        form.schuhgroesse.data = member.schuhgroesse
        form.kleider_oberteil.data = member.kleider_oberteil
        form.kleider_hosen.data = member.kleider_hosen
        form.kleider_cap.data = member.kleider_cap
        form.zimmerwunsch.data = member.zimmerwunsch
        form.spirit_animal.data = member.spirit_animal
        form.fuehrerschein.data = member.fuehrerschein
        # Handle both Enum and string values (migration compatibility)
        if hasattr(member.role, 'value'):
            form.role.data = member.role.value
        else:
            form.role.data = str(member.role)
        form.is_active.data = member.is_active
    
    if form.validate_on_submit() and _validate_admin_continuity(member, form):
        old_access = (member.role.value, getattr(member.funktion, 'value', member.funktion),
                      bool(member.vorstandsmitglied), member.is_active)
        new_access = (form.role.data, form.funktion.data or None,
                      bool(form.vorstandsmitglied.data), form.is_active.data)
        if old_access != new_access:
            if not ActionConfirmationService.check('permissions', member, request.form.get('action_password'), admin=True):
                return render_template('admin/edit_member_enhanced.html', form=form, member=member)
            member.rotate_auth_generation()
        deactivating = member.is_active and not form.is_active.data
        if deactivating:
            DriveAccessService.deactivate(member)
            SecurityService.invalidate_password_links(member.id)
            SecurityService.invalidate_mfa_reset_links(member.id)
        # Update all fields
        member.vorname = form.vorname.data
        member.nachname = form.nachname.data
        member.rufname = form.rufname.data or None
        SecurityService.update_primary_email(member, form.email.data)
        member.telefon = form.telefon.data or None
        
        # Personal data
        member.geburtsdatum = form.geburtsdatum.data if form.geburtsdatum.data else None
        member.nationalitaet = form.nationalitaet.data or None
        
        # Address
        member.strasse = form.strasse.data or None
        member.hausnummer = form.hausnummer.data or None
        member.plz = form.plz.data or None
        member.ort = form.ort.data or None
        
        # Association data
        member.funktion = form.funktion.data if form.funktion.data else None
        member.beitritt = normalize_to_month_start(form.beitritt.data)
        member.vorstandsmitglied = form.vorstandsmitglied.data
        
        # Physical data
        member.koerpergroesse = form.koerpergroesse.data
        member.koerpergewicht = form.koerpergewicht.data
        member.schuhgroesse = form.schuhgroesse.data
        
        # Clothing
        member.kleider_oberteil = form.kleider_oberteil.data or None
        member.kleider_hosen = form.kleider_hosen.data or None
        member.kleider_cap = form.kleider_cap.data or None
        
        # Preferences
        member.zimmerwunsch = form.zimmerwunsch.data or None
        member.spirit_animal = form.spirit_animal.data or None
        member.fuehrerschein = form.fuehrerschein.data or None
        
        # System
        member.role = Role(form.role.data)
        member.is_active = form.is_active.data
        
        if _commit_member_form(form):
            if deactivating and not DriveAccessService.process_member(member.id, actor_id=current_user.id):
                flash('Mitglied deaktiviert; der Drive-Entzug bleibt als Adminaufgabe offen.', 'warning')
            SecurityService.log_audit_event(
                AuditAction.ADMIN_EDIT_MEMBER, 'member', member.id
            )
            flash('Mitglied gespeichert.', 'success')
            return redirect(url_for('admin.member_detail', member_id=member.id))

    return render_template('admin/edit_member_enhanced.html', form=form, member=member)

@bp.route('/members/<int:member_id>/area-permissions', methods=['GET', 'POST'])
@login_required
def member_area_permissions(member_id):
    from flask import after_this_request
    from sqlalchemy.exc import SQLAlchemyError
    from backend.models.member_area_grant import MemberAreaGrant
    from backend.services.area_permissions import AreaPermissionService

    @after_this_request
    def private_response(response):
        response.headers['Cache-Control'] = 'no-store'
        return response

    if not current_user.is_admin() and (request.method != 'GET' or current_user.id != member_id):
        abort(403)
    member = Member.query.get_or_404(member_id)
    form = FlaskForm()
    if form.validate_on_submit():
        try:
            if AreaPermissionService.replace_grants(member, request.form.getlist('scopes'), request.form.get('action_password')):
                db.session.commit()
                flash('Bereichsfreigaben gespeichert. Das Mitglied muss sich erneut anmelden.', 'success')
                return redirect(url_for('admin.member_area_permissions', member_id=member.id))
        except ValueError as error:
            db.session.rollback()
            flash(str(error), 'error')
        except SQLAlchemyError:
            db.session.rollback()
            flash('Bereichsfreigaben konnten nicht gespeichert werden.', 'error')
    grants = MemberAreaGrant.query.filter_by(member_id=member.id).order_by(MemberAreaGrant.id.desc()).all()
    # Eigene Zugriffe (Kontomenue > Sicherheit) markieren keinen Bereich (UX-4, Regel 5).
    return render_template('admin/member_area_permissions.html', member=member, form=form,
                           scopes=AreaPermissionService.SCOPES, grants=grants,
                           active_scopes={g.scope for g in grants if g.revoked_at is None},
                           nav_area='verein' if current_user.is_admin() else None)


@bp.route('/members/<int:member_id>/travel-documents', methods=['GET'])
@login_required
def member_travel_documents(member_id):
    from flask import after_this_request

    @after_this_request
    def private_response(response):
        response.headers['Cache-Control'] = 'private, no-store'
        response.headers['Referrer-Policy'] = 'no-referrer'
        return response

    if not MemberSensitiveService.can_read_travel(current_user):
        abort(403)
    if not SecurityService.check_step_up_access():
        return redirect(url_for('auth.step_up', next=url_for('admin.member_travel_documents', member_id=member_id)))
    member = Member.query.get_or_404(member_id)
    try:
        fields = MemberSensitiveService.read_travel(current_user, member_id)
    except SensitiveDataReadError:
        return render_template('errors/500.html'), 500
    SecurityService.log_audit_event(AuditAction.READ_SENSITIVE_OTHERS,
                                   'member_sensitive', member_id,
                                   extra_data={'field_scope': 'travel_documents'})
    return render_template('admin/member_travel_documents.html', member=member, fields=fields)


@bp.route('/members/<int:member_id>/sensitive', methods=['GET', 'POST'])
@login_required
@admin_required
@require_step_up
def member_sensitive(member_id):
    """View/edit member sensitive data"""
    member = Member.query.get_or_404(member_id)
    
    from backend.models.member_sensitive import MemberSensitive
    sensitive_data = MemberSensitive.query.filter_by(member_id=member_id).first()

    # Guard both reads and stale/direct form submissions before any mutation.
    if sensitive_data:
        try:
            data = SecurityService.read_member_sensitive(sensitive_data.payload_encrypted)
        except SensitiveDataReadError as error:
            flash(str(error), 'error')
            return render_template('errors/500.html'), 500
    else:
        data = {}
    
    if request.method == 'GET':
        SecurityService.log_audit_event(
            AuditAction.READ_SENSITIVE_OTHERS, 'member_sensitive', member_id
        )
        
        return render_template('admin/member_sensitive.html', member=member, data=data, form=FlaskForm())
    
    elif request.method == 'POST':
        data = {
            'pass_nummer': request.form.get('pass_nummer'),
            'pass_ausgestellt': request.form.get('pass_ausgestellt'),
            'pass_ablauf': request.form.get('pass_ablauf'),
            'id_nummer': request.form.get('id_nummer'),
            'id_ausgestellt': request.form.get('id_ausgestellt'),
            'id_ablauf': request.form.get('id_ablauf'),
            'fuehrerschein': request.form.get('fuehrerschein'),
            'allergien': request.form.get('allergien')
        }
        
        encrypted_data = SecurityService.encrypt_json(data)
        
        if sensitive_data:
            sensitive_data.payload_encrypted = encrypted_data
        else:
            sensitive_data = MemberSensitive(
                member_id=member_id,
                payload_encrypted=encrypted_data
            )
            db.session.add(sensitive_data)
        
        db.session.commit()
        
        SecurityService.log_audit_event(
            AuditAction.UPDATE_SENSITIVE_OTHERS, 'member_sensitive', member_id
        )
        
        flash('Sensible Daten gespeichert.', 'success')
        return redirect(url_for('admin.member_detail', member_id=member_id))

@bp.route('/events/new', methods=['GET', 'POST'])
@login_required
def create_event():
    """Alte Adresse: Event erfassen liegt seit UX-2 unter /events/new (F15)."""
    return redirect(url_for('events.new'), code=308)

@bp.route('/members/<int:member_id>/reset-password', methods=['GET', 'POST'])
@login_required
@admin_required
def reset_member_password(member_id):
    """Reset member password"""
    member = Member.query.get_or_404(member_id)
    
    if (request.method == 'POST'
            and ActionConfirmationService.check('admin_password', member, request.form.get('action_password'), admin=True)):
        # Check confirmation
        if request.form.get('confirm') != 'RESET':
            flash('Bitte gib "RESET" ein, um zu bestätigen.', 'error')
            return render_template('admin/reset_member_password.html', member=member)
        
        # Generate new password
        new_password = SecurityService.generate_secure_password()
        
        # Update member password
        SecurityService.lock_credential_member(member.id)
        member.set_password(new_password)
        SecurityService.invalidate_password_links(member.id)
        db.session.commit()
        
        # Log audit event
        SecurityService.log_audit_event(
            AuditAction.ADMIN_RESET_PASSWORD, 'member', member.id,
            extra_data={'admin_id': current_user.id, 'ip': request.remote_addr}
        )
        
        # Store password in session for display
        session['temp_password'] = {
            'member_name': member.display_spirit_rufname,
            'password': new_password,
            'timestamp': datetime.utcnow().isoformat()
        }
        return redirect(url_for('admin.show_temp_password'))
    
    return render_template('admin/reset_member_password.html', member=member)

@bp.route('/members/<int:member_id>/reset-2fa', methods=['GET', 'POST'])
@login_required
@admin_required
def reset_member_2fa(member_id):
    """Reset member 2FA"""
    member = Member.query.get_or_404(member_id)
    
    if (request.method == 'POST'
            and ActionConfirmationService.check('admin_mfa', member, request.form.get('action_password'), admin=True)):
        # Check confirmation
        if request.form.get('confirm') != 'RESET':
            flash('Bitte gib "RESET" ein, um zu bestätigen.', 'error')
            return render_template('admin/reset_member_2fa.html', member=member)
        
        SecurityService.lock_credential_member(member.id)
        SecurityService.invalidate_mfa_reset_links(member.id)
        member.rotate_auth_generation()
        # Get MFA data
        mfa_data = MemberMFA.query.filter_by(member_id=member.id).populate_existing().first()
        
        if mfa_data and mfa_data.is_totp_enabled:
            # Disable 2FA
            mfa_data.is_totp_enabled = False
            mfa_data.totp_secret_encrypted = None
            mfa_data.activated_at = None
            mfa_data.last_verified_at = None
            
            # Delete backup codes
            MFABackupCode.query.filter_by(member_id=member.id).delete()
            
            db.session.commit()
            
            # Log audit event
            SecurityService.log_audit_event(
                AuditAction.ADMIN_RESET_2FA, 'member', member.id,
                extra_data={'admin_id': current_user.id, 'ip': request.remote_addr}
            )
            
            flash(f'2FA für {member.display_spirit_rufname} wurde zurückgesetzt.', 'success')
        else:
            db.session.commit()
            flash(f'2FA für {member.display_spirit_rufname} war nicht aktiviert.', 'info')
        
        return redirect(url_for('admin.member_detail', member_id=member.id))
    
    return render_template('admin/reset_member_2fa.html', member=member)

@bp.route('/members/<int:member_id>/security-overview')
@login_required
@admin_required
def member_security_overview(member_id):
    """Fruehere Sicherheitsuebersicht (UX-4): steht jetzt auf dem Mitglied."""
    Member.query.get_or_404(member_id)
    return redirect(url_for('admin.member_detail', member_id=member_id))

@bp.route('/temp-password')
@login_required
@admin_required
def show_temp_password():
    """Show temporary password for admin"""
    temp_password_data = session.get('temp_password')
    if not temp_password_data:
        flash('Kein temporäres Passwort verfügbar', 'error')
        return redirect(url_for('admin.members'))
    
    # Check if password is not too old (5 minutes)
    timestamp = datetime.fromisoformat(temp_password_data['timestamp'])
    if datetime.utcnow() - timestamp > timedelta(minutes=5):
        session.pop('temp_password', None)
        flash('Temporäres Passwort ist abgelaufen', 'error')
        return redirect(url_for('admin.members'))
    
    # Clear the temporary password from session after displaying
    session.pop('temp_password', None)
    
    return render_template('admin/temp_password.html', 
                         member_name=temp_password_data['member_name'],
                         password=temp_password_data['password'])

# Admin Merch Routes (UX-6a: Runden, Sortiment, fruehere Bestellungen)
_MERCH_OLD_TABS = {'orders': 'frueher', 'supplier': 'runden', 'articles': 'sortiment'}


@bp.route('/merch')
@login_required
@merch_manager_required
def merch():
    """Merch-Verwaltung mit drei Tabs. Keine Filter, keine Gruppierung (A-056 entfaellt)."""
    from backend.models.merch_article import MerchArticle
    from backend.models.merch_order import MerchOrder
    from backend.models.merch_round import MerchRound, MerchRoundStatus as RS
    from backend.services.merch_rounds import MerchRoundService as S, chf_text

    tab = request.args.get('tab', 'runden')
    tab = _MERCH_OLD_TABS.get(tab, tab)
    if tab not in ('runden', 'sortiment', 'frueher'):
        tab = 'runden'
    rounds = MerchRound.query.order_by(MerchRound.created_at.desc()).all()
    draft = next((r for r in rounds if r.status == RS.ENTWURF), None)
    running, finished = [], []
    for rnd in rounds:
        step = S.step(rnd)
        orders = S.active_orders(rnd)
        if rnd.status == RS.ABGEBROCHEN:
            finished.append({'round': rnd, 'step': 'Abgebrochen',
                             'meta': rnd.cancelled_at.strftime('%d.%m.%Y') if rnd.cancelled_at else ''})
            continue
        meta = f'{len(orders)} ' + ('Bestellung' if len(orders) == 1 else 'Bestellungen')
        if orders:
            meta += f' · CHF {chf_text(sum(o.goods_rappen for o in orders))}'
        if rnd.deadline and step in (1, 2):
            meta += f' · Frist {rnd.deadline.strftime("%d.%m.%Y")}'
        row = {'round': rnd, 'meta': meta, 'step': f'{step}/8 · {S.step_label(rnd)}', 'open': step < 8}
        (finished if step == 8 else running).append(row)

    articles = legacy_orders = None
    active_articles = inactive_articles = []
    if tab == 'sortiment':
        articles = MerchArticle.query.order_by(MerchArticle.name).all()
        active_articles = [a for a in articles if a.is_active]
        inactive_articles = [a for a in articles if not a.is_active]
    elif tab == 'frueher':
        legacy_orders = MerchOrder.query.order_by(MerchOrder.created_at.desc()).all()
    return render_template('admin/merch/index.html', active_tab=tab, open_round=S.open_round(), draft=draft,
                           running=running, finished=finished, active_articles=active_articles,
                           inactive_articles=inactive_articles, legacy_orders=legacy_orders)


def _merch_round_or_404(round_id):
    from backend.models.merch_round import MerchRound
    rnd = db.session.get(MerchRound, round_id)
    if rnd is None:
        abort(404)
    return rnd


def _merch_round_form_values(rnd=None, form=None):
    from backend.services.merch_rounds import chf_text
    if form is not None:
        ids = set()
        for raw in form.getlist('variant_ids'):
            if str(raw).isdigit():
                ids.add(int(raw))
        return {'title': form.get('title', ''), 'description': form.get('description', ''),
                'supplier': form.get('supplier', ''), 'deadline': form.get('deadline', ''),
                'subsidy': form.get('subsidy', ''), 'variant_ids': ids}
    if rnd is None:
        return {'title': '', 'description': '', 'supplier': '', 'deadline': '', 'subsidy': '0.00', 'variant_ids': set()}
    return {'title': rnd.title, 'description': rnd.description or '', 'supplier': rnd.supplier or '',
            'deadline': rnd.deadline.isoformat() if rnd.deadline else '',
            'subsidy': chf_text(rnd.subsidy_rappen).replace('’', ''),
            'variant_ids': {ri.variant_id for ri in rnd.items}}


def _merch_round_form(rnd):
    from backend.models.merch_round import MerchRoundStatus as RS
    from backend.services.merch_rounds import MerchRoundError, MerchRoundService as S
    if rnd is not None and rnd.status not in (RS.ENTWURF, RS.OFFEN, RS.GESCHLOSSEN, RS.BESTELLT):
        flash('Diese Runde lässt sich nicht mehr bearbeiten.', 'info')
        return redirect(url_for('admin.merch_round_detail', round_id=rnd.id))
    errors, status = {}, 200
    if request.method == 'POST':
        try:
            saved = S.save_round(current_user, request.form, rnd.id if rnd else None)
            flash('Runde gespeichert.', 'success')
            return redirect(url_for('admin.merch_round_detail', round_id=saved.id))
        except MerchRoundError as exc:
            errors, status = exc.field_errors or {'title': str(exc)}, 400
            flash(str(exc), 'error')
    values = _merch_round_form_values(rnd, request.form if request.method == 'POST' else None)
    return render_template('admin/merch/round_form.html', rnd=rnd, values=values, errors=errors,
                           catalogue=S.catalogue_choices()), status


@bp.route('/merch/rounds/new', methods=['GET', 'POST'])
@login_required
@merch_manager_required
def merch_round_new():
    """Runde vorbereiten (Entwurf). Gibt es schon einen Entwurf, dorthin."""
    from backend.models.merch_round import MerchRound, MerchRoundStatus as RS
    draft = MerchRound.query.filter_by(status=RS.ENTWURF).first()
    if draft is not None and request.method == 'GET':
        flash('Es gibt schon einen Entwurf. Bitte diesen weiterbearbeiten.', 'info')
        return redirect(url_for('admin.merch_round_detail', round_id=draft.id))
    return _merch_round_form(None)


@bp.route('/merch/rounds/<int:round_id>')
@login_required
@merch_manager_required
def merch_round_detail(round_id):
    from backend.services.accounting import AccountingService
    from backend.services.merch_rounds import ROUND_STEPS, MerchRoundService as S
    rnd = _merch_round_or_404(round_id)
    step = S.step(rnd)
    orders = sorted(S.active_orders(rnd), key=lambda o: o.member.display_spirit_rufname.lower())
    orders_all = sorted(rnd.orders, key=lambda o: (not o.is_active, o.member.display_spirit_rufname.lower()))
    from backend.services.merch_exceptions import MerchExceptionService as E
    paid = {o.id: S.is_paid(o) for o in orders}
    return render_template(
        'admin/merch/round_detail.html', rnd=rnd, step=step, step_label=S.step_label(rnd), round_steps=ROUND_STEPS,
        orders=orders, orders_all=orders_all, paid=paid, E=E, tools=E.tools(rnd), exceptions=E.round_summary(rnd),
        open_exceptions=E.round_open_count(rnd), flags={o.id: E.flags(o) for o in orders},
        paid_count=sum(1 for o in orders if paid[o.id]), handed=sum(1 for o in orders if o.handed_over_at),
        totals=S.totals(rnd), split=S.split(rnd), collect=S.collect_list(rnd),
        missing=S.members_without_order(rnd) if step == 2 else [], member_count=S.active_member_count(),
        readable_receipts={r.id for r in rnd.receipts if AccountingService.can_read_receipt(r, current_user)})


@bp.route('/merch/rounds/<int:round_id>/edit', methods=['GET', 'POST'])
@login_required
@merch_manager_required
def merch_round_edit(round_id):
    return _merch_round_form(_merch_round_or_404(round_id))


@bp.route('/merch/rounds/<int:round_id>/action', methods=['POST'])
@login_required
@merch_manager_required
def merch_round_action(round_id):
    """Ein Schritt der Runde. Doppeltes Absenden ist harmlos: der Dienst prueft den Stand."""
    from backend.services.merch_rounds import MerchRoundError, MerchRoundService as S
    rnd = _merch_round_or_404(round_id)
    do = request.form.get('do', '')
    done = {
        'open': ('Runde geöffnet. Alle Mitglieder können bestellen.', lambda: S.open(current_user, rnd.id)),
        'close': ('Runde geschlossen.', lambda: S.close(current_user, rnd.id)),
        'reopen': ('Runde wieder geöffnet.', lambda: S.reopen(current_user, rnd.id)),
        'ordered': ('Lieferantenbestellung vermerkt.', lambda: S.mark_ordered(current_user, rnd.id)),
        'receipt_done': ('Beleg erledigt.', lambda: S.receipt_done(current_user, rnd.id)),
        'delivered': ('Ware ist da. Jetzt je Person übergeben.', lambda: S.mark_delivered(current_user, rnd.id)),
        'cancel': ('Runde abgebrochen. Niemand zahlt etwas.', lambda: S.cancel(current_user, rnd.id, request.form.get('reason'))),
        'delete': ('Entwurf gelöscht.', lambda: S.delete(current_user, rnd.id)),
    }.get(do)
    if done is None:
        abort(400)
    message, action = done
    try:
        action()
    except MerchRoundError as exc:
        flash(str(exc), 'error')
        return redirect(url_for('admin.merch_round_detail', round_id=round_id))
    flash(message, 'success')
    if do == 'open':
        S.notify_opened(rnd)
    if do == 'delete':
        return redirect(url_for('admin.merch'))
    return redirect(url_for('admin.merch_round_detail', round_id=round_id))


@bp.route('/merch/rounds/<int:round_id>/prices', methods=['GET', 'POST'])
@login_required
@merch_manager_required
def merch_round_prices(round_id):
    """Effektive Preise: erfassen, Folgen pruefen, festlegen (erst dann Offene Posten)."""
    from backend.models.merch_round import MerchRoundStatus as RS
    from backend.services.merch_rounds import MerchRoundError, MerchRoundService as S
    rnd = _merch_round_or_404(round_id)
    if rnd.status != RS.BESTELLT:
        flash('Die Preise lassen sich in diesem Schritt nicht erfassen.', 'info')
        return redirect(url_for('admin.merch_round_detail', round_id=rnd.id))
    items = S.collect_list(rnd)
    keys = [f'price-{ri.id}' for ri, _qty in items] + ['invoice']
    values = {k: request.form.get(k, '') for k in keys} if request.method == 'POST' else {}
    errors, form_error, preview, status = {}, None, None, 200
    if request.method == 'POST' and not request.form.get('edit'):
        try:
            if request.form.get('confirm'):
                created = S.set_prices(current_user, rnd.id, request.form)
                flash(f'Preise festgelegt. {created} Offene Posten erstellt.' if created
                      else 'Preise festgelegt. Niemand muss etwas bezahlen.', 'success')
                return redirect(url_for('admin.merch_round_detail', round_id=rnd.id))
            preview = S.preview_prices(rnd, request.form)
        except MerchRoundError as exc:
            errors, form_error, status = exc.field_errors, str(exc), 400
    goods = 0
    if preview is not None:
        goods = sum(i.quantity * preview.prices.get(i.round_item_id, 0) for o in S.active_orders(rnd) for i in o.items)
    return render_template('admin/merch/round_prices.html', rnd=rnd, items=items, values=values, errors=errors,
                           form_error=form_error, preview=preview, goods=goods), status


@bp.route('/merch/rounds/<int:round_id>/receipt', methods=['POST'])
@login_required
@merch_manager_required
def merch_round_receipt(round_id):
    """Rechnung des Lieferanten als Beleg in die Buchhaltung (wie «Beleg einreichen»)."""
    from datetime import date
    from backend.models.accounting import Account
    from backend.services.accounting import AccountingError, AccountingService
    from backend.services.drive_storage import DriveError, DriveValidationError
    from backend.services.merch_rounds import MerchRoundError, MerchRoundService as S
    rnd = _merch_round_or_404(round_id)
    target = url_for('admin.merch_round_detail', round_id=rnd.id) + '#beleg'
    if not S.can_attach_receipt(rnd):  # vor dem Upload: sonst laege der Beleg schon in Drive
        flash('Belege gehören zu einer Runde ab «Beim Lieferanten bestellt» bis zum Abschluss.', 'error')
        return redirect(target)
    file = request.files.get('file')
    if file is None or not (file.filename or '').strip():
        flash('Bitte eine Datei wählen.', 'error')
        return redirect(target)
    account = Account.query.filter_by(code='6650').first()
    try:
        fy = AccountingService.get_or_create_fiscal_year(date.today().year)
        receipt = AccountingService.upload_receipt(
            file=file, uploader=current_user, fiscal_year_id=fy.id,
            suggested_account_id=account.id if account else None,
            comment=f'Merch {rnd.title}'[:200], display_name=f'Merch {rnd.title}'[:120])
        S.attach_receipt(current_user, rnd.id, receipt)
        flash('Beleg hochgeladen. Er liegt in der Buchhaltung.', 'success')
    except (AccountingError, DriveValidationError, MerchRoundError) as exc:
        flash(str(exc), 'error')
    except DriveError:
        current_app.logger.error('Merch-Beleg-Upload fehlgeschlagen', exc_info=True)
        flash('Upload fehlgeschlagen. Bitte später erneut versuchen.', 'error')
    return redirect(target)


@bp.route('/merch/rounds/<int:round_id>/handover/<int:order_id>', methods=['POST'])
@login_required
@merch_manager_required
def merch_round_handover(round_id, order_id):
    from backend.services.merch_rounds import MerchRoundError, MerchRoundService as S
    rnd = _merch_round_or_404(round_id)
    try:
        S.handover(current_user, rnd.id, order_id, undo=bool(request.form.get('undo')))
        flash('Übergabe zurückgenommen.' if request.form.get('undo') else 'Übergeben.', 'success')
    except MerchRoundError as exc:
        flash(str(exc), 'error')
    return redirect(url_for('admin.merch_round_detail', round_id=rnd.id))


def _merch_round_order_or_404(rnd, order_id):
    from backend.models.merch_round import MerchRoundOrder
    order = MerchRoundOrder.query.filter_by(id=order_id, round_id=rnd.id).first()
    if order is None or not order.is_active:
        abort(404)
    return order


def _render_merch_order(rnd, order, *, preview=None, preview_kind=None, data=None, errors=None,
                        form_error=None, status=200):
    from backend.services.merch_exceptions import REASONS, MerchExceptionService as E
    from backend.services.merch_rounds import MerchRoundService as S
    return render_template(
        'admin/merch/round_order.html', rnd=rnd, order=order, step=S.step(rnd), step_label=S.step_label(rnd),
        tools=E.tools(rnd), claim=S.claim_for(order), paid=E.paid(order), refund=E.refund_due(order),
        offer=E.open_offer(order), history=E.history(order), reasons=REASONS, E=E,
        items=[i for i in order.items if i.quantity], choices=E.replacement_choices(order),
        preview=preview, preview_kind=preview_kind, data=data or {}, values=request.form if request.method == 'POST' else {},
        errors=errors or {}, form_error=form_error), status


@bp.route('/merch/rounds/<int:round_id>/orders/<int:order_id>')
@login_required
@merch_manager_required
def merch_round_order(round_id, order_id):
    """Bestellung korrigieren (UX-6b): Positionen, Zahlungsstand, Werkzeuge, Verlauf."""
    rnd = _merch_round_or_404(round_id)
    return _render_merch_order(rnd, _merch_round_order_or_404(rnd, order_id))


@bp.route('/merch/rounds/<int:round_id>/orders/<int:order_id>/<any(cancel, offer):tool>', methods=['POST'])
@login_required
@merch_manager_required
def merch_round_order_tool(round_id, order_id, tool):
    """Storno oder Ersatzangebot: zuerst Vorschau Vorher/Nachher, erst «confirm» speichert."""
    from backend.services.merch_exceptions import MerchExceptionService as E
    from backend.services.merch_rounds import MerchRoundError
    rnd = _merch_round_or_404(round_id)
    order = _merch_round_order_or_404(rnd, order_id)
    target = url_for('admin.merch_round_order', round_id=rnd.id, order_id=order.id)
    if request.form.get('edit'):
        return _render_merch_order(rnd, order)
    try:
        if request.form.get('confirm'):
            if tool == 'cancel':
                E.cancel_item(current_user, rnd.id, order.id, request.form)
                flash('Storniert. Beträge und Offener Posten sind nachgeführt.', 'success')
            else:
                E.offer_replacement(current_user, rnd.id, order.id, request.form)
                flash('Angebot gesendet. Es wirkt, sobald das Mitglied zustimmt.', 'success')
            return redirect(target)
        if tool == 'cancel':
            preview, data = E.preview_cancel(order, request.form)
        else:
            preview, data = E.preview_offer(order, request.form)
    except MerchRoundError as exc:
        return _render_merch_order(rnd, order, errors=exc.field_errors, form_error=str(exc), status=400)
    return _render_merch_order(rnd, order, preview=preview, preview_kind=tool, data=data)


@bp.route('/merch/rounds/<int:round_id>/orders/<int:order_id>/withdraw', methods=['POST'])
@login_required
@merch_manager_required
def merch_round_order_withdraw(round_id, order_id):
    from backend.services.merch_exceptions import MerchExceptionService as E
    from backend.services.merch_rounds import MerchRoundError
    rnd = _merch_round_or_404(round_id)
    order = _merch_round_order_or_404(rnd, order_id)
    try:
        done = E.withdraw_offer(current_user, rnd.id, order.id)
        flash('Angebot zurückgezogen.' if done else 'Kein offenes Angebot.', 'success' if done else 'info')
    except MerchRoundError as exc:
        flash(str(exc), 'error')
    return redirect(url_for('admin.merch_round_order', round_id=rnd.id, order_id=order.id))


@bp.route('/merch/rounds/<int:round_id>/orders/<int:order_id>/missing', methods=['POST'])
@login_required
@merch_manager_required
def merch_round_order_missing(round_id, order_id):
    """Fehlende Menge je Position (Teillieferung) oder Nachlieferung (Menge 0). Kein Geld."""
    from backend.services.merch_exceptions import MerchExceptionService as E
    from backend.services.merch_rounds import MerchRoundError
    rnd = _merch_round_or_404(round_id)
    order = _merch_round_order_or_404(rnd, order_id)
    try:
        change = E.set_missing(current_user, rnd.id, order.id, request.form.get('item_id', type=int) or 0,
                               request.form.get('missing'))
        if change is None:
            flash('Unverändert.', 'info')
        else:
            flash('Nachlieferung vermerkt.' if change.kind.value == 'NACHLIEFERUNG' else 'Fehlende Menge vermerkt.', 'success')
    except MerchRoundError as exc:
        flash(str(exc), 'error')
    back = request.form.get('back')
    if back == 'round':
        return redirect(url_for('admin.merch_round_detail', round_id=rnd.id))
    return redirect(url_for('admin.merch_round_order', round_id=rnd.id, order_id=order.id))


@bp.route('/merch/rounds/<int:round_id>/outage', methods=['GET', 'POST'])
@login_required
@merch_manager_required
def merch_round_outage(round_id):
    """Ausfuehrung faellt aus: waehlen, Grund, Vorschau je Person, fuer alle stornieren."""
    from backend.services.merch_exceptions import MerchExceptionService as E
    from backend.services.merch_rounds import MerchRoundError, MerchRoundService as S
    rnd = _merch_round_or_404(round_id)
    if not E.tools(rnd)['outage']:
        flash('«Ausführung fällt aus» geht ab der Lieferantenbestellung bis zur Verteilung.', 'info')
        return redirect(url_for('admin.merch_round_detail', round_id=rnd.id))
    collect = S.collect_list(rnd)
    values = request.form if request.method == 'POST' else {}
    errors, form_error, rows, chosen, status = {}, None, None, None, 200
    if request.method == 'POST' and not request.form.get('edit'):
        chosen = next((ri for ri, _q in collect if str(ri.id) == request.form.get('round_item_id')), None)
        reason = (request.form.get('reason') or '').strip()
        try:
            if chosen is None:
                raise MerchRoundError('Ausführung wählen.', {'round_item_id': 'Ausführung wählen.'})
            if request.form.get('confirm'):
                changes = E.outage(current_user, rnd.id, chosen.id, reason)
                flash(f'{chosen.label} für {len(changes)} {"Bestellung" if len(changes) == 1 else "Bestellungen"} storniert.', 'success')
                return redirect(url_for('admin.merch_round_detail', round_id=rnd.id))
            if len(reason) < 3:
                raise MerchRoundError('Grund eingeben (die Mitglieder sehen ihn).', {'reason': 'Grund eingeben.'})
            rows = E.preview_outage(rnd, chosen.id)
        except MerchRoundError as exc:
            errors, form_error, rows, status = exc.field_errors, str(exc), None, 400
    return render_template('admin/merch/round_outage.html', rnd=rnd, step=S.step(rnd), step_label=S.step_label(rnd),
                           collect=collect, values=values, errors=errors, form_error=form_error, rows=rows,
                           chosen=chosen), status


@bp.route('/merch/rounds/<int:round_id>/collect.csv')
@login_required
@merch_manager_required
def merch_round_csv(round_id):
    from backend.services.merch_rounds import MerchRoundService as S
    rnd = _merch_round_or_404(round_id)
    return Response(S.collect_csv(rnd), mimetype='text/csv; charset=utf-8',
                    headers={'Content-Disposition': f'attachment; filename="merch-runde-{rnd.id}-sammelliste.csv"'})


@bp.route('/merch/orders')
@login_required
@merch_manager_required
def merch_orders():
    """Alte Adresse: fuehrt zum Tab «Frühere Bestellungen»."""
    return redirect(url_for('admin.merch', tab='frueher'))


@bp.route('/merch/orders/<int:order_id>')
@login_required
@merch_manager_required
def merch_order_detail(order_id):
    """Fruehere Bestellung (alter Shop), nur lesen."""
    from backend.models.merch_order import MerchOrder
    order = MerchOrder.query.get_or_404(order_id)
    return render_template('admin/merch/order_detail.html', order=order)


@bp.route('/merch/orders/<int:order_id>/status', methods=['GET', 'POST'])
@login_required
@merch_manager_required
def update_order_status(order_id):
    """Both legacy endpoints share the same atomic status operation."""
    from backend.models.merch_order import MerchOrder
    from backend.services.merch_order_status import MerchOrderStatusService, MerchStatusError

    MerchOrder.query.get_or_404(order_id)
    if request.method == 'POST':
        next_url = SecurityService.local_return_target(request.form.get('next'))
        try:
            changed = MerchOrderStatusService.change(order_id, current_user, request.form.get('status'))
            flash('Bestellstatus und Forderung gespeichert.' if changed else 'Bestellstatus ist unverändert.', 'success')
        except MerchStatusError as exc:
            flash(str(exc), 'error')
        return redirect(next_url or url_for('admin.merch_order_detail', order_id=order_id))
    return redirect(url_for('admin.merch_order_detail', order_id=order_id))

@bp.route('/merch/orders/<int:order_id>/status-update', methods=['POST'])
@login_required
@merch_manager_required
def update_order_status_alt(order_id):
    """Compatibility endpoint, with the same permissions and transaction."""
    return update_order_status(order_id)

@bp.route('/merch/articles/<int:article_id>')
@login_required
@merch_manager_required
def merch_article_detail(article_id):
    """Admin article detail"""
    from backend.models.merch_article import MerchArticle
    from backend.models.merch_variant import MerchVariant
    
    article = MerchArticle.query.get_or_404(article_id)
    variants = MerchVariant.query.filter_by(article_id=article_id).all()
    
    return render_template('admin/merch/article_detail.html', article=article, variants=variants)

@bp.route('/merch/articles/new', methods=['GET', 'POST'])
@login_required
@merch_manager_required
def create_merch_article():
    from backend.services.merch_variants import MerchVariantService
    from backend.services.merch_prices import MerchPriceError
    article = None
    if request.method == 'POST':
        try:
            article, count = MerchVariantService.save(request.form, current_user)
            flash(f'Artikel "{article.name}" mit {count} aktiven Varianten gespeichert. Bestehende Ausführungspreise bleiben erhalten.', 'success')
            return redirect(url_for('admin.merch_article_detail', article_id=article.id))
        except MerchPriceError as exc:
            return render_template('admin/merch/article_form.html', article=article,
                price_errors=exc.errors, existing_colors=request.form.getlist('colors'),
                existing_sizes=request.form.getlist('sizes')), 400
    return render_template('admin/merch/article_form.html', article=None)

@bp.route('/merch/articles/<int:article_id>/edit', methods=['GET', 'POST'])
@login_required
@merch_manager_required
def edit_merch_article(article_id):
    from backend.models.merch_article import MerchArticle
    from backend.models.merch_variant import MerchVariant
    from backend.services.merch_variants import MerchVariantService
    from backend.services.merch_prices import MerchPriceError
    article = MerchArticle.query.get_or_404(article_id)
    if request.method == 'POST':
        try:
            article, count = MerchVariantService.save(request.form, current_user, article_id)
            flash(f'Artikel "{article.name}" mit {count} aktiven Varianten gespeichert. Bestehende Ausführungspreise bleiben erhalten.', 'success')
            return redirect(url_for('admin.merch_article_detail', article_id=article.id))
        except MerchPriceError as exc:
            return render_template('admin/merch/article_form.html', article=article,
                price_errors=exc.errors, existing_colors=request.form.getlist('colors'),
                existing_sizes=request.form.getlist('sizes')), 400
    variants = MerchVariant.query.filter_by(article_id=article_id, is_active=True).all()
    return render_template('admin/merch/article_form.html', article=article,
        existing_colors=sorted({v.color for v in variants}), existing_sizes=sorted({v.size for v in variants}))

@bp.route('/merch/articles/<int:article_id>/variants/new', methods=['GET', 'POST'])
@login_required
@merch_manager_required
def create_merch_variant(article_id):
    """Legacy: Variants werden über die Artikel-Form gepflegt."""
    return redirect(url_for('admin.edit_merch_article', article_id=article_id))

@bp.route('/merch/variants/<int:variant_id>/edit', methods=['GET', 'POST'])
@login_required
@merch_manager_required
def edit_merch_variant(variant_id):
    """Legacy: Varianten-Bearbeitung entfällt, bitte Artikel-Form nutzen."""
    from backend.models.merch_variant import MerchVariant
    variant = MerchVariant.query.get_or_404(variant_id)
    return redirect(url_for('admin.edit_merch_article', article_id=variant.article_id))



@bp.route('/members/<int:member_id>/recovery-links')
@login_required
@admin_required
def recovery_links(member_id):
    from flask import after_this_request
    @after_this_request
    def private(response):
        response.headers['Cache-Control'] = 'no-store'
        response.headers['Referrer-Policy'] = 'no-referrer'
        return response
    member = Member.query.get_or_404(member_id)
    rows = AuthToken.query.filter(AuthToken.member_id==member.id,
        AuthToken.purpose.in_([AuthTokenPurpose.PASSWORD_RESET,AuthTokenPurpose.MFA_RESET])).order_by(AuthToken.id.desc()).limit(20).all()
    return render_template('admin/recovery_links.html',member=member,rows=rows)
