# Revisionsgrenzen und Prüfstand: A-059/A-066/A-069/A-070/A-073/A-074

## Vertrag vor Abgleich (18.11.2026)

U2-04a/b/c als zusammenhängenden Revisionslebenszyklus frisch belegen. Belegquelle
und -ziel sowie Budget nur im offenen Jahr mutieren; bestehende Rollen erhalten.
Vorlage erstellt eine versionierte Prüffassung, Beanstandung blockiert Bestätigung
bis zur dokumentierten Erledigung. Wiederöffnung braucht Grund, alte Bestätigung,
Snapshot und Bericht bleiben erhalten. Jahreswerte einschliesslich Eröffnungssaldo
bleiben eingefroren; Vorjahresänderung verlangt bewusste neue Vorlage.
Berichtfehler hebt Bestätigung nicht auf. Retry verwendet unveränderte Bytes und
gleiches reserviertes Ziel und darf keine neuere Fassung überschreiben.

Vorhandene Rollen-/Versions-/Altstand-/Rollbacktests ergänzen um verkettete
Vorlage/Beanstandung/Bestätigung/Berichtfehler/Wiederöffnung/Korrektur/Neuvorlage
und verspäteten Berichtretry sowie echte SQLite-Fehler beim Erledigen und
Wiederöffnen. Nur belegte Lücken korrigieren. Synthetischer Reporttransport,
keine neue Revisionspolitik, Migration oder echte Drive-/Mail-/Produktionsaktion.

## Frische Zuordnung der sechs Befunde

| ID | Vorhandene Korrektur und aktueller Nachweis |
|---|---|
| A-059 | attach_receipt_to_booking sperrt Quell-/Zieljahr und erhält gebundenen Beleg, sobald eines nicht OPEN ist; Originalroute und frisch geladener Zustand geprüft. |
| A-066 | set_budget und Budgetformular respektieren Jahresstatus und exakte Beträge; Revisionsablauf prüft gesperrte Mutation ebenfalls. |
| A-069 | active_snapshot/get_opening_balance und PDF verwenden die eingereichte Fassung; Vorjahreskorrektur verändert alten Saldo nicht, Abweichung sperrt Bestätigung. |
| A-070 | AccountingReportService trennt Bestätigung vom Bericht, speichert Bytes/Ziel vor Upload und ermöglicht Retry mit Versuchsversion; verspäteter Bericht bleibt an alter Fassung. |
| A-073 | withdraw erhält alte Bestätigung, Snapshot und Bericht mit Grund/Person/Zeit; neue Vorlage ersetzt keine alte Fassungszeile. |
| A-074 | Rollen und erwartete Fassung werden geprüft; explizite offene Beanstandungen sperren Bestätigung auch nach Neuvorlage, Erledigung erhält Person/Zeit. |

Keine zusätzliche Produktivkorrektur für diese abgegrenzten Befunde erforderlich.
Keine neue Revisionsermächtigung oder nachträglich erfundene Altbestätigung.

## Ergänzte Ablauf- und Datenbanknachweise

Drei neue Fälle in tests/services/test_revision_lifecycle_contract.py:
- Zwei echte Prüffassungen mit Beleg, Budget und offenem Vorjahr. Während erster
  Vorlage sind Budget und Belegumhängung gesperrt. Beanstandung blockiert die
  Bestätigung bis Erledigung. Bericht-Timeout nach synthetischer Dateierstellung
  lässt Bestätigung erhalten. Vorjahreskorrektur verändert eingefrorenen Saldo
  nicht. Nach begründeter Wiederöffnung werden Betrag, Budget und Belegzuordnung
  bewusst korrigiert; zweite Vorlage enthält neue Werte und neuen Anfangssaldo.
  Berichtretry der ersten Fassung nutzt exakt alte Bytes und dieselbe Datei,
  lässt zweite Fassung unberührt und überschreibt deren Zustand nicht. Alte
  Snapshotdaten und Bestätigungszeit bleiben gleich; Historienroute zeigt Grund
  und alten Bericht. Veraltete Bestätigung abgewiesen, aktuelle Fassung bestätigt.
- Je ein echter SQLite-DBAPI-Fehler bei Beanstandungserledigung und Wiederöffnung:
  before_update-Hook führt SELECT auf absichtlich fehlende synthetische Tabelle
  aus. Vollständiger Spaltenvergleich von Jahr, Buchung, Budget, Beleg, Konten,
  Kommentaren, alter RevisionApproval und versionierter AccountingRevision bleibt
  nach Rollback gleich. Neutrale Fehlermeldung, gleicher gültiger Retry erfolgreich.

Vorhandene Tests umfassen native Rollen/Systemadmin-Stellvertretung, CSRF,
veraltete Formulare, Commitfehler, offene alte Beanstandungen, unveränderte
RevisionApproval-Altzeilen, Altstand ohne erfundenen Snapshot, Eröffnungssaldo-
Abweichung, echte PDF-Bytes und unveränderte alte Kontobezeichnungen. Berichttests
prüfen Renderfehler, unbekannten Uploadausgang, lokalen Abschlussfehler, laufende/
abgelaufene Versuche und Altworker sowie abweichende/verschobene/archivierte Ziele.

Reporttransport vollständig synthetisch über vorhandene Fixture; kein echter
Upload, keine Benachrichtigung oder sonstiger externer App-Zugriff. Keine neue
Migration und keine Produktiv-/Template-/Asset-/ENV-Änderung; bestehende Anchor-
Docs enthalten die unveränderten Verträge. PWA bleibt 3.16.89 / pwa.8cd4f56f.js.
Reale Drive-Konflikte/Rechte, PostgreSQL-Parallelität und Browser separat offen.

## Frische lokale Prüfungen

run_existing_tests.py als audit_bootstrap; pytest -q --disable-warnings
--tb=short -p no:cacheprovider: **109 bestanden, 1227 Warnungen, 81.26 s, Exit 0**.
Auswahl: services/test_revision_lifecycle_contract.py, test_accounting_year_guards.py,
test_accounting_revisions.py, test_accounting_frozen_reports.py und
test_accounting_report_retry.py; routes/test_booking_values.py,
test_finance_area_permissions.py und test_upload_selection_permissions.py.
Synthetisches SQLite, dotenv und ausgehende Sockets gesperrt.

node --test tests/js/*.test.cjs: **241 bestanden**, Exit 0.
python scripts/check_assets.py erfolgreich. Keine neue Gesamtsuite-/PostgreSQL-/
Browser-/Geräteabnahme. Migrationszyklus-/Downgrade-Sperrtests laufen nur auf
isolierten temporären SQLite-Tabellen, keine App-/Produktionsmigration.

Abschlussprüfung: 141 eindeutige Register-IDs, genau eine bereite Paketzeile,
lokale Steuerungslinks und Branchvorfahr geprüft. git diff --check ohne Fehler.
