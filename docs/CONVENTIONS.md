# Code-Konventionen

Stabile Code-Standards für Gourmen PWA. Bei jeder Änderung mit anderen Pattern: erst hier prüfen, ob es schon existiert.

## Sprache & Lokalisierung

- **UI-Sprache**: Deutsch (kein Schweizer Hochdeutsch mit ß; "ss" verwenden)
- **Code-Identifiers**: Englisch (Variablennamen, Funktionsnamen, Klassennamen)
- **Kommentare im Code**: Deutsch oder Englisch, einheitlich pro Datei
- **Commit-Messages**: Deutsch oder Englisch, einheitlich pro Phase/Initiative
- **Currency**: Beträge intern in **Rappen** als `int` (kein Float für Geld!), Felder enden auf `_rappen`

## Service-Layer-Pattern

Externe Integrationen und komplexe Business-Logik leben in `backend/services/<name>.py` als Klassen mit `@staticmethod` oder `@classmethod`-Methoden.

### Vorlage

```python
# backend/services/<name>.py

import logging
from flask import current_app

logger = logging.getLogger(__name__)


class <Name>Service:
    """Wrapper around <external service> / <business domain>."""

    @staticmethod
    def some_action(param: str) -> dict:
        """Do something. Return structured result, log errors."""
        try:
            # Configuration aus current_app.config
            api_key = current_app.config.get('SOME_API_KEY')
            if not api_key:
                logger.warning("API key not configured, skipping action")
                return {'success': False, 'reason': 'not_configured'}

            # Tatsächliche Aktion
            result = ...

            return {'success': True, 'data': result}
        except Exception as e:
            logger.error(f"Action failed: {e}")
            return {'success': False, 'error': str(e)}
```

### Regeln

- **Keine Geschäftslogik in Routes** außer Permission-Checks und Form-Validierung
- **Keine direkten externen API-Calls in Routes** – immer über Service
- **Strukturierte Rückgabe** (Dict mit `success`, `data` o.ä.) statt rohem API-Response
- **Errors loggen, nicht crashen** außer bei wirklich kritischen Fehlern (z.B. `CRYPTO_KEY` fehlt)
- **Konfiguration aus `current_app.config`** lesen, nicht direkt aus `os.environ`
- **Transaktionale E-Mails** nur über `MailService` (`RESEND_API_KEY` gesetzt → Resend/HTTPS, sonst SMTP)
- **Externe Storage-/API-Services** (Beispiel: `DriveStorageService`) muessen idempotente Schreib-Operationen anbieten und bei API-Fehlern explizite Service-Errors werfen (z.B. `DriveError`, `DriveValidationError`). Routes catchen die Service-Errors, mappen sie auf Flash-Meldungen und committen DB-Aenderungen erst nach erfolgreichem externen Call (Drive zuerst, DB danach – siehe `docs/capabilities/drive.md` Sektion 7.2).
- **Feature-Flags**: neue, schaltbare Capabilities laufen hinter einem Boolean-Flag in `Config` (Beispiel: `DRIVE_FEATURE_ENABLED`). Routes / UI pruefen das Flag explizit; ohne Flag liefern Routes 404, UI rendert eine «Bald verfuegbar»-Card.

## Routes / Blueprints

### Vorlage

```python
# backend/routes/<area>.py

from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_required, current_user
from backend.extensions import db, csrf, limiter
from backend.services.<name>_service import <Name>Service

bp = Blueprint('<area>', __name__)


@bp.route('/list')
@login_required
def list_view():
    """Liste mit Permission-Filter."""
    if current_user.is_admin():
        items = Item.query.all()
    else:
        items = Item.query.filter_by(visibility=Visibility.MEMBER).all()
    return render_template('<area>/list.html', items=items)


@bp.route('/new', methods=['GET', 'POST'])
@login_required
@limiter.limit("10 per minute", methods=['POST'])
def create():
    form = ItemForm()
    if form.validate_on_submit():
        result = ItemService.create_from_form(form, current_user)
        if result['success']:
            flash('Erfolgreich angelegt', 'success')
            return redirect(url_for('<area>.list_view'))
        flash(result.get('error', 'Fehler beim Anlegen'), 'error')
    return render_template('<area>/new.html', form=form)


@bp.route('/api/webhook', methods=['POST'])
@csrf.exempt
def webhook():
    """Externer Webhook (z.B. Stripe). Signature-Verifikation Pflicht."""
    if not <Name>Service.verify_signature(request):
        return '', 401
    return <Name>Service.handle_webhook(request.get_json()), 200
```

### Regeln

- **Permissions explizit**: `@login_required`, `current_user.is_admin()`, `@admin_required` (nur `Role.ADMIN`), oder `@verein_member_required` für **Lesenden** Zugriff ausgewählter Admin-Oberflächen durch alle aktiven Mitglieder (siehe `backend/routes/admin.py`; schreibende/sensitive Routen bleiben `@admin_required`)
- **Event-Sichtbarkeit**: Listen/Queries über `Event.apply_audience_filter(query, member)`; Einzelzugriff über `event.is_visible_to(member)` (sonst 403). iCal-Feeds mit `for_calendar=True` (nur `vorstandsmitglied`, kein Admin-Shortcut). `VORSTANDSSITZUNG` erzwingt `audience=board` via `Event.resolve_audience_for_type`.
- **Manuelle RSVP-Erinnerungen**: beide Einstiege in `events.py` nutzen nach
  der Sichtbarkeitsprüfung `_can_send_participation_reminders(event)`:
  Organisator dieses Events oder `is_admin()`. Vorstandsstatus oder eine andere
  Vereinsfunktion allein gewähren kein Versandrecht. Ablehnung erreicht den
  Versandservice nicht; API antwortet 403, Formularroute leitet mit Fehlermeldung
  zum Event zurück. Login und CSRF bleiben erforderlich.
- **Legacy-Push-Registrierung (A-118)**: alte und aktuelle Subscribe-API nutzen
  denselben Endpoint-Upsert. Ein neues Gerät ersetzt keine anderen Geräte; derselbe
  Endpoint behält seine ID, aktualisiert Schlüssel und wird reaktiviert. Fehlende
  keys/Commitfehler rollen zurück. Keine neue Eigentums-/Abmeldepolitik daraus
  ableiten; parallele Endpointanlage benötigt getrennten PostgreSQL-Nachweis.
- **Legacy-Push/BillBro (A-116/A-117)**: NotifierService bleibt für bestehende
  Aufrufer boolesch, zusätzliche Detailresultate bedienen BillBro-Anzeige und Audit.
  Gemeinsamer aktiver Gerätesender/Cleanup statt eigener Webpush-/Löschschleife.
  Temporäre Fehler erhalten die Subscription; nur 410 deaktiviert, ohne Löschung.
  Kein Logfallback oder fehlendes Gerät als Versand bestätigen. BillBro wählt
  tatsächliche aktive Audience-Mitglieder, Reminder nur ohne Tipp; geschlossene
  bzw. finanziell abgeschlossene Schätzrunden werden nicht erneut beworben.
  Zahlen zeigen Transportannahmen/Fehler und Personen mit mindestens einer Annahme;
  keine Phasen-/Zahlungsänderung und keine automatische Ersatzmail.
- **Reminder-Ergebnisse/Timeout (A-112/A-115)**: Sender-success beschreibt
  Verarbeitung; status sent/partial/failed/skipped und genaue Gerätezähler sind
  separat. Cron-Batch-success verlangt keine Sender-/Gerätefehler; processing_success
  unterscheidet Gerätefehler von Verarbeitungsfehlern. HTTP-Cron/CLI reichen Fehler
  als 500/Exit 1 weiter, normale Skips als Erfolg. Org-Detailresultat zusätzlich zum
  kompatiblen booleschen Einstieg. Zehn Sekunden am aktiven und alten webpush-Aufruf
  explizit übergeben; Connect-/Read-Timeout, kein hartes Gesamtjobbudget.
  Geplante Reminder reservieren pro Event, Art, Mitglied und Subscription
  vor Transport. Nur eindeutige Ablehnungen sind bei erneuter Auswahl wiederholbar.
  Unbestätigte Ergebnisse blockieren weitere Versuche und bleiben sichtbar.
  Transportannahme ist keine Zustellung.
- **RSVP-Auswahl (A-044)**: `EventRsvpService` prüft explizites teilnahme=True/False
  mit responded_at als Antwort. Kein Datensatz/NULL-Antwort/fehlende Zeit bleibt
  offen; keine historische Antwort erfinden. Reminder und Statistik verwenden
  denselben aktiven Audience-Bestand, Wochenreminder nur ursprüngliche Zusagen.
  BillBro compute/record_guess/update_guess erhalten die ursprüngliche Antwortzeit.
  Gerätezählung trennt Versuche, Annahmen, Fehler und Personen mit mindestens einer
  Transportannahme; keine Zustellung behaupten. Verarbeitung-success allein ist
  kein Beleg fehlerfreier Geräteversuche. Keine neue automatische Wiederholung.
- **Jahresplanung (A-034)**: `YearPlanningService.build(year)` erzeugt nur
  fehlende Monatsessen, prüft DateTime im Tagesbereich [00:00, Folgetag 00:00)
  und hält aktive Mitglieder in ID-Reihenfolge mit `FOR UPDATE` bis zum Commit.
  Keine Terminkorrektur/-löschung; neue Zeit 23:59:59 wie manuelle Anlage.
  Route speichert alle Termine gemeinsam, Rollback und gebundenes Jahr bei Fehler.
  Serielle Wiederholung muss leer bleiben; echte PostgreSQL-Rennen separat prüfen,
  insbesondere konkurrierende manuelle Anlage ausserhalb der Planungssperre.
- **Event-Ortsdaten (A-027/A-039)**: beide EventForm-Klassen erben die Ortsfelder
  und Prüfung von `EventLocationForm`. Erst nach vollständiger Validierung
  `EventLocationService.apply(event, form.validated_location)` aufrufen. Explizit
  leere Felder werden None, entfernte/manuell ersetzte Orte behalten keine alte
  Places-Identität. Sichtbare Website hat Vorrang, ein vorhandener Google-Fallback
  ist auf GET im Feld vorbefüllt und kann ausdrücklich entfernt werden. Koordinaten
  endlich/in Grenzen und paarweise, Preislevel Integer 0..4, Kategorien JSON-Liste
  von Texten, Links HTTP(S) mit Host, Textlängen gemäss Modell. Fehlerwerte behalten.
- **Eventdatum beim Bearbeiten (A-038)**: DateField mit bisheriger Uhrzeit inklusive
  Mikrosekunden kombinieren. Erstellung behält 23:59:59; keine Neudeutung alter
  Zeitwerte oder iCal-Zeitzonen. Kalendersequenz weiter nur über vorhandenen
  Zustandsvergleich ändern.
- **Bereinigungs-Rückkehr (A-028)**: Zu-/Absage führt `event_id` im internen
  Cleanupziel mit. GET löst diese nur innerhalb der berechtigten offenen Queue
  auf; ungültige/abgeschlossene Ziele fallen auf den begrenzten `i`-Index zurück.
  Gebundene Bewertungsfehler behalten Vorrang, bestehende Zurück-/Weiter-/Undowege
  bleiben erhalten. Querykontext allein gibt keinen Eventzugriff.
- **Bewertungen (F8 / U3-03a)**: `rating_prompt.can_rate_event(event, member_id,
  participation)` prueft fuer Neuanlage/Bearbeiten, Eventdetail/Cleanup und
  Bewertungs-Prompt gemeinsam `allow_ratings`, vergangenen Eventzeitpunkt
  (naives UTC wie bestehende Event-/Promptkonvention) und effektive
  BillBro-Anwesenheit. Keine Organisatorausnahme und keine Frist nach hinten.
  Event-Sichtbarkeit weiter vorab pruefen; erhaltene Einzelbewertungen bleiben
  gemaess Event-Leserecht sichtbar. Eigene Loeschroute unveraendert.
- **BillBro-Altlinks (A-001)**: `/billbro/?event_id=…` und der alte Rechner
  bleiben als login-/sichtbarkeitsgeprüfte Redirects zum Event-Tab erhalten.
  Teilnahme-/Organisationsprüfung bleibt am jeweiligen Einstieg bestehen; keine
  unkontrollierten Query-Rückkehrziele übernehmen. Der PDF-Platzhalter erzeugt
  kein PDF und kehrt mit entsprechendem Hinweis zum Event-Tab zurück.
- **GGL-Ableitungen (A-022)**: `GGLService.refresh_event_points(event)`
  aktualisiert die gesamte Eventrangliste ohne eigenen Commit; direkte erlaubte
  Tippänderung/-rücknahme und RSVP mit Rechnung speichern Angaben und Ableitungen
  gemeinsam. Ohne Rechnung keine Punkte/Ränge/Abweichungen; Rechnungsreset löscht
  sie vollständig. Geschlossene Runde sperrt auch `record_guess`; nach finanziellem
  Abschluss bleiben ausschliesslich die vorhandenen Korrekturwege zulässig.
- **BillBro / GGL**: `event.supports_ggl` (nur `MONATSESSEN`) steuert Schätzung, Rangliste und `GGLService.calculate_event_points`. Ohne GGL (z.B. Vorstandssitzung): nur Ess-Typ + Rechnungssplit.
- **CSRF**: standardmässig an. `@csrf.exempt` nur für externe Webhooks **mit** Signature-Check
- **Rate-Limit**: für Login, Reset, Upload, sensitive Endpoints, **öffentlicher iCal-Feed** (`60/min` pro Feed-Token via `key_func` auf den URL-Token)
- **Cron-Testzugang**: `/cron/test` nur bei `CRON_TEST_ENABLED is True` und gültigem
  `CRON_AUTH_TOKEN` ausführen; auch lokal keine Ausnahme für fehlendes Token.
  Die Verfügbarkeit wird nicht aus `ENV`, `DEBUG` oder `TESTING` abgeleitet.
  Basis-/Produktions-/Testkonfiguration sperren, `DevelopmentConfig` schaltet
  explizit frei. Reguläre Cron-Endpunkte behalten ihre bestehende Auth-Regel.
- **Form-Handling**: WTForms (`FlaskForm`), `validate_on_submit()`-Pattern
- **Öffentliche Hitlist** (`GET /restaurants`): Query `page`, `q` (Textsuche), `sort` mit `rating` (Standard), `recent` oder `name`; Verarbeitung über `get_landing_restaurant_table`.
- **Flash-Nachrichten** auf Deutsch
- **Redirect nach POST** (PRG-Pattern)
- **Step-Up beim Zugriff auf sensible Daten**: `SecurityService.check_step_up_access()` + ggf. `require_step_up`-Decorator. Sicherheitsänderungen benötigen stattdessen den eigenen Nachweis aus U1w (siehe unten).
- **Step-Up-Sitzungsbindung**: Ablaufzeit und `sensitive_access_member_id` müssen
  zum angemeldeten Mitglied passen. Legacy-Freigaben ohne Mitgliedsbindung,
  fremde, abgelaufene oder fehlerhafte Freigaben werden verworfen. Erteilen nur
  im authentifizierten Kontext; vorhandene konfigurierte TTL bleibt massgeblich.
  Flask-Login-Signale für Login, Logout und Cookie-Wiederanmeldung entfernen
  diese Freigabe sowie `2fa_secret`, `pending_2fa_user_id` und `step_up_next`.
  Keine vollständige Session-Löschung: andere Einstellungen bleiben erhalten.

### Verpflichtender erster Passwortwechsel (U1t / A-076)

`PasswordChangeService.enforce` prüft global vor Views den bestehenden
DB-Zustand `password_changed_at IS NULL`. Auch Admins, direkte URL-Aufrufe,
API-/POST-Aufrufe und Cookie-Wiederanmeldung sind betroffen. Kein Testing-Bypass.
Alle erfolgreichen Passwort-/MFA-Loginzweige verwenden `after_login_target`:
Pflichtwechsel hat Vorrang vor `next`, MFA bleibt dem Pflichtwechsel vorgeschaltet.

Explizite Ausnahmen: `auth.change_password`, `auth.logout`, tokengebundene
`auth.reset_password`, `auth.activate`, `auth.reset_2fa`; `static`, `service_worker`,
`health` sowie Blueprints `public`, `cron`, `calendar_feed` mit ihren eigenen
Zugriffsregeln. Unbekannte Endpoints behalten 404/405. Anonyme Anfragen sind nicht
Gegenstand dieser Sperre, ihre bisherigen Login-/Tokenprüfungen bleiben bestehen.

`password_change_return` enthält Mitglieds-ID und ein mit `local_return_target`
geprüftes Ziel. Auth-Pfade werden als Zwischenziele ausgeschlossen. Das erste
gültige Ziel bleibt bestehen, spätere Seitenaufrufe überschreiben es nicht.
Nur HTML-GET/HEAD darf bei einer direkten Sperre ein Ziel setzen, keine API-
Abfragen oder Mutationen. Login/Logout/Cookie-Login löschen diesen Zustand.
Nach erfolgreichem Pflichtwechsel wird er erneut geprüft und einmalig verbraucht;
Fallback Dashboard. Freiwilliger Passwortwechsel führt weiterhin zum Profil.

HTML-GET/HEAD: 302 zum Wechsel; HTML-Mutation: 303, keine spätere Wiederholung.
JSON (`request.is_json` oder bester Accept-Typ JSON) und `/api/`: 403 mit
`error=password_change_required` und festem `next`. Sperrantworten `no-store`.
CSRF bleibt davor wirksam. Fehler beim Passwort/Commit lassen die Pflicht bestehen.
Andere Fachtests markieren ihre regulären Konten ausdrücklich mit einem
abgeschlossenen Passwortwechsel; spezielle Initialpassworttests setzen NULL.

### Sichere Rückkehrziele über Login und Step-Up

Passwort- und MFA-Login prüfen Rückkehrziele mit
`SecurityService.local_return_target()`: nur root-relative Pfade, keine externen
oder protokollrelativen Adressen, Backslashes oder Steuerzeichen im Pfad.
Erlaubte Query/Fragment-Anteile bleiben erhalten. Das Ziel wird beim erfolgreichen
Passwortschritt zusammen mit `pending_2fa_user_id` als `pending_2fa_next` gespeichert.
MFA liest nur dieses Ziel, keine neue `next`-Angabe. Ein neuer Login-Aufruf verwirft
den bisherigen MFA-Vorgang; Login/Logout/Cookie-Wiederanmeldung entfernen auch
das Rückkehrziel. Fehlgeschlagene MFA-Eingaben erhalten es für die Wiederholung.
Step-Up verwendet denselben Prüfer für Query-`next`, Formular-`next`,
Formular-`next_url` und gespeichertes `step_up_next` in dieser Priorität. Der erste
zulässige Wert gewinnt; ungültige gespeicherte Werte werden sofort entfernt.
Bei Fehlern bleibt nur ein geprüftes Ziel erhalten, bei Erfolg wird es verbraucht.
Das gilt auch bei noch gültiger Step-Up-Freigabe.
`ratings.rate_event` prüft Query-/Formular-`next` vor sämtlichen Erfolgs- und
Fehlerverzweigungen mit demselben Prüfer; das erste zulässige Ziel (Query vor
Formular) gewinnt. Ohne gültiges Ziel bleiben die bisherigen Event-Tabs und
Anker massgeblich. `admin.update_order_status` sowie Dokument-Umbenennen,
Verschieben, Archivieren und Wiederherstellen prüfen freies Formular-`next`
ebenfalls mit `local_return_target()`. Ungültige Ziele nutzen den bestehenden
internen Fallback. Feste Erfolgsziele nach Archivieren/Wiederherstellen bleiben
unverändert; der Prüfer ersetzt keine Zugriffsprüfung der Zielroute.

### Bewertungsreminder (U3-03c)

Cron nutzt weiterhin UTC-Vortag und MONATSESSEN; Auswahl und direkter Sender
pruefen allow_ratings/published. Empfaenger benoetigen aktive Mitgliedschaft,
Eventzugriff und effektive Anwesenheit nach can_rate_event, keine eigene
Bewertung und aktive Subscription. Relative Formularlinks ueber registrierte
Routes bauen: url_map-Adapter mit APPLICATION_ROOT funktioniert auch ohne
HTTP-Request im Cron-App-Kontext. Kein synthetischer Host im Payload.
Der gemeinsame Wiederholungsschutz für geplante Reminder gilt auch für
Bewertungsreminder. sent_count/Einzelergebnis von Batch-Erfolg und echter
Zustellung unterscheiden.

### Bewertungsfehler ohne Eingabeverlust (U3-03b)

Ungueltige Bewertungs-POSTs rendern die gebundene EventRatingForm mit HTTP 422
und Cache-Control no-store direkt; Erfolg bleibt PRG. Keine Formulardaten in
Session, URL oder Logs. `_render_event_detail`/`_render_cleanup` verwenden die
vorher geprueften Sichtbarkeits-/Schreibrechte; Bereinigung bindet den Fehler an
die Event-ID statt an den ersten offenen Eintrag. Neue GET-Formulare immer mit
formdata=None, Edit-POST ohne obj-Fallback (fehlende Pflichtwerte nicht aus der
DB ergaenzen). Gemeinsame `_rating_fields.html` zeigt raw_data bei Fehlern
escaped an, einschliesslich ungueltiger Auswahl, Feldmeldungen und Fokus.

## Models

### Vorlage

```python
from datetime import datetime
from enum import Enum
from backend.extensions import db


class ItemKind(Enum):
    A = 'A'
    B = 'B'


class Item(db.Model):
    __tablename__ = 'items'

    id = db.Column(db.Integer, primary_key=True)
    
    # Required fields
    title = db.Column(db.String(200), nullable=False)
    kind = db.Column(db.Enum(ItemKind), nullable=False)

    # Foreign Keys mit explizitem ondelete
    member_id = db.Column(
        db.Integer,
        db.ForeignKey('members.id', ondelete='RESTRICT'),
        nullable=False, index=True,
    )

    # Optional / nullable
    notes = db.Column(db.Text)

    # Money in Rappen
    amount_rappen = db.Column(db.Integer)

    # Soft-Delete
    deleted_at = db.Column(db.DateTime)

    # Timestamps (immer last)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    @property
    def is_deleted(self):
        return self.deleted_at is not None
```

### Regeln

- **Tabellennamen**: Snake-Case Plural (`members`, `events`, `event_ratings`)
- **Enums**: Python `Enum`-Class als `db.Enum(MyEnum)`
- **Beträge**: immer `int` (Rappen), niemals Float
- **Foreign Keys**: explizit mit `ondelete=` (CASCADE, SET NULL, RESTRICT)
- **Soft-Delete**: via `deleted_at` (nullable DateTime), nicht via Boolean-Flag
- **Timestamps**: `created_at`, `updated_at` (auto via `onupdate=`)
- **Indexes**: auf häufig gefilterte Felder (`email`, FK-Felder, Suche)
- **Properties statt Methoden** für read-only Berechnungen ohne Argumente

### Migrationen

- **Eine Migration = eine logische Änderung**
- **Eigener Commit** für Migrations-Datei, nie zusammen mit Code-Änderungen
- **Reversibel** (downgrade-Funktion ausfüllen)
- **Lokal getestet** vor Push (lokales `flask db upgrade && flask db downgrade && flask db upgrade`)
- **Major Schema-Änderungen**: vorher Backup, mit User absprechen

Pre-Deploy verwendet einen sessiongebundenen PostgreSQL-Advisory-Lock. Dessen
Verbindung bis zum Ende von `upgrade()` ausgecheckt halten; Freigabe auf genau
derselben Verbindung bestaetigen. Erwerbs-/Freigabefehler invalidieren die
Verbindung, damit kein unklarer Session-Lock in den Pool zurueckkommt. Ein
Controller-Test ersetzt nicht den PostgreSQL-Nachweis konkurrierender Deploys.

Private PostgreSQL-Abnahmen verwenden Modusauswahl ohne beabsichtigte Skips;
ein uebersprungener Pflichtfall ist ein Fehlerexit. Konkurrenznachweise muessen
den konkreten blockierenden Backend-PID bestaetigen und Worker-Verbindungen
mit DB-seitigen Verbindungs-/Statement-/Lockzeitlimits begrenzen. Thread- und
SQL-Simulationen separat als Steuerungspruefung dokumentieren.

Historische PostgreSQL-Typumwandlungen beim kalten Neuaufbau: einen benannten
Enum vor ALTER COLUMN explizit/checkfirst anlegen und den Text-/Enum-Cast
angeben. Revisionsgraph erhalten; keine automatische Altwertbereinigung oder
erneute Anwendung einer bereits vermerkten Revision. Solche Korrekturen bleiben
separate Migrationscommits und brauchen echte isolierte Bootstrappruefung.

Vollstaendiger Anwendungsschemavergleich: eine private DB aus Originalmigrationen
gegen eine zweite private DB aus aktuellen Modellen auf derselben PG-Version
vergleichen. Kataloginventare und jede Differenz vor einem Fehlerassert sichern.
Nur Alembics Versionstabelle ausschliessen; Namen/Layout und semantische Luecken
getrennt erklaeren, ohne den strikten Befund nachtraeglich gruen zu markieren.
Vorhandene Daten/Sequenzen nicht allein zur kosmetischen Kongruenz neu aufbauen.

## Forms (WTForms / Flask-WTF)

```python
from flask_wtf import FlaskForm
from wtforms import StringField, SelectField, SubmitField
from wtforms.validators import DataRequired, Length, Email


class MyForm(FlaskForm):
    name = StringField('Name', validators=[DataRequired(), Length(max=100)])
    role = SelectField('Rolle', choices=[
        ('MEMBER', 'Mitglied'),
        ('ADMIN', 'Admin'),
    ], validators=[DataRequired()])
    submit = SubmitField('Speichern')
```

- **Labels Deutsch**, mit Großbuchstaben am Anfang
- **Validators explizit**, niemals `optional()` ohne Begründung
- **Choices als Tuple** `(value, label)`, value matcht Enum-Werten
- **Submit-Button am Ende** als `SubmitField`
- **Mitgliedsdaten Admin/Profil**: `nationalitaet` und `zimmerwunsch` nutzen dieselben Listen `NATIONALITAET_CHOICES` und `ZIMMERWUNSCH_CHOICES` aus `backend.models.member`. In `admin.edit_member` werden von der Liste abweichende gespeicherte Werte (Legacy-Freitext) temporär als Zusatz-Choice ergänzt (`_select_choices_with_legacy`), damit Speichern ohne Datenverlust möglich ist.
- **Komplexe Module**: alle Forms eines Moduls in einer eigenen Datei `backend/forms/<modul>.py` (Beispiel: `backend/forms/accounting.py`), kein Inline-Definieren im Route-File. Reine State-Mutations via POST-Button (z.B. Jahresfreigabe) laufen als einfache HTML-Forms mit manuellem `csrf_token()` (Validierung via `flask_wtf.csrf.validate_csrf`).

### Optionale Zahlen in Mitgliedsdaten

Profil, Mitgliederanlage und Admin-Bearbeitung verwenden die Feldfabriken in
`backend/forms/member_fields.py`. Grösse/Gewicht sind ganze Zahlen von 0 bis
2147483647 (technische PostgreSQL-INTEGER-Grenze); Schuhgrösse ist eine endliche,
nicht negative Gleitkommazahl. Leere Eingaben inklusive reiner Leerzeichen
werden `None`; Null bleibt eine Zahl. Keine zusätzlichen fachlichen Grenzwerte.
Konvertierung und Prüfung erfolgen in WTForms vor jeder Mutation. Routes
übernehmen die typisierten `.data`-Werte ohne nachträgliches `int()`/`float()`.
Bei Fehlern bleibt das Formular mit seinen Eingaben stehen. Admin verwendet
weiterhin TextInput, das Profil seine bisherigen Zahlenfelder.

### Profil-Mailadresse: Konflikte behandeln

`ProfileForm.validate_email` prüft vor jeder Profiländerung die belegte Adresse
anderer Konten (einschliesslich deaktivierter). Das eigene Konto ist ausgenommen.
Der Vergleich folgt der bestehenden DB-/Login-Schreibweise, ohne neue
Normalisierung. Der Profil-Commit behandelt zusätzlich `IntegrityError` mit
vollständigem Rollback. Nur ein danach nachweisbarer Adresskonflikt wird am
E-Mail-Feld gemeldet; andere Integritätsfehler erhalten eine neutrale Meldung.
Formularwerte bleiben erhalten, DB-/SQL-Fehlertexte werden nicht ausgegeben.
Dies gilt auch für Administration/Anlage: `MemberForm.validate_email` verwendet
nur die von der Edit-Route gesetzte `editing_member_id` als Ausnahme; bei Anlage
keine Ausnahme. `_commit_member_form()` schützt den ersten Mitglieds-Commit.
Bei Konflikten keine dauerhaften Folgeaktionen (sensible Daten, Onboarding-Token,
Mail, Audit). Fehler nach erfolgreichem ersten Commit folgen dem separaten
Onboarding-Vertrag U1y weiter unten.

### Letzten aktiven Admin bewahren

`admin.edit_member` prüft nach WTForms und vor jeder Mutation über
`_validate_admin_continuity`, dass eine Herabstufung oder Deaktivierung keinen
Bestand von null aktiven Admins erzeugt. Ein inaktiver Admin oder aktives
gewöhnliches Mitglied zählt nicht als Ersatz. Ablehnung ist ein Feldfehler an
Rolle/Aktivstatus; das gesamte Formular bleibt ungespeichert und ohne Erfolgs-Audit.
Eine Übergabe funktioniert durch vorherige Vergabe an ein anderes aktives Mitglied.

Alle Adminzeilen werden in ID-Reihenfolge mit `FOR UPDATE` gesperrt. Danach
werden handelndes und bearbeitetes Mitglied neu gelesen und aktive Admins neu
gezählt (PostgreSQL READ COMMITTED). Verlorene Adminrechte oder Deaktivierung
des Handelnden führen vor Mutation zu 403. Sperren bleiben bis zum vorhandenen
Commit/Rollback bestehen. SQLite prüft die Abläufe, nicht parallele PostgreSQL-
Sperren. Direkte DB-/Skriptänderungen werden dadurch nicht abgesichert.

## Sitzungs- und Gerätewiderruf (U1v / A-077, A-082)

`Member.auth_generation` ist eine zufällige 32-stellige Hex-Version, die
`set_password()` sowie MFA- und administrative Berechtigungsänderungen rotieren.
Alle Credential-Schreibwege halten die bestehende Mitgliedssperre bis zum Commit.
`Member.get_id()` liefert `id:generation`; Flask-Login speichert genau diesen
Wert in Session und signiertem Remember-me-Cookie. Der Loader prüft aktive
Mitgliedschaft und Version bei jedem Laden. Legacy-IDs ohne Version werden
abgelehnt; beim Rollout ist eine erneute Anmeldung erforderlich. Migrationsdefault
`0` dient nur bestehenden DB-Zeilen, nicht als Ausnahme für alte Cookies.

Passwort-/MFA-Mailreset und administrative Resets entwerten alle alten Sitzungen,
Gerätefreigaben und begonnenen MFA-Logins. Normale Passwortänderung erhält nach
Commit nur die aktuelle Sitzung plus deren gültiges Gerätevertrauen, ohne dessen
Frist zu verlängern. Selbst-Einrichtung/-Deaktivierung von MFA erhält die aktuelle
Sitzung, entwertet aber sämtliches bisheriges Gerätevertrauen. Step-Up verfällt.
Rollen-, Funktions-, Vorstands- und Aktivitätsänderungen im Adminformular rotieren
ebenfalls; gewöhnliche Profilfelder nicht. Deaktivierung entwertet zudem alte
Passwort-/Aktivierungs-/MFA-Resetlinks; Drive-Verifikation folgt ihrem eigenen Vertrag.

Passwortlogin speichert `pending_2fa_generation`. Der MFA-Schritt prüft diese
unter der Mitgliedssperre erneut; fehlende Version, Inaktivität oder inzwischen
entfernte MFA führen zurück zur Anmeldung. Nach einem Commit darf nur dieselbe
Generation angemeldet/erhalten werden, nie eine zwischenzeitlich neu geladene
Resetgeneration. Aktivierung mit bestehender MFA verlangt eine neue Anmeldung.

Gerätevertrauen entsteht ausschliesslich nach erfolgreichem TOTP im Login und
expliziter Checkbox. Es enthält Mitglied, Zugangsversion, Ausstellungs- und
Ablaufzeit, maximal **30 Tage**, ohne automatische Verlängerung. Fehlende,
abgelaufene, überlange, zukünftige oder fehlerhafte Angaben werden verworfen.
Der bisherige POST `/auth/2fa/remember-device` ohne Faktorbeweis liefert 403.
Logout lässt gültiges Gerätevertrauen für einen späteren Passwortlogin bestehen;
es ist keine aktive Sitzung. Remember-me-Cookie und laufende Sitzung behalten
ihre bestehenden separaten Fristen. Kein neuer Geräteverwaltungsbildschirm.

Step-Up bindet `sensitive_access_member_id` nun an die vollständige versionierte
Login-Identität. Testfixtures verwenden `auth_id()` für reguläre Anmeldungen;
kein Testing-Bypass im Loader. Transaktionsrollback erhält die bisherige Version.
Widerruf wirkt auf die nächste Authentifizierungsprüfung; bereits laufende
Requests werden nicht abgebrochen. Echte PostgreSQL-Paralleltests bleiben nötig.

## Passwortlinks bei Zugangsaenderungen

Normaler Passwortwechsel, Passwort-Reset per Link, Aktivierung und Admin-
Passwortreset sperren die Mitgliedszeile mit
`SecurityService.lock_credential_member()` vor der Aenderung. Beim normalen
Wechsel wird das aktuelle Passwort erst anhand dieses frischen Stands geprüft.
Reset/Aktivierung verwenden vor Mutation erneut `_resolve_auth_token(...,
lock=True)`: frischer Tokenzweck, Ablauf, Verwendung und aktives Mitglied.

`SecurityService.invalidate_password_links()` entwertet offene `PASSWORD_RESET`-
und `ONBOARDING`-Links desselben Mitglieds in derselben Transaktion wie das neue
Passwort. Der Helfer committet nicht selbst. `used_at` kennzeichnet sowohl
Verbrauch als auch Widerruf; bestehende Links werden dadurch vom Resolver
abgelehnt. Kein globales Löschen von Tokens oder Aendern anderer Tokenzwecke.

Bei Ausgabe eines neuen Passwort-/Aktivierungslinks sperrt `_issue_auth_token`
dieselbe Mitgliedszeile und ersetzt nur ältere Links desselben Zwecks. Neue
Anforderung nach erfolgreichem Wechsel bleibt möglich. Ausgabe und Verbrauch
verwenden unveränderte Tokenformate/Fristen. PostgreSQL-Sperren müssen vor
Veröffentlichung parallel getestet werden; lokale SQLite-Tests genügen dafür
nicht. Allgemeiner Sitzungswiderruf bleibt separat; MFA-Resetlinks siehe unten.

## MFA-Resetlinks bei Faktoränderungen

`SecurityService.invalidate_mfa_reset_links()` entwertet ausschliesslich offene
`MFA_RESET`-Links des Mitglieds in der aktuellen Transaktion. Erfolgreiche
Einrichtung, Selbstdeaktivierung, Mail-Reset und bestätigter Admin-Reset
verwenden diesen Helfer vor ihrem Commit. Admin-Reset entwertet auch bei bereits
deaktivierter 2FA. Andere Tokenzwecke und andere Mitglieder bleiben erhalten.

Diese Wege und die MFA-Linkausgabe verwenden dieselbe Mitgliedssperre wie die
Passwortwege. Einrichtung/Deaktivierung lesen danach den MFA-Stand neu; eine
zwischenzeitlich erfolgte Aktivierung wird nicht überschrieben. Mail-Reset
prüft den Link nach Bestätigung unter der Sperre erneut. Neue MFA-Linkausgabe
ersetzt ältere desselben Zwecks. Frist und bestehender GET-/CSRF-Vertrag aus U1k
bleiben erhalten. Kein Geräte-/Sitzungswiderruf oder vollständiges Recovery-
Verfahren dadurch abgedeckt. Echte PostgreSQL-Parallelabnahme bleibt nötig.

## Google-Adressverifikation

Ausgabe und Verbrauch von `GOOGLE_EMAIL_VERIFY` ausschliesslich über
`GoogleEmailVerificationService`. Die bestehende `AuthToken.token_hash`-Spalte
(128 Zeichen) enthält zwei SHA-256-Hexwerte: Lookup-Hash des zufälligen Tokens
und Bindungshash über Token, Null-Trennzeichen und konkrete Google-Adresse.
Keine Adresse im Link, kein rohes Token in der DB. Andere Tokenzwecke verwenden
weiter ihr bisheriges Format. Ungebundene alte Google-Links werden abgelehnt;
das Mitglied muss einen neuen Link anfordern. Gültigkeit bleibt sieben Tage.

Ausgabe sperrt die Mitgliedszeile, ersetzt unbenutzte Links desselben Zwecks
und speichert Adressänderung samt neuem Token in einer Transaktion. Verbrauch
liest Mitglied und Token nach der Mitgliedssperre neu, prüft Adresse/Zweck,
Aktivstatus/Ablauf/Verbrauch und setzt `used_at` zusätzlich bedingt. Erst nach
erfolgreichem Commit wird eine Einladung möglich. PostgreSQL verwendet dafür
`FOR UPDATE`; SQLite-Tests ersetzen keinen echten Paralleltest.

Externe Mails bekommen einen unveränderlichen Adress-Snapshot, keinen nach
Commit erneut geladenen Member mit möglicherweise neuer Adresse. Mail-Wiederaufnahme
bleibt separat. Drive-Einladungen und Widerrufe folgen dem folgenden Outbox-Vertrag.

## Dauerhafte Drive-Zugangsaufgaben (U1s / A-089)

`DriveAccessService.queue_revocation()` erfasst alte Adresse/Drive zusammen mit
Adresswechsel oder Deaktivierung, ohne eigenen Commit. Verifikation erfasst den
Invite in derselben Transaktion wie den Tokenverbrauch. `DriveAccessTask` speichert
`pending/failed/done/cancelled`, Versuche, Zeitpunkte und feste Fehlercodes.
Ausstehende Invites werden bei Wechsel/Deaktivierung verworfen; bekannte frühere
Invite-Ziele werden zusätzlich zum aktuellen Adressziel widerrufen. Deaktivierung
entwertet Google-Links und Verifikationsstatus, Reaktivierung braucht neue Verifikation.

Alle beteiligten App-Wege sperren dieselbe Mitgliedszeile. Admin-Bearbeitung sperrt
wie bisher zuerst Admins in ID-Reihenfolge, danach das Zielmitglied. Abarbeitung
liest unter der Mitgliedssperre neu und hält diese bis nach API und Commit eines
einzelnen Schritts. Widerrufe vor Invites; Fehler stoppen die Abarbeitung. Keine
selbst committenden Audit-Helfer innerhalb dieser Transaktion. Auditzeilen werden
gemeinsam mit dem Auftragsstatus gespeichert; bei Adminaktionen ist der Admin Akteur.

`DriveStorageService.apply_membership()` arbeitet nur auf dem gespeicherten Drive
und der gespeicherten Adresse, paginiert vollständig und hat keine DB-Seiteneffekte.
Fehlende Permission ist nach erfolgreicher Liste erledigt; Delete-404 erfordert
erneute Prüfung. Fehlendes Drive/API-Recht ist kein erfolgreicher Entzug. Invite-
Wiederholung prüft zuerst vorhandene Freigaben, kein blindes Create-Retry. Rohe
Fehlerantworten weder anzeigen noch speichern/loggen. Bei API-Erfolg/DB-Fehler
bleibt die Aufgabe offen und wird idempotent wiederholt.

Offene Aufgaben bleiben in `admin.index` auch ohne Drive-Feature sichtbar, nur für
Admins. Wiederholung per CSRF-geschütztem POST für aktive Admins. Fehlende Drive-ID
wird ausschliesslich mit ausdrücklicher Checkbox-Zuordnung auf das konfigurierte
Vereins-Drive gesetzt; vorhandene IDs bleiben unverändert. Kein automatischer Cron
oder neuer externer Dienst. PostgreSQL-Nebenläufigkeit und echte Drive-Fehler müssen
vor Veröffentlichung zusätzlich abgenommen werden.

## Logging

- **Modul-Logger**: `logger = logging.getLogger(__name__)` am Datei-Anfang
- **Niemals `print()`** in Backend-Code; nutze `logger.info/warning/error/debug`
- **Sensitive Daten nicht loggen**: keine Passwörter, kein verschlüsselter Inhalt, keine API-Keys
- **In Routes**: `current_app.logger.info(...)` ist auch ok für Request-Kontext
- **Exception-Logging**: Exception-Text/Traceback nur, wenn keine vertraulichen Werte
  enthalten sein können. HTTP-Fehler können URLs mit API-Schlüsseln enthalten.
- **Auth-/Places-Logs**: nur feste Vorgangsnamen, Ergebnisse und sichere numerische
  Metadaten (HTTP-Status, Anzahl). Keine MFA-Geheimnisse oder Codes, Passwortformulare,
  Request-Dictionaries, Rückkehr-URLs, Places-Parameter, vollständigen API-Antworten
  oder ungefilterten Fehlertexte. Auch Logger-Argumente müssen geheimnisfrei sein;
  blosses Verschieben auf DEBUG genügt nicht. Tests prüfen Erfolgs- und Fehlerpfade.

## Audit-Log

Sensible Aktionen werden geloggt via `SecurityService.log_audit_event(...)`. Pflicht für:

- Login / Logout
- 2FA aktivieren / deaktivieren / Backup-Code-Verwendung
- Passwort-Änderung / Reset
- Member-Daten ändern (admin-seitig)
- Sensitive-Daten lesen (Step-Up)
- Externe Aktionen (Payment-Webhook, etc.)

Aktionen sind in `AuditAction`-Enum definiert. Bei neuer Aktion: Enum erweitern.

## MFA-Reset-Bestätigung

`auth.reset_2fa` verändert bei GET/HEAD weder MFA noch Backup-Codes oder Token.
Erst ein gültiger POST mit CSRF und ausdrücklicher Formularbestätigung führt
den bestehenden Reset aus. Tokenzweck, Ablauf, Verbrauch und aktives Konto
werden bei jedem Aufruf erneut geprüft. Die Bestätigungsantwort verwendet
`Cache-Control: no-store` und `Referrer-Policy: no-referrer`.

## MFA-Backup-Codes

Bei erfolgreicher MFA-Einrichtung ersetzt `replace_backup_codes()` die Codes
unter der bestehenden Mitgliedssperre: alte Codes widerrufen, zehn neue gesalzene
Hashes speichern. Der Helfer committet nicht; Faktoraktivierung, Codeersetzung
und MFA-Linkwiderruf gehören in dieselbe Transaktion. GET/HEAD erzeugen weder
MFA-Zeilen noch Backup-Codes. Andere Mitglieder bleiben unberührt.

Bewusste PRG-Ausnahme: Die bestätigte Einrichtung liefert die bestehende
Backup-Code-Ansicht direkt als POST-Antwort (`no-store`, `no-referrer`). Klartext
lebt nur im Request und in dieser Antwort, niemals in Session/Cookie oder DB.
Rendern vor Commit, Ausgabe erst danach; Fehler rollen zurück und erhalten den
Einrichtungsschlüssel für einen erneuten Versuch. Wiederholte POSTs bei aktivem
Faktor ersetzen/zeigen keine Codes. Der alte GET-Einstieg verweist nur auf den
bestehenden Weg Deaktivierung plus Neueinrichtung; keine automatische Erneuerung
bei verbrauchten Codes. Bei verlorener Antwort ist dieser Weg ebenfalls nötig.
Browser-Zurück/gespeicherte Kopien können nicht nachträglich gelöscht werden.

MFA-Backup-Codes behalten gesalzene Hashes. Zur Prüfung immer
`SecurityService.check_backup_code()` verwenden, niemals einen neu erzeugten
Hash auf Gleichheit suchen. `consume_backup_code()` prüft ausschliesslich aktive
Codes des betreffenden Mitglieds und verbraucht den Treffer mit bedingtem UPDATE
(`used_at` und `revoked_at` weiterhin NULL). Erst nach genau einer geänderten
Zeile und erfolgreichem Commit darf die Route anmelden. Bei Schreibfehlern
Rollback ohne Anmeldung; im Audit nur die Code-ID, nie Code oder Hash.

## Encryption (Fernet)

Sensible Felder werden via `SecurityService.encrypt_json()` / `decrypt_json()` ver-/entschlüsselt. Verwendung:

- `MemberSensitive` (z.B. AHV, IBAN – falls erfasst)
- `MemberMFA.totp_secret_encrypted`
- Optional bei neuen sensitiven Feldern

**Niemals** den `CRYPTO_KEY` rotieren in Production – würde alle Daten korrupten. Falls Rotation wirklich nötig: geplante Migration mit Re-Encryption pro Feld.

`MemberSensitive` wird vor Anzeige **und vor dem Überschreiben** über
`SecurityService.read_member_sensitive()` gelesen. Entschlüsselungs-/Formatfehler
erzeugen `SensitiveDataReadError`, niemals leere Ersatzwerte oder eine Löschung.
Routes zeigen die bestehende technische Fehlerseite (HTTP 500) mit sicherer
Flash-Meldung, ohne sensibles Bearbeitungsformular. Nur ein tatsächlich fehlender
Datensatz erlaubt die leere Ersterfassung. Logs enthalten weder Payload, Schlüssel,
Klartext noch ursprüngliche Exception. Audit-Logging liegt ausserhalb der
Lesefehlerbehandlung. Regression: `tests/routes/test_sensitive_data_preservation.py`.

## Templates

- **Englische Klassennamen** (BEM, siehe `docs/UI.md`)
- **Deutsche Texte** in HTML
- **Macros** für wiederverwendbare Fragmente in `templates/partials/`
- **Layouts** via Jinja-Vererbung von `base.html`
- **Keine Inline-Styles** (siehe `docs/UI.md`)
- **CSRF-Token** in Formularen: `{{ form.hidden_tag() }}`

## Tests

- **pytest** als Framework (`pytest.ini` im Repo-Root, `tests/`-Verzeichnis parallel zu `backend/`)
- Tests in `tests/services/`, `tests/routes/`, `tests/models/` parallel zur `backend/`-Struktur
- Fixtures fuer DB, App-Context, Test-User (bei Bedarf in `tests/conftest.py`)
- **Mindestens** fuer neue Services: Unit-Tests fuer Sanitization-/Validierungs-Funktionen
  und kritische Edge-Cases. Beispiel: `tests/services/test_drive_storage.py`
  testet `sanitize_drive_filename` und `sanitize_svg_bytes` (Pflicht, da Marketing-Use-Case
  SVGs aus dem Web zulaesst).
- Bei externen API-Calls: Mocking, kein Live-Hit gegen Drittsystem in Unit-Tests.
- **Route-Smoke**: bei komplexen Jinja-Templates mindestens ein GET mit Test-DB-Daten,
  wenn die Seite z. B. Relationen (`Event` im Upload-Modal auf `/docs/`) rendert –
  sonst zerspringt die UI in Production/Dev erst zur Laufzeit (pytest-Beispiel:
  `tests/routes/test_docs_smoke.py`).

## Imports

```python
# 1. Standard-Library
import os
from datetime import datetime

# 2. Third-Party
from flask import Blueprint, render_template
from sqlalchemy import text

# 3. Lokal
from backend.extensions import db
from backend.models.member import Member
from backend.services.security import SecurityService
```

Reihenfolge: Standard → Third-Party → Lokal. Keine Mixed-Imports innerhalb eines Blocks.

## Code-Style

- **PEP 8** als Basis
- **Zeilenlänge**: 100 Zeichen weich, 120 hart
- **Type Hints** wo sie helfen, kein Zwang
- **Docstrings** für public-Methoden in Services und nicht-triviale Funktionen
- **Keine kommentierte Code-Blöcke** im Repo (Git zeigt History)
- **Keine narrativen Kommentare** (`# Increment counter`); nur warum, nicht was

## Fehlerhandling in Production

- **`/health`** Endpoint zeigt App-Health (DB-Connect-Test)
- **Fehler-Templates** in `templates/errors/` (404, 500, 403)
- **App-Boot ohne DB möglich** (siehe `app.py` Fallback-App), damit Healthchecks bei DB-Down zumindest melden können

## Aktionsgebundene Identitätsbestätigung (U1w)

Für eigenen Passwortwechsel, MFA-Einrichtung/-Deaktivierung, administrative
Passwort-/MFA-Resets und Änderungen bestehender Kontoberechtigungen gilt
`ActionConfirmationService`: Passwort des Handelnden im selben POST erneut
prüfen. Ein Step-Up-Fenster ersetzt dies nicht. Der signierte Formularnachweis
bindet Aktion, versionierte handelnde Identität, zufällige Anmeldesitzungskennung,
Ziel-ID und Ziel-Zugangsversion; maximale Gültigkeit 600 Sekunden. Keine Secrets
im Nachweis, keine gespeicherte Authentifizierungsfreigabe und keine automatische
Wiederholung des POST nach Redirect. Neue Werte und Passwort kommen gemeinsam.

Vor Schreiben unter Mitgliedssperren Login-Identität und Rechte frisch prüfen.
Verlorene handelnde Identität oder Adminrechte führen direkt zu 403, ohne neue
privilegierte Formularausgabe. Adminaktionen sperren wie der Letzter-Admin-Schutz alle Admins nach ID, dann das
Ziel. Jede erfolgreiche geschützte Mutation muss die Ziel-Zugangsversion atomar
rotieren: dies ist der dauerhafte Einmalverbrauch, einschliesslich Cookie-Replay.
Bei Rollback kein Verbrauch; erneute Ausführung braucht erneut das Passwort.
Nicht auf Aktionen ohne garantierte Rotation übertragen. Fehler speichern keine
Teiländerungen; gewöhnliche Profiländerungen benötigen keinen Passwortnachweis.

`action_session` wird bei Login/Logout/Cookie-Wiederanmeldung entfernt.
Formularantworten sind `no-store`; Passwortprüfungen sind auf fünf pro Minute
je Endpoint/IP begrenzt, über den Limiter der aktuellen App (erst im Request
auflösen, damit frühe Blueprint-Imports keine uninitialisierte Extension binden).
Bestehende CSRF- und Loginprüfungen bleiben davor aktiv. Zusätzliche Pflicht-MFA
wird nicht eingeführt; Einrichtung verlangt weiterhin den neuen TOTP.
Recovery mit Einmallink bleibt separat. Mitgliederanlage/initiale Rechte und
vollständige Rollenmatrix sind mit diesem Paket noch nicht abgeschlossen.
Details und Grenzen: `initiatives/app-audit/U1W_AKTIONSBESTAETIGUNG.md`.

### Mitgliederanlage (U1x)

`member_create` bestätigt initiale Rechte mit dem aktuellen Adminpasswort im
Anlage-POST. Ohne bestehende Zielgeneration bindet der Nachweis stattdessen eine
zufällige Auftragskennung. Deren SHA-256-Hash wird als `ActionConfirmationUse`
mit dem Mitglied im ersten Commit gespeichert (eindeutiger Primärschlüssel).
Der Service committet nicht selbst. Niemals zwischen Nachweisprüfung und Anlage
separat committen oder den Verbrauch nur im Cookie speichern. GET legt keine
Verbrauchszeile an. Rollback erhält den Auftrag; nach Commit bleiben Wiederholungen
auch mit geändertem Formular und altem Cookie gesperrt. Spätere Mail-/Auditfehler
geben den Auftrag nicht wieder frei. Kein Widerruf der Adminsitzungen erforderlich.
Sitzungsbindung, 600 Sekunden Frist, Sperrreihenfolge, frische Rechteprüfung,
CSRF und Rate-Limit folgen U1w. Tabelle vor Nutzung der U1x-App migrieren;
keine Bereinigung noch gültiger Verbrauchsnachweise. Rollenmodell und bestehende
Onboarding-Folgeprobleme bleiben separat. Details: `initiatives/app-audit/U1X_MITGLIEDERANLAGE.md`.

### Onboarding-Zustellung und Wiederholung (U1y / A-139)

`OnboardingService.prepare()` erzeugt einen gehashten ONBOARDING-Token mit
`recipient_email`, `issued_generation` und `delivery_status='pending'`.
Bei Anlage werden Token, Mitglied und U1x-Verbrauch zusammen committet; bei
Wiederholung Tokenersetzung und Aktionsverbrauch zusammen. Erst danach `deliver()`.
Transport verwendet die gespeicherte Adresse, keine später neu geladene Zieladresse.
Keine Klartexttokens in DB, Session, Audit oder Fehlerlogs; keine automatische
Transportwiederholung. Neue Einladung ersetzt ältere ONBOARDING-Links, sieben Tage
gültig. Andere Tokenzwecke bleiben erhalten. Vor Aktivierung unter Mitgliedssperre
Empfänger und Zugangsversion erneut prüfen; Legacy-Links ohne Snapshots behalten
ihren bisherigen Vertrag und sind nicht Grundlage einer erneuten Einladung.

Status `accepted` bestätigt nur Maildienst-Annahme, niemals Zustellung. Ausnahme,
negatives Ergebnis oder Fehler beim Speichern werden als unbestätigt/offen
ausgewiesen. Spätes Ergebnis betrifft ausschliesslich die eigene Token-ID. Audit
und Versandstatus werden nach Transport gemeinsam gespeichert; Rollback lässt
den zuvor gesicherten Link bestehen. Ein Prozessabbruch lässt `pending` für die
manuelle Wiederaufnahme zurück. Allgemeine Audit-Ausfallsicherheit bleibt separat.

`admin.onboarding` ist ein separater Admin-GET/POST-Einstieg. Er benötigt für POST
frisches Passwort und den U1x-Einmalverbrauch unter `onboarding_resend`, zusätzlich
an Zielgeneration und angezeigte Adresse gebunden. Nur aktives Konto mit aktuellem
Ausgabesnapshot derselben Zugangsversion darf erneut eingeladen werden. Nach
Aktivierung/Passwortwechsel/Sicherheitswiderruf bestehende Recoverywege verwenden.
Normale Profilbearbeitung erhält dadurch keine zusätzliche Passwortabfrage.

## Service-Worker-Cache (U1z)

Private APIs, Dokumentdownloads, Tokenlinks und sonstige dynamische Antworten
sind network-only mit no-store; keine nutzerbezogenen Offline-Fachdaten.
Statische Zulassung und Antwortpruefung gelten auch beim Installieren und Lesen.
Keine globalen Cache-Lookups, keine pauschale Loeschung fremder Origin-Caches.
Details und Grenzen: ARCHITECTURE.md und U1Z_CACHE_NUTZERTRENNUNG.md im App-Audit.

## Event-/Bewertungssichtbarkeit (U1-R02)

Einzelbewertungen mit Namen/Kommentaren sind fuer alle angemeldeten Mitglieder
mit Eventzugriff lesbar (bestaetigt 18.10.2026); Teilnahme ist kein Lesekriterium.
Schreibberechtigung bleibt separat. Oeffentliche Restaurantaggregate/Teaser
beruecksichtigen nur publizierte all-Events. Interne Monatsessenstatistiken
filtern vor Aggregation nach Event.apply_audience_filter; Teilnahmequoten nach
der Sichtbarkeit des jeweiligen Mitglieds. Event-Edit setzt Formularinitialwerte
nur bei GET. Eigene Forderungen bleiben bei Sichtbarkeitsverlust erhalten;
Dashboard zeigt dann keine Eventmetadaten oder gesperrten Links.

## Beleg-/Dokumentzuordnung (U1-R03)

Eventoptionen in Dokument- und Belegformularen werden vor Limitierung ueber
Event.apply_audience_filter gefiltert. Direkte Buchungszuordnung beim Belegupload
nur fuer Schatzmeister/Admin und nur fuer offene Jahre mit sichtbarem Event;
Mitglieder reichen ohne Buchungszuordnung ein. Query-Kontext ist ebenfalls geprueft.
AccountingService prueft dieselben Grenzen vor Drive-I/O, DriveStorageService
prueft Eventzuordnung vor Upload. Vorhandene Belege in Auswahl/Kontext/Download
und Zuordnung folgen can_read_receipt: eigener Einreichender oder Finanz-/
Revisionsrolle/Admin, zusaetzlich alle verknuepften Eventberechtigungen.
Der eigene Vorgang/Status bleibt bestehen; das erteilt kein Leserecht auf ein
inzwischen gesperrtes Eventdokument. Umfassende Ordner-/Drive-Rechte folgen U1-R04.

## Begrenzte sensible Reisedokumentansicht (U1-R04a)

`admin.member_travel_documents` ist GET-only fuer aktive Reisekommissare/Admins
nach sitzungsgebundenem Step-Up. `MemberSensitiveService` prueft Rolle und aktuelle
Identitaet vor Entschluesselung und gibt nur sechs Pass-/ID-Felder ans Template.
Keine Allergien, Fuehrerscheindaten oder unbekannten JSON-Felder in dieser Ansicht.
Lesefehler bleiben ohne Mutation; Antworten inklusive Fehler/Step-Up-Redirect
tragen private/no-store und no-referrer. Bestehende eigene/Admin-Editwege bleiben.
Schatzmeister erhalten keinen Ersatz-Zugriff auf den Gesamtpayload: definierte
sensible Zahlungsfelder existieren aktuell nicht.

## Zusaetzliche Bereichsfreigaben (U1-R04b1)

MemberAreaGrant speichert Vergabe und Widerruf mit Actor/Zeitpunkt. Partial-Unique-
Index verhindert mehrere aktive Eintraege je Mitglied/Scope; neue Vergabe nach
Entzug erzeugt neue Historie. Keine automatisch vergebenen Rechte in der Migration.
AreaPermissionService erlaubt nur registrierte Scopes, aktive Konten und die
jeweilige Funktionsrolle/Admin oder aktive Einzelvergabe. travel_documents ist
zunaechst der einzige Scope; er hebt Step-Up/Feldprojektion nicht auf.
Adminverwaltung nutzt action=area_permissions, Ziel-/Sitzungs-/Aktionsbindung,
frisches Passwort und gleiche Mitgliedssperren wie U1w. Historie und rotierte
Zugangsversion committen atomar; Fehler rollen beides zurueck. Kein Secret im
Verlauf. Mitglieder lesen nur eigene Freigaben, nur Admin schreibt. Funktionsrechte
bleiben unabhaengig bestehen; Entzug einer Zusatzfreigabe entzieht kein Vereinsamt.

## Finanzbereichsfreigaben (U1-R04b2)

accounting_write impliziert accounting_read. Schatzmeister hat write, Revisor read;
gezielte Freigaben ergaenzen dies. Explizite Endpointmengen unterscheiden lesende
Ansichten/Exporte und schreibende Buchungs-/Import-/Budget-/Beitragswege. Nicht
aufgefuehrte Endpoints erhalten keine implizite Freigabe. Kontenplan/Jahresanlage
sind fuer Finanzbearbeitung erreichbar. Revisionsstatuswechsel bleiben bis R04d
bei ihren nativen Rollen, niemals durch einen allgemeinen Finanzscope freigeben.
Read-only zeigt keine Kommentar-/Bearbeitungsformulare. Vereinsnavigation und
Belegrechte nutzen denselben Scopepruefer; Eventrecht fuer Belege bleibt zusaetzlich.

## Reisebereichsfreigaben (U1-R04b3)

travel_manage gilt fuer native Reisekommissare und gezielte Freigaben. Event-
Verwaltung verwendet AreaPermissionService.can_manage_event mit aktiver Identitaet,
Audience und Admin/Organisator/Reisebereich. Auch BillBro-Controls und Polling
verwenden diese Pruefung. Ausflug-Anlage und Typwahl sind serverseitig begrenzt;
Reiseberechtigte koennen Ausfluege auch nach Selbstzuweisung nicht umtypisieren.
travel_documents bleibt ein separater Scope mit Step-Up. RSVP-Erinnerungen bleiben
Organisator/Admin, Jahresplanung und Loeschung Admin. Keine neuen UI-Klassen.

## Merchbereichsfreigaben (U1-R04b4)

merch_manage erlaubt Marketingchef, Systemadmin oder explizit Freigegebenen die
vorhandene Merchverwaltung. Alle admin.merch*-Leseseiten und Mutationswege nutzen
den gemeinsamen merch_manager_required-Pruefer. Mitgliederwege bleiben auf eigene
Bestellungen gebunden, auch fuer Bereichsverwalter. UI verwendet denselben Scope;
Vorstandsamt oder fremde Funktionsrechte genuegen nicht. Kein neues CMS.

## Dokumentklassifikation (U1-R04c1 Grundlage)

DocumentPolicy ordnet eine Drive-ID explizit als Datei/Ordner einer Leseebene und
einem Pflegebereich zu. Keine Namensheuristik/Altbestandsfreigabe. Unbekannte oder
ungueltige Policy ist nur fuer aktive Admins lesbar. DocumentPermissionService
prueft Datei, direkten Elternordner, Event und gleichnamige Belegreferenzen. Root
ist nur Navigation, keine Schreibfreigabe. Pflege setzt Lesen voraus. Die neuen
Scopes documents_manage/board_documents_manage sind gezielte Zusatzfreigaben.
classify prueft aktuellen aktiven Admin, erlaubte Werte und erwarteten Vorzustand;
Policy und DocumentPolicyChange bleiben in einer Caller-Transaktion. PostgreSQL-
Sperrnachweis bleibt offen. Routenbindung folgt separat in R04c2.

## Dokumentrouten und Transportgrenze (U1-R04c2)

DocumentBrowserService filtert Listen, Suche, Pfade und Ordnerpicker mit der
lokalen Policy, bevor Daten an Templates/JSON gehen. Ungefilterte Child-Counts
werden Nichtadmins nicht angezeigt. Picker zeigt lesbare Ordner zum Navigieren,
markiert aber nur pflegbare Ziele als can_select. Backend prueft Ziele erneut.
DriveStorageService wiederholt Rechtepruefungen vor Upload/Download/Pflege-I/O;
Download/Move/Rename pruefen den tatsaechlichen Drive-Elternordner erneut.
Uploads uebernehmen explizite Ordnerpolicy plus Historie in derselben lokalen
Transaktion; unbekannte Adminuploads bleiben unklassifiziert. Archivierung
verlangt Pflege des Dokuments und Leserecht im konfigurierten gemeinsamen Archiv,
aendert aber nie dessen Lese-/Pflegepolicy. Wiederherstellung braucht Zielpflege.
Adminzuordnung ist CSRF-geschuetzt, validiert Drive-Zugehoerigkeit und Vorzustand.
Alle Dokumentantworten private,no-store; keine neue UI-Klasse. Die externe
Drive-Berechtigung ist eine separate, noch offene Abnahme.

## Dokument-Loeschjournal (U1-R04c3)

permanently_delete_document prueft aktiven Admin, explizite Klassifikation,
Event-/Receipt-Referenzen, Archiv (auch Live-Parent), aktuellen Dateinamen sowie
bestaetigte Aufbewahrungspruefung mit Begruendung. Kein allgemeines Loeschen von
Belegen/Eventdokumenten. DocumentDeletionRequest wird vor externem Trash dauerhaft
committet; eindeutige Drive-ID verhindert blindes Wiederholen. Abschlussjournal,
DB-Entfernung und Erfolgs-Audit committen gemeinsam. Bei Remote-/Abschlussfehler
bleibt pending erhalten; keine automatische Wiederholung. Adminansicht zeigt den
unklaren Ausgang. PostgreSQL-/Live-Abnahme und Wiederherstellungsabgleich bleiben
gesondert. Keine pauschale atomare Garantie ueber Drive und DB behaupten.

## Hauptadressbindung von Zugangstoken (U1-R05a)

Passwort-/MFA-Reset und Aktivierung verlangen recipient_email passend zur
aktuellen Hauptadresse (getrimmt/kleingeschrieben verglichen). Ungebundene Altlinks
werden abgelehnt; keine nachtraegliche Snapshot-Erfindung. Aktivierung behaelt
zusaetzlich issued_generation. Ablauf-/used-Pruefung und Zwecktrennung bleiben.
Primary-Mailaenderungen verwenden unter Mitgliedssperre update_primary_email;
Adresswechsel und Widerruf aller offenen Passwort-/Aktivierungs-/MFA-Links werden
zusammen committet. Damit wirkt auch ein Wechsel zurueck nicht reaktivierend.
Linkseiten no-store/no-referrer. Legacy-Aktivierung ohne Einladungssnapshot kann
nicht automatisch erneut eingeladen werden: vorhandener Passwort-Recoveryweg
bzw. bestaetigter Admin-Recoveryweg, keine stille neue Einladung/2FA-Umgehung.

## Normalisierte Hauptmail (U1-R05b)

PrimaryEmailService vereinheitlicht Formularfilter, Konfliktquery und Login/
Recovery-Lookup: ASCII-Rand-Leerraum entfernen, kleinschreiben, keine Alias-
Umdeutung. Profil/Admin speichern neue Eingaben kanonisch; bestehende Adressen
werden nicht pauschal umgeschrieben. SQL-Unique-Index ueber lower(trim(email,
ASCII-Leerraum)) schliesst konkurrierende Schreibvarianten ein. Migration prueft
Konflikte vor Indexanlage und stoppt ohne Kontozusammenlegung. Inaktive Konten
belegen ihre Adresse weiterhin. Mehrdeutiger Lookup vor Migration liefert keinen
Account. Google-Mail ist weiterhin separat und erhaelt keine neue 1:1-Regel.

## Persistierter Recoveryversand (U1-R05c)

RecoveryLinkService speichert Tokenhash/Empfaengersnapshot/pending und Anfrage-
Audit vor Versand. Unter Mitgliedssperre wird pending nach sending beansprucht;
keine DB-Sperre bleibt waehrend Mailtransport offen. accepted verlangt eine
positive Antwort mit Message-ID ohne Fehler, ansonsten unconfirmed. Ergebnis-
Commitfehler bleibt sending; keine automatische Wiederholung. Ein neuer bewusster
Antrag ersetzt den alten Link. Adminstatus zeigt Zeit/Zweck/Ergebnis ohne Tokenhash
oder Klartextlink. Oeffentliche Antwort ist kontoneutral. MailService behandelt
fehlende SMTP-Konfiguration/Zugang als Fehlschlag, nicht als Annahme. Provider-
Fehlertexte von Passwort/MFA/Onboarding werden nicht in Logs oder Status uebernommen,
da sie Linkinhalte spiegeln koennten. Echte Zustellung bleibt gesonderte Abnahme.


## Hosting-Recovery (U1-R07)

Admin-Recovery nur als expliziter CLI-Einstieg, nie als oeffentliche Route.
Vorschau ohne Mutation; keine DB-Transaktion waehrend interaktiver Eingaben.
Danach aktuelle Mitgliedssperre und Vergleich der zuvor gelesenen Generation;
Passwort, Widerrufe und Audit gemeinsam committen. Keine Passwortargumente,
Ausgabe oder Klartextpersistenz. Hostingidentitaet wird extern nachgewiesen;
Audit nennt diesen Ursprung und Operator-/Vorgangsreferenz explizit, statt eine
App-Anmeldung vorzutäuschen. Existierende aktive Adminrolle voraussetzen;
keine Reaktivierung, Rollenvergabe oder Schluesselrotation im Notfallkommando.


## Buchungseingaben (U2-01)

CHF-Eingaben fuer Buchungen exakt in Integer-Rappen umwandeln, keine automatische
Fuenf-Rappen-Rundung. Nichtendliche Werte, Rappenbruchteile und Ueberschreitung
der vorhandenen Integer-Spalte ablehnen. Formulare erhalten Eingaben und zeigen
Feldfehler; Service prueft unabhaengig Betrag und Datum im Geschaeftsjahr.
Updates validieren alle Kandidaten vor dem ersten Setzen von ORM-Feldern.
Bankbuchungsjahr folgt dem Bankdatum, nicht dem Beitrags-/Forderungsjahr.
Historische Werte werden durch diese Eingabegrenze nicht korrigiert.


## Atomare Importverbuchung (U2-02a)

AccountingService.create_booking und get_or_create_fiscal_year akzeptieren
`commit=False` fuer zusammengesetzte Transaktionen: validieren/anlegen/flushen,
niemals dort committen. Der aufrufende BankImportService committet genau einmal
oder rollt bei jedem Fehler zurueck. Importkopf vor Bankzeile sperren, danach
Jahr und Forderung frisch sperren. Status-/Loeschwege teilen Kopf-/Zeilensperren.
Wiederholung einer bereits verarbeiteten Zeile schreibt keine Zahlung erneut fort.
Keine Eindeutigkeit allein auf payment_ref, da echte Aufteilung mehrere Buchungen
benoetigt. SQLite-Nachweis ersetzt keinen PostgreSQL-Konkurrenztest.


## Einzelposten und Bankzahler (U2-02b1)

Forderungstilgung nur durch Eingang; aktives Konto zur Richtung und Forderungsart,
Mitglied/Event konsistent zur Forderung. Zugeordnetes Mitglied ist Schuldner,
nicht automatisch Bankzahler. Banknamen nur nach explizitem learn_payer_alias
uebernehmen, damit Fremdzahlungen keine falschen Alias-Zuordnungen erzeugen.
Freiwilliger Ueberschuss bei Essen/Merch verlangt excess_action=rounding;
Forderung nur um ihren Anteil erhoehen, Zusatzbetrag getrennt buchen. Ohne
passende Wahl oder bei defer nichts buchen, Bewegung pending lassen. Persistierte
Mehrfachzuordnung/offene Reste folgen in U2-02b2; kein automatisches Umdeuten.


## Teilzuordnungen (U2-02b2)

Pro Bankbewegung muss gelten: gebucht + Rueckzahlungsbedarf vorgemerkt + Rest =
Originalbetrag. Positive Integer-Rappen, nie ueber Rest oder offene Forderung.
Version aus angezeigtem Formular unter Sperre vergleichen, gemeinsam mit neuer
Zuordnung/Buchung/Forderung committen. Wiederholung mit alter Version ablehnen;
keine automatische Neuausfuehrung. Erfolgsjournal nicht nachtraeglich ueberschreiben.
Bankzahler bleibt im Originalauszug, Forderungsschuldner steht in jeder Zuordnung;
keine Aliasvergabe aus Sammel-/Fremdzahlung. Importbuchungen (auch historische
ueber payment_ref/booking_id erkannte) nicht frei bearbeiten. Zuordnungen schuetzen
vor Ignorieren/Importloeschen. Korrekturvertrag gesondert, keine stille Altdatenreparatur.


## CSV-Betrags- und Sammelpruefung (U2-03a)

Bank-CSV strikt lesen: eindeutige Pflichtspalten, ganze Rappen, genau eine
positive Ein-/Ausgangsangabe je Hauptzeile. Parserfehler als BankImportError
mit Datensatz/Feld, keine Teilimporte oder still uebersprungenen Detailzeilen.
Sammelanzahl und CHF-Summe muessen exakt stimmen. Fremdwaehrung nur einheitlich
und mit passendem Originalgesamtbetrag im Kopf; erst danach Integer-Verteilung
mit deterministischem Rest. Fehlende Details nie auf den Bankbetrag hochrechnen.


## Importidentitaet (U2-03b)

Neue Bankimporte speichern source_fingerprint (SHA-256 der Datei). Referenzlose
Zeilen: H2-Hash aller Originalspalten/Details plus Vorkommensnummer in der Datei;
identische Zeilen innerhalb einer Datei bleiben erhalten. Kollision aus anderer
Datei oder altem H-Schluessel zur Klaerung ablehnen, nicht still deduplizieren.
Bekannte Bankreferenz nur bei identischen Originaldaten/Details wiederverwenden.
Importkopf, neues Jahr, Zeilen und Zaehlwerte gemeinsam committen oder rollback.
Keine automatische Interpretation oder Reparatur historischer Identitaeten.


## Jahres-Sperrgrenze (U2-04a)

Budget nur OPEN; Quelle und Ziel einer Belegzuordnung muessen beide OPEN sein.
Ungebundener Beleg benoetigt nur offenes Ziel. Betroffene Schreibwege sowie
Revisionszustandswechsel laden das Jahr frisch unter FOR UPDATE. Mehrere Jahre
in ID-Reihenfolge sperren, danach Beleg sperren und alten Zuordnungsstand vergleichen.
Keine negative/gebrochene/nichtendliche Budgeteingabe; Null ist erlaubt.
Diese Sperrgrenze ist noch keine versionsgebundene Revisionshistorie (U2-04b).


### Versionsgebundene Revisionsaktionen

Revisionsformulare senden review_version; Services sperren das Jahr frisch
und vergleichen diese Version vor jeder Mutation. Vorlage erzeugt einen neuen
Snapshot. Ruecknahme/Wiederoeffnung verlangt Grund, Schatzmeister oder Admin;
Bestaetigung nur Rechnungspruefer oder sichtbar stellvertretender Admin.
Keine Finanzdelegation darf Revisionszustaende wechseln. Beanstandungen sind
explizit, alte Kommentare bleiben Hinweise. Erledigung haelt Person/Zeit fest,
offene Beanstandungen sperren auch eine erneute Vorlage beim Bestaetigen.
Keine Bestaetigung oder Berichtreferenz loeschen/ueberschreiben. Berichtresultate
an die bestaetigte Version binden, auch wenn inzwischen wiedergeoeffnet wurde.

### U2-04c1: Auswertungen eingefrorener Fassungen

IN_REVIEW/CLOSED verwenden die eingereichten Summen, Kontobezeichnungen und
Anfangssalden; PDF einer alten Bestaetigung verwendet deren Fassung auch nach
Wiederoeffnung. Differenz zum aktuellen Vorjahresjournal wird sichtbar; vor
Bestaetigung ist dann Ruecknahme/neue Vorlage erforderlich. Bereits abgeschlossene
Folgejahre werden nicht still umgeschrieben. Altabschluesse ohne Snapshot sind
als solche gekennzeichnet; kein nachtraeglicher historischer Saldo erfunden.


### Wiederholung versionsgebundener Berichte

PDF-Bytes vor Upload dauerhaft speichern, Drive-ID vor Create persistieren.
Wiederholung darf nie eine neue Datei-ID verwenden, wenn die alte bereits
gespeichert ist. Vorhandene Datei muss binaren Inhalt, MIME, Parent und aktiven
Zustand bestaetigen; keine stillen Ersatzdateien bei Abweichungen.
Versuchsnummer sperrt Abschluss eines alten Workers; fuenf Minuten laufender
Versuch, danach Wiederaufnahme mit derselben Datei-ID. Erfolg erst nach
lokalem Abschlusscommit. Fehler/unklares Ergebnis erhalten Bestätigung und
Wiederholungsdaten; keine geheime Payload oder Providerfehler in der UI.


### Aktive Buchungen und erhaltene Ruecknahmen

Booking.reversal_id / BankPaymentAllocation.reversal_id kennzeichnen erhaltene
zurueckgenommene Zeilen. Journal, Summen, Budget/Ist, Zeitreihen, Vergleich,
Beitragsauswertung, CSV und neue Revisionssnapshots zaehlen nur reversal_id NULL.
Historienabfragen und bestehende Revisionen behalten alte Zeilen. Ruecknahme ist
keine Gegenbewegung und darf keine fiktiven Einnahmen/Ausgaben erzeugen.
Zuordnungsruecknahme immer ganze aktuelle Bankversion, Pflichtgrund, native oder
gezielte Finanz-Schreibberechtigung; Quelle bleibt erhalten. Wiederzuordnung
ueber Teilzuordnungsweg, nicht Alt-Einzelweg. Bankimport mit Historie niemals
ignorieren/loeschen. Belege bleiben an der alten Buchung, Zielauswahl nur aktiv.

Bei Importzuordnungen bezeichnet effective_booking auch die gesondert bestaetigte
3620-Ueberschussbuchung. Vormerkung und Bestaetigung bleiben getrennt erhalten;
Ruecknahme muss beide aus aktiven Summen nehmen. Eine Bestaetigung belegt keinen
Ausgang; Forderungszahlungen duerfen dadurch nicht erhoeht werden.

Rueckzahlungsabgleich sperrt Ausgangsimport/-bewegung, Zahlungsjahr und dann
Bestaetigungen nach ID. Ruecknahmen verwenden dieselbe Reihenfolge. Aktive
Ausgangszuordnungen verhindern Eingangsruecknahme; nach Ausgangsruecknahme wird
der Bedarf aus erhaltenen Journalzeilen erneut berechnet. Keine zweite
Summenbuchung, keine Veraenderung eines bereits geschlossenen Eingangsjahrs.

Kontoauswertungen: aktive sowie im Jahr bebuchte/budgetierte inaktive Konten
aufnehmen. Live-Ist nach Kontoart saldieren (IN-OUT bzw. OUT-IN), Gruppen nach
Art und Namen trennen. Neue Prueffassungen markieren account_actual_mode als
direction_net; alte Fassungen bleiben unveraendert. Neue und bearbeitete
Buchungen verlangen ein aktives richtungsgleiches Konto. K1-Rueckfluesse
getrennt auf 3620/6710; keine automatische Altdatenumbuchung.

Optionaler Legacy-Audit-Helfer: eigener INSERT innerhalb eines Savepoints;
Auditfehler ergibt False und ein inhaltsfreies Betriebslog. Fremde offene
Fachaenderungen bleiben in der aeusseren Transaktion. Fach-Flush-/Commitfehler
werden nicht als optionale Auditfehler verschluckt. Bestehender Erfolgscommit
bleibt fuer Altaufrufer erhalten. Neue atomare Sicherheitsablaeufe verwenden
weiterhin verpflichtende Audit-INSERTs innerhalb ihres eigenen Fachcommits.

Eventloeschung verwendet keinen optionalen Audit-Helfer: Event, einfache
Teilnahmen und Audit werden atomar gespeichert. Referenzierte Dokumente,
Bewertungen, Belege, Forderungen/Buchungen oder BillBro/GGL-Fachstand sperren
den einfachen Loeschweg; Fehler bewahren saemtliche Ausgangsdaten.

BillBro-Eingaben verwenden MoneyService.parse_positive_rappen: exakte positive
Rappen, striktes Schweizer Zahlenformat, Integer-Grenze, keine stillschweigende
Rundung. Vor Fachmutation pruefen; HTML-Fehler behalten korrigierbare Eingabe,
AJAX liefert errors nach Feld. MoneyService.to_rappen bleibt Legacy fuer
andere Aufrufer; neue Eingaben duerfen dessen permissive Konvertierung nicht
als Validierung behandeln. Automatische Gesamtbetraege ebenfalls pruefen.

Bereinigungs-Undo nur bei unveraendertem Event-/Teilnahmenachzustand; spaetere
Fachwerte/Bewertungen/Finanzreferenzen sperren den einfachen Weg. Konflikt
verbraucht alten Nachweis, technischer Commitfehler behaelt ihn fuer erneuten
Versuch. Alte Sessions ohne Nachzustandsfingerabdruck duerfen nichts loeschen.

Organisatorwechsel aendert keine Teilnahmezeilen. Weder alte Fachwerte
loeschen noch neue Zusage erfinden; Teilnahme und finanzielle Korrekturen
bleiben eigene explizite Aktionen. Erfolgsmeldung muss dies korrekt benennen.

MerchPriceService validiert beide Katalogpreise vor Mutation: exakte Rappen,
Null erlaubt, Integer-Grenze und Mitgliederpreis hoechstens Einkaufspreis.
Fehler behalten Formularwerte; historische Bestellpreise werden nicht korrigiert.

BillBro-Erstabschluss: BillBroShareService verteilt mit exakten Bruechen und
stabilem Mitglied-ID-Gleichstand; keine Rollenpauschale bei unterschiedlichen
Restrappen. Gesamtsumme, Einzelanteile und erste Forderungen in einem Commit.
AccountingService.create_claims_for_billbro(commit=False) speichert nicht selbst.
Vorhandene Abschluesse/Forderungen sperren direkte Neuberechnung; F3/F4 separat.
Gespeicherte Einzelanteile vor Kategorie-Fallback verwenden, null ist ein Betrag.
Gewichte: positive endliche Dezimalzahl, maximal 40 Zeichen und Betragsexponent
zwischen -100 und 100; technische Ressourcenbegrenzung vor Fraction-Konvertierung.

Anzeigeauswahlen duerfen persistente ORM-Relationen nicht ersetzen. Merch-GETs
verwenden catalogue_variants/catalogue_colors nach Artikel-ID und einen
getrennten existing_items-Kontext. Keine Dirty-/Delete-orphan-Seiteneffekte.

Artikelpflege loescht keine Merch-Varianten. Auswahlvergleich mit Unicode NFC,
vereinheitlichten Leerraeumen und casefold; Originalschreibweise behalten.
Altduplikate sperren die Pflege und mehrdeutige aktive Bestellwahl, niemals
.first() fuer eine mehrdeutige Ausfuehrung. Artikel-Zeilensperre fuer Pflege.
Bestehende Ausfuehrungspreise erhalten; Basispreise nur fuer neue Kombinationen.
MerchOrderItem.description_snapshot/source: order fuer neue Position, vor
Katalogaenderung legacy_catalogue fuer bisher angezeigten Alttext. Legacy ist
keine behauptete Originalbestellbezeichnung. Positionspreise bleiben erhalten.

Merch-Bestellbearbeitung verwendet gebundene Positionspreise statt aktuelle
Katalogpreise fuer vorhandene Ausfuehrungen. Mengenanpassung derselben
Ausfuehrung ist keine definitive Preisfestlegung; neue Positionen verwenden
die im Formular gezeigten Preise. Versionsfingerabdruck prueft Bestellung
und Anzeige-Kontext vor Mutation. Nulloperationen schreiben nichts.
Vorhandene Forderungen oder widerspruechliche Altbetraege sperren den einfachen
Aenderungsweg. Historische/inaktive eigene Varianten im getrennten Kontext
anzeigen und erhalten, nicht erhoehen. Fachkorrektur/Rundenmodell separat.

Versionsfingerabdruecke sortieren projizierte Varianten nach ID, unabhaengig
von ORM-Relationsreihenfolge. Farb-/Groessenpaare im JS als JSON-Paar
schluesseln; Trennzeichen in freien Bezeichnungen sind nicht eindeutig.

Merch-Statuswechsel verwenden MerchOrderStatusService: Bestellzeile sperren,
Positionen/Summen und bestehende Forderungen pruefen, Status/Lieferzeitpunkt/
Forderung mit genau einem Commit. create_claim_for_merch_order(commit=False)
ueberlaesst den Commit dem Aufrufer. Wiederholter gleicher Status schreibt nichts,
Rueckschritte brauchen einen gesonderten Korrekturablauf. Kein stiller Altbestand-
Abgleich; bereits gebuchte Zahlungen oder erlassene Posten werden nicht ersetzt.

BillBroStateService erkennt finalen Gesamtbetrag, gespeicherte Rollen-/Einzel-
anteile oder Essensforderungen als Korrekturstand. Direkte RSVP-/BillBro-
Mutationen verwenden before_billbro_finalization nach login_required:
Eventzeile sperren/neu laden, Sichtbarkeit pruefen, bei Historie ohne DML
abbrechen. HTML zeigt Korrekturhinweis, AJAX 409 mit correction_required.
Erstabschluss verwendet dieselbe Historienpruefung. billbro_closed allein
schliesst nur die Eingaberunde, nicht zwingend die finanzielle Abrechnung.
Forderungen entstehen beim atomaren Erstabschluss, nicht nach einem bereits
committeten Zahlwegwechsel. Bereinigung behaelt ihre strengere U2-09-Grenze.

BillBro-Korrektur b1 ist ein eigener Prepare/Confirm-Weg. Vorschau schreibt
nichts und bindet konkrete Eingabe/Akteur/auth_generation/Event/Ausgangsstand
per URLSafeTimedSerializer, Zweck billbro-correction-v3, Ablauf 30 Minuten.
Bestaetigung sperrt Event, betroffene Jahreszeilen und Posten und prueft erneut.
Request-Hash in BillBroCorrection verhindert doppelte Anwendung. Alte Posten
werden vor Ersatz vollstaendig als before_json gesichert; after_json beschreibt
den neuen Stand. Historie und Fachwerte haben einen Commit. Referenzierte oder
bezahlte/erlassene Posten niemals im unbezahlten Weg ersetzen. Kein Backfill.
Manuelle Zahlung/Erlass und private Bestaetigung laden Posten mit Zeilensperre,
damit sie keine gleichzeitig ersetzten Posten aus veraltetem ORM-Stand schreiben.

Rechnungskorrektur b2 bindet auch die Restaurantrechnung im Vorschautoken.
GGLService.project_points berechnet rein aus anwesenden Personen mit Tipp:
absolute Differenz, Null vor allen Abweichungen, durchschnittlicher Rang bei
Gleichstand. rank/points sind Float fuer exakt darstellbare halbe Werte.
Bei Rechnungswechsel werden Differenz/Rang/Punkte mit Abrechnung und Historie
committet. Reine Gesamtbetrag-/Zahlwegkorrektur erhaelt GGL-Werte. Alte
V1-Vorschauen neu vorbereiten. Keine automatische Altdaten-Neuberechnung.

Ess-Typ-Korrektur b3a: konkrete Typen aller bestehenden Anwesenden signieren;
reine hypothetische Verteilung ueber getrennte Datenobjekte, keine ORM-Mutation
in Vorschau. Bestaetigung aktualisiert Typen/Anteile/Posten/Historie atomar.
RSVP/Anwesenheit und GGL bleiben bei reiner Typkorrektur unveraendert. Unbekannte
oder abwesende Zielzeilen ablehnen; V2-Vorschauen neu vorbereiten.


### BillBro-Anwesenheit und Antwort (U2-17b3b)

Participation.teilnahme ist dreistufig (True/False/NULL fuer Zusage/Absage/keine
Antwort); responded_at bleibt die urspruengliche Antwortzeit. Organisations-
markierungen schreiben ausschliesslich billbro_attendance. billbro_attending
ist die gemeinsame ORM-/SQL-Projektion: explizite Anwesenheit, sonst Legacy-
Teilnahme, NULL als False. BillBro-Anteile, Forderungen, GGL und Essenstatistik
verwenden diese Projektion; RSVP-Anzeigen verwenden weiterhin teilnahme.
Rundenschluss/Erstabschluss halten die effektive Anwesenheit explizit fest.
Gespeicherte Schätzungen/Ess-Typen bleiben bei Abwesenheit erhalten; aktive
Anteile und GGL-Werte entfallen. Bereinigungs-Undo respektiert Anwesenheitsdaten.

Korrekturvorschau v4 bindet auch aktuell berechtigte Mitglieder und Anwesenheit.
Neue Anwesende erst bei Bestaetigung mit teilnahme=NULL anlegen; keine Vorschau-
DML. Event-/Forderungs-/GGL-/Anwesenheitswerte und Historie atomar speichern.
Vorherige Vorschautokens werden abgewiesen, bestehende Historien bleiben lesbar.

Bewertungs-Schreibrecht und Bewertungsaufforderungen verwenden ebenfalls
billbro_attending; die bestehende Organisator-Ausnahme bleibt bestehen.
RSVP-Erinnerungen vor dem Event bleiben bei der urspruenglichen Antwort.
Kein automatischer Versand wird durch Anwesenheitskorrekturen ausgeloest.


U2-17c0 erweitert den Vorschauvertrag auf v5: privater Ausgangszahlweg benoetigt
private_unpaid_confirmed=yes und getrimmten Klaerungsvermerk (1..1000 Zeichen).
Signiertes Payload ist allein massgeblich beim Bestaetigen; nachtraegliche
unsignierte Formularwerte ersetzen die Erklaerung nicht. History.after_json
haelt private_unpaid_clarification fest. Bestehende Zahlungs-/Buchungs-/Jahres-
grenzen gelten unveraendert; Erklaerung ist kein Zahlungsnachweis.


U2-17c1a: BillBroDraftService trennt bezahlte Vereinsentwuerfe vom wirksamen
Abschluss. Signierte 30-Minuten-Vorschau bindet Zugang, Event, Vorschlag,
Forderungen, Buchungen, Zuordnungen und offene Entwurfs-IDs. Speichern prueft
den Stand unter Event-/Jahres-/Forderungssperren; dieselbe Vorschau ist
wiederholbar. Anzeige wird rein aus demselben geprueften Snapshot berechnet.
Neuer Entwurf markiert vorherigen als superseded; Rueckzug mit Grund als
withdrawn. Beide erhalten alle Finanzdaten und Entwurfshistorie.
Organisation schreibt, accounting_read mit Eventzugriff liest. Geschlossenes
Jahr erlaubt nur Vorbereitung, keine Wiedereroeffnung oder Finanzfreigabe.
Eventloeschung schuetzt Entwuerfe und explizite Anwesenheit auch bei False.
PostgreSQL-Parallelitaet bleibt separat nachzuweisen.


U2-17c1b1: MemberClaim.paid_rappen bleibt Bruttoeingang. refunded_rappen
summiert aktive ClaimRefundPayment-Zuordnungen frisch aus der Datenbank;
net_paid_rappen = Brutto minus Rueckfluss. open_rappen und refund_due_rappen
sind die positiven Gegenrichtungen gegen expected_rappen. sync_payment_status
verwendet dieselbe Bilanz; Null-Soll ohne Restschuld ist beglichen.
Ruecknahme erhaelt alle Links, schreibt Status erst nach Flush der Ruecknahme
fort und sperrt Eingangsruecknahme bei aktiver Forderungsrueckzahlung. Keine
Verrechnung mit dem separaten Eingangsueberschussmodell BankRefundConfirmation.
Entwurfsvorschau v2 bindet Rueckzahlungslinks/-zuordnungen und zeigt brutto,
Rueckfluss, netto. Alte v1-Vorschauen neu vorbereiten; gespeicherter Verlauf
bleibt lesbar, geaenderter Ausgangsstand erfordert neuen Entwurf.


U2-17c1b2: BillBroFinanceService verwendet eigene signierte 30-Minuten-Vorschau
fuer accounting_write plus Eventzugriff; Organisationsrecht allein reicht
nicht. Entwurfsinhalt/-status und Ausgangszustand vor Mutation erneut pruefen.
apply_event teilt Anwesenheit/Ess-Typ/GGL/Anteile mit dem unbezahlten Weg;
Finanzfreigabe erhaelt jedoch bestehende Claims und setzt nur Soll/Status,
auch Soll 0 bei Abwesenheit. Neue Claims nur fuer neue Schuldner. Ein Commit
fuer Event/Claims/Historie/Entwurf, keine Bankmutation. Rueckgabe mit Grund
verwendet withdrawn und dokumentiert Finanzakteur/Zeit.
ClaimPaymentEvidence fordert passende aktive Eingangszuordnungen fuer den
Bruttostand; ungeklaerte Altwerte sperren Freigabe. ClaimRefundService bindet
aktuelle Finanzkorrektur, Claim und Bankversion; positiver Betrag bis Bankrest
und Rueckzahlungsbedarf, aktives 6710, Ausgang nicht vor aktiven Eingaengen,
nur Ausgangsjahr offen. Ursprungsjahr bleibt bei Folgejahresausgang geschlossen.
Eigene Zahlungsansicht filtert serverseitig auf Mitglied; Organisation/Finanz
sieht Eventposten, Bankarbeitsplatzlinks nur mit accounting_read. Eventzugriff
bleibt Voraussetzung. Keine automatische Ueberweisung oder Benachrichtigung.

U3-01/B02: PrivateReminderService bindet Anzeigeaktionen an Mitglied,
Zugangsgeneration, Claim, Betrag, Empfaenger, Ziel und monotone Version (30 min).
Unter Claim-Sperre erneut pruefen; unmittelbare Wiederholung ohne Mutation,
veraltete/ABA-Formulare ablehnen. Nur eigene Praeferenzfelder schreiben.
Korrektur kopiert Ausblenden nur bei gleichem Betrag/Empfaenger; ansonsten
zuruecksetzen und Aenderung markieren. Legacy-Zahlungswerte unveraendert lassen.
Vereins-Postenansichten filtern creditor_member_id IS NULL. Private Bestaetigung
liefert HTTP 410; auch manuelles Begleichen privater Posten ist gesperrt.

### Optionale Bewertungskategorien (U3-03d1/F8)

EventRating.mean_rating ist das ungerundete Mittel vorhandener Kategorien;
average_rating bleibt die gerundete persoenliche Anzeige. Aggregationen ueber
RatingSummaryService verwenden mean_rating, jede Bewertung mit gleichem Gewicht.
Kategorie-NULL ist fehlend, kein Nullsternwert; summary liefert None bei leerem
Nenner und category_counts getrennt von count. Oeffentliche/interne Restaurant-
und Eventaggregate teilen diese Logik. Bestehende Filter bleiben unveraendert;
Formularfreigabe folgt d2. Downgrade bei NULL ohne erfundene Ersatzwerte sperren.

U3-03d2 schaltet optionale Formulare frei: Optional vor NumberRange fuer
Getraenke/Service, leer/fehlend/Whitespace → None. Nichtleere ungueltige Werte
weiter als Fehler behandeln. Makro bietet Nicht bewertet auch bei vorhandenem
Zahlenwert immer als Reset an; required ausschliesslich am Essenfeld. Counts
je Kategorie sichtbar, oeffentliche Disclosure nur mit Aggregaten. D1-Migration
vor jedem spaeteren Rollout Voraussetzung; keine Live-Migration hier.

### G1-Ausgleichsentwuerfe und Finanz-Klaerung (c2a–b)

BillBroCorrectionDraft.workflow trennt club_amount von creditor_change.
Alle Listings, Ersetzungen, Rueckzuege und Freigabeeinstiege nach Workflow
filtern. G1 darf nicht als bestehende Vereinskorrektur finanziell freigegeben werden.
reviewed ist nur fuer creditor_change erlaubt. Seit c2c darf auch dieser Workflow
ueber seinen eigenen Aktivierungsservice applied werden; review allein ist
ausdruecklich noch keine Aktivierung.
Review-Akteur/Zeit/Vermerk/Hash separat erhalten, auch nach Ersetzung.

Ausgleich je Person: leer bleibt unbekannt; bekannte Anrechnung inklusive 0
braucht ausdrueckliche Klaerung und Vermerk. Keine privaten Eingangszaehler
fortschreiben. Vereins-Brutto/Rueckfluss/Netto mit ClaimPaymentEvidence pruefen;
Legacy-Privatwerte nie als Beleg verwenden. MoneyService.parse_nonnegative_rappen
verwendet denselben exakten/endlich begrenzten CHF-Vertrag wie positive Betraege,
mit explizitem Nullwert. Ziel, tatsaechliche Restaurantzahlung und interner
Empfaengerausgleich sind getrennte Angaben, Eigenanteil bleibt sichtbar.

Neue Vorschau/Speichern/Review bindet Akteur/Zugangsversion/Event/Snapshot und
aktuellen Entwurfsstand. Reviewwiederholung anhand review_hash idempotent,
Akteur und Finanzrecht zuerst pruefen. Commit-/ORM-Fehler vollstaendig rueckrollen;
unveraenderte signierte Vorschau im Fehlerfall ueber retry_preview wieder
anzeigen, ohne Textdaten in Session/URL abzulegen. Bei Stalezustand neu vorbereiten.


### G1-Erstaktivierung und Auslagenabgleich (c2c)

Ersetzte Forderungen behalten ID, nominales Soll, Brutto und ursprünglichen Status;
`is_current` steuert alle aktiven Listen, Erinnerungen und Bankzuordnungen.
`settlement_credit_rappen` mindert den Rest, niemals als neuer Bankeingang buchen.
`retained_rappen` ist ausschliesslich der bestätigte behaltene Teil eines belegten
alten Vereinsnettoeingangs; übriges Netto bleibt auf der alten Forderung erstattbar.
Neue Forderungen verweisen mit source_correction_id auf die Aktivierung; zusätzliche
Restaurant-Ausgleichsforderung hat billbro_component=settlement, getrennt vom Anteil.

Aktivierung signiert Akteur/Zugangsversion/Event/Entwurf/Snapshot und Finanzzuordnung;
vor Schreiben alles unter Event-/Jahres-/Claim-Sperren neu lesen. Derselbe Token
wiederholbar, andere Vorschau nach Anwendung stale. Rollback vollständig, unveränderte
signierte Vorschau und Eingaben nach ORM-/Commitfehler wieder anzeigen. Ersetzung, Korrektur und automatischer Reset sind bei aktiver G1-Aktivierung
oder offenen Gegenposten gesperrt; Rücknahme und erneute Vorbereitung folgen c2d.

BillBroSettlementObligation ist keine Buchung; nur echte OUT-Zuordnung auf 6100
mit BillBroSettlementPayment mindert die Verpflichtung. Rest/Version/Jahr/Datum,
Berechtigung und vorhandene Zahlungsevidenz prüfen. Zurückgenommene Zuordnungen
bleiben historisch und öffnen den Rest erneut. G1-Quellbelege und behaltene alte
Eingänge sind gegen gewöhnliche Rücknahme gesperrt. Alte Mitgliederrückzahlungen
bleiben getrennt auf 6710. Keine automatischen Überweisungen oder Nachrichten.


### G1-Rücknahme und Folgewechsel (c2d)

BillBroCreditorReversal verknüpft Aktivierungs-/Rücknahmehistorie eindeutig und
schützt ihren Downgrade nach Verwendung. Original-Review/applied-Status bleibt
historisch; aktuelle Wirkung aus der Rücknahmeverknüpfung ableiten, nicht allein
aus dem Draftstatus. BillBroCreditorLifecycle ist gemeinsame Quelle für aktive
Aktivierungen, offene Gegenposten und Struktur-/Bankrücknahmegrenzen.

Rücknahme reaktiviert Originalanteile und archiviert neue Anteil-/Restaurant-
Ausgleichsclaims, jeweils mit vorhandenen IDs. Brutto und reale Rückflüsse bleiben.
Alte behaltene Vereinsanteile freigeben; bei privaten Originalanteilen Anrechnung
neu mit Vermerk/Bestätigung erfassen. Privaten Legacycounter nie interpretieren.
Private Erinnerung bei geändertem Rest/Empfänger wieder anzeigen, auch wenn das
nominale Soll gleich bleibt. Neue Erinnerungstokens brauchen monotone Version.

Zurückgenommene Auslagen haben offenen Rest 0; nominales Soll und ausgezahltes Ist
bleiben sichtbar. Für tatsächlich ausgezahltes Ist einen getrennten SONSTIGES-
Claim auf 3620 an den Empfänger erzeugen. Archivierte neue Vereinseingänge bleiben
auf 6710 zurückzuzahlen. Kein gegenseitiges Aufrechnen oder automatischer Transfer.
Alle Gegenposten müssen durch echte Bankbewegungen erledigt sein, bevor ein weiterer
G1-Entwurf möglich wird. Ursprüngliche Anteilforderungen dürfen offen bleiben.

Strukturkorrektur verlangt offene betroffene Jahre; neue Gegenbewegung nur offenes
Zahlungsjahr (G3). G1-Quell-/Kompensationsschutz bei Bankrücknahme nach Jahreslocks
neu lesen. Zurückgenommene G1-Quellen sind nach normalen Regeln wieder korrigierbar;
Auszahlungen als Grundlage einer Rückforderung bleiben geschützt. Snapshot bindet
alle Event-Claims, Jahres-/Bank-/Auslagen-/Rücknahme-/Draftstände und Klärung je
Beteiligtem. Rechte vor Idempotenz; Event/Jahre/Claims/Auslagen sperren; Fehler mit
vollständigem Rollback und erhaltenem Originaltoken/Formwerten beantworten.


### Merch-v2-Runden (U2-18a)

Zielbasis c90082e wiederverwenden; Legacy-Modelle bleiben unter ihren bestehenden
Python-Imports und *_legacy-Tabellen les-/bearbeitbar, bis der Cutover beauftragt ist.
Neue Rundenbestellungen verwenden MerchOrderV2/MerchOrderItemV2 und kanonische
v2-Tabellen. Kein v2-Claim über das Legacy-FK merch_order_id; stattdessen eindeutiges
merch_v2_order_id, ClaimType.MERCH, Einnahme über vorhandenes 3400-Bankjournal.
Bank-/Jahresregeln und echte Teilzahlungen bleiben im Accounting-Service.

Während OPEN genau eine verbindliche Bestellung pro Member/Runde; Änderungen und
eigener Rückzug mit Historie, erneute Einreichung ohne neuen Zuschuss. Sperren vor
effektiven Preisen. Endpreis je Ausführung = tatsächlicher Einkaufspreis, keine
freie Marge. Zuschuss einmal pro Member/Runde = min(festgelegter Betrag, Warenwert).
Nullwarenwert/Nullanteil zulässig, dann keinen künstlichen Nullclaim erzeugen.
Gesamt/Warenwert, geschuldeter Anteil, Zuschuss und echter Zahlungseingang getrennt.

Formtoken bindet Akteur/Zugang/Runde/Aktion/Version und Nonce (30 Minuten). Eigene
Bestellung serverseitig auf actor.id begrenzen; fremdes member_id hat keine Wirkung.
Aktionshistorie bindet Eingabepayload an Requesthash: gleicher Request idempotent,
andere Eingaben mit altem Nachweis ablehnen. Staleversion verlangt erneute Prüfung;
Formwerte erhalten. Nach Datenbankfehler Originaltoken erneut anzeigen, solange sein
Stand noch gilt oder der Request schon protokolliert ist. Finanzpreisvorschau bindet
den vollständigen Runden-/Katalog-/Bestell-/Claim-/Jahresstand und konkrete Preise.
Ein Commit für Preise, Claims, Status und Historie. Neue Claims bezahlt=0, niemals
manuelles v2-PAID als Bankbeweis. Nach Festschreiben keine einfache Preis-/Status-
rücknahme; Gegenposten/Lieferausnahmen separat mit Belegen abarbeiten.

DRAFT nur Merch-Verwaltung und Finanz-Leserecht; aktive Mitglieder sehen geöffnete
Runden und eigene Bestellbeträge. Nur merch_manage (inkl. bestehender Delegation)
verwaltet Katalog/Runde/Preise, accounting_read allein darf nicht festschreiben.
Rundentitel bei v2-Forderungen im Dashboard/Bankarbeitsplatz anzeigen, damit gleiche
Merchbeträge aus mehreren Runden bzw. Legacy nicht verwechselt werden.


### Merch-Rechnungen, Gutschriften und Bankabgleich (U2-18b)

Vorhandenes MerchRoundSupplierInvoice um finanzielle Klassifikation erweitern;
Originalbeleg ohne Beträge bleibt unklassifiziert. Konkrete MerchInvoiceLine bindet
Menge einer definitiven Bestellposition desselben Lieferanten. Keine doppelten
Rechnungsmengen oder automatische Altbelegklassifikation. Rechnungssumme folgt
gebundenen Warenpreisen; Nebenkosten-/Preisabweichungen nicht still zuordnen.

Zuschuss einmal pro Member/Runde auf verbleibende Positionswerte verteilen:
grösster Rest, Gleichstand Positions-ID. Auf mehrere Rechnungen verteilte Mengen
kumulativ rappengetreu, unberechnete Mengen behalten ihren Anteil. Originalmenge,
Ausführungspreis und Rechnungsbrutto unverändert; cancelled_quantity ist separat.
Kommerzielle Lieferanten-Gutschrift mit echter Zustimmung und Finanzfreigabe senkt
aktuellen Warenwert, Zuschuss und Claimsoll, ohne bezahlte Bruttowerte zu ändern.
Sie erzeugt keine Bankbuchung und öffnet keine geschlossenen Zahlungsjahre.

6650/6660-Aufteilung ist Teil derselben realen Ausgangsbewegung. Pro unveränderter
Finanzrevision kumulativ ganzzahlig aufteilen, keine Null-/Negativbuchungen; historische
Zuordnungen erhalten. Explizite Rechnungsposition verwendet eigene Anteile, nicht
Rechnungsdurchschnitt; differenzierte und undifferenzierte aktive Ausgänge nicht
ungeprüft mischen. Nach Gutschrift neue Zahlungen mit neuer Budgetbasis. Aktuelle
Nettosicht und historische Bruttokonten können deshalb abweichen, sichtbar erklären.

Lieferantenrückfluss 3620 und Mitgliederrückzahlung 6710 jeweils unabhängig nur durch
echte Bankbewegung vermindern. Teilbeträge bis Bankrest und zugehörigem Restposten,
nur offenes Zahlungsjahr. Ungenutzten Zuschuss nie auszahlen. Merkbare Ein-/Ausgänge,
Versionen, Buchungskern, Person, Rechnung und Aktionshistorie prüfen. Bankrücknahme
unter Jahr/Runde/Rechnung/Claim-Sperren validiert Quelle und darf keinen negativen
Lieferanten-Nettoausgang unter verbleibenden Rückflüssen erzeugen. V2-Claims weder
manuell als bezahlt markieren noch ohne Bankevidenz fortschreiben.

Finanzsignatur bindet Akteur/Zugang, Runde/Quelle/Position, kompletten Finanzsnapshot
und Bankbewegung/-version. Rechte vor Idempotenz; anderer Betrag mit altem Request
ablehnen. Ein Commit für Teilausgaben, Links, Claims und Historie. ORM-/Commitfehler
vollständig rückrollen und gültigen Originalnachweis/Eingaben erneut anzeigen.
Merch-Verwaltung oder Finanz-Schreibrecht darf Rechnungen zuordnen; Gutschrift und
Bankabgleich ausschliesslich accounting_write. Finanzleserecht liest, aber mutiert
nicht. Normale Mitglieder sehen keine fremden Finanzansichten oder Banklinks.


### Merch-Warenjournal (U2-18c1)

Nur merch_manage erfasst tatsächliche Mengenbewegungen nach definitiver Bestellung.
Originalmenge/Preis, Zahlung und physische Menge getrennt bewahren. Journal append-only
mit gegenbuchender void-Zeile für Erfassungsfehler, tatsächliche Retouren separat.
0 <= übergeben <= erhalten <= Original minus Storno. Gutschrift darf erhaltenen
Bestand nicht unterschreiten: zuerst nötige Mitglieder-/Lieferantenretoure erfassen.
Physische Mutation unter Rundensperre mit vollständigem Finanz-/Mengenfingerabdruck,
Akteur/Zugang, Zeitgrenze und Idempotenz. Kein finanzieller Zwischencommit; ein Commit
für Bewegung, Rundenversion und Audit. Änderung und Gegenkorrektur invalidieren
alte Finanznachweise. Fehler halten gültigen Originaltoken/Rohwerte ohne Session
oder URL vor. Beide Warenrichtungen dürfen nicht aus Zahlungsflags abgeleitet werden.
Aktuelle Erfüllung separat aus vollständiger Übergabe und belegtem ausgeglichenem
Claim-Netto; Bankrücknahme wirkt sofort in der Anzeige. Kein vorzeitiger Rundenschluss.

### Merch-Ersatzzustimmung und Rundenschluss (U2-18c2)

MerchReplacement enthält unveränderlichen Angebotsinhalt und Basis-Hash sowie
monotone Übergangsversion/History-IDs. offered -> accepted/declined, accepted -> managed,
managed -> applied; offene Zustände können durch Verwaltung mit Grund withdrawn werden.
Nur betroffenes aktives Mitglied stimmt zu, auch Admin nicht stellvertretend. Verwaltung
bestätigt reale Lieferantenklärung mit Datum/Vermerk; nur accounting_write übernimmt
finanziell. Jede Aktion bindet Zugang/Runde/Art/Snapshot/Version/Nonce für 30 Minuten.
Veränderte Ware, Zahlungen oder Katalogdaten verlangen neues Angebot und neue Zustimmung;
Rückzug bleibt bei veraltetem Angebot möglich. Keine parallelen offenen Rundenangebote.
Komplette Zustimmungsübergangskette prüfen, nicht nur zuletzt gespeicherten Status.

Ersatzübernahme storniert die vereinbarte Original-Rechnungsmenge und ergänzt eine
neue Bestellposition zum zugestimmten Stückpreis in einem Commit. Originalpreis und
Originalmenge bleiben, stornierte Menge separat. Alte Bank-/Claim-IDs erhalten; kein
zwischenzeitlicher Rückzahlungsnachweis aus dem technischen Storno. Einmaliger Zuschuss
auf gesamte Restbestellung, erforderlichen neuen Claim bei vorherigem Nullanteil anlegen.
Für JSON-Historie neue Dicts zuweisen: nach Flush kein in-place-Mutieren derselben
Payloadreferenz, da SQLAlchemy dies nicht zuverlässig als Änderung erkennt.

MerchLifecycleService.sync läuft nur im Schreibvorgang, nach gefüllter neuer Aktions-
historie. Abschluss braucht vollständige Rechnungsmengen, Übergaben und belegten
Nettoausgleich aller Mitglieder/Lieferanten, keine offenen Ersatz-/Erstattungsfälle.
Spätere Retouren/Korrekturen bleiben Verwaltung vorbehalten und führen nur zu
ORDERED_AT_SUPPLIER/DELIVERED zurück, nie zu OPEN. Erster closed_at bleibt historisch,
round_complete/round_followup zeichnen Übergänge auf. Ein Commit mit dem Auslöser;
Fehler im Abschluss rollen auch Cash-/Warenmutation zurück. Datei nicht verpflichtend.
SQLite-Batchänderung der Positions-Unique-Constraint benötigt vor Transaktionsbeginn
ausgeschaltete FK-Erzwingung und anschliessenden foreign_key_check; PostgreSQL ändert
Constraint ohne Tabellenkopie. Keine lokale oder produktive Datenbank hier migriert.

U2-18d: Gesamtausfall eines Lieferanten braucht vollständige Rechnungszuordnung,
wirkliche Retouren über sämtliche betroffenen Rechnungen zusammen und keine offenen
Ersatzangebote. Nur accounting_write darf echte Lieferantenzustimmung bestätigen.
Parent supplier_failure plus eigene credit-Aktion/Beleg je Rechnung atomar sichern;
gemeinsame finale Budgets und unabhängige Refundreste, keine Rechnung zwischencommitten.
Originaltoken nach Speicherfehler wiederverwendbar, aktuelles Recht vor Replay.

### Vorhandene Merch-Lieferantenbelege (U2-18e)

invoice_projection teilt Header-, Lieferanten-, Restmengen- und exakte Zuschussregeln
zwischen Neuanlage/Klassifikation. pending_invoice liefert reine hypothetische Zeilen,
keine ORM-Beziehung oder Schreiboperation in der Vorschau. Bekannte Lieferanten-/
Referenz-/Datumswerte erhalten, Rechnungsreferenzen innerhalb Runde/Lieferant eindeutig.

Klassifikation nur bei sämtlich NULLen Finanzfeldern und ohne Positions-, Gutschrift-,
Bank- oder frühere Zuordnungshistorie. Finanzielle Nullwerte sind bereits Nutzung.
Vorschau bindet Zugang/Generation/Runde/Beleg/Snapshot/konkrete Eingaben für 30 Minuten;
Bestätigung ignoriert unsignierte Betrag-/Mengenüberschreibungen. Rechte vor Replay.
Runde -> Rechnungen -> Claims sperren, aktuelles Original erneut prüfen, ein Commit
mit Positionen, Version und invoice_classify-Historie sowie Abschlussableitung.
Rollback erhält unveränderte Originalvorschau und Rohwerte. Keine Bank-/Claimmutation.

Finanzielle Belegklassifikation gewährt keine Dateirechte: in Auswahl/Vorschau nur
finanzielle Beleg-ID, keine geschützten Dateinamen/Drive-IDs oder signierten Client-
Snapshots mit solchen Metadaten. Dateizugriff verbleibt im vorhandenen Dokumentbereich.

### Hauptbereichsnavigation (U4-01 / A-002)

Keine eigenen request.endpoint-Prefix-Bedingungen je Navigationsfläche. Reihenfolge,
Linkziele und Aufgabenbereiche zentral in NavigationService; genaue Endpunktausnahmen
vor Blueprint-Regel. Events umfasst BillBro/Bewertungen und admin.create_event;
Verein umfasst Dokumente, Buchhaltung und Merch-Runden. Kontoseiten und Authwege
bewusst ohne aktiven Hauptbereich, unbekannte Endpunkte ebenfalls. Neue Blueprints
brauchen eine ausdrückliche Politik; registrierte Blueprints im Regressionstest erfassen.

Sidebar und Bottom-Nav teilen _primary_nav_links.html mit bestehenden Klassen/Icons.
Aktiver Link aria-current=page beim tatsächlichen Einstieg, location auf Unterseiten;
keine URL-/next-/Queryheuristik und keine Berechtigungsableitung aus Navigation.
Öffentlich/anonym keine App-Navigation. Keine Kontextmutation oder Datenbankabfrage
im Navigationsservice; Aufrufer darf das konstante Modell nicht verändern.

### Tab-URL und Verlauf (U4-02 / A-003)

Standardtabs verbinden Links/Panels über explizite data-tab-Schlüssel und erhalten
data-default-tab unabhängig von der aktuellen Auswahl. Keine Positionspaarung;
Legacy-supplier-Panel ohne Link bleibt serverseitig. Server normalisiert unbekannte/
leere Tabwerte, Events ohne heutigen Anlass auch tab=heute auf echten Standard.
Initiale gebundene Fehlerformulare nicht anhand der Request-URL überschreiben.

Clientwechsel nur bei gleichem Origin/Pfad/Nicht-Tab-Querykontext und ohne forceNavigation,
Modifier, Download oder anderes Fensterziel. Vor erfolgreichem history.pushState
keine UI-Mutation; vorhandenen history.state erhalten. popstate ohne neue Historie,
Fokusübertragung oder Dokument-Scrolling; fehlende/unbekannte Tabs auf echten Standard.
Veränderter Kontext und sensible forceNavigation-Ziele verlangen Serverprüfung.
Reine Serverleisten Events/GGL bleiben nativ, Hamburg-Tagesauswahl bleibt lokal ohne URL.

Abhängige Links/GET-Filter ausserhalb des Widgets nur explizit über
`data-tab-context-for="<eindeutige Widget-ID>"` binden (A-015). Aktivierung inklusive
servergewählter Fehleransicht und History synchronisiert nur markierte gleich-
ursprüngliche HTTP(S)-Links und versteckte `tab`-Felder in GET-Formularen.
Zielpfad/übrige Querywerte/Fragment erhalten; POST-Identitäten, Jahresauswahl und
feste Filter einzelner Panels bleiben unabhängig. Reine Serverleisten nicht binden.

### Tab-Semantik/Tastatur (U4-03 / A-004)

Events-/GGL- und Legacy-Merch-Verwaltungsleisten sind echte Seitennavigation mit
aria-current: deren Daten werden je Zielserverseite geladen. Keine tablist/tab-Rollen
oder Pfeiltastenübernahme bei diesen Links. Lokale Widgets haben beschriftete tablist,
eindeutige IDs, reziproke aria-controls/aria-labelledby und serverseitiges hidden auf
inaktiven Panels; Standardlinks bleiben ohne JS nativ erreichbar. Roving tabindex
und gemeinsame manuelle Tastaturaktivierung erst nach gültiger JS-Initialisierung.

Pfeile/Home/End verändern nur Fokus und Tab-Einstieg; Enter/Leertaste nutzt denselben
Klick-/History- oder forceNavigation-Weg, einmal pro Tastendruck. Modifier/ungeeignete
Tasten nativ, deaktivierte Ziele überspringen, bei horizontalen Leisten Auf/Ab nicht
abfangen. History übernimmt keinen Fokus. Beim Verlassen der Liste den aktiven Tab
als Tab-Einstieg setzen. Hamburg nutzt dieselbe Logik lokal ohne URL-Verlauf; eigenen
doppelten Klickcontroller nicht beibehalten. Bestehende IDs/Anker und Formwerte erhalten.

Standalone-Hamburg lädt tabs.js separat; update_pwa_version.py führt deshalb auch
seine versionierten Script-URLs nach. Bestehendes Zeit-/Zugriffsgate unverändert,
kein implizites Wiederöffnen der abgelaufenen Reiseansicht.

### Native Filter-/Bearbeitungs-Disclosures (U4-04 / A-005)

Gemeinsames static/js/v2/disclosures.js steuert ausschliesslich native
details[data-disclosure-key]. Bestehende sessionStorage-Keys/1-0-Werte erhalten;
Standard aus ursprünglichem open-Markup, Lese-/Schreib-/Getterfehler abgefangen.
Auf gescheitertes Lesen bei bfcache-Rückkehr den aktuellen Zustand behalten.
Nur explizite data-disclosure-close auf GET-Filterformular oder Reset-/Aktionslink
schliesst; POST, abgebrochene Ereignisse, Modifier, Download/andere Fenster bleiben
unberührt. Kein preventDefault, keine Speicherung von Filter-/Formularwerten.

window.GourmenDisclosures.init(root) initialisiert Details und Nachkommen einmalig,
ohne bestehende Interaktion zurückzusetzen. Aktionen delegiert mit nächstem
verwaltetem Details als Owner; AJAX-Mounts rufen init nach DOM-Einfügung explizit auf.
Persisted pageshow gleicht gespeicherte Zustände ab; kein globaler DOM-Observer.
Nicht markierte Details bleiben nativ ohne zusätzliche Listener oder Storage.

### Gemeinsame dekorative Lucide-Icons (U4-05 / A-006)

Templates importieren lucide_icon ausschliesslich aus partials/_lucide_icon.html.
Keine lokalen Makrokopien. Signatur symbol_id, icon_class='icon'; zweites Argument
positions- oder keywordgebunden. Bestehende CSS-Klassen und Sprite-ID erhalten.
SVG bleibt aria-hidden=true; sichtbare Texte/ARIA-Namen am umgebenden Bedienelement
beibehalten. Das Makro ist keine API für alleinstehende benannte SVG-Grafiken.
Keine safe-Filter für Parameter, keine Inline-Styles/zusätzlichen Icon-Varianten.
Auch fachliche Wrapper wie event_type_icon verwenden den Import.

### Offline-Assetprüfung (U4-06 / A-008)

Nach Änderungen am Asset-Workflow bzw. auslieferungsrelevanten statischen Quellen
python scripts/check_assets.py ausführen. Standardbibliothek, kein Appimport,
Build oder Reparieren; Exit 1 bei Inkonsistenz. Tatsächliche Hashbytes und kanonisch identische
Quellkopie verlangen (Textvertrag U4-07 unten), keine Ausnahme für falsche Zielbytes. CSS-Kaskade/Freshness über vorhandenen
build_css.build(css_root) prüfen; optionaler Pfad ermöglicht isolierte Prüfungen
ohne Änderung der Builderglobals. Konkrete statische Referenzen prüfen, dynamische
Jinja-/JS-URLs nicht als vollständig abgedeckt behaupten. Alte Fingerprints nicht
automatisch löschen; eine Hashkorrektur verlangt nachvollziehbare Bytegleichheit
und synchronisierte Manifest-/Auslieferungsverweise.

### Kanonische Text-Fingerprints (U4-07 / A-008)

scripts/asset_bytes.py definiert die begrenzte Textgruppe .css/.js/.html/.svg
(case-insensitiv): nur CRLF-Bytepaare zu LF ersetzen. Einzelnes CR, BOM, sonstige
Bytes/Whitespace/Schlussnewline unverändert; alle übrigen Suffixe bytegetreu.
Fingerprinter hasht und schreibt denselben einmal gelesenen kanonischen Snapshot.
Quellen bleiben unverändert, Manifest fremder Builder und alte Kopien erhalten.
Prüfer normalisiert nur die Vergleichsquelle; Hashkopien selbst müssen kanonisch
sein und den tatsächlichen Bytehash tragen. Ungültiges Manifest vor Kopieschreiben
ablehnen. Keine universelle Textdekodierung oder stille Ausnahme für CRLF-Zielkopien.

### Gemeinsamer Asset-Build (U4-08)

Standardworkflow python scripts/build_assets.py [--version X.Y.Z], optional --root.
Staging nur aus static/Templates, bestehende Builder/Versionshelfer/Fingerprinter
wiederverwenden. Konkrete Referenzen ergeben deterministisch topologisch sortierte
Abhängigkeiten, Inhalte vor ihrem Hash aktualisieren. Zyklen und neue referenztragende
CSS-Bundlequellen ablehnen statt Wiederholungsschleifen zu erraten. Bestehende
unversionierte URLs und Query-/Fragmentteile erhalten. Kein automatischer
Versionsbump, Pruning oder Veröffentlichung. Erst nach erfolgreichem Assetcheck
geänderte Outputs übernehmen, Inputs vorher erneut auf Änderungen vergleichen.
Validierungsfehler unverändert, Kopierfehler bei Übernahme können Teilstand
hinterlassen; keine Dateisystemtransaktion oder durchgehende Sperre zusichern.

### Desktop-Shellbreite (A-014)

Sidebar und Desktop-Inhaltsabzug verwenden gemeinsam --sidebar-width. Ab 1024px
reserviert nur body[data-authenticated=true] ohne data-layout=public den Platz:
main-content width:calc(100% - var(--sidebar-width)) und gleicher linker Abstand.
Prozentbasis des Body-Inhalts statt 100vw erhält Platz für Scrollbars/Safe Areas.
Anonyme/Public-Seiten bleiben zentriert; mobile Navigation und Maximalbreite bleiben
bestehen. overflow-x:clip ersetzt keine korrekte Shellgeometrie.

### Public-Drawer am Desktopbreakpoint (A-100)

Visuelles Ausblenden eines nativen modalen Dialogs beendet dessen Modalität nicht.
public-drawer.js beobachtet deshalb denselben Desktopbreakpoint wie CSS (1024px),
schliesst den offenen Dialog und synchronisiert aria-expanded. Fokus mobil zum
sichtbaren Trigger, nach Desktopwechsel zum sichtbaren aktiven/ersten Desktoplink.
Geschlossener Resize verschiebt keinen Fokus und öffnet nicht automatisch wieder.
Verspätete close-Events lesen den aktuellen open-Zustand statt neuerliche Öffnung
als geschlossen zu markieren; native Navigationslinks bleiben unverändert.

### Angewendetes Theme und Startpräferenz (A-098)

ThemeManager.getTheme liefert die bestehende Startpräferenz (gültig gespeichert,
sonst hell). getCurrentTheme liest dagegen den gültigen angewendeten data-theme-
Zustand, mit Startpräferenz als Fallback. Toggle/Schalter verwenden diesen wirksamen
Zustand; Systemwechsel und resetToSystem dürfen keine abweichende Schalteranzeige
oder erneutes Setzen desselben Themes beim nächsten Klick bewirken.

### Sichtbare Feldlabels und Merch-Zeilen (A-017)

WTForms-Labels bei überschriebenen Input-/Select-IDs mit demselben expliziten
for-Ziel rendern. Bestehende JS-IDs erhalten. Aktive Merchformulare und dynamische
Zeilen nutzen merch-<color|size|quantity>-<Artikel-ID>-<Zeilenindex> mit sichtbarem
Label-for. Bei entfernbaren Zeilen neue Indizes aus maximalem vorhandenem Index
statt Anzahl ableiten; Artikel-/Zeilenzuordnung bleibt eindeutig. POST-Namen und
vorgefüllte Auswahl-/Preiswerte dafür nicht ändern.

### Gemeinsame Feldfehler (A-018a)

`partials/_form_macros.html`: field_input(field, describedby='', **kwargs) verwendet
das vorhandene WTForms-Widget und ergänzt bei Fehler aria-invalid=true sowie
<echte ID>-error in aria-describedby. Bestehende Render-/Aufrufer-/Hilfereferenzen
kombinieren, eindeutige IDs gross-/kleinschreibungssensitiv erhalten. field_errors
rendert passende ID; bei eigener Input-ID dieselbe als input_id übergeben. Beispiele:
field_input(form.name) plus field_errors(form.name), bzw.
field_input(form.name, id='custom') plus field_errors(form.name, input_id='custom').
Gültige Felder ohne verwaiste Fehlerreferenz, Prefixe und Escaping bei WTForms/Jinja.

Gebundene Fehlerantworten dürfen nicht durch Redirect oder gespeicherten
Disclosurezustand verborgen werden. Kontoformular: Fehlerantwort offen ohne
Persistenzkey, normaler GET mit bestehendem Key. Buchungsformular zeigt den ersten
fehlerhaften Schritt serverseitig und initialisiert JS aus demselben Zustand.
Keine automatische Fokusübernahme oder neue Berechtigung aus UI-Zustand ableiten.

### Profil-/Eventfeldfehler (A-018b)

Profil-/Sensitive-Formulare verwenden den gemeinsamen field_input/field_errors-
Vertrag mit unveränderten WTForms-Prefixen und active_tab-Identität. Custom-IDs
von Event-Selects auch an field_errors(input_id=...) übergeben. Hinweise über
aria-describedby referenzieren; bei fehlerhaften hidden-Places-Daten das sichtbare
Restaurantfeld mit der vorhandenen alert-Liste als Korrektureinstieg verbinden.
Step-Up-/Speicher-/Validierungspolitik dafür nicht ändern.

### Gemeinsame Seitennavigation (A-122)

Vorhandene landing-pagination-/Statusregeln liegen in v2/components.css im
main-v2-Bundle; öffentliche und interne Consumer verwenden dieselben Klassen.
Kein ausschliesslich öffentliches Stylesheet als Voraussetzung für interne
Archivnavigation. Native Link-/Query-/Filter-/Fragmentverträge dabei erhalten.

### Legacy-Merch-Gruppierung (A-056)

Im Bestellungen-Tab von admin.merch gruppiert sort=member/article denselben
explizit gefilterten Bestand. Fehlender/ungültiger Status bedeutet alle Status,
auch zusammen mit Mitglied-ID/Textsuche; kein implizites BESTELLT bei Gruppierung.
Der separate Lieferanten-Tab bleibt ausdrücklich auf ausstehende BESTELLT begrenzt.
Keine Status-/Preis-/Forderungsmutation durch GET oder Gruppierungswechsel.

### Kalendercache und abhängige Anzeigenamen (A-124/A-125)

Kalendersnapshot und RELEVANT_FIELDS enthalten dieselben Schlüssel inklusive audience
und getrimmter Notizen. Aktives Event-Edit erhöht bei mehreren Änderungen einmal.
Profil-/Adminbearbeitung erfasst vor Namensmutation display_spirit_rufname und ruft
refresh_organizer_events im selben Speichervorgang auf; kein eigener Commit. Nur bei
geändertem effektivem Namen zugeordnete Eventversionen erhöhen. Fehler rollen beides
zurück. Keine automatische Versionierung beliebiger direkter SQL-/ORM-Schreibzugriffe.
DTSTAMP/LAST-MODIFIED aus gespeichertem Event.updated_at/created_at, fehlende Altwerte
mit UTC-Epoche; Abrufuhrzeit bleibt ausserhalb der Feedbytes. Datum/ID als stabile
Reihenfolge. ETag über ganze Bytes und Werkzeugs schwacher If-None-Match-Vergleich,
Token-/Aktivitätsprüfung vor 304. Kein Ersatz für echte Kalender-/PostgreSQL-Abnahme.

### Offline-JSON und Hintergrundrefresh (A-101/A-102)

Im Worker bestimmt expectsJson gemeinsam den Fehlerbody und den Vorrang vor der
neutralen HTML-Ersatzseite: /api/-Pfad oder application/json-Accept erhält bei
Netzfehler JSON/503/no-store, auch mit zusätzlichem HTML-Accept. Statische mutable
Assets aktualisieren im Hintergrund mit event.waitUntil; Transportfehler erhalten
den bestehenden Cacheinhalt und erlauben den nächsten Refresh. VM-Nachweise
ersetzen keine echte Worker-Lebensdauer-/PWA-/Mehrtababnahme.

### PWA-Reload und laufende Formulare (A-103)

Alle pwa.js-Reloads durch requestUpdateReload führen, auch manuelle Timer.
Erstübernahme ohne Reload; Formular/Editor oder input/change/submit-Aktivität
verhindert automatische Wiederladung. Konservativer Schutz auch leerer und
servervorbefüllter Formulare; kein Wertvergleich oder private Entwurfsspeicherung.
Expliziter Reload fragt bei geschützter Seite zur Reloadzeit nativ nach. submit/
reset/Fokus sind keine Freigabe; Fehlerformulare behalten Schutz. Jeder Tab
entscheidet unabhängig. Hinweis nutzt bestehende alert-/btn-Klassen ohne Fokus-
oder Timeoutübernahme. Workeraktivierung und Cachegrenzen bleiben unverändert.

### Kontrollierte Offline-Rückkehr (A-107)

Statischer Offlinefallback und erhaltene Templatekopie zeigen den Browser-Netzstatus
ohne App-Erreichbarkeits-/Syncbehauptung. Keine Timer/automatischen Redirects.
Manueller nativer Reload erhält aktuelle URL, Startseite bleibt eigene Linkwahl.
Keine privaten Seiten-/Daten-Caches behaupten; U1z bleibt massgeblich.

### Places-Zeitlimits und Fehlervertrag (A-108)

PlacesService verwendet für beide GETs timeout=(3.05, 8), keine automatischen
Retries. Connect-/Read-/Inaktivitätslimit, kein hartes Gesamtjobbudget. Bestehende
Listen-/None-APIs bleiben kompatibel; raise_on_error=True für aktive JSON-Routen
wirft ausschliesslich PlacesUnavailable mit festem code. Timeout → 504, sonstige
Provider-/HTTP-/Transport-/Formatfehler → 503; ZERO_RESULTS/NOT_FOUND bleiben
Leer-/Nichtgefundenzustände. Keine Exception-/Providertexte/Keys/Sessiontoken/
Suchwerte loggen oder zurückgeben. Vorhandenen fehlenden-Key-Mockmodus erhalten.
Beide aktiven Inlinecontroller prüfen HTTP/JSON und aborten Fetch/Body nach 12 s.
Veraltete Such-/Auswahlantworten ignorieren, Detailfehler überschreiben keine
Formfelder. Fehlerhinweis nennt manuelle Eingabe/erneuten Versuch; POST bleibt
netzfrei. Legacydatei ohne Templateconsumer nicht als aktive Implementierung zählen.

### Legacy-Bestellkarten und Mengenzähler (A-106)

admin.merch begrenzt sort=member auf 25 Karten/Seite, Positionen mit selectinload
je Page laden und get_item_count weiter als Summe quantity verwenden. Stabile
Sortierung created_at/ID absteigend. Paging/Status-Rückkehr erhält Filter und
aktuelle Seite; Filter-Submit/Reset startet neu. Jenseits letzter Page auf letzten
gültigen Bestand umleiten, leere Filtermenge auf erste Page. Artikel-/Lieferanten-
aggregate weiterhin über ihren gesamten gefilterten Bestand berechnen, keine
Finanz-/Statusänderung durch GET. Memberauswahl bleibt bestehender Dropdownbestand.

### GGL-Lesepfade ohne Einzelabfragen (A-104)

Saisonrangliste lädt gültige Teilnahmeauswahl über einen Season-Join, Rennen
gruppiert dieselbe Filterart einmal nach Event. Keine Punkte-/Durchschnitts-/
Gleichstands-/Publikations-/Mitgliedschaftsregeln dabei ändern. Memberattachment
gesammelt; Performancehelper kann ranking/member_stats/members_by_id vorbereitet
übernehmen (None bedeutet selbst laden, leere Daten nicht erneut laden).
ggl.index bereitet ausschliesslich den nativen angeforderten Tab vor und nutzt
requestlokale Ranglisten-/Statistikdicts je benötigter Saison. Kein prozessweiter
Privatdatencache; Saison-/Altlink-/Fallbackkontext erhalten. Nicht benötigte
Paneldaten werden nicht berechnet; Tablinks navigieren nativ zum Server.

### Gemeinsamer Bereinigungsbestand (A-030)

get_cleanup_state lädt Kandidaten, eigene Teilnahmen und Bewertungs-IDs in Batches
und leitet Fortschritt/offene Liste aus denselben Daten mit bestehenden Regeln ab.
_render_cleanup verwendet auch ausgewählte Teilnahme/Bewertungsstatus daraus.
get_progress/list_open_cleanup_events bleiben eigenständig nutzbare Wrapper,
kein Cache über Mutationen/Requests. Sichtbarkeit, Beitritt, heutige Zeitgrenze und
RSVP-/Bewertungs-/BillBro-Regeln nicht verändern. Gemeinsamer Contextprocessor
fordert Fortschritt nur für dashboard.index an, den einzigen Templateconsumer;
andere Templates erhalten Defaultwerte ohne Historienabfragen. Keine neue
Historienfrist, Löschung oder Snapshot-Isolationsgarantie für parallele DB-Schreiber.

### Accounting-Listen und vollständige Finanzwerte (A-105)

Indexlisten ausschliesslich über AccountingIndexService begrenzen, bestehende
AccountingService-Voll-APIs/Exporte nicht versehentlich paginieren. Jede Liste hat
eigenen journal/receipts/claims/imports/comments/contributions_page-Schlüssel,
25 Zeilen und vor SQL-OFFSET geklemmte Seitenzahl (auch übergrosse Eingaben).
Tablinks müssen denselben Whitelist-Kontext wie das gerenderte Widget tragen;
Paging verändert nur eigene Page und Zieltab. Keine fremden Queryziele übernehmen.
Finanz-/Gruppensummen vollständig, nicht aus sichtbaren 25 Zeilen ableiten.
ClaimListItem nutzt originale net/open/is_open/status_display-Properties mit
batchweise ermittelten aktiven Rückflüssen, nie Cacheattribute an ORM-Claims setzen.
Vereins-/aktuelle-Claimfilter, Erlass/Anrechnung und beide Rückflussarten bewahren.
Importlöschbarkeit behält auch bestehende zurückgenommene Allocation als Sperre.
Saldo-Zeitreihe summiert alle Buchungen als skalare SQL-Tagesgruppen. Keine
Schreib-/Commitlogik im Readservice; keine neue Historien- oder Rechtepolitik.


### Asynchrone Docs-Ordnerauswahl

Jedes Öffnen/Root-Retry entwertet alte Requests und löscht Auswahl/Applyzustand;
AbortController beendet offene Fetches. Zusätzlich Öffnungsgeneration und lokaler
Kindladeversuch prüfen, weil Antworten trotz Abort eintreffen können. Zuklappen
entwertet einen noch laufenden Kindversuch; vollständig geladene Zweige nur
verbergen. Alte Close-Events dürfen eine bereits neue offene Instanz nicht leeren.
Nie aktuelle Zielinputs aus einem alten Antwortcallback beschreiben. Erst bewusstes
Übernehmen schreibt die Auswahl; Abbruch verändert keine Zielwerte. Ordnernamen
über textContent, IDs nicht in CSS-Selektoren interpolieren. can_select nur exakt
true aktiviert Auswahl; serverseitige Rechte bleiben massgebend. Root-/Kindfehler
und ungültige JSON-Struktur sichtbar mit Retry, keine stillen falschen Leerlisten.


### Docs-Uploadfehler ohne verlorene Formularwerte (A-127)

Login/Feature/CSRF zuerst, nichtleeres Ziel mit require_folder(write=True) und
Eventzugriff vor jeder Fehleranzeige prüfen. Fehlende Datei/fehlendes Ziel und
bekannte Drivefehler rendern docs/upload.html mit demselben Dialog statt Redirect.
Validierung 422, Kontingent-/Dienstfehler 503; Erfolg bleibt nativer Ordnerredirect.
Werte nur requestlokal, Jinja escaped, keine Datei-/Formulardaten in Session/URL.
Ausgewähltes sichtbares Event nötigenfalls an normale 50er-Optionsliste anhängen.
Ordnerlabel aus dem Submit ist ausschliesslich ein escaped Anzeigehinweis (max.
200 Zeichen), niemals Autorisierung/Driveidentität; nur die ID ist das geprüfte Ziel.
Ungültige oder ausserhalb des DB-Integerbereichs liegende Eventwerte vor SQL ablehnen.
Keine automatische Wiederholung von Uploads/Exactly-once-Zusage daraus ableiten.


### Begrenzte Dokumentensuche (A-131/A-132/A-133)

search_files liefert listkompatible SearchResults mit limited statt stillem
Abschneiden. 50 Treffer erst nach Scope und optionalem can_read-Prädikat; der
Browser-Service übergibt unveränderte Dateirechte samt Event-/Receiptgrenzen und
filtert ausgegebene Pfadsegmente weiter nach Leserecht. Kein Zähler versteckter
Treffer an Templates. Pro Suchlauf maximal zehn Seiten zu 50 Kandidaten, 200
Ordner-Metadatenlesungen, Pfadtiefe 80; Scope Root umfasst verschachtelte Ordner.
Ordnerpfade inklusive gemeinsamer Vorfahren nur requestlokal speichern, Listen
je Treffer kopieren; kein globaler Cache über Mitglieder/Mutationen. Datei-IDs
entdoppeln. Grenzen bedeuten limited, auch bei null Treffern. Zyklus, wiederholtes
Pagetoken, ungültige Daten oder Transportfehler bedeuten DriveError, kein falsempty.
Routes trennen idle/short/error/ready und limited; nicht anhand leerer Liste allein
einen erfolgreichen Suchlauf behaupten. Bestehenden vollständigen Pfadhelper für
andere Verbraucher erhalten. Keine konstante Laufzeit-/SQL-/Exactly-once-Zusage.


### Dateiaktionen: Kontext, Restoregrenze und Live-No-op (A-134/A-135/A-136)

Alle vier Quick-Action-Trigger tragen den vollständigen Dateinamen, Dialogöffnung
setzt nur textContent und bindet die eindeutige Beschreibung per aria-describedby.
Formaction weiterhin aus encodeURIComponent(Dokument-ID), keine Dateinamen als
Identitäts-/Rechtequelle. Move/Restore löschen die alte Zielauswahl pro Öffnung.
Restore prüft nach bisherigen Rechten/Drivevalidierung zusätzlich den Live-Zielpfad
bis zur Drivewurzel (höchstens 80 Ebenen); Archiv/Nachkommen oder unsichere Kette
brechen vor Move/DB/Audit ab. Kein globaler Cache der Archivzuordnung.
Bereits erreichtes Live-Moveziel darf einen abweichenden App-Parent samt last_seen_at
abgleichen: lokaler Commit mit Rollback bei Fehler, DOCUMENT_AUTO_SYNCED mit
parent_updated statt erfundenem DOCUMENT_MOVED. Konsistenter No-op schreibt nichts.
Bestehende normale Moves, Klassifikation und optionale Auditgrenze bleiben erhalten;
keine gemeinsame Drive-/DB-Transaktion oder parallele Exactly-once-Garantie.


### Explizite RSVP-Ziele und serielle Wiederholung (A-138)

events.rsvp akzeptiert genau einen Formwert teilnahme=true/false. Fehlende,
mehrdeutige oder andere Werte mit 400 ohne Mutation; kein Legacy-Toggle-Fallback.
AJAX verwendet denselben Formvertrag mit JSON-Fehler/-Erfolg, nicht einen neuen
JSON-Bodyvertrag. Neuer/geänderter Zustand oder fehlende Antwortzeit setzt Antwort
und responded_at einmal; bestätigtes gleiches Ziel schreibt, berechnet und auditiert
nichts. Nicht nur den Boolwert vergleichen: Legacy-Bool ohne Zeit darf erstmals
bestätigt werden. Bei fachlicher/GGL-/Commitexception Rollback und Fehler weitergeben.
Audit nach Fachcommit beschreibt action=set und Ziel; optionales fehlendes Audit
niemals durch erneuten Fachaufruf nachholen. Bestehende Guard-/Sichtbarkeits-/
BillBro-, native Rückkehr- und GGL-Regeln erhalten. Der vorhandene Eventlock bleibt,
keine neue Versionskontrolle für alte abweichende Requests/PG-Gesamtgarantie.


### Deaktivierte Bewertungen in Statistikaggregaten (A-047)

get_monatsessen_statistics begrenzt die Ratingabfrage per Event-Join auf
allow_ratings=True *nach* dem bestehenden Jahres-/Organisator-/Sichtbarkeitsbestand.
Den Eventbestand selbst nicht auf Ratingsfreigabe filtern: Besuche, Teilnahme,
BillBro-/Kosten-/Trinkgeld-/Küchenstatistiken bleiben vollständig. Restaurantwerte,
Organisator-Bewertungen, Best-/Schlechtestrekord und Ratingannotation beim höchsten
Trinkgeld müssen dieselbe freigegebene Bewertungsmenge verwenden. Keine Ratings
löschen oder Modellhelper global leeren; Wiederaktivierung bezieht Altwerte wieder
ein. F8-Mittel/optionale Kategorien und bestehende API-/Ratingtab-Gates erhalten.


### Vollständige Legacy-Neubestellungen (A-048)

MerchOrderCreateService prüft alle übermittelten Zeilen vor dem ersten INSERT.
Kanonische positive Artikel-IDs, passende Farb-/Grössen-/Mengenarrays, ganze
nichtnegative Mengen, aktive eindeutige Varianten und gültige aktuelle Preise
sind Pflicht. Mengen derselben Variante aggregieren, auch kostenlose Mengen;
Mengen und beide Gesamtsummen auf MoneyService.MAX_RAPPEN begrenzen. Leere oder
teilweise ungültige Auswahl wird vollständig abgelehnt, keine Teilbestellung.
Leere Farbzeilen ohne weitere Controls sind normale unbestückte Katalogzeilen.
Neuanlage aktiviert beim Submit alle Zeilencontrols für stabile Arrayzuordnung.
Das gemeinsame Bearbeitungsformular erhält Fehlereingaben escaped und zeigt
nicht mehr verfügbare Auswahl ohne verborgene Katalogmetadaten. HTTP 400 nach
Rollback, Erfolg Redirect; vorhandene Edit-Preisbindung/Versionierung erhalten.
Keine neue Idempotenz für wiederholte erfolgreiche Neuanlage-POSTs.


## Rekonstruierte Bestellversuche und Google-Adresszuordnung (06.12.2026)

Legacy-Merch: GET erzeugt nur einen signierten Mitglied-/Nonce-Nachweis, keine DB-
Reservation. Nachweis vor Anlage prüfen, positive Auswahl normalisiert hashen.
Mitgliedszeile FOR NO KEY UPDATE vor Ergebnislesen sperren. Order, Positionen und
MerchOrderAttempt in einem Commit; gleicher Versuch/gleiche Auswahl öffnet dieselbe
Order unabhängig vom späteren Katalog-/Orderstatus. Abweichende Auswahl abweisen,
neues Formular ist neuer Versuch. Kein Rücksetzen nachgelagerter Finanzzustände.
Ungültige Auswahl und Speicherfehler erhalten korrigierbaren Formular-/Versuchskontext.

Google-Adresse: normalisierte nichtleere Adresse exklusiv für ein Konto,
einschliesslich inaktiver/unverifizierter Konten. Case/ASCII-Randwhitespace wie im
Unique-Ausdrucksindex behandeln, keine Provider-Aliasregeln. Konflikt vor Token-
Ersetzung/Widerruf prüfen, DB-Unique-Rennen vollständig rückrollen; keine fremden
Kontodetails anzeigen. Migration stoppt bei vorhandenen Dubletten ohne Änderungen.
D-01 ist entschieden; direkter Drive-/PostgreSQL-Betriebsnachweis bleibt separat.

GGL: evaluated_results verbindet GGL-Eventtyp, positive Rechnung/Schätzung,
effektive Anwesenheit und gespeicherte nichtnegative Punkte/Differenz. Lesende
Ansichten verwenden dieselbe Basis; keine Neuberechnung. Aktive Mitglieder ohne
Ergebnisse plus ausgeschiedene mit eigenen Ergebnissen in der Saisontabelle,
auch laufende Saison. Keine zusätzlichen Zugriffsrechte aus Ergebnisanzeige.

Der Sprite-Sammler liest feste Ergebnisstrings aller Jinja-Bedingungszweige,
ohne Bedingungen auszuwerten. Dynamische/unvollständige Zweige weiterhin ablehnen.
PostgreSQL-Prüfungen ausschliesslich in eigenem privatem Cluster; acht vorbereitete
native/Onlinefälle bleiben ohne Ausführung offen. Niemals alte Prüfergebnisse des
verlorenen Standes als Ergebnisse der Rekonstruktion übernehmen.
