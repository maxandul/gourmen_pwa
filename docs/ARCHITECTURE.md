# Architektur

Stabile High-Level-Übersicht zur Gourmen PWA. Bei substantiellen Architektur-Änderungen pflegen.

## Stack

- **Sprache**: Python 3.11
- **Framework**: Flask 3.x (App-Factory-Pattern)
- **ORM**: SQLAlchemy 2.x via Flask-SQLAlchemy
- **Migrationen**: Alembic via Flask-Migrate
- **DB Production**: PostgreSQL (psycopg v3 via `_normalize_database_url`)
- **DB Development**: SQLite (`instance/gourmen_dev.db`)
- **Auth**: Flask-Login + WTForms + pyotp (TOTP-2FA) + cryptography (Fernet)
- **Web-Server Production**: Gunicorn
- **Cache/Queue**: Redis (für Flask-Limiter-Storage, optional)
- **Frontend**: Server-rendered Jinja2 + Custom CSS V2 (BEM + Tokens) + Vanilla JS
- **PWA**: Service Worker (`static/sw.js`), Web Manifest, Push API mit VAPID
- **Hosting**: Railway (Web + Cron)

Pre-Deploy: `scripts/migrate_deploy.py` haelt eine eigene ausgecheckte Verbindung
mit sessiongebundenem Advisory-Lock ueber die gesamte Alembic-Ausfuehrung und
gibt ihn auf derselben Verbindung frei. Private Konkurrenzfaelle auf PG16/17
belegt; echter Deployment-/Betriebsnachweis bleibt davon getrennt.
Zielruntime-/Installationsnachweis: [ABS-09](initiatives/app-audit/ABS_09_RUNTIME_DEPLOY.md).
`chardet` ist wegen der unbeschraenkten ReportLab-Abhaengigkeit explizit auf
eine von Requests unterstuetzte Version festgelegt.

Separate PostgreSQL-Abnahme: `.github/workflows/postgres-acceptance.yml` enthaelt
zwei GitHub-hosted Jobs mit privaten temporaeren Clustern und Protokollartefakten.
Ausloeser nur Testzweig ci/gourmen-pg-acceptance; Push-/Lauffreigabe vor erster
Ausfuehrung erforderlich, siehe [ABS-11](initiatives/app-audit/ABS_11_POSTGRES_CI.md).

Aktuell: isolierter Testbetrieb freigegeben, PostgreSQL 17.12 verwendet.
`tests/postgresql/schema_inventory.py` vergleicht zwei private Anwendungsschemata
(Migrationen/Modelle) ueber PostgreSQL-Kataloge und sichert Rohinventare/Differenzen.
[ABS-13](initiatives/app-audit/ABS_13_SCHEMABEFUNDE.md): 13 bestehende PG-Pruefungen
bestanden, neuer Vollvergleich deckt reale Schema-Luecken auf und bleibt rot.
Produktive Dienste und Datenbank unveraendert; keine Freigabe aus Namensklassifikation.

## Modul-Struktur

```
backend/
├── app.py              # App-Factory create_app()
├── config.py           # DevelopmentConfig / ProductionConfig / TestingConfig
├── extensions.py       # db, login_manager, csrf, limiter
├── models/             # SQLAlchemy Models
├── routes/             # Flask Blueprints (URL-Endpoints)
├── services/           # Business Logic (Service-Layer)
└── forms/              # FlaskForm-Definitionen (falls separat)

templates/              # Jinja2 Templates
├── partials/           # Layout-Shells, _head_*, Macros
├── auth/, events/, dashboard/, admin/, ...
└── errors/             # 404, 500, 403

static/
├── css/v2/             # Aktuelles Design-System (Tokens, Base, Components, Layout)
├── css/                # Spezialisiertes (animations, responsive, mobile-touch, …)
├── js/                 # app.js, pwa.js, google-maps.js, places-autocomplete.js
├── js/v2/              # Theme-Toggle, Tabs, Accordion, Search, ...
├── img/, icons/        # Statische Assets, Lucide-Sprite
├── sw.js               # Service Worker (von /sw.js ausgeliefert)
└── manifest.json       # PWA Manifest

migrations/             # Alembic-Migrationen
scripts/                # Einmal-Skripte und Tools (Seed, Migration, Asset-Gen)
docs/                   # Diese Dokumentation
```

Gemeinsame Zahlenfelder für Profil und Mitgliederverwaltung liegen als
WTForms-Feldfabriken in `backend/forms/member_fields.py`; Validierungsregeln
und Speichergrenzen stehen in `CONVENTIONS.md`.

## Blueprints

Registrierung in `backend/app.py`:

| Blueprint | URL-Prefix | Zweck |
|---|---|---|
| `public` | `/` | Landing, public Info |
| `auth` | `/auth` | Login, 2FA, Passwort-Reset |
| `dashboard` | `/dashboard` | Member-Dashboard |
| `events` | `/events` | Event-Liste, -Detail, Teilnahme |
| `billbro` | `/billbro` | Bill-Splitting-Berechnung |
| `ggl` | `/ggl` | Gourmen Guessing League Ranking |
| `member` | `/member` | Member-Profile, Settings, Google-Login-Adresse fuer Drive |
| `admin` | `/admin` | Vereinsverwaltung: Dashboard `admin/index` mit **`.admin-hub`** (Hero-Kacheln, siehe `docs/UI.md`); Mitgliederliste und Merch-Übersicht **lesend** für alle aktiven Mitglieder (`verein_member_required`); Bearbeiten, sensible Daten, Security, Mail-Test und Merch-Mutationen nur `Role.ADMIN` (`admin_required`) |
| `docs` | `/docs` | **Phase 03 + 09:** Vereinsdokumente im Google Shared Drive – Drive-Browser (Ordner-Tiles, Breadcrumb, Dateiliste), Detail, Upload, Rename, Move, Archive, Restore, Hard-Delete, Download, Admin-Re-Sync. Sichtbar nur bei `DRIVE_FEATURE_ENABLED=true`. Spec: `docs/capabilities/drive.md`. |
| `calendar_feed` | (root) | **Phase 05:** Öffentlicher ICS-Feed pro Mitglied – `GET /calendar/<token>.ics` (ohne Login), Rate-Limit pro Token, `ETag`/`Cache-Control`. Spec: `docs/capabilities/calendar.md`. |
| `merch_rounds` | `/merch/rounds` | Merch-v2-Runden: Katalog/Ausführungen, Vorbereitung, verbindliche eigene Bestellung, Sperren und definitive Preis-/Zuschussvorschau mit MemberClaim-Anbindung. Separater Einstieg bis zum Cutover. |
| `accounting` | `/accounting` | **Phase 04 + 04b:** Buchhaltung – Tab-Index (Journal/Import/Offene Posten/Belege/Budget/Abschluss), ZKB-CSV-Import mit Review-Screen (Dedup, Sammelbuchungs-Splitting, Auto-Vorschläge), Offene Posten (`MemberClaim`), Buchungsworkflow, Beleg-Upload (alle aktiven Mitglieder, Ablage in Drive `Buchhaltung/{Jahr}/`), Revisions-Workflow (submit/approve + Revisorenbericht-PDF), Statistik, CSV/PDF-Export, Kontenplan-Verwaltung (Admin). Zugriff: `SCHATZMEISTER`/`RECHNUNGSPRUEFER`/`ADMIN` (Beleg-Upload: aktives Mitglied). Spec: `docs/capabilities/accounting.md`. |
| `notifications` | `/notifications` | **Legacy:** VAPID/Subscribe/Unsubscribe/Test (NotifierService); aktuelle Clients nutzen `push_notifications` unter `/api/...`. |
| `ratings` | `/ratings` | Event-Ratings |
| `push_notifications` | (root) | API für Web-Push: `/api/vapid-public-key`, `/api/push/subscribe`, `/api/push/subscription-status`, … |
| `cron` | (root) | Cron-Trigger-Endpoints (auth via Token) |

## Models (Auswahl)

- **`Member`** – Vereinsmitglied, UserMixin, Rollen `MEMBER`/`ADMIN`, mit `Funktion`-Enum
- **`MemberSensitive`** – verschlüsselte sensible Felder (Fernet via `CRYPTO_KEY`)
- **`MemberMFA`** + **`MFABackupCode`** – 2FA-Konfiguration
- **`Event`** – Vereinsevents (Monatsessen, Ausflug, Generalversammlung, Vorstandssitzung, Essen (Buchhaltung)) mit Google-Places-Daten, BillBro-Kalkulationsfeldern, `audience` (`all`/`board`) für Vorstands-only-Sichtbarkeit und `bill_paid_by`/`bill_payer_member_id` (Zahlweg der Rechnung, **Phase 04b**); „Kuche“ ist Freitext mit Vorschlagsliste (HTML `datalist`) aus bereits gespeicherten Werten — Google Places befuellt das Feld nicht (Place-Typen liefern keine verlaessliche Kulinarik-Lesart).
- **`Participation`** – Teilnahme an Event mit Rolle (sparsam/normal/allin), Schätzbetrag (für GGL), Punkten
- **`Document`** – schlanker DB-Cache zu einer Drive-Datei (**Phase 09**): `drive_file_id`, `drive_parent_id`, optional `uploader_id`/`event_id`, `last_seen_at`, `unavailable_since`, `created_at`. Der Abgleich erhält lokale Zuordnungen bei vorübergehender Abwesenheit. Metadaten (Name, MIME, Groesse) kommen von der Drive-API; Archiv ist ein Ordner (`DRIVE_ARCHIVE_FOLDER_ID`), kein DB-Status mehr. Spec: `docs/capabilities/drive.md`.
- **`EventRating`** – Bewertung eines Events (Food/Drinks/Service)
- **`MerchArticle/Variant/Order/OrderItem`** – Vereins-Merchandise-Shop
- **`PushSubscription`** – Web-Push-Subscriptions pro Member+Gerät
- **`AuditEvent`** – Audit-Log sensibler Aktionen
- **`FiscalYear`/`Account`/`BudgetEntry`/`Booking`/`Receipt`/`RevisionComment`/`RevisionApproval`** – Buchhaltungsmodul (**Phase 04**): E/A-Rechnung mit Status-Lifecycle `open → in_review → closed`, Beträge in Rappen (Integer), Belege als Drive-Referenzen. Spec: `docs/capabilities/accounting.md`.
- **`BankStatementImport`/`BankTransaction`/`MemberClaim`/`MemberBankAlias`** – ZKB-Import und Offene Posten (**Phase 04b**): CSV-Import mit Dedup (ZKB-Referenz bzw. Content-Hash), Transaktions-Status `pending → booked/ignored`, offene Posten pro Mitglied (Beitrag/Essensanteil/Merch/Reise) mit Teilzahlungen, gelernte Bank-Aliase für Namens-Matching. Spec: `docs/capabilities/accounting.md` Sektion 11.

Detail siehe direkt im Code unter `backend/models/`.

## Service-Layer

Services in `backend/services/` sind die einzige Stelle für:

- Komplexe Business-Logik (BillBro-Kalkulation, GGL-Punkte)
- Verschlüsselung und 2FA (`SecurityService`)
- Externe Integrationen (Google Places, Google Drive, Web-Push, Resend/SMTP-Mail; weitere Anbieter sind nicht implementiert)

**Routes** rufen Services, **Services** rufen Models. Routes enthalten keine Geschäftslogik außer Permission-Checks und Form-Handling.

Aktuelle Services:

| Service | Zweck |
|---|---|
| `EventRsvpService` | Gemeinsamer aktiver/audiencegeprüfter Antwortbestand für Reminder, Teilnahmezahlen und fehlende Antwortaufforderungen; ursprüngliche Antwort getrennt von BillBro-Anwesenheit/-Angaben. |
| `YearPlanningService` | Fehlende Monatsessen im Tagesbereich erkennen, stabile Organisatorrotation und transaktionale Sperre aktiver Mitglieder; Route committet/rollt die gesamte Planung zurück. |
| `EventLocationService` / `EventLocationForm` | Gemeinsame reine Ortsdatenprüfung für Eventanlage/-bearbeitung, konsistente Entfernung/Ersetzung, Feldfehler vor ORM-Mutation; keine Places-Netzaufrufe beim Speichern. |
| `AreaPermissionService` | Explizite Bereichsfreigaben mit vorhandenen Funktionsrechten; persistente Vergabe-/Widerrufshistorie in MemberAreaGrant, aktionsgebundene Adminbestaetigung und atomarer Sitzungswiderruf. |
| `MemberSensitiveService` | Zweckgebundene lesende Pass-/ID-Ansicht fuer Reisekommissar/Admin; Rollen- und Step-Up-Pruefung vor Entschluesselung, sechs Feldwerte statt Gesamtpayload (U1-R04a). |
| `OnboardingService` | Aktivierungstoken mit Empfänger-/Zugangsversion-Snapshot vor Versand sichern, Versandresultat am Token festhalten und ausdrücklich bestätigte neue Einladung ermöglichen (U1y). Keine automatische Mail-Outbox. |
| `ActionConfirmationService` | Frischer Passwortbeweis direkt bei Sicherheitsmutationen; signierter, sitzungs-/aktions-/zielgebundener Formularnachweis. Einmalverbrauch bestehender Ziele über U1v-Zielgeneration; Mitgliederanlage und erneute Einladung über atomar gespeicherten `ActionConfirmationUse` (U1x/U1y). |
| `AuthenticationService` | Versionierte Flask-Login-Identitäten, Widerrufsprüfung bei Session/Remember-me, begrenztes TOTP-Gerätevertrauen und Erhalt der aktuellen Sitzung nach eigenem Passwortwechsel. |
| `PasswordChangeService` | Zentrale Request-Sperre für Konten mit Initialpasswort; priorisiert Pflichtwechsel nach Login/MFA und erhält ein kontogebundenes Rückkehrziel. |
| `DriveAccessService` | Dauerhafte Shared-Drive-Aufgaben (`DriveAccessTask`): atomare Erfassung bei Google-Adresswechsel, Verifikation und Deaktivierung; Widerruf vor Einladung, Admin-Wiederholung. Transport ohne DB-Commit über `DriveStorageService.apply_membership`. |
| `GoogleEmailVerificationService` | Adressgebundene Google-Bestätigungslinks, Ersetzung und einmaliger Verbrauch; feste Adress-Snapshots für Mail/Invite. Regeln in `CONVENTIONS.md`. |
| `SecurityService` | Hashing, Encryption (Fernet), 2FA, Step-Up-Auth, Audit-Log |
| `GGLService` | Ranking-Berechnung, Punkte, Saisonwertung |
| `BillBroAttendanceService` | Tatsaechliche Anwesenheit vor Abschluss mit erhaltenem RSVP, berechtigter Mitgliederauswahl und atomarer GGL-Anpassung. |
| `BillBroFinanceService` | Finanzielle Pruefansicht/Freigabe oder begruendete Rueckgabe von Vereinsentwuerfen; bestehende Forderungs-IDs und Banknachweise erhalten. |
| `ClaimRefundService` / `ClaimPaymentEvidence` | Belegten Forderungsrueckzahlungsbedarf mit realem 6710-Ausgang abgleichen; Banknachweise vor Freigabe/Abgleich konsistent pruefen. |
| `BillBroCreditorReversalService` / `BillBroCreditorLifecycle` | Finanzielle Rücknahme einer aktiven G1-Aktivierung mit eigener unverlierbarer BillBroCreditorReversal-Verknüpfung, reaktivierten Originalanteilen und neuen 3620-/6710-Gegenposten. Lebenszyklus sperrt Folgekorrektur bis zur tatsächlichen Erledigung. |
| `BillBroCreditorActivationService` | G1-Umstellung aus reviewed-Entwurf, auch nach erledigter Rücknahme; ersetzt aktive Forderungen bei erhaltenen Claim-/Bank-IDs, getrennte Anrechnung und signierte Finanzhistorie; atomar und wiederholbar. |
| `BillBroSettlementPaymentService` | G1-Auslagenverpflichtungen und reale 6100-Bankausgänge mit BillBroSettlementObligation/Payment verbinden; Rücknahme erhält die Evidenz. Keine Überweisung. |
| `BillBroCreditorChangeService` | G1-Ausnahmevergleich und versionierte creditor_change-Entwuerfe in bestehender Draft-Ablage; getrennte Finanz-Klaerungsbestaetigung mit erhaltenem Reviewnachweis. Aktivierung getrennt im nachfolgenden Service. |
| `BillBroDraftService` | Zahlungsgebundene Vereinskorrekturentwuerfe mit BillBroCorrectionDraft-Historie; Vorbereitung/Rueckzug ohne finanzielle Wirkung (U2-17c1a). |
| `BillBroCorrectionService` | Signierte Vorschau, unveraenderter Ausgangsstand und atomare unbezahlte Rechnungs-/Gesamtbetrag-/Zahlweg-/Ess-Typ-/Anwesenheitskorrektur mit GGL-Vorschau und BillBroCorrection-Historie (U2-17b1/b2). |
| `BillBroStateService` | Erkennt Abschluss-/Anteils-/Forderungshistorie; gemeinsamer Route-Guard sperrt direkte Mutationen nach Abschluss (U2-17a). |
| `BillBroShareService` | Exakte gewichtete Restverteilung, gespeicherte Einzelanteile und atomarer Erstabschluss mit Forderungen (U2-12). |
| `merch_catalogue.catalogue_context` | Gebuendelter lesender Artikel-/Variantenkontext ohne ORM-Relationsmutation (U2-13). |
| `MerchFinanceService` | Klassifiziert v2-Lieferantenrechnungen nach Positionen, berechnet einmalige Zuschussanteile und kommerzielle Gutschriften; echte 6650/6660-Teilzahlungen und unabhängige 3620-/6710-Rückflüsse mit erhaltener Bankhistorie. |
| `merch_rounds.MerchRoundService` | Versionierte v2-Rundenaktionen mit MerchRoundAction-Historie, fester gedeckelter Subvention und exakter Preisfreigabe; echte Mitgliederzahlungen über bestehende 3400-Bankzuordnung. |
| `MerchOrderStatusService` | Gemeinsame atomare Vorwaertswechsel mit Forderung und stabilem Lieferzeitpunkt, keine implizite Finanzkorrektur (U2-16a). |
| `MerchOrderCreateService` | Vollständige Legacy-Neubestellvalidierung vor Schreibzugriff: geformte Arrays, aktive eindeutige Varianten, aggregierte Mengen/Rappensummen; ein Commit, gebundene Snapshots und korrigierbarer Fehlerkontext (A-048). |
| `MerchOrderEditService` | Gebundene Positionspreise, unveraenderte Wiederholung, Versionsvergleich und atomare Mengenbearbeitung ohne Forderungskorrektur (U2-15). |
| `MerchVariantService` | Normalisierte Auswahl, stabile IDs/Preise, Deaktivierung und gesicherte Bestellbezeichnungen bei Artikelpflege (U2-14). |
| `MerchPriceService` | Exakte nichtnegative Katalogpreise vor Artikel-/Variantenmutation (U2-11). |
| `MoneyService` | Beträge in Rappen rechnen, Rundung, Trinkgeld-Regeln |
| `PlacesService` | Google-Places-Lookup mit Connect-/Readlimit 3.05/8 s; aktive JSON-Routen unterscheiden Timeout (504), Dienst-/Formatfehler (503), keine Treffer (200/[]) und fehlende Details (404). Manuelle Ortsvalidierung bleibt netzfrei. |
| `MailService` | Transaktionale E-Mails (Resend HTTPS oder SMTP) |
| `PushNotificationService` | Web-Push-Versand via pywebpush, Subscription-Mgmt |
| `VAPIDService` | VAPID-Key-Bereitstellung für Push |
| `CronService` | Reminder-Trigger (3-Wochen, Montag, Rating-Tag) |
| `NotifierService` | Kompatible boolesche Push-Einstiege und BillBro-Detailresultate über gemeinsamen aktuellen Gerätesender/Cleanup; kein Log-/Mailfallback als Erfolg. |
| `MonatsessenStatsService` | Statistiken über Monatsessen |
| `RatingSummaryService` | Reine gemeinsame F8-Auswertung fuer Event/API und oeffentliche/interne Restaurantaggregate; Kategorie-NULLs auslassen, Mittel je Bewertung vor Aggregation nicht runden, Kategorieanzahlen getrennt. |
| `RatingPromptService` | Logik wann Rating angezeigt wird |
| `RetroCleanupService` | Datenbereinigungs-Workflow für Member |
| `DriveStorageService` | Google Shared Drive – Drive-Browser (**Phase 09**): `list_folder`, Breadcrumb, Volltextsuche, Upload mit Zielordner, Move/Archive/Restore, Auto-Sync/Resync, Member-Invite/Removal. Sanitization (`sanitize_drive_filename`, `sanitize_svg_bytes`), MIME-Allowlist, 100 MB Limit, transientes Retry mit `tenacity`. Spec: `docs/capabilities/drive.md`. |
| `CalendarFeedService` | **Phase 05:** RFC-5545-iCal-Feed aus veröffentlichten Zukunfts-Events (`icalendar`), Token-Lifecycle (`Member.ical_token`), `ical_sequence`-Bump bei kalender-relevanten Feldänderungen und abhängigen Organisator-Anzeigenamen über Profil-/Admin-Speicherwege; stabile gespeicherte Feedzeitstempel, kein Abrufzeitstempel. Spec: `docs/capabilities/calendar.md`. |
| `AccountingService` | **Phase 04 + 04b:** Buchhaltung – Konten, Geschäftsjahre (Status-Lifecycle, Budget-Vorschlag bei Jahreseröffnung), Buchungen, Budget vs. Ist, Belege (Drive-Upload via `DriveStorageService` nach `Buchhaltung/{Jahr}/`), Offene Posten (`MemberClaim`: Erzeugung für Beiträge/BillBro/Merch, Begleichen, Eingangs-Bestätigung), Revisions-Kommentare, Statistik-Auswertungen, CSV-Export. Spec: `docs/capabilities/accounting.md`. |
| `AccountingPdfService` | **Phase 04:** Revisorenbericht und Jahresabschluss als PDF (`reportlab`, pure Python). Saemtlicher PDF-Code isoliert in `backend/services/accounting_pdf.py`. |
| `BankImportService` | **Phase 04b:** ZKB-CSV-Import – Parsing (UTF-8/CP1252, Sammelbuchungs-Splitting, EUR→CHF-Verteilung), Dedup (ZKB-Referenz/Content-Hash), Auto-Vorschläge (Konto/Mitglied/Posten/Event), Verbuchen inkl. Claim-Abgleich und Aufrundungs-Split, Alias-Lernen. Code: `backend/services/bank_import.py`. Spec: `docs/capabilities/accounting.md` Sektion 11. |

## Auth-Flow

`init_extensions()` registriert zusätzlich `PasswordChangeService.enforce` als
globale Request-Prüfung nach CSRF. Angemeldete Konten mit
`Member.needs_password_change` erreichen bis zum erfolgreichen Passwortwechsel
keine Fachseiten oder kontobasierten Schreibaktionen. Passwortwechsel/Logout
und explizite öffentliche bzw. tokengebundene Wege bleiben erreichbar. Details
und Ausnahmen stehen in `CONVENTIONS.md`; kein neues DB-Feld nötig.

`init_extensions()` verbindet die Flask-Login-Signale `user_logged_in`,
`user_logged_out` und `user_loaded_from_cookie` je App mit
`SecurityService.clear_auth_transients()`. Dadurch entfernen alle erfolgreichen
Anmeldewege und Logout kontogebundene Zwischenzustände, insbesondere sensible
Freigaben und begonnene MFA-Einrichtungen. Step-Up prüft zusätzlich die
Bindung an die versionierte Login-Identität.

`Member.auth_generation` ist die serverseitige Zugangsversion. Flask-Login
verwendet `id:generation` für Sitzung und signiertes Remember-me-Cookie. Der
Loader akzeptiert nur aktive Mitglieder mit aktueller Version. Passwortwechsel,
MFA-Lifecycle und Änderungen an Rolle/Funktion/Vorstandsstatus/Aktivität rotieren
die Version in der jeweiligen Transaktion. Normale eigene Passwortänderung
erhält nur die aktuelle Sitzung samt gültigem Gerätevertrauen; Selbst-Einrichtung
und Selbst-Deaktivierung von MFA erhalten die aktuelle Sitzung ohne Gerätevertrauen.
Resetwege widerrufen sämtliche alten Versionen. Details in `CONVENTIONS.md`.

```
LOGIN
  ├─ POST /auth/login  (Email + Passwort)
  ├─ Member.check_password() (werkzeug)
  ├─ wenn 2FA aktiv:
  │     ├─ Gültiges versioniertes Gerätevertrauen (30 Tage)? → eingeloggt
  │     └─ sonst: Redirect /auth/2fa/verify
  └─ Login-Audit-Event

2FA VERIFY
  ├─ TOTP via pyotp (window=3 für Clock-Skew)
  ├─ alternativ Backup-Code (gehasht in DB)
  └─ Optional: "Remember this device"

STEP-UP (sensible Daten)
  ├─ Time-limitierter Re-Auth via Passwort
  ├─ TTL: SENSITIVE_ACCESS_TTL_SECONDS (default 300)
  └─ SecurityService.check_step_up_access()

SENSITIVE-FELDER (MemberSensitive, totp_secret_encrypted)
  └─ Fernet-Encryption via CRYPTO_KEY
     (CRYPTO_KEY-Verlust = Daten-Verlust!)

RESET / ONBOARDING TOKENS
  ├─ Tabelle auth_tokens (Hash statt Klartext, purpose + expires_at + used_at)
  ├─ Password-Reset via Mail (1h gueltig)
  ├─ 2FA-Reset via Mail (1h gueltig)
  ├─ Onboarding-Aktivierung via Mail (7 Tage gueltig)
  └─ Google-Login-Adresse-Verify via Mail (7 Tage gueltig, Phase 03)
```

Der Backup-Code-Zweig verbraucht den verifizierten Code über
`SecurityService.consume_backup_code()` vor `login_user()`. Ein bedingtes UPDATE
verhindert die Anmeldung bei zwischenzeitlichem Verbrauch/Widerruf; ein
fehlgeschlagener Commit wird zurückgerollt. Die Hashes bleiben unverändert.

Die bestätigte MFA-Einrichtung ersetzt Backup-Codes atomar mit dem Faktor und
zeigt den Klartext direkt in der erfolgreichen POST-Antwort. GET erzeugt keine
Codes; keine Klartext-Zwischenspeicherung für einen Redirect. Der bestehende
Deaktivierungs-/Neueinrichtungsweg ermöglicht die erneute Ausgabe bei Verlust.

Das interne Rückkehrziel des Passwort-Logins wird über den MFA-Zwischenschritt
in der signierten Session mitgeführt (`pending_2fa_next`). Es wird vor und nach
dem Zwischenschritt geprüft und bei erfolgreichem Login oder neuem Loginversuch
entfernt. Die MFA-Anfrage kann es nicht mit einem eigenen Query-Parameter ersetzen.

## PWA-Aspekte

- **Service Worker** wird vom Origin-Root unter `/sw.js` ausgeliefert (ausschliesslich Route in der App-Factory `create_app()` in `backend/app.py`, nicht im Public-Blueprint)
  - `Content-Type: application/javascript`
  - `Service-Worker-Allowed: /`
  - `Cache-Control: no-cache` (Updates müssen schnell wirken)
- **Cache-Buster** bei jedem UI-Deploy: siehe `docs/UI.md` Sektion „Cache-Buster"
- **Push-Notifications** via VAPID (`VAPID_PRIVATE_KEY`, `VAPID_PUBLIC_KEY`); Subscriptions in DB
- **Client-Registrierung** in `static/js/pwa.js`: `navigator.serviceWorker.register('/sw.js', { scope: '/' })` (nicht `/static/`); legacies Scope `/static/` wird beim erfolgreichen Register entfernt
- **`member.technical`** (`templates/member/technical.html`): Einstellungs-Hub für **Push**, **Kalender-Abo (iCal/Webcal)**, **Homescreen/PWA**, **Technik/Offline**; Verweis auf **`member.security`** (Passwort, 2FA). Auf **localhost** Hinweis/Toast wenn kein Service Worker (`?pwa_sw=1`), damit Push-Init nicht an `serviceWorker.ready` hängt (`static/js/app.js`). **Kalender:** persönlicher Feed unter `/calendar/<token>.ics` (öffentlich, Token in URL); Aktivierung/Regenerieren/Deaktivieren per API unter `/member/settings/calendar/*` — Spec `docs/capabilities/calendar.md`.
- **Install-/Push-Einblendungen** (`static/js/pwa.js`, nur eingeloggte Member, keine `public.*`): **Install** nur im Browser-Tab (iOS-Anleitung, Android/Chromium nach `beforeinstallprompt`); **Push-Promo** nur in **`display-mode: standalone`** (installierte PWA); jeweils wegklickbar mit **7-Tage**-Cooldown über `localStorage`; im Text Hinweis auf **Einstellungen → Technik** (`member.technical`). Promos liegen oben im **scrollenden** Dokument unter `#top-notifications` innerhalb von `main` (keine fixe Overlay-Leiste mehr). Tab-Fokus erneut `syncNotificationPermissionPromo()` (gedrosselt).
- **Basis-Healthcheck** `GET /health` nur in der App-Factory (`backend/app.py`); **`GET /health/db`** (DB-Ping) bleibt am Public-Blueprint (`backend/routes/public.py`)

### Service-Worker Caching-Strategie

- **Release-Version** (Cache-Buster): `const VERSION` in `static/sw.js` und `const PWA_VERSION` in `static/js/pwa.js` (siehe `scripts/update_pwa_version.py`)

| Request-Typ | Strategie | Cache | Begründung |
|---|---|---|---|
| **HTML / Navigation** | Netz mit `cache: 'no-store'` | kein | Bei Netzfehler nur neutrale statische Offline-Seite |
| **Zugelassene Static Assets** | Fingerprint: cache-first; sonst stale-while-revalidate mit `event.waitUntil` | aktueller STATIC_CACHE | Same-Origin, statische Pfade/Endungen, Query nur `v`, keine Authorization/Range |
| **API / sonstige GETs** | network-only mit `cache: 'no-store'` | kein | Keine privaten Offline-Antworten, kein dynamischer Cache |
| **Offline-Fallback** | aktueller STATIC_CACHE, kein globales `caches.match` | STATIC_CACHE | JSON/503 fuer APIs bzw. application/json-Accept (auch bei zusätzlichem HTML-Accept); JSON hat Vorrang vor HTML-Fallback. Text/503 fuer andere GETs; übriges HTML kann neutrale Offline-Seite zeigen; manueller Retry der aktuellen URL, kein navigator.onLine-Redirect oder behaupteter Sync (A-107) |

Lesen und Schreiben verlangen HTTP 200, explizites `public`, kein `private` oder
`no-store`, keine Weiterleitung oder Content-Disposition. Installation verwendet
dieselbe Antwortpruefung. Logout/Kontowechsel verlassen sich nicht auf einen
asynchronen Cache-Clear. Regression: `tests/js/sw_cache_isolation.test.cjs`.

### Update-Pfad (skipWaiting + clients.claim)

1. **Install** des neuen SW: `self.skipWaiting()` synchron im Install-Handler → kein `waiting`-State.
2. **Activate** des neuen SW:
   - nur alte eigene Cache-Namen `gourmen-(static-|dynamic-)?vX.Y.Z` werden geloescht;
   - dynamische Alt-Caches werden entfernt; es wird kein neuer dynamischer Cache angelegt;
   - `navigationPreload.disable()` (falls verfuegbar); Antworten daraus werden nicht verwendet;
   - `self.clients.claim()` → der neue SW kontrolliert sofort alle offenen Tabs;
   - alle Clients erhalten `postMessage({ type: 'SW_ACTIVATED', ... })`.
3. **Client** (`static/js/pwa.js`):
   - `controllerchange` führt durch requestUpdateReload: ohne Formular/Editor/Bearbeitung einmal reloaden; sonst dauerhaftes status-Banner mit explizitem Neuladen. Der gemeinsame Guard deckt auch beide manuellen Timerwege ab;
   - die allererste Aktivierung (vorher kein Controller) reloadet **nicht**, weil die Page bereits korrekt laeuft.

Praktische Konsequenz: Kein manueller Cache-Clear nötig. Workerchecks laufen alle fünf Minuten und beim Fokus (ohne Garantie bei inaktiven/offline Tabs). Workerübernahme allein lädt Formulare nicht neu: vorhandene Eingabeflächen oder input/change/submit-Aktivität im Tab verschieben den Reload. Auch leere/abgewiesene/vorbefüllte Formulare sind konservativ geschützt. Aktivität bleibt nur als Boolean im Speicher, keine privaten Werte/Dateien. Explizites Neuladen prüft zur tatsächlichen Reloadzeit und fragt bei geschützter Seite nativ nach; Abbruch bleibt wirksam. Keine automatische Freigabe bei submit/reset oder Fokus, kein tabübergreifender Reloadauftrag. Reale PWA-/Datei-/Mehrtababnahme bleibt offen.

## Cron-Jobs

Der HTTP-Testpfad `/cron/test` ist standardmässig gesperrt
(`CRON_TEST_ENABLED=False` in `Config`). Nur `DevelopmentConfig` aktiviert ihn
explizit; auch dort ist ein konfiguriertes und gültiges `CRON_AUTH_TOKEN` nötig.
Der Schalter ist eine Python-Konfiguration, keine neue ENV-Variable.
Die regulären Scheduler-Endpunkte und der One-Shot-Prozess bleiben unverändert.

`run_cron_reminders.py` ist ein **One-Shot-Script** (kein Daemon), wird vom Hosting-Scheduler aufgerufen. Steuerung via `SERVICE_TYPE=cron` in `start.sh`.

Drei Reminder-Typen:

1. **3-Wochen-Reminder** – täglich, prüft Events 21 Tage in der Zukunft
2. **Wochen-Reminder** – nur Montags, für Events in derselben Woche
3. **Rating-Reminder** – täglich, für Events vom Vortag

## Externe Services

| Service | Zweck | Status |
|---|---|---|
| **Railway** | App-Hosting (Web + Cron + Postgres + Redis-Plugin) | aktiv |
| **Google Places API** | Place-Suche und -Details beim Event (Autocomplete: `establishment`, nicht nur `restaurant`) | aktiv |
| **Google Maps API** | Karten-Anzeige im Frontend | aktiv |
| **Infomaniak** | Domain/DNS | aktiv |
| **Resend (HTTPS)** | Transaktionale E-Mails aus der App (Production, empfohlen) | aktiv (Phase 2) |
| **SMTP (Infomaniak / sonst)** | Transaktionale E-Mails lokal oder mit SMTP-faehigem Hosting | optional |
| **Google Workspace** | Vereins-Mail-Domain (`@gourmen.ch`), Shared Drive fuer Dokumente | aktiv (Phase 02/03) |
| **Google Drive API v3** | File-Storage fuer Vereinsdokumente (Service-Account, Shared Drive `GOOGLE_DRIVE_ID`) | aktiv (Phase 03) |
| **RaiseNow / Stripe** (geplant) | TWINT-Zahlungen | geplant Phase 6 |
| **Meta Cloud API** (geplant) | WhatsApp Business | geplant Phase 7 |

Aktive Initiative: `docs/initiatives/workspace-railway/` (aeltere Detailphasen: `modules-and-hosting/`). Strategischer Rahmen: `docs/STRATEGY_2026.md`.

## Datenfluss-Beispiele

### Event-Anlage (Admin)

```
Admin → /admin/events/new (POST)
  → EventForm.validate_on_submit
  → Wenn place_id gesetzt:
      → PlacesService.lookup_place(place_id) → Place-Felder befüllen
  → Event() insert + Participations für alle Members anlegen
  → Audit-Log
  → Redirect /events/<id>
```

### BillBro-Eingabe (Member)

```
Member → /events/<id>/billbro/guess (POST)
  → Schätzbetrag in Participation.guess_bill_amount_rappen
  → Audit-Log

Nach Event (Rechnungsbetrag eingetragen):
  → MoneyService berechnet Anteile pro Rolle
    (sparsam=0.7, normal=1.0, allin=1.3)
  → MoneyService berechnet Trinkgeld + Rundung
  → GGLService.calculate_event_points(event_id)
    → fractional ranking nach Differenz
    → Punkte (N - rank + 1)
```

### Push-Reminder (Cron)

```
Cron-Trigger → run_cron_reminders.py
  → CronService.run_3_week_reminders()
    → Events 3 Wochen in Zukunft finden
    → pro berechtigtem Push-Gerät Reservation im ReminderDelivery-Register
    → frische oder wiederholbare Reservation an den Push-Transport übergeben
    → Transportausgang speichern und im Batch-Ergebnis ausweisen
```

## Bekannte Schwächen

- **Drei Hilfs-Routes** (`init_db`, `migrate`, `test_migrate`): einmalige Migration-Helper, sollten bei Cleanup entfernt werden.
- **Tests**: pytest und isolierter Auditstarter vorhanden; PostgreSQL-/Browser-/Betriebsabnahmen separat.

## Lokale Dokumentrechte (App-Audit R04c)

Drive bleibt Quelle fuer Inhalte/Dateinamen. DocumentPolicy und
DocumentPolicyChange speichern ausschliesslich lokale Zugriffsklassifikation
und deren Aenderungshistorie. DocumentPermissionService verbindet diese Regeln
mit Event- und Belegrechten. Keine implizite Uebertragung auf externe Drive-
Freigaben. R04c1 liefert die Grundlage; DocumentBrowserService bindet seit R04c2 die
App-Einstiege an und filtert die Drive-Transportdaten vor der Darstellung.


DocumentDeletionRequest haelt Loeschabsicht und Abschluss pro Drive-ID dauerhaft
fest. Der externe Trash-Aufruf folgt erst nach gespeichertem Intent; bei unklarem
Ausgang ist keine blinde Wiederholung erlaubt. Das ersetzt keine externe Abnahme
oder allgemeine Drive-Sync-Recovery (U2/U5).


RecoveryLinkService verwendet die vorhandenen AuthToken-Snapshot-/Statusspalten
fuer persistierten Passwort-/MFA-Resetversand. Statuswechsel vor/nach Transport
vermeiden Send-before-commit und blinde Wiederholungen; Klartexttoken bleiben nur
im laufenden Request. Mailservice-Annahme ist kein Zustellnachweis.


## Admin-Notfallkommando (U1-R07)

`backend/cli.py` registriert `flask --app backend.app admin-recover`. Es gibt
keine HTTP-Route. AdminRecoveryService bereitet Passwort-/optional MFA-Reset,
AuthToken-Widerruf und Audit in einer Transaktion vor. Nur bestehende aktive
Admins, Vorschau als Standard, verdeckte Passwortbestaetigung und explizite
Zielbestaetigung. Hostingzugriff ist die externe Vertrauensgrenze, keine neue
App-Authentisierung. Runbook/Pruefgrenzen: U1_R07_ADMIN_NOTFALL.md im App-Audit.


## Bank-Zuordnungsjournal (U2-02b2)

BankPaymentAllocation speichert neue Teilzuordnungen als eigenstaendige,
append-only Evidenz mit Betrag, Art, Forderung/Journalbuchung, Operator und Zeit.
BankTransaction.allocation_version bindet bestaetigte Teilauftraege an den
angezeigten Stand. PaymentAllocationService teilt dieselbe Kopf-/Zeilen-/Jahr-/
Forderungssperre und Commitgrenze wie BankImportService. Bestehender Einzelweg
schreibt ebenfalls Journalzeilen; Altbestand wird nicht automatisch rueckbefuellt.
Zuordnungsansicht zeigt gebuchte Anteile, Rest und vorgemerkte Rueckzahlung getrennt.
Vormerkung ist keine Ausgabe/Bankanweisung und bleibt offen bis zum gesonderten
Rueckfluss-/Korrekturablauf. Migration u202b220261018 separat, kein Live-Lauf.


### Versionierte Revision (App-Audit U2-04b)

AccountingRevisionService fuehrt lokale Revisionswechsel unter Jahressperre
atomar aus. AccountingRevision speichert pro Jahr/Fassung eingereichte
Journal-/Budget-/Belegreferenzen sowie Bestaetigung, Stellvertretung,
Ruecknahmegrund und Berichtreferenz. Alte RevisionApproval-Zeilen bleiben
unveraendert; FiscalYear.revision_approval liefert nur die aktuell gueltige
Bestaetigung. Historie ist separat lesbar.


### Berichts-Wiederaufnahme (U2-04c2)

AccountingReportService trennt fachliche Bestaetigung von PDF-/Drive-Abschluss.
AccountingRevision speichert exakte PDF-Bytes, reservierte Datei-/Ordner-ID,
Versuchszahl, Zeitpunkt und Zustand. DriveStorageService.reserve_file_id und
upload_reserved_pdf sind ein eigener idempotenter Transport fuer diese Berichte;
generische Uploads bleiben unveraendert. Kein DB-Lock waehrend Remote-I/O.


### Ruecknahme von Importzuordnungen (U2-02c1)

BankAllocationReversal verbindet Grund, Person, Zeit und Bankversion mit
erhaltenen Zuordnungen/Buchungen. AllocationReversalService nimmt den gesamten
aktiven Zuordnungsstand atomar zurueck; Quellenbewegung und alte Zeilen werden
nicht geloescht. Zahlungsjahr und betroffene Forderungen werden frisch gesperrt.

Bestaetigte Rueckzahlungsueberschuesse: BankRefundConfirmation verknuepft die
Vormerkung mit der Einnahmenbuchung auf 3620. RefundConfirmationService prueft
Schreibrecht, aktuelle Bankversion und offenes Zahlungsjahr atomar.

BankRefundPayment verknuepft eine Ausgangszuordnung mit BankRefundConfirmation.
RefundPaymentService bucht den vorhandenen Ausgangsteilbetrag atomar auf 6710;
die Vormerkung liefert das Mitglied, die Ausgangsbewegung Datum und Jahr.

SecurityService.log_audit_event ist der optionale Legacy-Protokollhelfer mit
Savepoint fuer seinen INSERT. Kein Audit-Outbox-/Zustellversprechen; betriebliche
Fehlermeldung ohne SQL-Parameter oder sensible Nutzdaten. Recovery-/Onboarding-
und Dokumentloeschservices behalten ihre strengere atomare Audit-Grenze.

EventDeletionService prueft Event-/Teilnahmehistorie und fuehrt erlaubte
Eventloeschung inklusive verbindlichem Audit in einem Commit aus. Keine
Dokument-/Finanzkaskade und kein externer Drive-Zugriff.

CleanupParticipationService fuehrt einfache Bereinigungsantworten und Undo
unter Event-/Teilnahmesperre aus. Der signierte Sitzungseintrag enthaelt den
Vorstatus und einen Fingerabdruck des eigenen Nachzustands, keine freie
Wiederherstellung alter Teilnahmedatensaetze.


ClaimRefundPayment (U2-17c1b1) verknuepft eine echte Ausgangszuordnung mit
erhaltener MemberClaim und BillBroCorrection. Bruttoeingang bleibt im Claim;
aktive Rueckfluesse werden separat summiert. Keine neue Bankbewegung durch
das Modell. Finanzfreigabe und neuer Bankabgleich folgen in c1b2.

U3-01/B02: `PrivateReminderService` verwaltet ausschliesslich eigene private
Anzeige-Praeferenzen auf MemberClaim. Dashboard, Eventdetail und eigene Liste
verwenden denselben Service. Keine Zahlungsbestaetigung, Buchung oder Nachricht.
Migration u30120261021 ist additiv; verwendete Praeferenzen sperren Downgrade.


### Merch-Zielbasis und Legacy-Abgrenzung (U2-18a)

Die v2-Modellbasis stammt aus dem dokumentierten Commit c90082e. Lokale Integration
verwendet kanonische Tabellen merch_articles/variants/orders/order_items sowie
merch_rounds/items, suppliers/colors/sizes und supplier_invoices. Python-Klassen der
vier v2-Artikel-/Bestellmodelle tragen V2-Suffix, damit bestehende Legacy-Imports und
Routes unverändert arbeiten können. Die bisherigen Tabellen liegen nach Migration
u218a20261110 unter *_legacy, ihre IDs und MemberClaim.merch_order_id bleiben erhalten.
MemberClaim.merch_v2_order_id bindet neue Forderungen eindeutig an v2-Bestellungen.
Kein automatisches Kopieren oder Gruppieren von Altbestellungen; kein Cutover.

MerchRoundAction protokolliert Akteur, Requesthash, Eingaben und Vorher/Nachher atomar.
U2-18b ergänzt die vorhandenen Lieferantenrechnungstabellen um finanzielle
Positionszuordnung, unveränderliche Originalkosten, aktuelle Restbudgets und
MerchInvoiceCredit/MerchFinanceAllocation. Echte Zuordnungen bleiben im bestehenden
BankPaymentAllocation-/Booking-Journal; MemberClaim.refunded_rappen berücksichtigt
aktive v2-Rückflüsse. U2-18c1 ergänzt Wareneingang/Übergabe; Ersatz und Abschluss
folgen in U2-18c2.


MerchFulfillmentService führt echte Warenbewegungen getrennt vom Geldjournal.
MerchFulfillmentMovement referenziert definitive Bestellposition, Akteur und
MerchRoundAction. Gegenkorrektur über eindeutige void_of_id, Originale erhalten;
keine automatische Erzeugung aus Altflags. Der Finanzsnapshot enthält auch dieses
Journal, damit physische Änderungen alte Gutschrift-/Bankvorschauen invalidieren.
MerchFinanceService prüft Mengen-/Historienkonsistenz und verhindert Gutschriften
unter noch vorhandenem physischem Bestand. Aktueller Erfüllungsstand ist aus
verbleibenden Mengen und belegtem Claim-Netto abgeleitet; keine stale Statusflags.
Migration u218c120261110 ausschliesslich additiv, keine Datenübernahme/Cutover.

MerchReplacementService ergänzt U2-18c2: unveränderliches konkretes Ersatzangebot,
eigene Mitgliederzustimmung, tatsächliche Lieferantenklärung der Verwaltung und
getrennte Finanzübernahme. MerchReplacement verknüpft Original-Rechnungsposition,
konkrete Variante, Mitglied und erzeugte Ersatzposition mit MerchRoundAction.
Originalpositionen, Forderungs-IDs und Cashjournal bleiben erhalten. Wiederholte
Ausführung in einer Bestellung ist für nachvollziehbare Ersatzpositionen möglich;
die OPEN-Bestellung erzeugt weiterhin höchstens eine Zeile je Sortimentseintrag.

MerchLifecycleService prüft Abschluss/Nachbearbeitung innerhalb der bestehenden
Mutationstransaktion. Alle normalen v2-Claim-Eingänge (Teilzuordnung und Einzelimport),
beide Rückflusswege, Lieferantenzahlungen, Waren- und Ersatzaktionen sowie Bankrücknahmen
werden berücksichtigt. Bankwege sperren nach Zahlungsjahr zuerst die Runde und
Rechnungen, danach Claims. Neue Linkhistorie vor Abschlussvalidierung ausfüllen.
GET schreibt keinen Abschluss. Keine produktiven Zugriffe oder Überweisungen.

MerchSupplierFailureService ergänzt U2-18d: signierte Folgenvorschau je betroffenem
Mitglied/Rechnung, gesamter Lieferantenstorno über mehrere Rechnungen einer Runde
in einer Transaktion. Parent-Aktion supplier_failure verbindet bestehende credit-
Gutschriftnachweise; vorhandene Bank-/Refundwege und Lifecycle bleiben massgeblich.
Keine zusätzliche Datenstruktur oder automatische Zahlung.

MerchInvoiceClassificationService ergänzt U2-18e: reiner Vergleich und separat
bestätigte einmalige finanzielle Zuordnung eines vorhandenen Lieferantenbelegs.
MerchFinanceService.invoice_projection/stage_invoice werden mit Neuanlagen geteilt;
Budgets können hypothetische Rechnungszeilen ohne ORM-Mutation projizieren.
Vorhandene ID/Drive-Referenz/Dateiname/Erfassungszeit bleiben. Kein neues Schema,
kein Zugriff auf Dateiinhalt und keine Änderung an DocumentPolicy oder Drive.

NavigationService liefert ein gemeinsames, rein darstellendes Navigationsmodell
(Dashboard/Events/GGL/Verein) und Aufgabenbereich für jeden bekannten Blueprint.
Exakte Endpunktausnahmen vor Blueprintzuordnung, Kontokontext getrennt. Globaler
Context-Processor und _primary_nav_links.html versorgen Sidebar/Bottom-Nav mit
identischen Links/Icons/ARIA-Zuständen. Keine DB-, Session- oder Rechteprüfung
ersetzt; öffentliche Seiten verwenden weiterhin ihren eigenen Rahmen.

Der gemeinsame Tabs-Controller enthält URL-/Historyauflösung (U4-02) und Tastatur-/
Semantiklogik (U4-03) für explizit gepaarte lokale Widgets. Servergeladene Leisten
bleiben echte Seitennavigation. Die eigenständige Hamburg-Seite lädt denselben
Controller für ihre lokalen Tagesbuttons; deren Programminhalt/URL bleiben unverändert.
Der Versionshelfer berücksichtigt neben base.html nun auch dieses Standalone-Template.

Der kleine native Disclosure-Controller (U4-04) wird über base.html versioniert
geladen und ersetzt die fünf Inline-Steuerungen in Events/GGL/Buchhaltung.
Acht Details-Instanzen einschliesslich des Kontenplan-Partials deklarieren vorhandene
Session-Keys und explizite GET-/Link-Schliessaktionen. Idempotentes init(root) wird
am bestehenden Events-AJAX-Mount aufgerufen; delegierte Aktionen erfassen neue
Nachkommen. Keine neue Abhängigkeit, kein Backend-/Rechte-/DB-Verhalten.
Die Legacy-Statistikvorlage ist kompatibel migriert; /accounting/stats leitet
weiterhin zum aktiven Statistik-Reiter um und rendert diese Vorlage nicht.

U4-05 entfernt 42 identische lokale lucide_icon-Definitionen; die vorhandene
Quelle partials/_lucide_icon.html versorgt nun auch Dashboard, Events/GGL,
Mitglied/Admin/Merch/Buchhaltung sowie öffentliche/Fehlerseiten. Auth/Docs
verwendeten diesen Import bereits. Bestehende fachliche Eventtyp-Wrapper bleiben
in ihren Templates und rufen das importierte dekorative SVG-Makro auf.

U4-06 ergänzt scripts/check_assets.py als unabhängigen read-only Offline-Preflight.
Es importiert nur Standardbibliothek und den bestehenden CSS-Builder, keine App/
Konfiguration. Manifestpfade bleiben innerhalb static, Hash-/Quellbytes, kanonisches
CSS-Bundle, PWA-Konstanten, versionsgebundene Shell-/Hamburg-URLs sowie konkrete
HTML-/SW-/Offline-/Webmanifest-Verweise werden geprüft. Keine Datei wird verändert.
Build-/Fingerprint-/Sprite-Zuständigkeiten bleiben getrennt; ein automatisierter
Gesamtbuild und dynamische Referenzauflösung sind weiterhin nicht implementiert.

U4-07 teilt die reine Standardbibliothek-Bytefunktion asset_bytes.canonical_bytes
zwischen Fingerprinter und Prüfer. Fingerprinter kann mit expliziter Repositorywurzel
in isolierten temporären Bäumen laufen, Standard-CLI bleibt unverändert. CSS-/JS-/
HTML-/SVG-Kopien werden mit LF statt CRLF gehasht/geschrieben, Quellen und andere
Dateitypen unverändert. Builderzuständigkeiten/Manifestfremdeinträge erhalten;
kein automatischer Gesamtbuild oder Rollback aller Dateiausgaben zugesichert.

U4-08 ergänzt build_assets.py als lokalen Ein-Befehl-Workflow. Static/Templates
werden ohne App/ENV in temporärem Baum gebaut. build_css.main(root),
update_pwa_version(version,root) und fingerprint_assets.main(root,files) erhalten
explizite Wurzeln/Dateigruppen bei unverändertem Einzel-CLI. Konkrete Abhängigkeiten
(etwa JS -> Push-Icons, Offline -> CSS/PWA) werden als DAG sortiert, Quellreferenzen
vor Hashgenerierung aktualisiert; gemeinsame Abschlussprüfung vor Ausgabe.
Keine Logo-/Sprite-Generatoren/Altdateilöschung oder Veröffentlichung. Übernahme
ist kein atomarer Deploy; Versionsänderungen bleiben explizit.

### GGL-Aufbereitung pro angeforderter Ansicht (A-104)

Native Tablinks zu ggl.index bereiten Tabelle, Performance oder Rennen separat
auf. Rangliste/Statistik je tatsächlich benötigter Saison einmal im Request;
keine Vorberechnung aller historischen Saisons. Ranglisten und Rennverlauf laden
Teilnahmen gesammelt, Personen werden im Batch zugeordnet. Performancehelper
bleibt auch ohne vorbereitete Daten eigenständig nutzbar. Gespeicherte Punkte/
Ränge bleiben unangetastet. Globaler Bereinigungskontext A-030 ist hiervon getrennt.

### Bereinigungsfortschritt bedarfsabhängig (A-030)

RetroCleanupService.get_cleanup_state bündelt Kandidaten, eigene Teilnahme und
eigene Bewertungs-IDs und liefert offene Queue/Fortschritt für den Cleanup-
Renderer. Bestehende Wrapper laden frisch; keine Privatdaten im globalen Cache.
Der Templatecontext fordert Fortschritt ausschliesslich im Dashboard an.
SQL-Abfragezahl wächst nicht je vergangenem Event; vollständige Kandidaten bleiben
im Speicher, keine neue Historybegrenzung oder PostgreSQL-Abnahme daraus ableiten.

### Begrenzte Buchhaltungs-Widgetlisten (A-105)

AccountingIndexService liefert read-only Seiten für Journal, Belege, aktuelle
Vereinsclaims, Importe, Kommentare und Beitragsbuchungen (25 Zeilen je Liste).
Alle freigegebenen Widgetpanels bleiben sofort vorhanden. Listenlinks erhalten
Jahr/Filter/andere Pageparameter; Finanzsummen und bestehende Voll-APIs/Exporte
bleiben vollständig. Journalbelege sind eine skalare Existenzmenge statt
Belegobjektladung je Buchung. Zeitreihe aggregiert Buchungstag/Richtung in SQL.
Claims verwenden vollständige skalare Gruppensummen und aktive Refundbatches,
aber nur 25 Detailmodelle; ClaimListItem delegiert Betragsproperties an die
bestehenden MemberClaim-Implementierungen ohne ORM-Cache oder Finanzmutation.
Vollständige skalare Claims-/Konfigurationsdaten bleiben grössenabhängig.


### Requestlokale Docs-Uploadkorrektur

POST /docs/upload rendert bei Validierungs-/bekannten Drivefehlern die schlanke
Vorlage docs/upload.html mit dem bestehenden Uploaddialog. Keine zusätzliche
Listing-/Breadcrumb-Driveabfrage für die Fehlerdarstellung; Formularkontext lebt
nur in dieser Antwort. Sicherheitsgates bleiben vor Rendering/Transport. Keine
neue Service-API, Schemaänderung, Sessionablage oder Hintergrundwiederholung.


### Dokumentensuche mit Requestgrenzen

DriveStorageService.search_files liefert SearchResults (listkompatibel, limited).
Scope und vom DocumentBrowserService bereitgestelltes Rechteprädikat liegen vor
dem Trefferlimit. Lokaler Pfadcache teilt Vorfahren; feste Seiten-/Metadaten-/
Tiefenlimits verhindern unbegrenzten Walk. Kein Cache/Index/Job über Requests.
Routes übernehmen explizite Suchzustände und Begrenzung in beide Suchtemplates;
kein Schema, neuer Transport oder neue Abhängigkeit. Details in CONVENTIONS.md.


### Live-Abgleich bei Dateiaktionen

DriveStorageService.restore_document hat zusätzlich einen eigenen begrenzten
Live-Zielpfadcheck ausserhalb des Archivs; keine Änderung der allgemeinen
Ancestryhelper anderer Verbraucher. move_document gleicht beim bereits erreichten
Live-Ziel abweichende lokale Parents ohne externen Move mit bestehendem
DOCUMENT_AUTO_SYNCED-Audit ab. Keine neue Tabelle/API oder gemeinsame Drive-/DB-
Transaktion; Rechte und Dokumentklassifikation bleiben getrennt erhalten.


## Rekonstruktion 06.12.2026

MerchOrderAttempt speichert nur Token-/Auswahlhash, Mitglied und gespeicherte
Legacy-Order. MerchOrderCreateService serialisiert Wiederholungen unter der
Mitgliedssperre und committet den Ergebnisnachweis atomar mit Order/Positionen.
GoogleEmailVerificationService prüft Adresskonflikte vor Nebenwirkungen; der
normalisierte Unique-Index schützt alle Konten. Private PostgreSQL-Prüfbasis in
scripts/run_postgres_checks.py ohne externe URL oder normalen Appstart.
Blueprintquellen demo.py/stats.py bleiben inaktiv; aktuelle und Legacy-Push-API
bleiben registriert, Testnotification führt zu member.technical.
