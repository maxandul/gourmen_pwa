# App-Audit und Zielbild fuer Refactoring / Redesign

## Aktuelle Arbeitssteuerung (06.12.2026)

Aktuelle Branch **recovery/app-audit-20261206**, ursprüngliche Branch auf 1bda9a5
unverändert. [Rekonstruktionsnachweis](RECOVERY_2026_12_06.md),
[Startauftrag](START_NEXT_AGENT.md), [Release-Entwurf](ABS_08_RELEASE_ENTWURF.md),
[141-Zeilen-Abgleich](ABS_08_ABNAHMEABGLEICH.csv). D-01/D-02 entschieden; keine
weitere lokale Refactoringfolge. Reale PostgreSQL-/Geräte-/Betriebsabnahmen offen.

## Nachweisregister der lokalen Umsetzung (12.11.2026)

Der aktuelle Auftrag umfasst die fortlaufende lokale Umsetzung entlang des Plans.
Die folgenden älteren Planungsstände bleiben als Verlauf erhalten; keine
Veröffentlichung oder externe Ausführung ist damit freigegeben.

| Paket | Status | Branch und Nachweis |
|---|---|---|
| ABS-14 Schemaausgleich | Migration und PostgreSQL-Tests umgesetzt | [Nachweis und Produktionsgrenzen](ABS_14_SCHEMA_AUSGLEICH.md). |
| ABS-13 PostgreSQL 17 und Vollvergleich | Vergleich ausgefuehrt; Schema nicht kongruent | 13 bisherige Faelle auf PG17.12 bestanden, neuer Schema-Test rot. 61 Tabellen vorhanden; zwei fehlende Spalten und drei Enumvertraege, weitere Namens-/Layout-/Defaultdifferenzen vollstaendig protokolliert. [Befunde](ABS_13_SCHEMABEFUNDE.md), [Ausfuehrung](ABS_13_POSTGRES17_SCHEMAVERGLEICH.md). Produktion unveraendert. |
| ABS-12 PostgreSQL-Ausfuehrung | 13/13 auf PostgreSQL 16.16 bestanden; weiterfuehrende Abnahmen offen | Erster echter Lauf fand fehlende historische Enum-Anlage; separat in 3f8dcb0 korrigiert. Zweiter Lauf neun Online-/vier native Faelle erfolgreich, Produktionsdeployments unveraendert. [Nachweis und Protokolle](ABS_12_POSTGRES_AUSFUEHRUNG.md). |
| ABS-11 separate PostgreSQL-CI | lokal vorbereitet; Push-/Lauffreigabe fehlt | Zwei frische GitHub-hosted Testjobs fuer neun Online-/vier native Faelle mit Commit-/Runtimeprotokoll. YAML/Bash lokal geprueft, kein PostgreSQL-Lauf. [Konkreter Freigabeumfang](ABS_11_POSTGRES_CI.md). |
| ABS-10 PostgreSQL-Konkurrenzabnahmen | vorbereitet; lokal gepruefte Steuerung, kein PostgreSQL-Lauf | Fuenf neue Adress-/Einmalcode-/Deployrennen, genaue Blockiererbeobachtung, Workerzeitlimits und Fehlerexit bei Pflicht-Skip. 67 lokale Tests bestanden, 13 PG-Skips; [Nachweis](ABS_10_POSTGRES_KONKURRENZ.md). |
| ABS-09 Zielruntime und Migrationssperre | lokal geprueft; PostgreSQL/Betrieb offen | Neuinstallation auf Python 3.11.9, Requests-/ReportLab-Abhaengigkeit gebunden, Migrationslock-Verbindung bis Upgrade-Ende gehalten, authentifizierter Runtimecheck mit Soll/Ist und Exitstatus. 2925 Python bestanden, acht PG-Skips, 247 JS und Assetcheck gruen, 19 Runtime-GETs bestanden. [Nachweis](ABS_09_RUNTIME_DEPLOY.md). |
| RECOVERY 06.12.2026 | rekonstruiert und lokal geprüft; externe Abnahmen offen | Bestellversuche, GGL, Hauptaktionen, Icon-Sammler und PG-Vorbereitung; Google-Unique-Regel umgesetzt, bisherige Reminder-Fenster bestätigt. 2915 Python bestanden / acht PG-Skips, 247 JS und Assetcheck grün. [Nachweis](RECOVERY_2026_12_06.md). |
| ABS-03 / A-111/A-114: Reminder-Wiederholung und Nachholfenster | A-111 lokal behoben; A-114 am 06.12. für diesen Release entschieden | A-111 schützt geplante Geräteversuche dauerhaft vor Duplikaten. Eindeutige Provider-Ablehnungen sind gezielt wiederholbar, unbestätigte Ausgänge bleiben sichtbar. A-114: bestehende Zeitfenster am 06.12.2026 für diesen Release bestätigt; kein Nachholen beauftragt. Frühere Prüfzahlen bleiben Paketgeschichte. 159 breite, 12 gezielte und 247 JS-Prüfungen grün. [Nachweis](ABS_03_CRON_WIEDERHOLUNG.md). |
| ABS-01 / A-121: Sicherung der Backup-Codes | vorhandene Korrekturen frisch geprüft; externe Abnahmen offen | Einmalanzeige, Einmalverbrauch, lokale Kopierpfade und Sicherungsbestätigung frisch geprüft. 58 Python-/247 JS-Prüfungen und Assetcheck grün. Browser, Drucker und echte Zwischenablage offen. [Nachweis](ABS_01_BACKUP_CODE_SICHERUNG.md). |
| ABS-01 / A-110/A-113: Sichere Places-Logs und Cron-Testzugang | vorhandene Korrekturen frisch geprüft; externe Abnahmen offen | Places-Logs/Fehlerantworten und Cron-Testsperre mit ProductionConfig frisch bestätigt. Freigeschalteter Test-Cron meldet fehlgeschlagene Läufe mit HTTP 500. 87 Python-Prüfungen grün. [Nachweis](ABS_01_PLACES_CRON_SICHERHEIT.md). |
| ABS-01 / A-096: Restaurantidentität in der öffentlichen Hitlist | behoben und lokal geprüft; externe Abnahmen offen | Öffentliche Hitlist aggregiert pro gespeicherter Place-ID oder konservativem manuellem Schlüssel. Namenswechsel bei gleicher ID erhalten Bewertungen, gleichnamige Filialen bleiben getrennt. 35 Python-Prüfungen grün. [Nachweis](ABS_01_RESTAURANT_IDENTITAET.md). |
| ABS-01 / A-095: Öffentliche Fehlerzustände und Suchkontext | behoben und lokal geprüft; externe Abnahmen offen | Landingpage und Hitlist melden einen Datenausfall als HTTP 503/no-store mit sicherem Log. Suchbegriff, Sortierung und Seite bleiben bei Retry erhalten. 10 Python-/244 JS-Prüfungen und Assetcheck grün. PWA 3.16.90. [Nachweis](ABS_01_PUBLIC_FEHLERZUSTAND.md). |
| ABS-01 / A-094: Zürcher Eventtag in öffentlicher Ansicht und Dashboard | behoben und lokal geprüft; externe Abnahmen offen | Landingpage, Hitlist und Dashboard teilen die Zürcher Mitternachtsgrenze. Datum-only-Events bleiben am Eventtag kommend. 31 Python-Prüfungen mit Sommer- und Winterzeit bestanden. [Nachweis](ABS_01_EVENT_TAGESGRENZE.md). |
| ABS-01 / A-093: Dokumentzuordnung bei Wiederherstellung | behoben und lokal geprüft; externe Abnahmen offen | Drive-Abgleich erhält App-ID, Uploader und Event bei vorübergehender Abwesenheit und reaktiviert dieselbe Datei. Rechte, Audit und ausdrückliche Löschregeln geprüft. 180 Python-/241 JS-Prüfungen und Assetcheck grün. Migration separat in 20c9181. [Nachweis](ABS_01_DOKUMENT_WIEDERKEHR.md). |
| ABS-01 / A-091/A-092: Drive-Fehler und Upload-Zuordnung | A-091 behoben und A-092 frisch geprüft; externe Abnahmen offen | A-091 fängt Drive-Fehler bei Dokumentaktionen, Upload, Detail und Abgleich kontrolliert ab. A-092 weist falsche Eventzuordnungen vor Datei- und DB-Anlage ab. 172 breite und danach 28 gezielte Python-Prüfungen, 241 JS-Prüfungen und Assetcheck bestanden. [Nachweis](ABS_01_DRIVE_FEHLERVERTRAG.md). |
| ABS-01 / A-088 bis A-090: Google-Adresse, Drive-Widerruf und letzter Admin | vorhandene Korrekturen frisch geprüft; externe Abnahmen offen | Zwei neue Abläufe prüfen Adresswechsel mit altem Link, fehlgeschlagenem Widerruf, Admin-Wiederholung und Einladung sowie die Adminübergabe mit anschliessendem Entzug. 85 Python-Prüfungen bestanden. [Nachweis](ABS_01_DRIVE_ZUGANG.md). |
| ABS-01 / A-084 bis A-087: Mitgliederdaten und Formularvalidierung | vorhandene Korrekturen frisch geprüft; externe Abnahmen offen | Fünf neue Fälle prüfen Mail- und Zahlenfehler mit Folgekorrektur sowie geschützte sensible Formulare nach Lesefehler. 145 Python-Prüfungen und weitere 17 Prüfungen zur Hauptmail bestanden. [Nachweis](ABS_01_MITGLIEDERDATEN.md). |
| ABS-01 / A-075 bis A-083: Anmeldung, Step-Up und MFA | vorhandene Korrekturen frisch geprüft; externe Abnahmen offen | Zwei neue Abläufe prüfen Backup-Code, Pflichtpasswortwechsel und Step-Up sowie bestätigten MFA-Reset, neue Codes und Gerätewiderruf. 224 Python-/241 JS-Prüfungen und Assetcheck bestanden. [Nachweis](ABS_01_AUTHENTIFIZIERUNG.md). |
| ABS-01 / A-071, A-072 | vorhandene Korrekturen frisch geprüft; externe Abnahmen offen | Die Belegauswahl und manipulierte Zuordnungen folgen den Event- und Finanzrechten. Vier neue Uploadabläufe mit CSRF und vollständigem Redirect prüfen «Meine Belege» und das Buchungsdetail. 70 Python-Prüfungen bestanden. [Nachweis](ABS_01_BELEGAUSWAHL_RUECKKEHR.md). |
| ABS-01 / A-067, A-068 | vorhandene Korrekturen frisch geprüft; PostgreSQL/Browser/Drive offen | Historische Konten und Richtungssummen stimmen mit Journal und Budgetvorschlag überein. Altfassung und gespeicherte PDF-Bytes bleiben bei Berichtswiederholung erhalten. Vier neue Ablauf-/Routenprüfungen, 120 Python-/241 JS-Prüfungen und Assetcheck bestanden. [Nachweis](ABS_01_KONTOHISTORIE.md). |
| ABS-01 / A-061, A-062, A-063, A-064, A-065 | vorhandene Korrekturen frisch geprüft; externe Abnahmen offen | A-061/A-062/A-063/A-064/A-065 lokal frisch geprüft: Vorhandene U2-02b/c- und U2-03a/b-Korrekturen erhalten CSV-/Identitätsprüfung, konsistente Zahlungszuordnung und Rücknahmehistorie. Zwei neue verkettete Import-/Teilzahlungs-/Rücknahme-/Neuzuordnungs- und echte SQLite-Fehler-/Rollback-/Retryfälle; keine Produktivlogik geändert. 161 Python-/241 JS-Prüfungen und Assetcheck bestanden. [Nachweis](ABS_01_BANKIMPORT_KORREKTUR.md); PWA 3.16.89 unverändert, PostgreSQL/Browser/echter Bankexport offen. |
| ABS-01 / A-059, A-066, A-069, A-070, A-073, A-074 | vorhandene Korrekturen frisch geprüft; externe Abnahmen offen | A-059/A-066/A-069/A-070/A-073/A-074 lokal frisch geprüft: Vorhandene U2-04a/b/c-Korrekturen erhalten Jahressperren, versionierte Bestätigung und eingefrorene Werte/Berichte. Drei neue vollständige Zwei-Fassungen-/verspäteter Berichtretry- und echte SQLite-Fehler-/Rollback-/Retryfälle; keine Produktivlogik geändert. 109 Python-/241 JS-Prüfungen und Assetcheck bestanden. [Nachweis](ABS_01_REVISION_PRUEFSTAND.md); PWA 3.16.89 unverändert, reale Drive-/PostgreSQL-/Browserabnahme offen. |
| ABS-01 / A-057, A-058, A-060 | vorhandene Korrekturen frisch geprüft; PostgreSQL/Browser offen | A-057/A-058/A-060 lokal frisch geprüft: Vorhandene U2-01/U2-02a-Korrekturen erhalten exakte Rappen, gespeicherte Jahresgrenzen und atomare Importverbuchung. Fünf neue Datumsgrenzen-/späte SQLite-DBAPI-Fehler-/vollständige Finanzsnapshot-/Retryfälle; keine Produktivlogik geändert. 99 Python-/241 JS-Prüfungen und Assetcheck bestanden. [Nachweis](ABS_01_BUCHUNGSWERTE_IMPORT.md); PWA 3.16.89 unverändert, PostgreSQL/Browser offen. |
| ABS-01 / A-049, A-051, A-053 | vorhandene Korrekturen frisch geprüft; PostgreSQL/Browser offen | A-049/A-051/A-053 lokal frisch geprüft: Vorhandene U2-11/U2-13/U2-16a-Korrekturen erhalten exakte Rappen, lesende GETs und atomare Status-/Forderungswechsel. Sechs neue verkettete Rappen-/Nullpreis-/Teilzahlungs-/Retry- und echte SQLite-Fehlerfälle für beide Statusendpunkte; keine Produktivlogik geändert. 210 Python-/241 JS-Prüfungen und Assetcheck bestanden. [Nachweis](ABS_01_MERCH_BETRAEGE_LESEWEGE.md); PWA 3.16.89 unverändert, PostgreSQL/Browser offen. |
| ABS-01 / A-050, A-054, A-055 | vorhandene Korrekturen frisch geprüft; PostgreSQL/Browser offen | A-050/A-054/A-055 lokal frisch geprüft: Vorhandene U2-14/U2-15-Korrekturen erhalten Varianten-IDs, Preise und getrennte Snapshotherkunft. Vier neue verkettete Neuanlage-/Katalog-/Edit-, Unicode-Reaktivierungs- und Flushfehler-/Rollback-/Retryfälle; keine Produktivlogik geändert. 142 Python-/241 JS-Prüfungen und Assetcheck bestanden. [Nachweis](ABS_01_VARIANTEN_PREISBINDUNG.md); PWA 3.16.89 unverändert, PostgreSQL/Browser offen. |
| ABS-01 / A-048 | lokal geprüft; PostgreSQL/Browser offen | Gesamte Neuauswahl vor erstem INSERT validiert; keine leere/teilweise Bestellung, strikte Array-/Mengen-/Summengrenzen und aktive eindeutige Varianten. Ein Commit mit bestehenden Snapshots, vollständiger Rollback und escaped Eingabeerhalt. Gemeinsames Create-/Editformular ersetzt duplizierten Controller; Edit-Preisbindung erhalten. 403 Python-/241 JS-Prüfungen und Assetcheck bestanden; PWA 3.16.89 / pwa.8cd4f56f.js. [Nachweis](ABS_01_BESTELLVALIDIERUNG.md); PostgreSQL/Browser und A-052 separat offen. |
| ABS-01 / A-047 | lokal geprüft; Browser/PostgreSQL offen | Interne Statistik begrenzt nur EventRating-Auswahl auf allow_ratings=True. Restaurant-/Organisatorwerte, Rekorde und Trinkgeld-Bewertungsannotation folgen derselben Auswahl; Events, Teilnahme und Finanzen erhalten. Acht neue Prüfungen zeigen echten Rot-Grün-Nachweis und vollständige Wiederaktivierung ohne Datenverlust. 277 Python-/239 JS-Prüfungen und Assetcheck bestanden. [Nachweis](ABS_01_DEAKTIVIERTE_BEWERTUNGEN.md); keine Migration/Assetänderung. |
| ABS-01 / A-140, A-141 | vorhandene Korrekturen frisch geprüft; PostgreSQL/Geräte offen | Vorhandene U1v/U1q/U1r/R05-Korrekturen gegen aktuelle Aktivierungs-/Widerrufswege frisch geprüft. Zwei neue vollständige Aktivierungs-/Passwort-/TOTP-Abläufe mit und ohne MFA: kein Bypass, Faktor/Backup-Codes erhalten; keine Produktivlogik geändert. 101 Python-/239 JS-Prüfungen und Assetcheck bestanden. [Nachweis](ABS_01_AKTIVIERUNG_LINKWIDERRUF.md); PostgreSQL/Geräte offen. |
| ABS-01 / A-139 | vorhandene Korrektur frisch geprüft; Zustellung/PostgreSQL offen | Vorhandene U1x/U1y-Korrektur frisch abgeglichen: Mitglied/Link/Verbrauch vor Versand gespeichert; Statusfehler erhalten den Link, manuelle Ersetzung statt automatischem Retry. 76 Prüfungen einschliesslich 15 neuer Pre-Send-/echter Ergebnis-DB-Fehlerfälle bestanden, Assetcheck erfolgreich. Keine Produktivlogik geändert. [Nachweis](ABS_01_EINLADUNGSZUSTELLUNG.md); reale Zustellung/PostgreSQL offen. |
| ABS-01 / A-137, A-138 | lokal geprüft; PostgreSQL offen | A-138 speichert genau einen expliziten true/false-Zielzustand; bestätigte Wiederholung ohne neue Antwortzeit, Punkte, Commit oder Audit. Erstbestätigung fehlender Antwortzeit erhalten; fachliche Fehler rollen zurück. Bestehende A-137-Auditkorrektur frisch abgeglichen, kein neuer Auditmechanismus. 288 Python-/239 JS-Prüfungen und Assetcheck bestanden. [Nachweis](ABS_01_RSVP_ZIELZUSTAND.md); PostgreSQL-Parallelität offen. |
| ABS-01 / A-134, A-135, A-136 | lokal geprüft; Drive/Browser offen | Vier Dateidialoge mit vollständigem Dateinamen/aria-describedby. Restore lehnt Archiv/Nachkommen sowie unsichere Zielpfade vor Änderungen ab. Bereits erreichtes Live-Ziel gleicht abweichenden App-Parent einmal mit DOCUMENT_AUTO_SYNCED ab, ohne externen Move; konsistenter No-op unverändert. 401 Python-/239 JS-Prüfungen und Assetcheck bestanden. [Nachweis](ABS_01_DATEIAKTIONEN.md); PWA 3.16.88, reale Drive-/Browserabnahme offen. |
| ABS-01/ABS-03 / A-131, A-132, A-133 | lokal geprüft; Drive/Browser offen | Unterbaum-/Lesefilter vor 50 sichtbaren Treffern, maximal zehn Kandidatenseiten/200 Pfadabfragen und 80 Pfadebenen. Requestlokaler gemeinsamer Pfadcache; vollständige/kurze/fehlgeschlagene/begrenzte Suche unterscheidbar. 40 Treffer: ursprünglicher Einzelpfadhelfer 80 → Suchcache 3 Metadatenabfragen. 360 Python-, danach 38 Anschluss- und 226 JS-Tests bestanden; Gruppen überlappen. Assetcheck/PWA 3.16.87. [Nachweis](ABS_01_DOKUMENTENSUCHE.md). |
| ABS-01 / A-127 | lokal geprüft; Browser/Drive offen | Fehler-POST rendert denselben Uploaddialog geöffnet auf schlanker Korrekturseite; Titel/Event/Ziel samt Label bleiben requestlokal erhalten. Datei bewusst erneut auswählen. Rechte/CSRF und erfolgreicher Redirect erhalten; Validierung 422, Kontingent/Dienstfehler 503. Älteres ausgewähltes sichtbares Event bleibt ausserhalb normaler 50er-Auswahl erhalten. 237 relevante Python-, 90 nach Build und 226 JS-Tests bestanden; Gruppen überlappen. Assetcheck/PWA 3.16.86. [Nachweis](ABS_01_UPLOAD_FORMULARERHALT.md). |
| ABS-02/ABS-01 / A-126, A-128, A-129, A-130 | lokal geprüft; Browser/Screenreader offen | Native Disclosure-Buttons mit aria-expanded/controls, eindeutige Auswahl per aria-pressed, verschachtelte Zweige direkt nach ihrem Elternordner. Dialog schon beim Laden offen, sichtbarer Root-/Kindfehler und Retry; Öffnungs-/Versuchsgeneration sowie AbortController verwerfen verspätete Antworten. 164 relevante Python-Tests, 139 nach Assetbuild und 217 JS-Tests bestanden; Gruppen überlappen. PWA 3.16.85, Assetcheck erfolgreich. [Nachweis](ABS_02_ORDNERAUSWAHL.md). |
| ABS-03 / A-105 | lokal geprüft; Geräte/PostgreSQL offen | Sechs Widgetlisten auf je 25 Zeilen begrenzt; Belegindikatoren/Importstatus und Rückflüsse gesammelt. Vollständige Summen, CSV und lokale Tab-/Filterhistorie erhalten. 80 Posten: 425 → 33 SQL. 237 gezielte Python-Prüfungen, 147 nach Assetbuild, 51 Anschlussprüfungen und 198 JS-Prüfungen bestanden; Gruppen überlappen. Assetcheck/PWA 3.16.84. [Nachweis](ABS_03_BUCHHALTUNGSLISTEN.md). |
| ABS-03 / A-030 | lokal geprüft; PostgreSQL/Betrieb offen | Gemeinsamer frischer Kandidaten-/Teilnahme-/Bewertungsbestand statt Einzelqueries, Cleanup rendert daraus; Fortschritt nur im tatsächlichen Dashboardconsumer. 21 Events: 88 → 4 SQL; breite Gruppe 1421 Tests bestanden. [Nachweis](ABS_03_BEREINIGUNG_ABFRAGEN.md). |
| ABS-03 / A-104 | lokal geprüft; PostgreSQL/Betrieb offen | Ranglisten-/Rennteilnahmen und Member gesammelt, nur angeforderter nativer Tab und benötigte Saison einmal aufbereitet. Bei 30 Events Tabelle/Performance/Rennen 116/116/172 → 6/13/6 SQL. 113 Python-/197 JS-Prüfungen, Assetcheck. [Nachweis](ABS_03_GGL_SKALIERUNG.md). |
| ABS-03 / A-106 | lokal geprüft; Geräte/PostgreSQL offen | Legacy-Bestellkarten auf 25/Page begrenzt, Positionen mit einer Sammelabfrage statt 5/40 Einzelabfragen; Filter/Status-Rückkehr und vollständige Artikelaggregation erhalten. 203 Python-/197 JS-Prüfungen, Assetcheck/PWA 3.16.83. [Nachweis](ABS_03_BESTELLLISTEN.md). |
| ABS-03 / A-108 | lokal geprüft; Dienste/Geräte offen | Beide Places-GETs mit Connect-/Readlimit, sichere 504/503 statt falscher Leerresultate; zwei aktive Inlinecontroller mit 12-s-Abbruch, Retry und Schutz veralteter Antworten. 187 Python-/197 JS-Prüfungen, Assetcheck/PWA 3.16.82. [Nachweis](ABS_03_PLACES_TIMEOUT.md). |
| ABS-03 / A-109 | vorhandene Korrektur frisch geprüft; Zustellung offen | Vorhandene U1-R05c-Korrektur frisch zugeordnet: fehlender SMTP-Host/Zugang liefert success=False; 11 Recovery-/Mailstatusprüfungen bestanden, kein echter Versand. [Nachweis](ABS_03_MAILSTATUS_ABGLEICH.md). |
| ABS-03 / A-107 | lokal geprüft; Geräte offen | Offlinefallback und Templatekopie ohne automatische Navigation/Timer oder erfundene Synczeit; manueller Retry erhält URL. 108 Python-/181 JS-Prüfungen, Assetcheck/PWA 3.16.81. [Nachweis](ABS_03_OFFLINE_RUECKKEHR.md). |
| ABS-03 / A-103 | lokal geprüft; Geräte offen | Gemeinsamer Reloadguard erhält Formular-/Editorseiten und Bearbeitungsaktivität, dauerhaftes Hinweisbanner mit expliziter Bestätigung; manuelle Timer und Erstaktivierung geprüft. 158 Python-/175 JS-Prüfungen, Assetcheck/PWA 3.16.80. [Nachweis](ABS_03_UPDATE_FORMULARE.md). |
| ABS-03 / A-101, A-102 | lokal geprüft; Geräte offen | API-/JSON-Accept hat auch bei zusätzlichem HTML Vorrang: JSON/503/no-store; vorhandenes waitUntil mit Fehler/Cacheerhalt/Retry frisch belegt. 149 Python-/161 JS-Prüfungen, Assetcheck/PWA 3.16.79. [Nachweis](ABS_03_OFFLINEVERTRAG.md). |
| ABS-03 / A-124, A-125 | lokal geprüft; Client/PostgreSQL offen | Stabile gespeicherte DTSTAMP/LAST-MODIFIED, vollständiger Notiz-/Audience-Snapshot und gemeinsame Profil-/Admin-Eventversionen mit Rollback; bedingte HTTP-Header geparst. 161 Python-/157 JS-Prüfungen, Assetcheck erfolgreich. [Nachweis](ABS_03_KALENDERVERTRAG.md). |
| ABS-02 / A-056 | lokal geprüft; Geräte offen | Gruppierung im Legacy-Bestellungen-Tab erhält alle explizit gefilterten Status/Mitglieder und Summen; implizites BESTELLT und Member-Join-Abbruch entfernt, Lieferanten-Tab unverändert. 196 gemeinsame Python-Prüfungen bestanden. [Nachweis](ABS_02_MERCH_GRUPPIERUNG.md). |
| ABS-02 / A-123 | lokal geprüft; Geräte offen | Importhistorie nutzt bestehende begrenzte accounting-budget-table ohne Sticky und umbrechenden vollständigen Dateilink; Journal bleibt sticky. 169 Python-/157 JS-Prüfungen, Assetcheck/PWA 3.16.78. Reale Geometrie-/Touchabnahme offen. [Nachweis](ABS_02_IMPORTTABELLE.md). |
| ABS-02 / A-122 | lokal geprüft; Geräte offen | Vorhandene Paginierungsregeln unverändert in gemeinsames Komponentenbundle verlagert; Archiv und öffentliche Listen erhalten dieselben Regeln. Erste/mittlere/letzte Seite behält Suche/Jahr/Organisator und Fragment. 188 Python-/157 JavaScript-Prüfungen bestanden, Assetcheck/PWA 3.16.77. [Nachweis](ABS_02_ARCHIV_SEITENNAVIGATION.md). |
| ABS-02 / A-018b | lokal geprüft; Geräte offen | Profil-/Sensitive-/Eventkopien nutzen gemeinsame Feldfehler samt Prefixen, Custom-IDs und Hinweisen; Places-Fehler verweisen auf sichtbares Restaurantfeld. Profilidentität und Step-Up-Gates erhalten; A-018a/b im vereinbarten Umfang lokal geprüft. 257 Python-/157 JavaScript-Prüfungen bestanden, Assetcheck/PWA 3.16.76. [Nachweis](ABS_02_FELDFEHLER_PROFIL_EVENTS.md). |
| ABS-02 / A-018 | gemeinsamer Teil lokal geprüft; Anschluss b siehe unten | A-018a: Gemeinsame Makros und acht Accounting-/Adminvorlagen mit eindeutigen Fehler-/Hilfereferenzen. Konto-POST erhält Werte/aktuellen Tab, Fehlerdisclosure bleibt offen; Buchung öffnet erste fehlerhafte Stufe. A-018a/b im vereinbarten Umfang lokal geprüft, siehe Anschluss b. 254 Python-/157 JavaScript-Prüfungen bestanden; 14 gezielte Anschlussfälle separat, Assetcheck/PWA 3.16.75. [Nachweis](ABS_02_FELDFEHLER_GEMEINSAM.md). |
| ABS-02 / A-017 | lokal geprüft; Geräte offen | Event-Labels zeigen auf tatsächliche Select-IDs; drei aktive Merch-Formulare und dynamische Zeilen mit eindeutiger Artikel-/Zeilen-ID und sichtbarem Label. Entfernte Zeilen verursachen keine ID-Dopplung. 205 Python-/157 JavaScript-Prüfungen bestanden, Assetcheck/PWA 3.16.74. [Nachweis](ABS_02_FORMULARLABELS.md). |
| ABS-02 / A-099 | aktiver Teil korrigiert; drei ungenutzte Reste/visuelle Abnahme offen | Vier aktive ungültige Deklarationen auf bestehende Texttokens/Vererbung korrigiert; drei Stellen ohne Templateconsumer ausdrücklich in SP-01 zurückgestellt. 126 Python-/154 JavaScript-Prüfungen bestanden, Assetcheck/PWA 3.16.73. [Nachweis](ABS_02_AKTIVE_DESIGNWERTE.md). |
| ABS-02 / A-098 | lokal geprüft; Geräte offen | Manager/Toggle lesen denselben angewendeten DOM-Zustand; gespeicherte Wahl und initialer Hell-Standard erhalten. 173 Python-/154 JavaScript-Prüfungen bestanden, Assetcheck/PWA 3.16.72. [Nachweis](ABS_02_THEME_ZUSTAND.md). |
| ABS-02 / A-100 | lokal geprüft; Geräte offen | Public-Drawer schliesst beim Desktopwechsel mit sichtbarem Fokusziel/Expandedabgleich; keine unsichtbare Wiederöffnung oder Fokusübernahme beim geschlossenen Resize. 197 Python-/149 JavaScript-Prüfungen bestanden, Assetcheck/PWA 3.16.71. [Nachweis](ABS_02_PUBLIC_DRAWER.md). |
| ABS-02 / A-014 | Quell-/Seitenvertrag korrigiert; visuell offen | Sidebar und Inhaltsabzug teilen Breitentoken, nur angemeldete Nicht-Public-Shell reserviert Navigation. 195 Python-/144 JavaScript-Prüfungen bestanden, Assetcheck/PWA 3.16.70; Chromiumstart durch Socket-Sperre blockiert. [Nachweis](ABS_02_DESKTOP_SHELL.md). |
| ABS-02 / A-015 | lokal geprüft; Geräte offen | Event-Nachbarlinks und Buchhaltungs-Jahresfilter/Reset folgen ausgewähltem Tab und History; POST-/Panel-/Serverwege erhalten. Anschlusskorrektur Topbar-Pause bei nativen Dialogen. 267 Python-/144 JS-Prüfungen, Assetcheck/PWA 3.16.69. [Nachweis](ABS_02_TABKONTEXT.md). |
| ABS-02 / A-016 | lokal geprüft; Geräte offen | Native Chartdialoge in Events/GGL/Buchhaltung, Fokus-/Escape-/Rückkehrweg mit Chart-/Scroll-/Resize-Erhalt; 238 Python-/139 JS-Prüfungen, Assetcheck/PWA 3.16.68. [Nachweis](ABS_02_CHART_DIALOG.md). |
| ABS-02 / A-119, A-120 | lokal geprüft; Geräte offen | Technikstatus mit hidden/Liveregion und vorhandenem alert-Stil; natives Flash-Schliessen, Timerbereinigung und lesbare Warnungen/Fehler. 178 Python-/124 JS-Prüfungen, Assetcheck/PWA 3.16.67. [Nachweis](ABS_02_STATUS_FLASH.md). |
| ABS-03 / A-118 | lokal geprüft; PostgreSQL offen | Legacy-/aktuelle Registrierung teilen Endpoint-Upsert, stabile IDs und andere Geräte erhalten; 167 gemeinsame Prüfungen inklusive Rollback/Retry und Login/CSRF. [Nachweis](ABS_03_MEHRGERAETE.md). |
| ABS-03 / A-116, A-117 | lokal geprüft | Gemeinsamer aktueller Gerätesender/Cleanup für alte Aufrufer, keine Subscriptionverluste bei temporären Fehlern oder Logfallback-Erfolge; konkrete BillBro-Zahlen, 258 Prüfungen. [Nachweis](ABS_03_LEGACY_PUSH.md). |
| ABS-03 / A-112, A-115 | lokal geprüft; Betrieb offen | Cron-Teil-/Totalfehler bis HTTP-/CLI-Status, erfolgreiche Skips und 10-s-Webpush-Timeout an beiden Pfaden; 289 gemeinsame Prüfungen, danach 17 Grenzfälle. [Nachweis](ABS_03_VERSANDSTATUS_TIMEOUT.md). |
| ABS-01 / A-044 | lokal geprüft | Gemeinsame RSVP-Auswahl/Statistik und ursprüngliche Antwortzeit erhalten; 193 gemeinsame synthetische Python-Prüfungen, keine echten Pushes. [Nachweis](ABS_01_RSVP_AUSWAHL.md). |
| ABS-01 / A-034 | lokal geprüft; PostgreSQL offen | Bestehende Tages-/Planungstermine erkennen, stabile Organisatorfolge, gesamter Plan mit Rollback/Retry; 99 gemeinsame aktuelle Python-Prüfungen. [Nachweis](ABS_01_JAHRESPLANUNG.md). |
| ABS-01 / A-027, A-038, A-039 | lokal geprüft | Gemeinsame Ortsvalidierung, Leeren/Ersetzen samt JSON-/Website-Roundtrip und Zeiterhalt; 1220 breite Routenprüfungen, danach 99 aktuelle gemeinsame Event-/Planungsprüfungen; 117 JS und Assetcheck. [Nachweis](ABS_01_EVENTPFLEGE.md). |
| ABS-01 / A-028 | lokal geprüft | Bereinigungszusage behält Anlass bis zur Bewertung; sichtbare Queue und bestehende Fehler-/Undo-/Abschlusswege erhalten. 108 gemeinsame Python-Prüfungen. [Nachweis](ABS_01_BEREINIGUNGSKONTEXT.md). |
| ABS-01 / A-021, A-022, A-032 | lokal geprüft | Exakttipp-/Gleichstandsbelege zugeordnet, direkte Tipp-/RSVP-Ableitungen und Reset korrigiert; 495 breite Prüfungen, danach 95 frische Anschlussprüfungen. [Nachweis](ABS_01_GGL_ABGLEICH.md). |
| ABS-01 / A-001 | lokal geprüft | Alte BillBro-Einstiege und PDF-Platzhalter mit erhaltenen Zugriffsprüfungen zum aktuellen Event-Tab; 182 gemeinsame Python-Prüfungen. [Nachweis](ABS_01_BILLBRO_ALTWEGE.md). |
| U4-08 / A-008 | lokal geprüft | Ein-Befehl-Build mit topologischem Referenzabgleich und temporärer Validierung, 177 Python-/111 JS-Prüfungen; echter Wiederholungslauf ohne Änderungen. [Nachweis](U4_08_ASSET_BUILD.md). |
| U4-07 / A-008 | lokal geprüft | Kanonische Text-Fingerprints für CSS/JS/HTML/SVG, LF-/CRLF-Äquivalenz und strikte Zielprüfung; Bestand unverändert. 161 Python-/111 JS-Prüfungen bestanden. [Nachweis](U4_07_TEXT_FINGERPRINTS.md). |
| U4-06 / A-008 | lokal geprüft | Read-only Assetprüfung für Hash-/Quellkopien, CSS-Aktualität, PWA und konkrete Referenzen; zwei belegte CSS-Hashnamen ohne Inhaltsänderung korrigiert; 139 Python-/111 JS-Prüfungen, echter Checker Exit 0. [Nachweis](U4_06_ASSET_CHECK.md). |
| U4-05 / A-006 | lokal geprüft | 42 bytegleiche Icon-Makros durch vorhandenen Import ersetzt; Signatur/SVG/Sprite/ARIA und fachliche Wrapper erhalten; 375 Python-/111 JS-Prüfungen bestanden. [Nachweis](U4_05_ICONS.md). |
| U4-04 / A-005 | lokal geprüft | Gemeinsamer nativer Disclosure-Controller, acht bestehende Keys, explizite Filter-/Reset-/Aktionssteuerung, Storagefehler/AJAX/bfcache; 314 Python-/111 JS-Prüfungen bestanden. [Nachweis](U4_04_DISCLOSURES.md). |
| U4-03 / A-004 | lokal geprüft | Native Seitennavigation von lokalen Widgets getrennt, vollständige IDs/ARIA-/Tastatursteuerung einschliesslich Hamburg; 1289 breite Python-/72 JS-Prüfungen, nach letzter Profilkorrektur 122 gezielte Python-Prüfungen. [Nachweis](U4_03_TAB_ACCESSIBILITY.md). |
| U4-02 / A-003 | lokal geprüft | Explizite Tab-/Panelzuordnung, echte Standards bei Back/Forward, unveränderte native/sensible Servernavigation; 62 Python- und 55 JS-Prüfungen (29 neu). [Nachweis](U4_02_TAB_HISTORY.md). |
| U4-01 / A-002 | lokal geprüft | Zentrale Aufgabenbereiche und gemeinsames Linkmarkup für Sidebar/Bottom-Nav, aria-current und Kontokontext getrennt; 76 gezielte Python-Prüfungen, gemeinsam 1236 Python-/26 JS-Regressionen. [Nachweis](U4_01_BEREICHSNAVIGATION.md). |
| U2-18e | lokal geprüft | Vorhandene Lieferantenbelege mit erhaltener ID/Dateireferenz, genauer reiner Vorschau und separater Bestätigung klassifizieren; gemeinsamer Rechnungs-/Zuschusskern, keine doppelte Rechnung oder Dateirechte. 245 gemeinsame Merch-Prüfungen und gemeinsam 1236 Python-/26 JS-Regressionen; [Nachweis](U2_18_MERCH_RUNDEN.md). |
| U2-18d | lokal geprüft | Vollständiger Lieferantenausfall über mehrere Rechnungen/Mitglieder mit gemeinsamer Folgenvorschau und atomaren Gutschriften; keine Teilstornos bei spätem Fehler. Gemeinsam 1006 Python-/26 JS-Regressionen, gezielt 81 Prüfungen; [Nachweis](U2_18_MERCH_RUNDEN.md). |
| U2-18c2 | lokal geprüft | Konkretes Ersatzangebot, eigene Mitgliederzustimmung, getrennte Lieferantenklärung und Finanzübernahme; automatischer Rundenschluss und Nachbearbeitung über Waren-/Bankwege. Gemeinsam 1006 Python-/26 JS-Regressionen; zuvor 58 gezielte neue Prüfungen; Migration 9229229 separat. [Nachweis](U2_18_MERCH_RUNDEN.md). |
| U2-18c1 | lokal geprüft | Wareneingang, Teilübergabe, Retouren und nachvollziehbare Fehlerkorrektur; physische Retoure vor Gutschrift, Zahlung/Übergabe getrennt. 923 Python-Regressionstests, aktueller Mengenlauf 40 und 26 JS (überlappend); Migration ae40c48 separat; [Nachweis](U2_18_MERCH_RUNDEN.md). |
| U2-18b | lokal geprüft | Lieferantenrechnungen/Teilzahlungen 6650/6660, positionsgebundene Zahlungen, bestätigte Gutschriften und getrennte 3620-/6710-Rückflüsse mit erhaltener Historie; 885 Python-/26 JS-Tests, Migration ea1ba00 separat. [Nachweis](U2_18_MERCH_RUNDEN.md). |
| U2-18a | lokal geprüft | Merch-v2-Runden von Katalog bis Preisfreigabe, gedeckelter Zuschuss, Mitgliederforderungen und bestehender 3400-Bankabgleich; 837 Python-/26 JS-Tests, Migration 8a3bbe8 separat, Legacy erhalten. [Nachweis](U2_18_MERCH_RUNDEN.md). |
| U2-17c2d | lokal geprüft | Rücknahme mit Gegenposten, tatsächlichen Teil-/Folgejahreszahlungen und erneuter G1-Aktivierung; 589 Python-/26 JS-Tests, separate Migration 3dca007. [Nachweis](U2_17C2_GLAEUBIGERWECHSEL.md). |
| U2-17c2c | lokal geprüft | Erstaktivierung aller drei Wechselrichtungen, erhaltene Bankhistorie, getrennte Anrechnung, offene 6100-/6710-Posten und realer Auslagenabgleich; 553 Python-/26 JS-Tests, Migration b67e82e separat. [Nachweis](U2_17C2_GLAEUBIGERWECHSEL.md). |
| U2-17c2a–b | lokal geprüft | Vergleich, versionierte Entwürfe, Historie/Rueckzug und getrennte Finanz-Klaerungspruefung; 201 Python-/26 JS-Tests, Migration c55ceab separat; noch keine Aktivierung neuer Forderungen. [Nachweis](U2_17C2_GLAEUBIGERWECHSEL.md). |
| U3-03d2 | lokal geprüft | Optionale Eingabe/Reset und Kategorieanzahlen; 200 Python-/26 JS-Tests; Abschlussnachweis im [Vertrag](U3_03D_OPTIONALE_BEWERTUNG.md). |
| U3-03d1 | lokal geprüft | Nullable Kategorien und gleichgewichtete Aggregation; 98 Python-/26 JS-Tests; Migration 5ef7fed separat. [Nachweis](U3_03D_OPTIONALE_BEWERTUNG.md). |
| U3-03c | lokal geprüft | Bewertungsreminder beachten F8/Eventfreigabe und verlinken aufs registrierte Formular; 88 Python-Tests, Transport ersetzt. [Nachweis](U3_03C_BEWERTUNGSREMINDER.md). |
| U3-03b | lokal geprüft | Bewertungsfelder/Text bei Fehlern direkt erhalten, Eventbindung in Bereinigung; 142 Python-/24 JS-Tests; [Nachweis](U3_03B_EINGABEERHALT.md). |
| U3-03a | lokal geprüft | F8-Schreibrechte fuer vergangene Events und tatsaechliche Anwesenheit; 122 Python-/24 JS-Tests, Erweiterung separat im [Nachweis](U3_03_BEWERTUNG.md). |
| U3-02 | lokal geprüft | Dashboard verwendet Saisonrang inklusive Gleichstand; 61 Python-/24 JS-Tests. [Nachweis](U3_02_GGL_DASHBOARD.md). |
| U3-01 / B02 | lokal geprüft | Eigene private Anzeige ohne Zahlungsbestaetigung; 122 Python-/24 JS-Tests am 10.11.2026. Migration b9727e4 separat. [Nachweis](U3_01_PRIVATE_ERINNERUNG.md). |
| U2-17c1b2 | lokal geprüft | Finanzfreigabe mit erhaltenen Claims/Banknachweisen und separatem 6710-Abgleich; 196 Tests, erweitert 2, 24 JS. Private/Glaeubigerwechsel-Faelle bleiben offen. [Nachweis](U2_17C_ZAHLUNGSERHALT.md). |
| U2-17c1b1 | lokal geprüft | Brutto-/Rueckfluss-/Nettobilanz und Ruecknahme; 64 Tests, erweitert 9, 24 JS; Gesamtregression 1510 bestanden. Migration 16d8f3d separat. [Nachweis](U2_17C_ZAHLUNGSERHALT.md). |
| U2-17c1a | lokal geprüft | Zahlungsgebundene Vereinsentwuerfe ohne Finanzmutation; 138 Python-Tests, erweitert 22; 24 JS-Tests. Migration 0856609 separat. [Nachweis](U2_17C_ZAHLUNGSERHALT.md). |
| U2-03b / A-063: Importidentität | Lokal geprüft, mehrdeutige Dateien gezielt klären | Migration b8e38ec separat, 78 Python-Tests; [Nachweis](U2_03_IMPORTPRUEFUNG.md) |
| U2-04a | lokal geprüft | Budget/Jahressperren und Quelle/Ziel der Belegzuordnung; 103 Python- und 19 Worker-Tests bestanden, PostgreSQL/Browser offen. [Nachweis](U2_04_REVISIONSGRENZEN.md). |
| U2-04b | lokal geprüft | Versionierte Prüffassungen, erhaltene Bestätigungen/Kommentare, begründete Wiederöffnung und Admin-Stellvertretung. 72 und erweitert 60 Python-Tests, 19 Worker-Tests bestanden; Migration separat. [Nachweis](U2_04_REVISIONSGRENZEN.md). |
| U2-04c1 | lokal geprüft | Stabile Abschlusszahlen und PDF alter Fassungen; Vorjahresdifferenz sichtbar. 30 Python- und 19 Worker-Tests bestanden. [Nachweis](U2_04_REVISIONSGRENZEN.md). |
| U2-04c2 | lokal geprüft | Wiederholbarer Bericht mit persistierten PDF-Bytes und fester Drive-ID; 50 Python- und 19 Worker-Tests bestanden. Migration separat; reale Drive-Abnahme offen. [Nachweis](U2_04_REVISIONSGRENZEN.md). |
| U2-02c1 | lokal geprüft | Versionierte atomare Ruecknahme mit Historie und Forderungsabgleich; 62, danach 44 und abschliessend 18 gezielte Python-Tests sowie 19 Worker-Tests bestanden. Migration separat. [Nachweis](U2_02C_ZUORDNUNGSKORREKTUR.md). |
| U2-02c2a | lokal geprüft | Ausdruecklich bestaetigter Ueberschuss auf 3620, getrennt vom offenen Rueckzahlungsbedarf; 46 Python- und 19 Worker-Tests bestanden. Migration separat. [Nachweis](U2_02C_ZUORDNUNGSKORREKTUR.md). |
| U2-02c2b | lokal geprüft | Tatsächlicher Ausgang auf 6710 mit Teilrückzahlung, Jahreswechsel und Rücknahmegrenzen; 64 Python- und 19 Worker-Tests bestanden. Migration separat. [Nachweis](U2_02C_ZUORDNUNGSKORREKTUR.md). |
| U2-05 | lokal geprüft | Historische Konten erhalten, Richtungssummen und Vorjahresvorschlag konsistent; 88 und anschliessend 23 Python-Tests bestanden. [Nachweis](U2_05_KONTOAUSWERTUNG.md). |
| U2-06 | lokal geprüft | Optionalen Audit-Insert isoliert; 88 Regressionen und 10 erweiterte Audit-Tests bestanden. [Nachweis](U2_06_AUDITFEHLER.md). |
| U2-07 | lokal geprüft | Event, Teilnahme und Audit atomar; 23 und anschliessend 65 Tests bestanden. Fachhistorie bleibt erhalten. [Nachweis](U2_07_EVENTLOESCHUNG.md). |
| U2-08 | lokal geprüft | Strikte BillBro-Betragseingaben und korrigierbare Feldfehler; 63 Python- und 19 Worker-Tests bestanden. [Nachweis](U2_08_BILLBRO_BETRAEGE.md). |
| U2-09 | lokal geprüft | Konfliktsicheres Bereinigungs-Undo; 25 und anschliessend 67 Tests bestanden. [Nachweis](U2_09_BEREINIGUNG_UNDO.md). |
| U2-10 | lokal geprüft | Organisationswechsel bewahrt Teilnahme und Finanzhistorie; 33 Tests bestanden. [Nachweis](U2_10_ORGANISATORWECHSEL.md). |
| U2-11 | lokal geprüft | Exakte Merch-Preise und Eingabeerhalt; 92 Python-/19 Worker-Tests bestanden. [Nachweis](U2_11_MERCH_PREISE.md). |
| U2-12 | lokal geprüft | Summengleiche Einzelanteile und atomarer Erstabschluss; 114 Python-/19 Worker-Tests. [Nachweis](U2_12_BILLBRO_VERTEILUNG.md). |
| U2-13 | lokal geprüft | Merch-Lesewege ohne Fachmutation, gebuendelte Katalogabfragen; 45 Tests. [Nachweis](U2_13_MERCH_LESEWEGE.md). |
| U2-14 | lokal geprüft | Stabile Varianten, normalisierte Auswahl und Bestellbezeichnungen; 61 Python-/19 Worker-Tests. Migration e9d6f95 separat. [Nachweis](U2_14_MERCH_VARIANTEN.md). |
| U2-17c0 | lokal geprüft | Private Nullzaehler nicht als Unbezahlt-Beweis; signierte Klaerung/Vermerk und Historie. 79 Python-/19 Worker-Tests. [Nachweis](U2_17C_ZAHLUNGSERHALT.md). |
| U2-17b3b | lokal geprüft | Anwesenheit von RSVP getrennt; 230 Tests, Anschluss 47/40, erweitert 23; 24 JS-Tests. Migration 3f09db1 separat. [Nachweis](U2_17B_BILLBRO_KORREKTUR.md). |
| U2-17b2-Nachkorrektur | lokal geprüft | Halbe Gesamtpunkte und gleiche Saisonraenge in persoenlicher Ansicht erhalten; 23 Tests. Gesamtlauf zuvor auf 02dd63f: 1439 Python-/24 JS-Tests bestanden. [Nachweis](U2_17B_BILLBRO_KORREKTUR.md). |
| U2-17b3a | lokal geprüft | Ess-Typ-Korrektur mit Vorschau, Verteilung und Historie; 82 Python-Tests. [Nachweis](U2_17B_BILLBRO_KORREKTUR.md). |
| U2-17b2 | lokal geprüft | Rechnung/GGL mit halben Rang-/Punktwerten; 91 Tests, erweitert 14; Migration 37e081c separat. [Nachweis](U2_17B_BILLBRO_KORREKTUR.md). |
| U2-17b1 | lokal geprüft | Unbezahlte Gesamtbetrag-/Zahlwegkorrektur mit Vorschau/Historie; 139 Tests, erweitert 41. Migration 3f16cb4 separat. [Nachweis](U2_17B_BILLBRO_KORREKTUR.md). |
| U2-17a | lokal geprüft | Direkte BillBro-Mutationen erhalten Abschluss-/Forderungs-/Anteilshistorie; 160 Python-Tests. [Nachweis](U2_17_BILLBRO_KORREKTURGRENZEN.md). |
| U2-16a | lokal geprüft | Atomarer Merch-Status/Forderung, stabile Wiederholung und Zahlungserhalt; 119 Python-/24 JS-Tests. [Nachweis](U2_16_MERCH_STATUS.md). |
| U2-15 | lokal geprüft | Bestellpreise/Positions-IDs erhalten, echte Nulloperation, Versionsvergleich und Mengen-Erhalt im JS; 80 Python-/23 JS-Tests; Nachkorrektur 82/24. Gesamtlauf auf 68246e2: 1320 bestanden. [Nachweis](U2_15_MERCH_PREISBINDUNG.md). |
| U2-03a / A-064, A-065: CSV-Prüfung | Lokal geprüft, Identität separat | 71 Python-Tests; [Nachweis](U2_03_IMPORTPRUEFUNG.md) |
| U2-02b2 / B01/F5: Mehrfachzuordnung | Lokal geprüft; Korrektur/Vollzug/extern offen | Migration b63c328 separat, 104 Python- und 19 Worker-Tests; [Nachweis](U2_02B_ZAHLUNGSZUORDNUNG.md) |
| U2-02b1 / A-061: Einzelposten-Zuordnung | Lokal geprüft; Sammel-/Restmodell in b2 | 75 Python-Tests, erweitert 43; 19 Worker-Tests; [Nachweis](U2_02B_ZAHLUNGSZUORDNUNG.md) |
| U2-02a / A-060: atomare Importverbuchung | Lokal geprüft, PostgreSQL offen | 61 Python-Tests; [Nachweis](U2_02_IMPORTTRANSAKTION.md) |
| U2-01 / A-057, A-058: Buchungswerte | Lokal geprüft, Browser/PostgreSQL offen | 71 Python- und 19 Worker-Tests; [Nachweis](U2_01_BUCHUNGSWERTE.md) |
| U1-R08 / lokaler Abschlussabgleich | U1 weiterhin offen | Gesamtsuite 903 bestanden/1 alte Erwartung; korrigiert und 34 betroffene Tests bestanden; [Abgleich](U1_R08_ABGLEICH.md) |
| U1-R07 / F1: Admin-Notfallweg | Lokal geprüft, Hostingnachweis offen | 53 Python-Tests; nach erweiterter Wiederherstellung 15 erneut; [Nachweis](U1_R07_ADMIN_NOTFALL.md) |
| U1-R06 / A-121: Backup-QR entfernt | Lokal geprüft, Browserabnahme offen | 26 Python- und 19 Worker-Tests; [Nachweis](U1_R06_BACKUP_QR.md) |
| U1-R05c / F1: persistierter Recoveryversand | Lokal geprüft, echte Zustellung offen | 78 Python- und 19 Worker-Tests; [Nachweis](U1_R05_LINKRESTVERTRAG.md) |
| U1-R05b / A-084: Hauptmailnormalisierung | Lokal geprüft, PostgreSQL offen | Migration b17be2b separat, 45 Python-Tests; [Nachweis](U1_R05_LINKRESTVERTRAG.md) |
| U1-R05a / F1: Hauptadressbindung | Lokal geprüft, U1 offen | 91 Python-Tests; [Nachweis](U1_R05_LINKRESTVERTRAG.md) |
| U1-R04c3 / F2/R13: Dokument-Loeschgrenzen | Lokal geprüft, Live-/PostgreSQL-Abnahme offen | Migration aa47d64 separat, 25 Python- und 19 Worker-Tests; [Nachweis](U1_R04C_DOKUMENTRECHTE.md) |
| U1-R04c2 / F2/R13: Dokumentzugriff | Lokal geprüft, externe Drive-Abnahme offen | 98 Python- und 19 Worker-Tests; [Nachweis](U1_R04C_DOKUMENTRECHTE.md) |
| U1-R04c1 / F2/R13: Dokumentpolicy-Grundlage | Grundlage lokal geprüft; Routenbindung in R04c2 | Migration 7d471a4 separat, 26 Python-Tests; [Nachweis](U1_R04C_DOKUMENTRECHTE.md) |
| U1-R04b4 / F2: Merchbereichsrechte | Lokal geprüft, U1 offen | 80 Python- und 19 Worker-Tests; [Nachweis](U1_R04B4_MERCHRECHTE.md) |
| U1-R04b3 / F2: Reisebereichsrechte | Lokal geprüft, U1 offen | 47 Python- und 19 Worker-Tests; [Nachweis](U1_R04B3_REISEBEREICHSRECHTE.md) |
| U1-R04b2 / F2: Finanzbereichsrechte | Lokal geprüft, U1 offen | 27 Python- und 19 Worker-Tests; [Nachweis](U1_R04B2_FINANZRECHTE.md) |
| U1-R04b1 / F2: Bereichsfreigaben-Grundlage | Lokal geprüft, PostgreSQL/Browser offen | Migration ee39355 separat, 56 Python- und 19 Worker-Tests; [Nachweis](U1_R04B1_BEREICHSFREIGABEN.md) |
| U1-R04a / R13: Reisedokumentansicht | Lokal geprüft, Browserabnahme offen | [Feldprojektion und Regression](U1_R04A_REISEDOKUMENTE.md); U1 offen |
| U1-R04 / F2/R13: Aktion-/Rolle-/Feldmatrix | a–c lokal geprüft, Revision R04d offen | [Matrix und getrennte Folgepakete](U1_R04_RECHTEMATRIX.md); U1 offen |
| U1-R03 / A-071: Beleg-/Dokumentauswahl | Lokal geprüft, 18.10.2026; U1 offen | 34 Tests bestanden; [Vertrag und Nachweise](U1_R03_BELEGAUSWAHL.md) |
| U1-R02 / A-026, A-037, A-042: Sichtbarkeit | Lokal geprüft, 18.10.2026; U1 offen | 63 Tests bestanden; [Vertrag und Nachweise](U1_R02_SICHTBARKEIT.md) |
| U1z / A-010: Cache-Nutzertrennung | Lokal geprüft, 18.10.2026; Browser/Geraete offen | `codex/app-audit-implementation-plan` über `5b6d28d`; [Vertrag und Nachweise](U1Z_CACHE_NUTZERTRENNUNG.md) |
| U1y / A-139: Onboarding-Zustellung | Lokal umgesetzt und geprüft, 16.10.2026; U1 offen | `codex/u1y-onboarding-delivery` über `95c213a`, Migration `9405a7a` separat; 57 erste und 159 abschliessende Tests bestanden; [Vertrag und Nachweise](U1Y_ONBOARDING_ZUSTELLUNG.md) |
| U1x / F1: Mitgliederanlage und initiale Rechte | Lokal umgesetzt und geprüft, 16.10.2026; U1 bleibt offen | `codex/u1x-member-creation-confirmation` über `536242d`; Migration `2c288ba` separat, abschliessend 63 Tests bestanden; [Vertrag und Nachweise](U1X_MITGLIEDERANLAGE.md) |
| U1w / F1: Aktionsgebundene Identitätsbestätigung | Lokal umgesetzt und geprüft, 14.10.2026; U1 bleibt offen | `codex/u1w-action-confirmation` über `74077f0`; 703 im Gesamtlauf bestanden, einziger Testfehler korrigiert; abschliessend 56 gezielte Tests bestanden; [Vertrag und Nachweise](U1W_AKTIONSBESTAETIGUNG.md) |
| U1v / A-077, A-082: Sitzungs- und Gerätewiderruf | Lokal umgesetzt und geprüft, 13.10.2026 | `codex/u1v-auth-revocation`; 669 im Gesamtlauf bestanden, einzige veraltete Migrationsannahme korrigiert/nachgeprüft; Migration separat; [Vertrag und Nachweise](U1V_SITZUNGS_GERAETEWIDERRUF.md) |
| U1u / A-080: Backup-Codes bei MFA-Neueinrichtung | Lokal umgesetzt und getestet, 13.10.2026 | `codex/u1u-mfa-backup-reenrollment`; 48 gezielte und 77 angrenzende Tests, fünf erweiterte Fälle separat; [Vertrag und Nachweise](U1U_MFA_BACKUP_NEUEINRICHTUNG.md) |
| U1t / A-076: ersten Passwortwechsel durchsetzen | Lokal umgesetzt und getestet, 13.10.2026 | `codex/u1t-required-password-change`; 628 Tests plus abschliessende Query-Regression; [Vertrag und Nachweise](U1T_PFLICHTWECHSEL.md) |
| U1s / A-089: dauerhafter Drive-Widerruf und Admin-Wiederholung | Lokal umgesetzt und geprüft, 12.10.2026; PostgreSQL/Drive separat | `codex/u1s-drive-access-revocation`; [Vertrag und Nachweise](U1S_DRIVE_WIDERRUF.md) |
| U1a / A-086: Daten bei Lesefehlern bewahren | Lokal umgesetzt und geprüft, 11.10.2026 | `codex/u1a-preserve-sensitive-data`; [Umsetzung und Tests](U1A_DATENERHALT.md) |
| U1b / A-081, A-110: Geheimnisse aus Logs entfernen | Lokal umgesetzt und geprüft, 11.10.2026 | `codex/u1b-secret-safe-logging`; [Umsetzung und Tests](U1B_LOGGING.md) |
| U1c / A-075: sensible Freigaben an die Anmeldung binden | Lokal umgesetzt und geprüft, 11.10.2026 | `codex/u1c-step-up-session`; [Umsetzung und Tests](U1C_STEP_UP.md) |
| U1d / A-113: Cron-Testzugang absichern | Lokal umgesetzt und geprüft, 11.10.2026 | `codex/u1d-cron-test-access`; [Umsetzung und Tests](U1D_CRON_TEST.md) |
| U1e / A-043: RSVP-Versandberechtigung vereinheitlichen | Lokal umgesetzt und geprüft, 11.10.2026 | `codex/u1e-reminder-permissions`; [Umsetzung und Tests](U1E_REMINDER_RECHTE.md) |
| U1f / A-079: MFA-Backup-Codes korrekt prüfen und einmalig verbrauchen | Lokal umgesetzt und geprüft, 11.10.2026 | `codex/u1f-backup-code-login`; [Umsetzung und Tests](U1F_BACKUP_CODES.md) |
| U1g / A-078, A-035 anteilig: sicheres Rückkehrziel bei Anmeldung | Lokal umgesetzt und geprüft, 11.10.2026 | `codex/u1g-login-return-target`; [Umsetzung und Tests](U1G_LOGIN_RUECKKEHR.md) |
| U1h / A-035 anteilig: sichere Step-Up-Rückkehr | Lokal umgesetzt und geprüft, 11.10.2026 | `codex/u1h-step-up-return-target`; [Umsetzung und Tests](U1H_STEP_UP_RUECKKEHR.md) |
| U1i / A-035 anteilig: sichere Bewertungsrückkehr | Lokal umgesetzt und geprüft, 11.10.2026 | `codex/u1i-rating-return-target`; [Umsetzung und Tests](U1I_BEWERTUNG_RUECKKEHR.md) |
| U1j / A-035: Merch-/Dokument-Rückkehr absichern | Lokal umgesetzt und geprüft, 11.10.2026 | `codex/u1j-merch-docs-return-target`; [Umsetzung und Tests](U1J_MERCH_DOKUMENT_RUECKKEHR.md) |
| U1k / A-083: MFA-Reset ausdrücklich bestätigen | Lokal umgesetzt und funktional geprüft; visuelle Abnahme offen, 11.10.2026 | `codex/u1k-mfa-reset-confirmation`; [Umsetzung und Tests](U1K_MFA_RESET_BESTAETIGUNG.md) |
| U1l / A-084 anteilig: Profil-Mailkonflikt kontrolliert behandeln | Lokal umgesetzt und geprüft, 11.10.2026 | `codex/u1l-profile-email-conflict`; [Umsetzung und Tests](U1L_PROFIL_MAILKONFLIKT.md) |
| U1m / A-084 anteilig: Mailkonflikte in Mitgliederverwaltung | Lokal umgesetzt und geprüft, 11.10.2026 | `codex/u1m-admin-email-conflict`; [Umsetzung und Tests](U1M_ADMIN_MAILKONFLIKT.md) |
| U1n / A-085: gemeinsame Zahlenvalidierung für Mitgliedsdaten | Lokal umgesetzt und geprüft, 12.10.2026 | `codex/u1n-member-numeric-validation`; [Umsetzung und Tests](U1N_ZAHLENFELDER.md) |
| U1o / A-088: Google-Bestätigungslinks an Adresse binden | Lokal umgesetzt und geprüft, 12.10.2026 | `codex/u1o-google-verification-binding`; [Umsetzung und Tests](U1O_GOOGLE_VERIFIKATION.md) |
| U1p / A-090: letzten aktiven Admin bewahren | Lokal umgesetzt und geprüft, 12.10.2026 | `codex/u1p-last-active-admin`; [Umsetzung und Tests](U1P_LETZTER_ADMIN.md) |
| U1q / A-141 anteilig: alte Passwortlinks entwerten | Lokal umgesetzt und geprüft, 12.10.2026 | `codex/u1q-password-link-revocation`; [Umsetzung und Tests](U1Q_PASSWORTLINK_WIDERRUF.md) |
| U1r / A-141 MFA-Anteil: alte MFA-Resetlinks entwerten | Lokal umgesetzt und geprüft, 12.10.2026 | `codex/u1r-mfa-link-revocation`; [Umsetzung und Tests](U1R_MFA_LINK_WIDERRUF.md) |


## Historischer Planungsverlauf – keine aktuellen Startanweisungen

Die folgenden datierten Stände bleiben als Quellen erhalten. Ihre damaligen Freigabegrenzen, offenen Entscheidungen und nächsten Schritte werden durch den aktuellen Umsetzungsplan eingeordnet.

Stand: 2026-10-10. Status: **in_progress**. Auftrag: vollstaendiges, mehrstufiges Audit;
danach User-Feedback zu den Empfehlungen, erst anschliessend Umsetzung.

**Übergabe vorbereitet (11.10.2026):** Bestätigte Planung samt 19 Vorschaufragmenten unter `mockups/` gesichert. Aktuelle Startanweisung in [AGENT_HANDOFF.md](AGENT_HANDOFF.md); U1a lokal implementieren erst nach Absenden des Startauftrags im neuen Chat. Keine App-Änderung, kein Push oder Deploy in dieser Vorbereitung.

**Aktueller Einstieg:** [Konsolidierte Gesamtvorlage und Restabdeckung](RESTABDECKUNG_GESAMTVORLAGE.md).
**B01 läuft:** [Buchhaltungspraxis](BUCHHALTUNG_PRAXISABGLEICH.md) konkretisiert
Budget und Buchungen mit denselben 18 Posten, unverändert bestätigt, sowie
ein Vereinskonto ohne Kasse, Reise-Rechnungen/Kartenzahlungen, Kontoabgleich und
Budget/Ist/GV. Private Essen nur Betragserinnerung; frühere Zahlungskontrolle
im Mockup entsprechend vereinfachen. Keine fachliche Gesamtabnahme.
Reise-Mehrkosten bleiben privat ausserhalb der App. Belege sind grundsätzlich
optional; Buchungen und Zuordnungen ohne Rechnungsbeleg müssen möglich sein.
Jahreswechsel: Zahlungsprinzip als delegierte Standardwahl; Bankbuchungsdatum
bestimmt Jahres-Ist, offene Rechnungen/Forderungen separat ausweisen.
Weitere Zahlungsregeln bestätigt: Vereinsauslagen bei Erstattung im Ist,
Sammelzahlungen auf mehrere Forderungen/Mitglieder verteilen, Merch-Zuschuss
nicht als zusätzliche Ausgabe zählen. Budgetvorschlag/GV-Beschluss mit
Versionshistorie ohne zusätzliche App-Freigaberunde bestätigt. Mitgliederbeiträge
ebenfalls bestätigt; zusammengeführter Arbeitsablauf in B01 dokumentiert.
Neue Buchhaltungsübersicht `buchhaltung-praxis-entwurf.html` mit «sieht gut aus» gestalterisch bestätigt; Prüfumfang/Grenzen in B01. Merch-Darstellung bestätigt, Aufteilung auf 6650/6660 in B01 ausgearbeitet. Ergänzende
Prozessentwürfe: private Betragserinnerung, Buchung ohne Belegdatei und Revision
mit direkter Wiederöffnung/Admin-Stellvertretung jetzt nachgeführt und lokal
geprüft. Merch-Lieferausnahmen in `merch-lieferausnahmen.html` mit «ok» gestalterisch
bestätigt: Teilübergabe, Einzelstorno, Ersatz-Zustimmung und Lieferantenausfall.
Nächstes: gezielte Restabdeckung und Zusammenführung zur Gesamtvorlage.
Ältere Entwürfe inzwischen nachgeführt: Merch-Bestätigungen bei Wiederöffnung
erhalten, Abschluss bei Zahlung UND Übergabe, aktuelle Sitzung nach normaler
Passwortänderung erhalten, Getränke/Service optional und gleichgewichtet.
Merch-Preisregel je Ausführung bestätigt: Einkaufspreis minus Zuschuss, keine Marge; Ersatz mit geändertem Preis/Mitgliederanteil vor Zustimmung. Ausführungspreise und Ersatz mit Nachzahlung sind jetzt dargestellt und lokal geprüft. Öffentliche Aggregate sind ebenfalls dargestellt und mit fehlenden Kategorien sowie ohne Bewertungen lokal geprüft. Geldflussregeln G1–G3 bestätigt. K1-Rückzahlungsposten und ergänzende Nettoübersicht bestätigt. Beitragsausnahmen/Budgethistorie konkretisiert; B02 zum persönlichen Ausblenden privater Erinnerungen bestätigt. Gesamtvorlage mit Entwurfsverzeichnis, Fachstand, U1–U6-Abhängigkeiten und Abnahmekriterien zusammengeführt. Gemeinsame Merch-Beispielrunde, Ausführungspreise im Shop, Beitragsausnahmen, Budgethistorie und B02 jetzt lokal ergänzt und geprüft; Ergänzungen mit «passt» gestalterisch bestätigt. R13 zu sensiblen Angaben/Dokumenten/laufender Revision bestätigt. Erstes begrenztes Umsetzungspaket U1a (Daten bei Lesefehlern bewahren) samt Abnahmekriterien vorbereitet, nicht beauftragt; technische Verträge und Inhaltsfreigaben bleiben.
**F8-Teilentscheid:** Bewertungen nach dem Anlass ohne Frist abgeben/ändern;
Getränke und Service optional. Essen bleibt bestehendes Pflichtfeld.
Ausgefüllte Kategorien sind im Einzelgesamtwert gleich gewichtet.
Restaurantgesamtwert als gleichgewichtetes Mittel der Einzelbewertungen über
alle Besuche bestätigt; nur tatsächlich Anwesende dürfen bewerten.
GGL-Regeln ebenfalls bestätigt. Öffentliche Restaurantaggregate erlaubt,
Einzelbewertungen/Namen/Kommentare intern; künftige Events geschützt,
Instagram nur verlinkt. Siehe [Bewertung/GGL](BEWERTUNG_GGL_ENTSCHEIDUNGEN.md)
und PUBLIC_HOMEPAGE_ENTWURF.md. Nächster Fachblock: Buchhaltungspraxis B01.
**F7-Teilentscheide:** verbindliche Bestellung trotz vorläufigem Preis, keine
zweite Bestätigung des definitiven Preises; Bestätigungen bei Wiederöffnung
erhalten, unveränderte Bestellungen nicht erneut einreichen. Abschluss erst bei
Zahlung UND Übergabe und erledigten Liefer-/Erstattungsfällen. Lieferausnahmen
einschliesslich Ersatz mit Zustimmung und Rückzahlung bestätigt. Zuschuss je
Mitglied/Runde, gedeckelt auf Warenwert und nach Storno neu berechnet, bestätigt.
Änderungs-/Stornowege ebenfalls bestätigt: offen durch Mitglied, geschlossen
über Verwaltung/Admin, nach Lieferantenauftrag erst Möglichkeit klären;
bezahlte Änderungen mit Folgenvorschau. Massgeblich: Merch-Entwurfsdokumente.
**F1-Teilentscheid:** Mitglieder-Wiederherstellung und Sitzungsverhalten sind
in KONTO_ZUGANG_ENTWURF.md bestätigt; eigener Systemadmin-Notfallzugang ebenfalls:
separate Wiederherstellungscodes, technischer Hosting-Wiederherstellungsweg,
kein zusätzlicher Ersatzadmin. Auch das ergänzende F1-Regelpaket ist bestätigt:
erneute Bestätigung sensibler Änderungen, einmalige ersetzbare Links,
externe Zugangsentzüge und erneute Anmeldung anderer Geräte inklusive 2FA.
**F2-Entscheid:** Systemadmin mit bereichsübergreifendem Bearbeitungsrecht,
einschliesslich Finanzen; differenzierte Vorstand-/Funktionsrechte und gezielte
Zusatzrechte sind bestätigt, siehe [Rollenentscheidungen](ROLLEN_ENTSCHEIDUNGEN.md).
Revisionsbestätigung regulär durch Revisor, bei Bedarf stellvertretend durch
Systemadmin mit sichtbarem Vermerk; keine Selbstbestätigung des Schatzmeisters.
F6 geändert:
Systemadmin und Schatzmeister dürfen abgeschlossene Jahre jeweils allein mit
Grund wiederöffnen, ohne Revisorzustimmung. Erneute Revision/Berichtshistorie bleiben.
Die [Gestaltungsabdeckung](ABDECKUNG_GESTALTUNG.md) bleibt die Musterübersicht.
**Abstimmungsgrenze:** Zustimmung zu Mockups gilt fuer Gestaltung und gezeigte
Benutzerfuehrung. Der fachliche Gesamtabgleich der Buchhaltung mit der
Vereinspraxis bleibt ausdruecklich offen. F3–F6 sind separat besprochene Einzelregeln.
[Revision und Korrektur](REVISION_KORREKTUR_ENTWURF.md) sind am 11. Oktober 2026
hinsichtlich Darstellung und gezeigter Benutzerfuehrung bestaetigt.
[Direktes Bearbeiten und Warteschlangen](INLINE_WARTESCHLANGE_ENTWURF.md) sind
am 11. Oktober hinsichtlich Darstellung und gezeigter Benutzerfuehrung bestaetigt.
[Merch-Mitgliedersicht](MERCH_MITGLIEDER_ENTWURF.md) gestalterisch bestaetigt.
[Verwaltung der Bestellrunde](MERCH_VERWALTUNG_ENTWURF.md) ebenfalls gestalterisch
bestaetigt. [Dokumente und Uploads](DOKUMENTE_UPLOAD_ENTWURF.md), Block 4,
gestalterisch bestaetigt. [Konto und Zugang](KONTO_ZUGANG_ENTWURF.md), Block 5,
ebenfalls gestalterisch bestaetigt. [Oeffentliche Homepage/Restaurantliste](PUBLIC_HOMEPAGE_ENTWURF.md)
mit eigenstaendigem Design ebenfalls bestaetigt. [Systemzustaende/E-Mails](SYSTEM_EMAIL_ENTWURF.md)
sind jetzt ebenfalls gestalterisch bestaetigt. Restabdeckung R01–R12 ist konsolidiert;
[Chart-/Sonderseitenzuordnung](CHARTS_SONDERSEITEN_ZUORDNUNG.md) liegt vor:
zehn aktive Chartpositionen zugeordnet; GGL-Mehrpersonenvergleich und Ausgabenbalken
mit «ok» bestaetigt. [Finanzergänzung R07/R08](FINANZ_ERGAENZUNG_ENTWURF.md)
ist gestalterisch bestaetigt. [Verwaltungszugänge R10](VERWALTUNGSZUGAENGE_ENTWURF.md)
sind gestalterisch bestaetigt. [Seitengeltung R01–R05](SEITENGELTUNG_GESAMTVORLAGE.md)
ist konkretisiert, CSV mit 83 Baseline-Einträgen aktualisiert. Als Naechstes
Fachrunde F1/F2, F7, F8 und eigener Buchhaltungs-Praxisabgleich B01.
Prozessrestvarianten und Fachregeln bleiben offen; F1/F2 konkret vorbereitet.
Die vom Nutzer gewuenschte juengere
Ueberarbeitung wurde auf `phase/10-merch-wip` (`c90082e`) identifiziert.
[Zielversion und Altbestand](MERCH_ZIELVERSION.md): altes System spaeter operativ
stilllegen, Daten fuer moegliche Uebernahme erhalten. Jetzt keine App-Aenderung.
Alle 83 Inventar-Templates sind in [GESTALTUNGSZUORDNUNG.csv](GESTALTUNGSZUORDNUNG.csv)
16 primaeren Musterfamilien zugeordnet. Drei bestaetigte Beispielansichten decken
noch nicht alle Muster ab. Das gemeinsame Formularmuster ist bestaetigt; als Naechstes folgen
Tabellen/Charts und weitere Prozesse gemaess Abdeckungsuebersicht.
Keine neue umfassende Befundsuche; keine App-Umsetzung.
[Formulare und Bearbeitung](FORMULARE_ENTWURF.md) liegen jetzt als interaktiver
Event-/Profilentwurf vor und sind als gemeinsames Muster bestaetigt.
[Listen, Tabellen und Charts](LISTEN_CHARTS_ENTWURF.md) sind als Grundmuster
bestaetigt. Zuordnung aller bestehenden Charttypen und Mobile-Pruefung mit elf
Mitgliedern bleiben offen. [Buchhaltungsprozesse](BUCHHALTUNG_PROZESSE_ENTWURF.md)
zeigen Buchung, Belegeinreichung und Zahlungszuordnung; diese drei Entwuerfe
sind bestaetigt. Als Naechstes folgen Revision und finanzielle Korrekturen.

**Bisheriger Verlauf:** [Gesamtbeurteilung und vorlaeufiges Zielbild](GESAMTBEURTEILUNG.md).
**App-Wechsel:** [Uebergabe fuer ChatGPT Work](AGENT_HANDOFF.md). Fortsetzung in der
neuen ChatGPT-App ausdruecklich in **Work**, nicht in Codex; Sicherung auf eigenem Branch.
Die erste Entscheidungsvorlage buendelt alle 141 Befunde in sechs vorgeschlagene
Umsetzungspakete; die Einzelzuordnung steht im [Paketregister](PAKETREGISTER.csv).
Der Nutzer hat die Zusammenfuehrung und fruehe Zielbildarbeit beauftragt, keine
App-Umsetzung. [Oberflaechenentwuerfe und Fachentscheidungen](OBERFLAECHENENTWUERFE.md)
konkretisieren jetzt Dashboard, Eventdetail und Buchhaltung fuer Mobile/Desktop
mit Tablet-Regeln; interaktive Vorschau in der Work-Unterhaltung. Rueckmeldung zu
Gestaltung der Fachseiten und F1 bis F8 steht aus. Dashboard-Inhaltsreihenfolge,
Kopfzeile, Navigation und Abstaende inklusive Logo, Lucide-Icons, Theme-Schalter
und Kontomenue sind vom Nutzer bestaetigt. Das Eventdetail ist in diesem Rahmen
mit Teilnahme, BillBro und Bewertungen als interaktiver Entwurf ausgearbeitet.
Auch das Eventdetail-Layout wurde bestaetigt. Der Buchhaltungsentwurf liegt jetzt
im selben Rahmen vor und wurde ebenfalls bestaetigt. Jetzt liegt der Vorschlag
[BillBro-Schritte und Bedienverhalten](BILLBRO_INTERAKTION.md) mit durchspielbarer
Work-Vorschau vor. Interaktionsdetails (Schritte, Scroll/Fokus, Bearbeiten/Loeschen,
mobile Klickzustaende, Fehler/Ruecknahme) und Fachentscheidungen werden vor
einer Umsetzung abgestimmt; die Layoutzustimmung ersetzt diese nicht.
BillBro wurde anschliessend grundsaetzlich bestaetigt, mit Korrekturen zur
Anwesenheit, automatischem Abwesend-Label bei fehlender Antwort nach Rundenschluss,
Rueckkehr von Rechnung zu Angaben und Trinkgeld in Prozent statt Anteil pro Person
im Pruefschritt. Details in BILLBRO_INTERAKTION.md; weiterhin keine App-Umsetzung.
F3 wurde danach bestaetigt: bezahlte Betraege erhalten, Differenzen als offene
Betraege bzw. Rueckzahlungsbedarf, Schatzmeisterbestaetigung bei betroffenen
Vereinszahlungen und Bestaetigung privater Eingaenge/Rueckzahlungen durch den
Auslegenden. F4 Zahlwegwechsel wurde ebenfalls bestaetigt: vor Abschluss durch
Organisation aenderbar, danach ohne Zahlungen mit Vorschau und nachvollziehbarem
Forderungsersatz; mit Zahlungen nur ueber Korrekturablauf mit Schatzmeister und
privater Eingangsbestaetigung durch den Auslegenden. F5 Teil-/Ueberzahlungen wurde
bestaetigt: Restbetrag bei Teilzahlung, ausdrueckliche Zuordnung der Ueberzahlung
durch den Schatzmeister (Aufrundung, andere offene Forderung oder Rueckzahlung),
doppelte Zahlung zur Klaerung statt automatischer Einnahme. F6 wurde ebenfalls
bestaetigt: Buchungssperre ab Revisionsfreigabe, Hinweise vs. blockierende
Beanstandungen, begruendete Rueckgabe durch Revisor und erneute Pruefung.
Wiederoeffnung abgeschlossener Jahre nach spaeterer Nutzerkorrektur durch
Systemadmin oder Schatzmeister allein, ohne Revisorzustimmung, mit Grund;
bisherigen Bericht erhalten, neue Version nach Revision.
F1/F2 Zugang/Rollen, F7 Merch und F8 Bewertungen/GGL bleiben offen.
Restpruefungen bleiben im
[Pruefstand und Abschlussplan](COMPLETION_PLAN.md); K1 bis K5 sind keine Voraussetzung
mehr fuer eine erste Gesamtbeurteilung. Aeltere Fortsetzungsnotizen sind Verlauf.

## Auftrag und Entscheidungsrahmen

**Nutzerentscheidung im Audit:** Die alten Merch-Bestell-/Bestelllistenseiten
werden nicht mehr benoetigt und sind fuer die spaetere Entfernung vorgesehen.
Aktueller Shop postet noch auf member.merch_order; gemeinsame Bestellverarbeitung
erhalten oder umziehen, Links/Rueckleitungen anpassen. Audit wird fortgesetzt,
in diesem Schritt keine App-Loeschung. Details: UI_REGISTRY_REVIEW.md, Durchlauf 10.

Die gesamte App wird untersucht: oeffentlicher und geschlossener Bereich,
alle Module, Tabs, Navigation, Filter-/Bearbeitungsbereiche, Formulare, Cards,
Tabellen, Diagramme sowie Bereinigung, BillBro, Merch und Buchhaltung als Workflows.
Auch CSS-Wachstum, Altlasten, Backend, Performance, PWA, Sicherheit, Betrieb,
Tests und veraltete Dokumentation gehoeren dazu. Ein umfassendes Refactoring
und ein Frontend-Redesign sind moegliche Ergebnisse, noch keine beschlossene Umsetzung.

**Ausgeschlossen auf ausdruecklichen Nutzerwunsch:** das pausierte Sideprojekt
Essens-Pokemon/Game einschliesslich `docs/GDD_FOOD_POKEMON.md`,
`docs/GDD_FOOD_POKEMON_REVIEW.md` und `docs/capabilities/game.md`.
Diese Dateien bleiben unangetastet. Das Rohinventar behaelt seine 47 Dokumente;
der aktuelle Dokumentations-Pruefumfang umfasst **44 Dokumente**.

Bewertung nach Nutzen, fachlicher Korrektheit, Konsistenz und Wartbarkeit fuer
einen kleinen Verein. Bestehende Regeln duerfen begruendet infrage gestellt werden.
Unterschiede werden in fachlich notwendige Varianten und historisch entstandene
Abweichungen eingeordnet. Gemeinsame Ursachen erhalten einen Befund mit mehreren
betroffenen Stellen, statt einer Vielzahl redundanter Einzelprobleme.

## Verbindliche Pruefmethode

- **Inventar ist kein Review.** Eine Datei, Route oder Seite gilt durch Auflisten,
  Suchtreffer, Syntaxpruefung oder einen erfolgreichen GET nicht als durchgeprueft.
- Status je Pruefobjekt: inventarisiert, Code gelesen, Verhalten verifiziert,
  Befund dokumentiert, abgeschlossen; alternativ offen mit konkretem Grund.
- Befunde trennen: bestaetigter Fehler, bestaetigte Strukturbeobachtung mit
  Empfehlung, Verdacht, Produkt-/Designentscheidung. Beleg und Unsicherheit angeben.
- Keine Loeschfreigabe allein durch fehlende Textreferenzen: dynamische Verwendung,
  registrierte Routes, Redirects, alte Links, Cron und externe Clients beruecksichtigen.
- Performance getrennt als Code-Hypothese, lokale Messung oder Produktionsmessung
  ausweisen. Dateigroessen sind keine gemessenen Ladezeiten.
- Kein pauschales Versprechen absoluter Fehlerfreiheit: Ziel ist nachvollziehbare
  Vollstaendigkeit des Pruefumfangs mit offen ausgewiesenen Grenzen.
- Keine App-Aenderungen, Migrationen, Deploys oder produktiven Schreibaktionen im Audit.
  Bestehende lokale, nicht versionierte Dateien bleiben erhalten.
- User-Feedback folgt auf den konsolidierten Befundkatalog; Zwischenberichte sind
  Fortschrittsstaende und keine neue Freigabeanforderung fuer jeden Durchlauf.

## Durchlaeufe und Status

| Nr. | Durchlauf | Status | Abschlussbeleg / naechste Arbeit |
|---|---|---|---|
| 00 | Pruefkonzept, Repository-Inventar, Baseline | done | 442 Dateien, 83 Templates, 172 Deklarationen; 168 registrierte Regeln in Testing; 69 bestehende Tests bestanden. Grenzen unten. |
| 01 | Querschnitt: Shell, Navigation, Tabs, Komponenten, Assets | in_progress | Alle 83 Templates strukturell erfasst; 7 Standard-Tab-Systeme und 13 Filter-Fundstellen eingeordnet. COMPONENT_REVIEW.md. Vollstaendige Interaktionsmatrix offen. |
| 02 | Alle Module und fachlichen Workflows | in_progress | 44 Event-/Workflow-, 18 Merch-, 31 Buchhaltungs-, 29 Auth/MFA/Profil/Zugangs-, 51 Dokument- und 7 Public/Dashboard-Szenarien plus dokumentierte Folgeproben, 141 Befunde insgesamt. Restfaelle in den Modul-Teilberichten. Kein Modul vollstaendig abgeschlossen. |
| 03 | CSS-/JS-Abhaengigkeiten und Altlasten | in_progress | 77 CSS-/JS-Dateien, 4 gerenderte Ladelisten, CSS-Build textlich konsistent. FRONTEND_REVIEW.md trennt Quellen, aktive Einbindungen und Bereinigungskandidaten. Komponentenvergleich, Token-Abgleich und 5 isolierte Theme-Proben ergaenzt. Vollstaendige Kaskade und Browser-Coverage offen. |
| 04 | Responsive UX und Barrierefreiheit | in_progress | Erste lokale Browser-Reproduktionen, Event an 8 und Buchhaltung an 5 Viewports; Desktop-Clipping, Tab-/Dialog-/Labelprobleme bestaetigt. BROWSER_REVIEW.md; B-14 bis B-58 ergaenzen Formulare, 320px, sechs Buchungs-Viewports sowie Public-/Chartdialoge. Echte Geraete und Restmatrix offen. |
| 05 | Backend, Datenintegritaet und Sicherheit | in_progress | Isolierte Rechte-/Integritaetspruefungen in Modulberichten und AUTH_REVIEW.md; A-141 ueber normale Reset-Anfragen, administrativen Passwortreset und alte MFA-Reset-Links nach Neueinrichtung bestaetigt. Keine vollstaendige Sicherheitsabdeckung; CSRF, Rate-Limits, reale Konfiguration und weitere Grenzen offen. |
| 06 | Performance, PWA, Integrationen und Betrieb | in_progress | 10 SW-/Update-, 5 Offline-, 6 Service-Vertrags- und 9 Versand-/Cron-Grenzproben, 5 Zeitfenster-/Transport- und 6 Legacy-Notifier-Proben sowie 120 Render-Messungen zur SQL-Skalierung in 3 Durchlaeufen, einschliesslich historischer Saisons/Geschaeftsjahre. PWA_PERFORMANCE_REVIEW.md / QUERY_SCALING_REVIEW.md; echte Ladezeiten, weitere Grenzen und Betrieb offen. |
| 07 | Dokumentationsabgleich | in_progress | 47 Inventareintraege, davon 3 Game-Dokumente ausgeschlossen; 44 im Pruefumfang: 30 teilweise abgeglichen, 14 nur am Einstieg eingeordnet; 5 lokale Dokumentationsproben. DOCUMENTATION_REVIEW.md; Betriebsnachweise separat erfasst. |
| 08 | Gegenpruefung, Lueckenschluss und Zielbild | in_progress | K0 konsolidiert; Gesamtbeurteilung und Zuordnung aller 141 Befunde vorhanden. Am 2026-10-10 grafische Entwuerfe fuer drei Ansichten, Mobile/Desktop und Tablet-Regeln ergaenzt. Abstimmung, Einzelobjektabschluss und gezielter Lueckenschluss offen. |
| 09 | User-Feedback und Umsetzungspakete | in_progress | B01: ein Bankkonto, Reise/Bankabgleich/Budget/GV, private Essen nur Erinnerung, Reise-Mehrkosten ausserhalb App, Belege optional; alle 18 Posten fuer Buchungen/Budget bestaetigt. Zahlungsprinzip als delegierte Standardwahl dokumentiert. Erstattungen/Sammelzahlungen/Merch ohne Doppelzaehlung bestaetigt. Budgetvorschlag/GV-Beschluss mit Historie und Beitragsablauf bestaetigt; Gesamtprozess zusammengefuehrt. Neue Buchhaltungsuebersicht gestalterisch bestaetigt; Merch-Darstellung bestaetigt, Postenaufteilung ausgearbeitet; private Erinnerung/Belegoptionalitaet/Revision nachgefuehrt. Vier Merch-Lieferausnahmen gestalterisch bestaetigt; Merch-Hauptregeln/Sitzungserhalt/optionale Bewertung nachgefuehrt; Merch-Preisregel je Ausfuehrung ohne Marge bestaetigt und visuell nachgefuehrt; oeffentliche Aggregate inklusive fehlender Angaben nachgefuehrt und lokal geprueft; Geldflussregeln G1-G3 bestaetigt; K1-Rueckzahlungsposten/Nettoansicht bestaetigt; Beitragsausnahmen/Budgethistorie konkretisiert, B02 privates Ausblenden bestaetigt; Gesamtvorlage zusammengefuehrt, gezielte Merch-/B01-Entwurfsharmonisierung lokal ergaenzt und geprueft; Ergaenzungen gestalterisch bestaetigt; R13-Rechtepaket bestaetigt; U1a als begrenzter Umsetzungseinstieg vorbereitet, nicht beauftragt; technische Vertraege/Inhaltsfreigaben bleiben. Planung samt 19 Mockups und Startanweisung fuer neuen Umsetzungschat gesichert. Keine Umsetzungsfreigabe in diesem Chat. |

## Abdeckungsmatrix fuer vertiefte Durchlaeufe

Alle folgenden Bereiche sind **noch nicht vollstaendig geprueft**:

| Bereich | Zusaetzlich zum normalen Anzeigen/Bedienen zu pruefen |
|---|---|
| Public / Login | Einstieg, Rueckkehr zur App, Suche/Sortierung/Pagination, SEO, Drittinhalte, Session-Zustaende |
| Dashboard | Relevanz, Priorisierung, zeitliche Hinweise, Links, offene Posten, rollenabhaengiger Inhalt |
| Events | Kommend/Archiv/Statistik, Erstellung/Bearbeitung, Planung, Sichtbarkeit, Vorher/Weiter, Teilnahme, Ratings, Hamburg-Sonderseite |
| BillBro / GGL | Phasen, Teilnehmerrollen, Schaetzung, Rundung, Finalisierung, Ruecknahme, Zahlweg, Ranggleichheit, Saison, Diagramme |
| Verein / Mitglieder | Profil, sensible Felder, Administration, Onboarding, Rollen/Funktionen, Deaktivierung |
| Technik / Sicherheit | Installation, Push, Kalender, 2FA, Reset, Backup-Codes, Step-Up, Logout und Accountwechsel |
| Dokumente | Ordnernavigation, Suche, Upload, Rename/Move, Archiv/Restore, Hard-Delete, Synchronisierung, externe Fehler |
| Merch | Sortiment, Varianten, Bestellung/Bearbeitung, Admin-Verarbeitung, Zahlung/Lieferung; dokumentierte vs. implementierte Workflows |
| Buchhaltung | Journal, Belege, Konten, Budget, Import/Dedup, Teilzahlung, Jahresabschluss, Revision, Exporte, Korrekturen |
| Bereinigung | Schrittfolge, Vorschlaege, Ueberspringen, Zurueck/Undo, Abbruch und Wiederaufnahme |
| Hintergrund/Betrieb | Reminder, Mail, Push, ICS, Health, Deployment, Migrationen, Backups, Konfiguration, verwaiste Helfer |

Fuer jede Seite: Rollen und Berechtigungen; leer/ein/viele/lange Inhalte;
Erfolg/Validierungsfehler/Serverfehler; Links und Browser-Zurueck; Speichern,
Doppelklick, Abbruch und Wiederaufnahme soweit anwendbar.

Visuelle Zielmatrix: 360/390 px Mobile, 768/820 px Tablet hochkant,
1024 px Tablet quer bzw. Uebergang, 1280/1440 px Desktop; ausserdem direkt
unter/auf/ueber tatsaechlichen CSS-Breakpoints. Reflow bei 320 CSS-px,
200%-Zoom, Hell/Dunkel, reduzierte Bewegung, Tastatur und Touch.
Simulation und echte Geraete strikt unterscheiden; Safari/iOS/PWA-Pruefungen
bleiben offen, solange kein entsprechender Testnachweis vorliegt.

## Baseline und Grenzen

- Code: `bf4d84aad2725070cf77f6d9fc5bc818a5e0a43f`, Branch `master`.
- 436 versionierte + 6 vorhandene nicht ignorierte lokale Dateien. Audit-Ausgaben
  selbst sind aus dem Inventar ausgeschlossen. Ignorierte Laufzeitdaten, venv,
  Datenbanken und private Schluessel gehoeren nicht zum Quellcodeinventar.
- Vorhandene lokale Dateien: build_logs.txt, drei Game-Konzeptdokumente,
  zwei pwa-Hashkopien. Sie sind nicht als produktiv eingesetzte Features gewertet.
- 172 AST-Route-Deklarationen sind **nicht** 172 produktive Endpunkte.
  Testing registriert 168 Regeln inkl. Static; Fallback-App und nicht registrierte
  Demo-/Stats-Blueprints erklaeren unterschiedliche Erfassungsmengen mit.
- Lokaler venv-Launcher funktioniert in dieser Sitzung nicht (referenzierter
  Python-Pfad nicht verfuegbar). Bestehende venv-Pakete laufen mit gebuendeltem
  Python 3.12.14. Kein Nachinstallieren von Dependencies.
- Testumgebung: `.env`-Laden unterbunden, Anwendungs-ENV entfernt, SQLite nur
  im Arbeitsspeicher, ausgehende Sockets gesperrt. Bestehende Tests unveraendert.
- **69 passed, 287 warnings**, 37.76 Sekunden. Kein Coverage-Prozent gemessen;
  kein Beleg fuer vollstaendige Fach-/Sicherheitsabdeckung. SQLite ersetzt keine
  PostgreSQL-Migrations-/Constraint-Pruefung. CSRF/Rate-Limit sind in Testing aus.
- 18 zusaetzliche GET-Aufrufe mit einem synthetischen Mitglied/Organisator:
  Routing/Rendering-Baseline, keine vollstaendigen Workflow- oder Browser-Tests.
- Erste lokale Browser-JavaScript-/Viewport-Pruefungen sind dokumentiert.
  Production-Commit, produktive Konfiguration, echte Geraete, reale Ladezeiten
  und externe Integrationen bleiben ungeprueft.

## Dateien / Fortsetzung

- [Dokumentationsabgleich](DOCUMENTATION_REVIEW.md), [47 Dokument-Pruefstaende](DOCUMENT_REVIEW_REGISTER.csv) und [offene Betriebsnachweise](OPERATIONS_EVIDENCE_REGISTER.md).

- [Wiederverbindung, Integrationen und Betrieb](INTEGRATION_OPERATIONS_REVIEW.md):
  [5 Offline-Proben](OFFLINE_RETURN_CHECKS.json) und
  [6 Service-Vertragsproben](INTEGRATION_CONTRACT_CHECKS.json) sowie [9 Versand-/Cron-Grenzproben](NOTIFICATION_BOUNDARY_CHECKS.json) und [5 Zeitfenster-/Transportproben](REMINDER_WINDOW_CHECKS.json) sowie [6 Legacy-Notifier-Proben](LEGACY_NOTIFIER_CHECKS.json); A-107 bis A-118.

- [Erste Befunde](FINDINGS.md): vorlaeufig, kein abschliessender Auditbericht.
- [PWA und Performance](PWA_PERFORMANCE_REVIEW.md): Cache-/Offline-/Update-Vertrag,
  [10 isolierte Algorithmus-Szenarien](SW_STRATEGY_CHECKS.json), `check_sw_strategies.cjs`.
- [Datenbank-Skalierung](QUERY_SCALING_REVIEW.md): vier Datenbestaende, sechs Seiten,
  je zwei frische Sessions; [48 Messungen](QUERY_SCALING_CHECKS.json), `check_query_scaling.py`.
  Zweiter Durchlauf: [48 weitere Messungen](COMMERCE_SCALING_CHECKS.json) fuer
  Bestellungen, Claims und Buchung-/Belegpaare, `check_commerce_scaling.py`.
  Dritter Durchlauf: [24 Historien-Messungen](HISTORY_SCALING_CHECKS.json) fuer
  mehrere Saisons/Geschaeftsjahre, `check_history_scaling.py`.
- [Frontend-Quellen und Altlasten](FRONTEND_REVIEW.md): Ladewege, Build-Gegenpruefung,
  Controller und Bereinigungskandidaten; [Asset-Nachweise](FRONTEND_ASSET_CHECKS.json).
- [Public und Dashboard](PUBLIC_DASHBOARD_REVIEW.md): Sichtbarkeit, Suche,
  Datumsgrenzen; [7 Szenarien](PUBLIC_DASHBOARD_CHECKS.json), `check_public_dashboard.py`.
- [Dokumentverwaltung](DOCS_REVIEW.md): erste Rechte-/Fehlerpfade,
  [7 isolierte Szenarien](DOCS_CHECKS.json), `check_docs_workflows.py`.
  [7 Upload-/Sync-Grenzfaelle](DRIVE_BOUNDARY_CHECKS.json), `check_drive_boundaries.py`.
- [Anmeldung und Profil](AUTH_REVIEW.md): erste Sitzungs-/Resetpruefungen,
  [7 isolierte Szenarien](AUTH_CHECKS.json), `check_auth_workflows.py`.
  [7 weitere MFA-Szenarien](MFA_CHECKS.json), `check_mfa_workflows.py`.
  [8 Profil-/Admin-Szenarien](PROFILE_CHECKS.json), `check_profile_workflows.py`.
  [7 Zugangs-/Verwaltungsszenarien](ACCESS_CHECKS.json), `check_access_lifecycle.py`.
- [Komponentenvergleich](COMPONENT_REVIEW.md): Tab-/Filter-/Formular-/Dialog-/Workflow-Muster.
- [Merch-Teilbericht](MERCH_REVIEW.md): Bestellung, Varianten, Status und Claims;
  [18 isolierte Szenarien](MERCH_CHECKS.json), `check_merch_workflows.py`.
- [Buchhaltungs-Teilbericht](ACCOUNTING_REVIEW.md): Betraege, Jahreszuordnung,
  Sperren, Belegzuordnung und erste Rechtepruefung;
  [7 isolierte Szenarien](ACCOUNTING_CHECKS.json), `check_accounting_workflows.py`.
  Dazu [12 Import-/Zuordnungsszenarien](BANK_CHECKS.json), `check_bank_workflows.py`.
  [7 Revisions-/Berichtsszenarien](REVISION_CHECKS.json), `check_revision_workflows.py`;
  darin eine Matrix mit 16 Rollen-/Aktionskombinationen.
  [5 Beleg-/Korrekturszenarien](RECEIPT_CHECKS.json), `check_receipt_workflows.py`.
- [Browserprotokoll](BROWSER_REVIEW.md): Reproduktionen, Viewport-Messungen und Screenshots.
- [Events und Workflows](EVENT_WORKFLOW_REVIEW.md): vertiefter Teilbericht,
  mit [18 isolierten Szenarien](EVENT_WORKFLOW_CHECKS.json); reproduzierbar via
  `check_event_workflows.py`. Fehlerbelege sind keine bestandenen Regressionstests.
  [Weitere 17 Szenarien](EVENT_FOLLOWUP_CHECKS.json) via `check_event_followup.py`
  erfassen Bewertungen, Event-Erstellung/Planung und GGL-Vergleiche.
  [9 Grenzfallpruefungen](EVENT_BOUNDARY_CHECKS.json) via `check_event_boundaries.py`
  erfassen Public-/Statistik-Datenfluss, Reminder und Loesch-/Ownership-Regeln.
- [Praezisierte Template-Erfassung](UI_PATTERN_SURVEY.csv): exakte Klassentokens;
  Details in UI_PATTERN_LOCATIONS.json, Zusammenfassung in UI_SURVEY_SUMMARY.json.
- [Dateiinventar](FILE_INVENTORY.csv): gesamter erfasster Repository-Bestand.
- [Route-Inventar](ROUTE_INVENTORY.csv): Deklarationen mit Decorators und Code-Ort.
- [Template-Matrix](TEMPLATE_MATRIX.csv): Suchmuster fuer vergleichbare Oberflaechen.
- [CSS-Inventar](CSS_INVENTORY.csv), [Dokumente](DOC_INVENTORY.csv), [Asset-Pruefungen](ASSET_CHECKS.csv).
- [Zusammenfassung](INVENTORY_SUMMARY.json), [Runtime-Pruefungen](RUNTIME_CHECKS.json), [Testergebnis](TEST_RESULTS.txt).
- `collect_inventory.py` erzeugt Rohinventare neu; dabei gesetzte Review-Status sind
  Startwerte. Manuelle Review-Fortschritte hier und im Befundkatalog pflegen,
  bis ein eigenes, beim Regenerieren erhaltenes Pruefregister eingefuehrt ist.
- `run_existing_tests.py` und `check_runtime.py` dokumentieren die isolierten Pruefungen.

Historische Fortsetzungsnotiz (aktuelle Reihenfolge: COMPLETION_PLAN.md): Paket D-05,
[UI-Registry-Abgleich](UI_REGISTRY_REVIEW.md)
erfasst alle 150 Tabellenzeilen als Suchstellenkarte und dokumentiert erste
manuelle Gegenpruefungen. Zweiter Durchlauf verfolgt Body/ID/Makros,
BEM-Kurzformen, Topbar/Dialogpause, Tool-Strip und sechs Legacy-CSS-Familien nach.
Dritter Durchlauf: Cards/Formulare/Tabellen/Hub weiter nachverfolgt;
Rueckwaertssuche mit 117 Kandidatenfamilien und ersten manuellen Einordnungen
(keine Fehlerzahl). Vierter Durchlauf: Bereichskomponenten und gemeinsame
Workflow-Bausteine nachverfolgt. Fuenfter Durchlauf: Public-Navigation und
Fehler-/Offline-Ladewege statisch abgeglichen. Einzelne Child-/Modifier-/
Basisdetails und Rueckwaertskandidaten bleiben offen. Sechster Durchlauf:
[Abdeckungsmatrix](UI_REGISTRY_COVERAGE.csv) fuer alle 150 Zeilen erstellt;
Siebter Durchlauf: auch 038/057/058/068 nachverfolgt, keine rein kartierte Zeile
mehr. 122 Codepfade teilweise geprueft, 5 Dokuabweichungen, 18 fehlende Merch-
Eintraege, 5 CSS-Kandidaten. Achter Durchlauf: alle 117 Rueckwaertskandidaten
in UI_REGISTRY_REVERSE_TRIAGE.csv eingeordnet; 64 Detailpruefungen explizit offen,
Rest auf Teil-Dokumentation, Hooks, Hilfsstile, 6 Registry-Luecken, 2 Suchartefakte
und 20 historische Hamburg-Familien verteilt. Weitere Registry-Varianten offen.
Neunter Durchlauf: zehn alte Merch-Kandidaten mit erreichbaren Routen und
lokalem CSS/Struktur nachverfolgt; aktuell noch 54 offene Detailfamilien im
Rueckwaertsregister. Alte Seiten sind keine verwaisten Dateien.
Zehnter Durchlauf: Places-/Formhilfen-Gruppe nachverfolgt, aktuell 44 offene
Detailfamilien. Nutzerentscheidung zum Entfall alter Merch-Seiten oben erfasst.
Elfter Durchlauf: Chart-/Navigations-/Statusgruppe nachverfolgt, 30 noch nicht
eingeordnete Detailfamilien; zusaetzlich zwei Statusanker mit gezielter offener
Browserfrage (hidden gegen display:block), siehe UI_REGISTRY_REVIEW.md.
Zwoelfter Durchlauf: alle 117 Rueckwaertsfamilien erstmals eingeordnet;
gezielte Restliste statt unspezifischer Kandidaten: PWA-Status, Event-Paginierung,
Flash-Schliessen, Warnstil, Backup-Code-QR. Keine Funktionsfreigabe; weitere
Registry-Varianten offen. Details im zwoelften Registry-Durchlauf.
D-01/D-02 als Namensabgleich und D-03 als statischer Feld-/Seed-Vertragsabgleich abgeschlossen, siehe DOCUMENT_CLOSURE_MATRIX.md; echte PWA-Update-/Offline-Gegenpruefung im Rahmen
der verfuegbaren Browserfunktionen bleibt offen.
B-21 bis B-25 ergaenzen Datei-Pflichtfeld,
Public-Drawer und Accounting-Chart; GGL mit Verlaufsdaten sowie verschachtelte
Drive-/Kalenderdialoge bleiben fuer spaetere Browserdurchlaeufe offen.
Systemtheme-Wechsel im Browser weiter offen. Offene fachliche Grenzen
aus allen Modul-Teilberichten bleiben fuer gezielte Gegenpruefung erfasst;
kein Modul ist durch die bisherigen Szenarien pauschal abgeschlossen.
Pro Modul Rollen, Fehler-/Leer-/Langdatenzustaende,
Formularschritte und Rueckleitungen pruefen. Die Browser-Testbasis hat vier Rollen;
bisherige Browser-Interaktionen erfolgten hauptsaechlich als Admin sowie ausgeloggt.
Die neuen Workflow-Reproduktionen nutzen Organisator und regulaeres Mitglied.
Alle Befunde einschliesslich Layoutproblem A-014 bleiben unveraendert im App-Code.

Dreizehnter Registry-Durchlauf: B-26 bis B-28 bestaetigen PWA-Status,
Flash-Schliessen und QR-Platzhalter (A-119 bis A-121). Belege in
BROWSER_REVIEW.md und browser/registry-followup.json. Event-Paginierung,
Warnstil und weitere Child-/Modifier-Pruefungen bleiben offen.

Vierzehnter Registry-Durchlauf: Archivnavigation und Warnzustand mit B-29/B-30
geprueft. A-122 zur fehlenden Paginierungsgestaltung; Seitennavigation und
Suchfiltererhalt positiv. Basisvarianten btn/alert/empty-state statisch
vertieft (ATOM_VARIANTS.json); Ghost/Secondary ohne CSS-Definition, Warntext
bleibt lesbar. Die gezielten Restpunkte aus Durchlauf 12 sind eingeordnet;
weitere Komponentenvarianten und die umfassende Interaktionsmatrix bleiben offen.

Fuenfzehnter Registry-Durchlauf: Namens-/Definitionsabgleich von sechs
Karten-/Formular-/Tabellenfamilien abgeschlossen (47 Definitionen,
36 verwendete Varianten). STRUCTURAL_VARIANTS_REVIEW.md trennt sinnvolle
Varianten, Inkonsistenzen und 13 Kandidaten ohne Consumer-Nachweis.
Weiterhin 122 Befunde; Interaktionsabdeckung bleibt separat offen.

Sechzehnter Registry-Durchlauf: B-31 bis B-33 pruefen Merch-Karten als
regulaeres Mitglied und Tabellen als Mitglied/Admin. Tastaturbedienung und
Erhalt lokaler Artikelauswahl positiv; generische Toggle-Namen und horizontaler
Fokussprung in der Mitgliederliste als Orientierungsthemen dokumentiert.
Weiterhin 122 Befunde. GGL-/Buchhaltungstabellen, andere Browser und
Screenreader bleiben offen. Beleg: browser/keyboard-followup.json.

Siebzehnter Registry-Durchlauf: B-34 bis B-36 bestaetigen Tastatur-Scroll
in GGL (Mitglied) und Budget (Admin/Revisor). GGL haelt Rang/Name sticky;
Budget-Konto scrollt entgegen dem Registry-Beispiel mit (Erweiterung A-012).
Weiterhin 122 Befunde. Journal/Belege/offene Posten/Import-Historie sowie
Langdaten und weitere Browser bleiben explizit offen.

Achtzehnter Registry-Durchlauf: B-37 bis B-40 schliessen die gezielte lokale
Tastaturprobe fuer befuelltes Journal, Belege, offene Posten und Import-Historie
als Admin ab. Neuer A-123: lange sticky Import-Dateispalte verdeckt weitere
Spalten/Aktion auf schmalem Display. Insgesamt 123 Befunde. Rollen-/Browser-/
Langdatenmatrix bleibt offen; Belege in browser/accounting-tables-keyboard.json.

Kalender-Vertragsdurchlauf: fuenf isolierte Proben zu Cache und SEQUENCE;
A-124/A-125, insgesamt 125 Befunde. CALENDAR_CONTRACT_REVIEW.md trennt
bestaetigte Service-Abweichungen von ungeprueftem Client-/Produktivverhalten.
Dokumentations-Abschlussmatrix auf aktuellen UI-Pruefstand nachgezogen.

Zweiter Kalenderdurchlauf: CAL-06 bis CAL-12 (sieben Gruppen) pruefen
Datumsgrenze, Board-Sichtbarkeit, Entpublizieren, sieben einzelne Felder,
Organisator-Rufname, vier Zeitumstellungsdaten und ungueltigen/inaktiven Zugang.
Positive Inhalts-/Zugangsproben; A-125 um abhaengigen Profilnamen erweitert.
Weiterhin 125 Befunde; echte Kalender-Clients und komplette Mutationsrouten offen.

Dritter Kalenderdurchlauf: CAL-13 bis CAL-20 pruefen originale Event-Edit-/
Delete-POSTs. A-125 (Notiz-Version) und A-026 (ignorierte Sichtbarkeit) bestaetigt;
stabile UID, einmaliges Hochzaehlen bei Mehrfachaenderung und ein Rechtefall
positiv. 20 Kalender-Pruefgruppen insgesamt, weiterhin 125 Befunde.

Dokumentdialog-Durchlauf: B-41 bis B-44 pruefen Upload/verschachtelten
Ordnerpicker an 390px, Rueckkehr/Abbruch und simulierten Ladefehler. A-126
zu fehlenden semantischen Aufklapp-/Auswahlzustaenden; insgesamt 126 Befunde.
Kein Upload; sichtbarer Zielname und Entwurfserhalt positiv.

Upload-Fehlerdurchlauf: B-45/B-46 bestaetigen Entwurfsverlust ohne Datei
(A-127) und fehlende Root-Picker-Fehlermeldung (A-128). Insgesamt 128 Befunde.
Originalcontroller mit lokal simuliertem 503, kein echter Upload.

Picker-Wiederaufnahme: B-47 bis B-49 bestaetigen erfolgreichen erneuten
Versuch nach Root-Fehler, fehlerhafte Hierarchiereihenfolge (A-129) und
unsichtbare Auswahl nach Zuklappen. Insgesamt 129 Befunde. Kein Upload;
weitere Zweig-/Daten-/Rollenvarianten bleiben offen.

Zweig-Durchlauf: B-50 bis B-52 pruefen unabhaengiges Zuklappen, erneuten
Ladeversuch bei anhaltendem Unterordnerfehler und fehlende Leerzustandsmeldung.
A-126 ergaenzt, weiterhin 129 Befunde. Zwei befuellte Nachbarzweige und
verzoegerte Antworten bleiben offen; keine App-Aenderung und kein Upload.

Asynchroner Picker-Durchlauf: PICK-01 bis PICK-04 am Originalcontroller mit
synthetischem DOM und kontrollierter Antwortreihenfolge. Zwei befuellte Zweige
und veraltete Unterordnerantwort positiv; parallele Root-Anfragen duplizieren
Zeilen und fordern nach Schliessen erneut Oeffnen an (A-130). Insgesamt 130
Befunde. Echte Browser-Bestaetigung dieser Rennen bleibt offen. Belege:
PICKER_ASYNC_CHECKS.json und DOCS_REVIEW.md.

Root-Rennen im Browser: B-53/B-54 bestaetigen A-130 mit nativen Dialogen,
zwei Root-Zeilen und Wiederoeffnen nach Schliessen samt Fokuswechsel. Lokale
synthetische Verzoegerung, kein Upload. Weiterhin 130 Befunde. Browserbeleg
fuer PICK-03/04 ergaenzt; andere Ablaufvarianten und Browser bleiben offen.

Dokumentensuche: acht isolierte Gruppen zu leeren/fehlgeschlagenen Suchen,
Mindestlaenge, Ordnerlinks und Suchpaginierung. A-131 (globale Begrenzung vor
Ordnerfilter) und A-132 (widerspruechliche Leerzustaende), insgesamt 132 Befunde.
Originalservice mit synthetischen API-Seiten; Suchbegriff bei Fehler erhalten.
DOCS_SEARCH_CHECKS.json und DOCS_REVIEW.md; reale Google-Suche/Browser offen.

Zweiter Suchdurchlauf: sechs Gruppen zu verschachtelten Suchbereichen,
Sonderzeichen, leerer API-Seite mit Fortsetzung, Folgefehlern und Pfadaufwand.
A-091 um Suchfehler erweitert; A-133 zu 100 redundanten Pfadabfragen bei 50
Treffern im gleichen zweistufigen Pfad. Insgesamt 133 Befunde. API-Aufrufe
isoliert gezaehlt, keine gemessene Produktionslatenz. DOCS_SEARCH_BOUNDARY_CHECKS.json.

Dateiaktionen: gemeinsame Dialoge von Liste/Detail quellenbasiert verglichen;
zehn Routenproben zu Erfolg, behandeltem Fehler und fehlendem Ziel. A-134 zum
fehlenden Dateikontext; A-127 um Entwurfserhalt erweitert. Insgesamt 134 Befunde.
DOCS_ACTION_CHECKS.json und DOCS_REVIEW.md. Mutationsservices ersetzt; keine
echte Dateiaenderung, Browser-/Service-Erfolgsabnahme weiterhin offen.

Aktionsdialoge im Browser: B-55 bis B-58 als regulaeres Mitglied mit zwei
synthetischen Dateien. A-134 bestaetigt; Abbruch/Escape und Dateizuordnung beim
Wechsel positiv. Weiterhin 134 Befunde. Kein Submit, Detail-/Mobil-/Fehlerpfade
weiter offen. browser/docs-actions-followup.json und BROWSER_REVIEW.md.

Dokument-Lifecycle: acht Originalservice-Proben mit zustandsbehaftetem Fake-Drive
und In-Memory-DB. Vier normale Erfolgswege mit passendem Audit-Eintrag positiv.
A-135 (Restore innerhalb Archiv) und A-136 (veralteter DB-Ordner bei bereits
erreichtem Ziel), insgesamt 136 Befunde. DOCS_LIFECYCLE_CHECKS.json; externe
Teil-/DB-Fehler und Parallelitaet weiterhin offen.

Dokument-Teilfehler: fuenf Gruppen nach externem Erfolg, bei DB-Commit-/Audit-
Insertfehlern. Wiederholung erweitert A-136; neuer A-137 zur fehlgeschlagenen
Session nach unterdruecktem Audit-Fehler. Insgesamt 137 Befunde. Original-
Services, Fake-Drive und In-Memory-DB; globale Audit-Aufrufer/Produktion offen.
DOCS_PARTIAL_FAILURE_CHECKS.json und DOCS_REVIEW.md.

Audit-Querschnitt: fuenf weitere Originalrouten-Gruppen ausserhalb Dokumente.
Login-/Event-Fehler erweitern A-137; Kalender und Login mit next bleiben
funktionsfaehig ohne Protokoll. Neuer A-138 zur RSVP-Umkehr bei Wiederholung
nach bereits gespeichertem Zustand. Insgesamt 138 Befunde. AUDIT_FAILURE_REVIEW.md
und AUDIT_FAILURE_ROUTE_CHECKS.json; weitere Audit-Aufrufer/Produktion offen.

Audit-Transaktionen: 64 direkte Aufrufstellen in sieben Dateien inventarisiert,
drei Originalhelfer-Proben zu offenen Fachaenderungen/Commit/Rollback. A-137
um die Transaktionsgrenze praezisiert, weiterhin 138 Befunde. Keine pauschale
Verhaltensfreigabe aller Aufrufer. AUDIT_CALL_INVENTORY.json,
AUDIT_TRANSACTION_CHECKS.json und AUDIT_FAILURE_REVIEW.md.

Mitgliederanlage: fuenf Originalrouten-Proben mit abgefangenem Versand.
A-139 zur Mailbeauftragung vor dauerhaftem Aktivierungstoken; A-137 um beide
Audit-Fehlerstellen erweitert. Normaler Versandfehler zeigt korrekt Warnung.
Insgesamt 139 Befunde. ONBOARDING_FAILURE_CHECKS.json / AUTH_REVIEW.md; kein
echter Versand. Projektbasis weiterhin bf4d84a, App-Code unveraendert.

Onboarding-Wiederaufnahme: drei Gruppen mit je zwei Original-POSTs. Duplikat-
schutz verhindert zweites Konto, aber erneute Anlage scheitert unbehandelt und
sendet keine Einladung neu. A-084/A-139 erweitert, weiterhin 139 Befunde.
ONBOARDING_RETRY_CHECKS.json / AUTH_REVIEW.md. Kein eigener Neusendepfad im
untersuchten Code; keine echte Mail und keine produktive Aenderung.

Aktivierungslink: sechs Originalrouten-Gruppen zu Erfolg/Wiederverwendung, Ablauf,
Zweck, deaktiviertem Mitglied, Passwortvalidierung und Auditfehler. Schutzfaelle
positiv; A-137 um bereits gespeichertes Passwort bei gescheitertem Abschluss
erweitert. Weiterhin 139 Befunde. ACTIVATION_BOUNDARY_CHECKS.json / AUTH_REVIEW.md.
Keine echten Accounts/Mails, Parallelitaet/MFA-/Browservarianten offen.

Aktivierungs-Sessions: drei Gruppen mit normalem Login nach Teilfehler, bereits
angemeldetem anderem Konto und MFA/Onboarding-Kombination. A-140: Aktivierung
umgeht vorhandene MFA-Pruefung bei gueltigem Link; normale Erreichbarkeit der
kombinierten Zustaende noch offen. Insgesamt 140 Befunde. ACTIVATION_SESSION_CHECKS.json
und AUTH_REVIEW.md. Keine echten Accounts oder MFA-Daten veraendert.

Onboarding/MFA-Folgeprobe, Abschluss 2026-10-10: Admin-Anlage, Anfangspasswort-
Login und originales MFA-Setup lassen den Aktivierungslink unbenutzt. Dieser
meldet anschliessend ohne MFA an; normaler Kontrolllogin verlangt MFA. A-140
ueber regulaere Routen erreichbar, weiterhin 140 Befunde. ONBOARDING_MFA_SEQUENCE_CHECKS.json
und AUTH_REVIEW.md. Keine echten Konten/Mails oder Produktionsschluessel beruehrt.

Token-Lebenszyklus, 2026-10-10: vier Originalrouten-Folgen zu alten Aktivierungs-
und Reset-Links nach normalem Passwortwechsel oder Reset mit anderem Link.
A-141: alle vier alten Links koennen das Passwort erneut setzen; anschliessende
Wiederverwendung wird korrekt abgelehnt. Insgesamt 141 Befunde.
CREDENTIAL_TOKEN_LIFECYCLE_CHECKS.json / AUTH_REVIEW.md. Ausgabehelfer direkt,
keine Mail-/Produktionspruefung; weitere Ausgabe-/Admin-/Tokenzweck-Grenzen offen.

Reset-Anfragefolgen, 2026-10-10: zwei Gruppen mit originaler Linkausstellung
ueber Passwort vergessen und abgefangenem Versand. Aelterer Link wirkt nach
Reset mit neuerem Link sowie nach administrativem Passwortreset weiter.
Admin-Login und Step-Up original durchlaufen. A-141 erweitert, weiterhin 141
Befunde. RESET_REQUEST_SEQUENCE_CHECKS.json / AUTH_REVIEW.md. Weitere
Tokenzwecke, Parallelitaet und Produktionsbestand offen; App unveraendert.

MFA-Link-Lebenszyklus, 2026-10-10: zwei Originalablauffolgen ueber Mail- und
Admin-Reset mit anschliessender echter lokaler MFA-Neueinrichtung. Alter Link
deaktiviert neue 2FA und entfernt deren Backup-Codes; verbrauchter Link bleibt
nach dritter Einrichtung gesperrt. A-141 erweitert, weiterhin 141 Befunde.
MFA_RESET_LINK_LIFECYCLE_CHECKS.json / AUTH_REVIEW.md. Keine echten Mails,
Konten oder Produktionsschluessel beruehrt; Parallelitaet/Produktion offen.

### Breite lokale Regression nach U2-04 (18.10.2026)

Anwendungsstand 8656282: isolierter Gesamtlauf **1073 bestanden, 14099 Warnungen,
662.96 s**. Kein dotenv oder Netz; kein Produktions-/PostgreSQL-/Geraetenachweis.
Details und Paketgrenzen: [U2-04](U2_04_REVISIONSGRENZEN.md). U1 bleibt offen.

Breite Regression nach U2-10 auf 623f5ba: **1212 bestanden, 16748 Warnungen,
727.76 s**; isoliert ohne dotenv/Netz. U2-11 separat geprueft, siehe Paketnachweis.
