# A-061 bis A-065: Bankimport und Zahlungskorrektur

## Vertrag vor Abgleich (18.11.2026)

Vorhandene U2-02b/c- und U2-03a/b-Korrekturen frisch belegen. CSV-Fehler und
unvollständige Sammelgruppen ohne Teilimport ablehnen. Referenzlose Bewegungen
bleiben nach Inhalt/Vorkommen unterscheidbar; andere Dateien/Altidentitäten
bei Mehrdeutigkeit zur Klärung sperren. Zahlungseingang, Schuldner, Konto und
explizite Rest-/Bankzahlerwahl gemeinsam validieren. Importbuchungen nicht frei
editieren. Begründete versionierte Rücknahme erhält Bankoriginal und alte
Buchungs-/Zuordnungszeilen, entfernt nur deren Zahlungswirkung. Andere Zahlungen
bleiben erhalten; erneute Zuordnung muss Summen und Versionsgrenzen respektieren.

Vorhandene Einzeltests ergänzen um echten Import zweier referenzloser Zahlungen,
Teilzahlungen auf dieselbe Forderung, Rücknahme nur einer Bewegung und erneute
Zuordnung sowie echten SQLite-Fehler bei Rücknahme nach Anlage der Historienzeile.
Nur konkrete Lücken korrigieren. Keine historische Reparatur, neue Finanzregel,
Migration, echte Bankdatei oder externe App-Aktion; PostgreSQL/Browser separat.

## Frische Befundzuordnung

| ID | Vorhandene Korrektur und aktueller Nachweis |
|---|---|
| A-061 | Einzel-/Teilzuordnung prüft Eingang, aktives Konto, Forderungsart, Schuldner und Event gemeinsam; Aufrundung/Bankzahleralias brauchen ausdrückliche Wahl. |
| A-062 | AccountingService sperrt freies Editieren importierter Buchungen; AllocationReversalService nimmt den ganzen aktiven Bewegungsstand unter Versions-/Jahres-/Forderungsprüfung atomar zurück und erhält alte Zeilen. |
| A-063 | SHA-256-Dateifingerprint und H2-Identität aus Originalspalten/Details/Vorkommen erhalten legitime ähnliche Zeilen; andere Datei, alter H-Schlüssel oder abweichende bekannte Bankreferenz werden ohne Teilimport gesperrt. |
| A-064 | parse_csv/_distribute_parent_amount prüfen genaue Anzahl und Beträge der Sammeldetails; nur verifizierte einheitliche Fremdwährungsgruppe wird exakt auf CHF verteilt. |
| A-065 | Ungültige CSV-Zahlen/Struktur erzeugen BankImportError mit Datensatz/Feld; Originalupload zeigt Fehler ohne Teilimport. |

Keine zusätzliche Produktivkorrektur für diese fünf abgegrenzten Befunde nötig.
Referenzlosigkeit begründet weiterhin keine automatische Bankidentität über
unterschiedliche Dateien; mehrdeutige Altbestände bleiben zur Klärung gesperrt.

## Ergänzte Ablauf- und Datenbanknachweise

Zwei neue Fälle in tests/services/test_bank_import_correction_contract.py:
- Echte synthetische CSV mit zwei referenzlosen 1000-Rappen-Eingängen und
  unterschiedlichen Zahlungszwecken. Beide importiert, auf dieselbe Forderung
  zugeordnet. Freies Buchungseditieren gesperrt. Rücknahme nur erster Bewegung
  entfernt genau deren 1000-Rappen-Zahlungswirkung, zweite Buchung/Zuordnung bleibt
  aktiv. Beide Bankoriginale mit Rohdaten/Datum/Richtung/Betrag/Schlüssel bleiben
  exakt erhalten. Erneute Zuordnung verwendet neue Version und neue Zeile;
  Wiederholung nach vollständiger Verbuchung wird gesperrt. Identischer CSV-Import
  erkennt beide Duplikate ohne weitere Zahlung oder Buchung. Kein unbestätigter Alias.
- Nach 2000-Rappen-Forderungszahlung plus 500-Rappen-Aufrundung erzeugt ein
  MemberClaim-before_update-Hook während Rücknahme durch SELECT auf fehlende
  synthetische Tabelle einen echten SQLite-DBAPI-Fehler. Vollständiger Vergleich
  von Konten, Importkopf/-zeile, Buchungen, Budget, Jahren, Aliasen, Forderungen
  und BankPaymentAllocation nach Rollback; auch neue Rücknahmehistorie fehlt.
  Gültiger Retry erhält beide alten Buchungen/Zuordnungen mit Rücknahmeverweis,
  entfernt Zahlungswirkung und dokumentiert Grund/Person, Bankoriginal unverändert.

Die neue Wiederholungsprobe erwartete zunächst die Versionsfehlermeldung. Der
Service sperrt die inzwischen vollständig verbuchte Bewegung bereits am Statusgate;
die Test-Erwartung wurde auf diese korrekte Meldung angepasst. Keine Produktiv-
änderung dafür. Erster breiter Lauf vor korrigierter Test-Erwartung: **160 bestanden, 1 fehlgeschlagen,
1439 Warnungen, 101.86 s**; nur die beschriebene Fehlermeldungsannahme.
Gezielte Nachprüfung: **2 bestanden, 43 Warnungen, 1.93 s**.

Bestehende Tests prüfen daneben unvollständige/abweichende Sammeldetails,
CHF-/Fremdwährungssummen, Datensatz-/Spalten-/Quote-/Betragsfehler,
Dateikollision/Altidentität/Bankreferenzkonflikt, echte Import-Insert-/Commitfehler,
abweichendes Mitglied/Event/Richtung/Konto, Fremdzahler, explizite Restwahl,
Mehrfachzuordnung, veraltete Versionen, historische Buchungen ohne Journal,
Revision/Jahressperre, Originalformulare/CSRF/Rückkehr und Rücknahme-Commitfehler.
Keine Produktiv-, Template-, Asset-, ENV- oder Migrationsänderung; Anchor-Docs
enthalten die unveränderten Verträge. PWA bleibt 3.16.89 / pwa.8cd4f56f.js.
Keine echte Bankdatei, historische Reparatur, PostgreSQL-Parallelitäts- oder
Browser-/Bankexportabnahme; keine externe App-Aktion.

## Abschliessender frischer Testlauf

run_existing_tests.py als audit_bootstrap; pytest -q --disable-warnings
--tb=short -p no:cacheprovider: **161 bestanden, 1440 Warnungen, 103.35 s, Exit 0**.
Auswahl: services/test_bank_import_correction_contract.py, test_bank_csv_validation.py,
test_bank_import_identity.py, test_bank_payment_assignment.py,
test_payment_allocations.py, test_allocation_reversal.py, test_bank_booking_atomicity.py,
test_bank_import.py, test_booking_import_contract.py; routes/test_booking_values.py,
test_import_history.py und test_finance_area_permissions.py. Die früheren/gezielten
Läufe überlappen und werden nicht addiert. Synthetisches SQLite, dotenv und
ausgehende Sockets gesperrt.

node --test tests/js/*.test.cjs: **241 bestanden**, Exit 0.
python scripts/check_assets.py erfolgreich. Keine neue Gesamtsuite-/PostgreSQL-/
Browser-/Geräteabnahme. Bestehende Migrationszyklus-/Downgrade-Sperrprobe läuft nur
auf isolierten temporären SQLite-Tabellen, keine App-/Produktionsmigration.

Abschlussprüfung: 141 eindeutige Register-IDs, genau eine bereite Paketzeile,
lokale Steuerungslinks und Branchvorfahr geprüft. git diff --check ohne Fehler.
