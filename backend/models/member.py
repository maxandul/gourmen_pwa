from datetime import datetime
import secrets
from enum import Enum
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from backend.extensions import db

class Role(Enum):
    MEMBER = 'MEMBER'
    ADMIN = 'ADMIN'

class Funktion(Enum):
    MEMBER = 'MEMBER'
    VEREINSPRAESIDENT = 'VEREINSPRAESIDENT'
    KOMMISSIONSPRAESIDENT = 'KOMMISSIONSPRAESIDENT'
    SCHATZMEISTER = 'SCHATZMEISTER'
    MARKETINGCHEF = 'MARKETINGCHEF'
    REISEKOMMISSAR = 'REISEKOMMISSAR'
    RECHNUNGSPRUEFER = 'RECHNUNGSPRUEFER'

# Nationalität choices for form validation
NATIONALITAET_CHOICES = [
    ('', 'Bitte wählen...'),
    ('CH', 'Schweiz'),
    ('IT', 'Italien'),
    ('Andere', 'Andere')
]

# Zimmerwunsch choices for form validation
ZIMMERWUNSCH_CHOICES = [
    ('', 'Bitte wählen...'),
    ('Einzelzimmer', 'Einzelzimmer'),
    ('Zweierzimmer', 'Zweierzimmer'),
    ('Egal', 'Egal')
]

class Member(db.Model, UserMixin):
    """Member model - contains non-sensitive data only"""
    __tablename__ = 'members'
    
    id = db.Column(db.Integer, primary_key=True)
    role = db.Column(db.Enum(Role), default=Role.MEMBER, nullable=False)
    is_active = db.Column(db.Boolean, default=True, nullable=False)
    
    # Personal data
    vorname = db.Column(db.String(100), nullable=False)
    nachname = db.Column(db.String(100), nullable=False)
    rufname = db.Column(db.String(100))
    geburtsdatum = db.Column(db.Date)
    nationalitaet = db.Column(db.String(50))
    
    # Contact data
    strasse = db.Column(db.String(200))
    hausnummer = db.Column(db.String(20))
    plz = db.Column(db.String(10))
    ort = db.Column(db.String(100))
    telefon = db.Column(db.String(50))
    email = db.Column(db.String(255), unique=True, nullable=False, index=True)
    __table_args__ = (db.Index('uq_members_primary_email_normalized',
        db.func.lower(db.func.trim(email, ' \t\r\n\v\f')), unique=True),)
    passwort_hash = db.Column(db.String(255), nullable=False)
    auth_generation = db.Column(db.String(32), nullable=False,
                                default=lambda: secrets.token_hex(16), server_default='0')

    # Google-Login-Adresse fuer Drive-Mitgliedschaft (Capability: drive.md, Sektion 4)
    # Kein UNIQUE: derselbe Google-Account darf theoretisch mehrfach hinterlegt sein.
    google_email = db.Column(db.String(255), index=True)
    google_email_verified = db.Column(db.Boolean, default=False, nullable=False)
    google_email_verified_at = db.Column(db.DateTime)

    # iCal personal feed (Phase 5, docs/capabilities/calendar.md)
    ical_token = db.Column(db.String(64), unique=True, nullable=True, index=True)
    
    # Association data
    funktion = db.Column(db.Enum(Funktion), default=Funktion.MEMBER)
    vorstandsmitglied = db.Column(db.Boolean, default=False)
    beitrittsjahr = db.Column(db.Integer)
    beitritt = db.Column(db.Date)  # Monatsbeginn (01.MM.YYYY)
    
    # Physical data
    koerpergroesse = db.Column(db.Integer)  # in cm
    schuhgroesse = db.Column(db.Float)      # EU size
    koerpergewicht = db.Column(db.Integer)  # in kg
    
    # Clothing data
    kleider_oberteil = db.Column(db.String(20))  # S, M, L, XL, etc.
    kleider_hosen = db.Column(db.String(20))
    kleider_cap = db.Column(db.String(20))
    
    # Preferences
    zimmerwunsch = db.Column(db.String(200))
    spirit_animal = db.Column(db.String(100))
    fuehrerschein = db.Column(db.String(200))  # Comma-separated list of categories
    
    # Timestamps
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    password_changed_at = db.Column(db.DateTime)
    
    # Relationships
    sensitive_data = db.relationship('MemberSensitive', backref='member', uselist=False, cascade='all, delete-orphan')
    mfa_data = db.relationship('MemberMFA', backref='member', uselist=False, cascade='all, delete-orphan')
    backup_codes = db.relationship('MFABackupCode', backref='member', cascade='all, delete-orphan')
    events_organized = db.relationship('Event', backref='organisator', foreign_keys='Event.organisator_id')
    participations = db.relationship('Participation', backref='member', cascade='all, delete-orphan')
    documents_uploaded = db.relationship('Document', backref='uploader', foreign_keys='Document.uploader_id')
    audit_events = db.relationship('AuditEvent', backref='actor', foreign_keys='AuditEvent.actor_id')
    
    def __repr__(self):
        return f'<Member {self.email}>'
    
    @property
    def full_name(self):
        """Buergerlicher Name (Vorname Nachname) – nur fuer die Ausnahmen in docs/DOMAIN.md."""
        return ' '.join(p for p in ((self.vorname or '').strip(), (self.nachname or '').strip()) if p)

    @property
    def anrede_name(self):
        """Anrede in E-Mails: Rufname, sonst Vorname, sonst buergerlicher Name (ohne Spirit Animal)."""
        return (self.rufname or '').strip() or (self.vorname or '').strip() or self.full_name

    @property
    def display_spirit_rufname(self):
        """Standard-Anzeige eines Mitglieds ueberall in der App: Spirit Animal + Rufname.

        Ohne Rufname gilt der Vorname, ohne Spirit Animal steht nur der Name.
        """
        name = self.anrede_name
        sp = (self.spirit_animal or '').strip()
        return f'{sp} {name}'.strip() if sp else name
    
    def set_password(self, password):
        """Set password hash"""
        self.passwort_hash = generate_password_hash(password)
        self.password_changed_at = datetime.utcnow()
        self.rotate_auth_generation()

    def rotate_auth_generation(self):
        """Invalidate previously issued authentication in the caller's transaction."""
        self.auth_generation = secrets.token_hex(16)
    
    def check_password(self, password):
        """Check password"""
        return check_password_hash(self.passwort_hash, password)
    
    @property
    def needs_password_change(self):
        """Check if user needs to change password on first login"""
        return self.password_changed_at is None
    
    def is_admin(self):
        """Check if member is admin"""
        return self.role == Role.ADMIN

    def has_funktion(self, funktion_name):
        """Check if member has the given Funktion (name, e.g. 'SCHATZMEISTER')"""
        return self.funktion is not None and self.funktion.name == funktion_name
    
    def get_id(self):
        """Get user ID for Flask-Login"""
        return f'{self.id}:{self.auth_generation}'
    
    @property
    def nationalitaet_display(self):
        """Get display name for nationality"""
        if not self.nationalitaet:
            return None
        
        # Map values to display names
        display_names = {
            'CH': 'Schweiz',
            'IT': 'Italien',
            'Andere': 'Andere'
        }
        return display_names.get(self.nationalitaet, self.nationalitaet)
    
    FUNKTION_LABELS = {
        'MEMBER': 'Member',
        'VEREINSPRAESIDENT': 'Vereinspräsident',
        'KOMMISSIONSPRAESIDENT': 'Kommissionspräsident',
        'SCHATZMEISTER': 'Schatzmeister',
        'MARKETINGCHEF': 'Marketingchef',
        'REISEKOMMISSAR': 'Reisekommissar',
        'RECHNUNGSPRUEFER': 'Rechnungsprüfer',
    }

    @property
    def funktion_display(self):
        """Anzeigename der Vereinsfunktion (wie in den Formularen)."""
        if not self.funktion:
            return None
        return self.FUNKTION_LABELS.get(self.funktion.value, self.funktion.value)

    @property
    def zimmerwunsch_display(self):
        """Get display name for zimmerwunsch"""
        if not self.zimmerwunsch:
            return None
        
        # Map values to display names
        display_names = {
            'Einzelzimmer': 'Einzelzimmer',
            'Zweierzimmer': 'Zweierzimmer',
            'Egal': 'Egal'
        }
        return display_names.get(self.zimmerwunsch, self.zimmerwunsch)
