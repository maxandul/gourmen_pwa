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
├── css/                # main-v2.css (generiertes Bundle aus css/v2), public.css (öffentliche Seiten)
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
| `admin` | `/admin` | Vereinsverwaltung (UX-4: kein eigener Hub mehr, `/admin/` leitet auf den Verein-Hub `member.index`); Mitgliederliste, Seite eines Mitglieds (`admin.member_detail`, `/admin/members/<id>`; Zugang/Sicherheit/Drive darin nur für Admins) und Merch-Verwaltung `/admin/merch` (Runden, Sortiment, frühere Bestellungen) nur mit Bereich `merch_manage` (`merch_manager_required`: Admin, Marketingchef oder Bereichsfreigabe; seit U2, unverändert in UX-6a); die frühere Sicherheitsübersicht leitet auf das Mitglied; Bearbeiten, sensible Daten, Security, Mail-Test nur `Role.ADMIN` (`admin_required`) |
| `docs` | `/docs` | **Phase 03 + 09, seit UX-7:** Vereinsdokumente im Google Shared Drive zeigen, suchen und öffnen: Ordnerliste, Ordner mit Unterordnern und Dateien, Suche, Detail (nur Dateien mit App-Eintrag), Download, Hochladen als Formularseite in den offenen Ordner (`/docs/upload?folder=<id>`, Pflege/Admin), Admin «Drive abgleichen». Umbenennen, Verschieben, Archivieren, Wiederherstellen, Löschen und die Zuordnung (`/docs/classify`, `/docs/admin/deletions` leiten auf `/docs/`) gibt es nur noch im Drive. Sichtbar nur bei `DRIVE_FEATURE_ENABLED=true`. Spec: `docs/capabilities/drive.md` (Stand vor UX-7, siehe `docs/initiatives/ux-pakete/steckbriefe/DOKUMENTE.md`). |
| `calendar_feed` | (root) | **Phase 05:** Öffentlicher ICS-Feed pro Mitglied – `GET /calendar/<token>.ics` (ohne Login), Rate-Limit pro Token, `ETag`/`Cache-Control`. Spec: `docs/capabilities/calendar.md`. |
| `accounting` | `/accounting` | **Phase 04 + 04b:** Buchhaltung – Tab-Index (seit UX-5: Buchen/Journal/Planen/Abschluss; Kontenplan als eigene Seite), ZKB-CSV-Import mit Review-Warteschlange (Dedup, Sammelbuchungs-Splitting, Auto-Vorschläge), Offene Posten (`MemberClaim`), Buchungsworkflow, Beleg-Upload (alle aktiven Mitglieder, Ablage in Drive `Buchhaltung/{Jahr}/`), Revisions-Workflow (submit/approve + Revisorenbericht-PDF), Statistik, CSV/PDF-Export, Kontenplan-Verwaltung (Admin). Zugriff: `SCHATZMEISTER`/`RECHNUNGSPRUEFER`/`ADMIN` (Beleg-Upload: aktives Mitglied). Spec: `docs/capabilities/accounting.md`. |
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
- **`Document`** – schlanker DB-Cache zu einer Drive-Datei (**Phase 09**): `drive_file_id`, `drive_parent_id`, optional `uploader_id`/`event_id`, `last_seen_at`, `created_at`. Metadaten (Name, MIME, Groesse) kommen von der Drive-API; Archiv ist ein Ordner (`DRIVE_ARCHIVE_FOLDER_ID`), kein DB-Status mehr. Spec: `docs/capabilities/drive.md`.
- **`EventRating`** – Bewertung eines Events (Food/Drinks/Service)
- **`MerchArticle/Variant`** – Sortiment (Artikel, Ausführung); **`MerchRound/RoundItem/RoundOrder/RoundOrderItem`** – Bestellrunden (UX-6a, Migration `u60120261220`; `MemberClaim.merch_round_order_id`, `Receipt.merch_round_id`); **`MerchRoundOrderChange`** – Lieferausnahmen je Bestellung (UX-6b, Migration `u60220261224`: Storno, Ersatz, Fehlt, Nachlieferung, Ausfall, mit Beträgen vorher/nachher; `MerchRoundOrderItem.missing_quantity`); **`MerchOrder/OrderItem`** – frühere Bestellungen des alten Shops, nur lesen
- **`PushSubscription`** – Web-Push-Subscriptions pro Member+Gerät
- **`AuditEvent`** – Audit-Log sensibler Aktionen
- **`FiscalYear`/`Account`/`BudgetEntry`/`Booking`/`Receipt`/`RevisionComment`/`RevisionApproval`** – Buchhaltungsmodul (**Phase 04**): E/A-Rechnung mit Status-Lifecycle `open → in_review → closed`, Beträge in Rappen (Integer), Belege als Drive-Referenzen. Spec: `docs/capabilities/accounting.md`.
- **`BankStatementImport`/`BankTransaction`/`MemberClaim`/`MemberBankAlias`** – ZKB-Import und Offene Posten (**Phase 04b**): CSV-Import mit Dedup (ZKB-Referenz bzw. Content-Hash), Transaktions-Status `pending → booked/ignored`, offene Posten pro Mitglied (Beitrag/Essensanteil/Merch/Reise) mit Teilzahlungen, gelernte Bank-Aliase für Namens-Matching. Spec: `docs/capabilities/accounting.md` Sektion 11.

Detail siehe direkt im Code unter `backend/models/`.

## Service-Layer

Services in `backend/services/` sind die einzige Stelle für:

- Komplexe Business-Logik (BillBro-Kalkulation, GGL-Punkte)
- Verschlüsselung und 2FA (`SecurityService`)
- Externe Integrationen (Google Places, Web-Push, Resend/SMTP-Mail, Infomaniak Storage, Stripe, Meta)

**Routes** rufen Services, **Services** rufen Models. Routes enthalten keine Geschäftslogik außer Permission-Checks und Form-Handling.

Aktuelle Services:

| Service | Zweck |
|---|---|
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
| `BillBroDraftService` | Zahlungsgebundene Vereinskorrekturentwuerfe mit BillBroCorrectionDraft-Historie; Vorbereitung/Rueckzug ohne finanzielle Wirkung (U2-17c1a). |
| `BillBroCorrectionService` | Signierte Vorschau, unveraenderter Ausgangsstand und atomare unbezahlte Rechnungs-/Gesamtbetrag-/Zahlweg-/Ess-Typ-/Anwesenheitskorrektur mit GGL-Vorschau und BillBroCorrection-Historie (U2-17b1/b2). |
| `BillBroStateService` | Erkennt Abschluss-/Anteils-/Forderungshistorie; gemeinsamer Route-Guard sperrt direkte Mutationen nach Abschluss (U2-17a). |
| `BillBroShareService` | Exakte gewichtete Restverteilung, gespeicherte Einzelanteile und atomarer Erstabschluss mit Forderungen (U2-12). |
| `MerchRoundService` | **UX-6a:** Bestellrunden – Schritte, Beträge (Eigenanteil = Warenwert − Zuschuss, Zuschuss höchstens Warenwert), Bestellen/Ändern/Stornieren, Preise festlegen mit Offenen Posten (idempotent, je Runde einmal), Beleg zuordnen, Übergabe, Abbruch, Sammelliste/CSV, Push beim Öffnen. Jede Verwaltungsaktion prüft `merch_manage`, sperrt die Runde und schreibt ein Audit-Ereignis. |
| `MerchExceptionService` | **UX-6b:** Lieferausnahmen je Bestellung – Position stornieren, Ersatz anbieten (wirkt mit Zustimmung des Mitglieds), fehlende Menge und Nachlieferung, Ausfall einer Ausführung für alle. Vorschau Vorher/Nachher, Sperre der Runde, Audit `MERCH_ROUND_ORDER_CHANGE`; der Offene Posten folgt dem neuen Eigenanteil, Zuviel wird Rückzahlungsbedarf (über `ClaimRefundService`). |
| `MerchOrderStatusService` | Gemeinsame atomare Vorwaertswechsel mit Forderung und stabilem Lieferzeitpunkt, keine implizite Finanzkorrektur (U2-16a). |
| `MerchVariantService` | Normalisierte Auswahl, stabile IDs/Preise, Deaktivierung und gesicherte Bestellbezeichnungen bei Artikelpflege (U2-14). |
| `MerchPriceService` | Exakte nichtnegative Katalogpreise vor Artikel-/Variantenmutation (U2-11). |
| `MoneyService` | Beträge in Rappen rechnen, Rundung, Trinkgeld-Regeln |
| `PlacesService` | Google-Places-Lookup für Restaurant-Daten |
| `MailService` | Transaktionale E-Mails (Resend HTTPS oder SMTP) |
| `PushNotificationService` | Web-Push-Versand via pywebpush, Subscription-Mgmt |
| `VAPIDService` | VAPID-Key-Bereitstellung für Push |
| `CronService` | Reminder-Trigger (3-Wochen, Montag, Rating-Tag) |
| `NotifierService` | In-App-Notifications |
| `MonatsessenStatsService` | Statistiken über Monatsessen |
| `RatingPromptService` | Logik wann Rating angezeigt wird |
| `RetroCleanupService` | Datenbereinigungs-Workflow für Member |
| `DriveStorageService` | Google Shared Drive – Drive-Browser (**Phase 09**): `list_folder`, Breadcrumb, Volltextsuche (seit UX-7 mit Ordnerfilter je API-Seite, Grenze 50 passende Treffer, `SearchResults.incomplete`), Upload mit Zielordner, Move/Archive/Restore (seit UX-7 ohne Route), Auto-Sync/Resync, Member-Invite/Removal. Sanitization (`sanitize_drive_filename`, `sanitize_svg_bytes`), MIME-Allowlist, 100 MB Limit, transientes Retry mit `tenacity`. Spec: `docs/capabilities/drive.md`. |
| `CalendarFeedService` | **Phase 05:** RFC-5545-iCal-Feed aus veröffentlichten Zukunfts-Events (`icalendar`), Token-Lifecycle (`Member.ical_token`), `ical_sequence`-Bump bei kalender-relevanten Feldänderungen. Spec: `docs/capabilities/calendar.md`. |
| `AccountingService` | **Phase 04 + 04b:** Buchhaltung – Konten, Geschäftsjahre (Status-Lifecycle, Budget-Vorschlag und Vorjahresbeitrag bei Jahreseröffnung, auch bei automatischer Anlage über `get_or_create_fiscal_year`; Jahresbeitrag offener Jahre änderbar), Buchungen, Budget vs. Ist, Belege (Drive-Upload via `DriveStorageService` nach `Buchhaltung/{Jahr}/`), Offene Posten (`MemberClaim`: Erzeugung für Beiträge/BillBro/Merch, Begleichen, Eingangs-Bestätigung), Revisions-Kommentare, Statistik-Auswertungen, CSV-Export. Spec: `docs/capabilities/accounting.md`. |
| `AccountingPdfService` | **Phase 04:** Revisorenbericht und Jahresabschluss als PDF (`reportlab`, pure Python). Saemtlicher PDF-Code isoliert in `backend/services/accounting_pdf.py`. |
| `BankImportService` | **Phase 04b:** ZKB-CSV-Import – Parsing (UTF-8/CP1252, Sammelbuchungs-Splitting, EUR→CHF-Verteilung), Dedup (ZKB-Referenz/Content-Hash), Auto-Vorschläge (Konto/Mitglied/Posten/Event), Verbuchen inkl. Claim-Abgleich und Aufrundungs-Split, Alias-Lernen. Code: `backend/services/bank_import.py`. Spec: `docs/capabilities/accounting.md` Sektion 11. |
| `navigation.nav_area_for` | **UX-1a:** ordnet jeden Endpunkt einem Bereich der Hauptnavigation zu (`dashboard`, `events`, `ggl`, `verein` oder keiner). Reine Funktion ohne DB; per Context-Processor `inject_nav_area` als `nav_area` in allen Templates. Code: `backend/services/navigation.py`. |
| `EventOrganizerService` | **UX-2:** Wer ein Event organisiert, ist dabei. `ensure_attending(event)` setzt die Zusage der Organisation (Erfassen, Jahresplanung, Wechsel), solange BillBro offen ist; die Meldungen fuer abgelehnte Absage / «Abwesend» liegen daneben. Code: `backend/services/event_organizer.py`. Regel: `docs/DOMAIN.md`. |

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
- **Basis-Healthcheck** `GET /health` nur in der App-Factory (`backend/app.py`), **vom Rate-Limit ausgenommen** (`limiter.exempt`): Railway prüft die Route laufend von einer einzigen internen Adresse; mit den Standard-Limits antwortete sie mit 429 und neue Deployments wurden nie «healthy» (Vorfall 17.12.2026); **`GET /health/db`** (DB-Ping) bleibt am Public-Blueprint (`backend/routes/public.py`)

### Service-Worker Caching-Strategie

- **Release-Version** (Cache-Buster): `const VERSION` in `static/sw.js` und `const PWA_VERSION` in `static/js/pwa.js` (siehe `scripts/update_pwa_version.py`)

| Request-Typ | Strategie | Cache | Begründung |
|---|---|---|---|
| **HTML / Navigation** | Netz mit `cache: 'no-store'` | kein | Bei Netzfehler nur neutrale statische Offline-Seite |
| **Zugelassene Static Assets** | Fingerprint: cache-first; sonst stale-while-revalidate mit `event.waitUntil` | aktueller STATIC_CACHE | Same-Origin, statische Pfade/Endungen, Query nur `v`, keine Authorization/Range |
| **API / sonstige GETs** | network-only mit `cache: 'no-store'` | kein | Keine privaten Offline-Antworten, kein dynamischer Cache |
| **Offline-Fallback** | aktueller STATIC_CACHE, kein globales `caches.match` | STATIC_CACHE | JSON/503 fuer APIs, Text/503 fuer andere GETs; HTML kann neutrale Offline-Seite zeigen |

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
   - `controllerchange`-Listener triggert genau **einmal** ein `window.location.reload()` (Reload-Guard `_reloadingForUpdate`);
   - die allererste Aktivierung (vorher kein Controller) reloadet **nicht**, weil die Page bereits korrekt laeuft.

Praktische Konsequenz: Ein neuer Deploy braucht keinen manuellen Cache-Clear mehr. Tab offen lassen → spaetestens beim naechsten Update-Check (alle 5 min oder beim Fokus) installiert sich der neue SW, claimt die Page und reloadet einmal.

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
| **Infomaniak** | Domain/DNS, Object Storage | aktiv |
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
    → für jeden Member mit Push-Subscription:
        → PushNotificationService.send_push_notification(...)
    → Audit-Log
```

## Bekannte Schwächen

- **Drei Hilfs-Routes** (`init_db`, `migrate`, `test_migrate`): einmalige Migration-Helper, sollten bei Cleanup entfernt werden.
- **Tests**: aktuell kein automatisches Test-Setup. Manuell + Production-Smoke-Testing.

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
Seit UX-6b (Migration `u60220261224`) hat eine Rückzahlung genau eine Quelle:
`correction_id` (BillBro-Korrektur) oder `merch_change_id` (Merch-Ausnahme mit
Geldfolge); `matches_claim()` prüft die Zugehörigkeit für Nachweis und Storno.

U3-01/B02: `PrivateReminderService` verwaltet ausschliesslich eigene private
Anzeige-Praeferenzen auf MemberClaim. Dashboard, Eventdetail und eigene Liste
verwenden denselben Service. Keine Zahlungsbestaetigung, Buchung oder Nachricht.
Migration u30120261021 ist additiv; verwendete Praeferenzen sperren Downgrade.
Stand 18.12.2026: `PrivateReminderService` und die zugehoerige Oberflaeche sind
auf Wunsch des Nutzers entfernt (`backend/services/private_reminders.py`
geloescht). Die drei Spalten `private_reminder_*` auf MemberClaim bleiben als
ungenutzte Altfelder, bis eine eigene Migration sie entfernt.
