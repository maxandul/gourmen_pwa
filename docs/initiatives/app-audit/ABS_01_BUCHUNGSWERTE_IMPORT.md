# A-057/A-058/A-060: Buchungswerte und Importatomarität

## Vertrag vor Abgleich (18.11.2026)

Vorhandene U2-01/U2-02a-Verträge frisch belegen: positive ganze Rappen ohne
Fünf-Rappen-Rundung, Buchungsdatum innerhalb Kalenderjahr und gespeicherter
Jahresgrenzen. Anlage/Bearbeitung/Import nutzen die Servicegrenze; Kandidaten
vor Mutation prüfen. Importverbuchung speichert Haupt-/Zusatzbuchung, Zahlung,
Alias, Zuordnungshistorie, Bankstatus und neues Zahlungsjahr atomar. Nach Fehler
kein Teilbestand; gültiger Retry einmal, weitere Verbuchung abweisen.

Bestehende ausdrückliche Überzahlungswahl, Finanz-/Revisionsrechte und historische
Bankdaten erhalten. Nur konkrete Lücken korrigieren. Ergänzte Nachweise für engere
gespeicherte Jahresgrenzen und tatsächlichen SQLite-Fehler beim späten Statusflush
mit bereits erfasstem Zahleralias. Keine neue Finanzregel, Migration oder reale
Datenänderung; PostgreSQL-Parallelität bleibt separat offen.

## Quellabgleich und ergänzte Nachweise

A-057: CHF-Formeingaben verwenden die exakte Rappenkonvertierung; der Service
verlangt positive Integer bis 2147483647. Historische Werte werden nicht gerundet.
A-058: validate_booking_date prüft Datumstyp, Kalenderjahr und gespeicherte
start_date/end_date. update_booking sammelt validierte Kandidaten vor Zuweisung;
Importanlage ruft dieselbe Prüfung auf und bestimmt das Jahr nach Bankdatum.
A-060: book_transaction enthält genau einen äusseren Commit mit Rollback aller
Fehlerpfade. _stage_transaction legt Jahr, Buchungen und Zuordnungen ohne eigene
Commits an. Bereits verarbeitete Zeile darf nicht nochmals fortgeschrieben werden.
Keine zusätzliche Produktivkorrektur für diese abgegrenzten Befunde erforderlich.

Fünf zusätzliche Fälle in tests/services/test_booking_import_contract.py:
- Gespeicherter Zeitraum 01.04.–30.09.2026: beide Randtage zulässig, Vortag und
  Folgetag gesperrt, obwohl beide im Kalenderjahr liegen. Direkte Anlage und
  Bearbeitung geprüft. Commit nach abgefangenen Validierungsfehlern statt Rollback
  verhindert das Verbergen versehentlich vorgemerkter Teiländerungen. Ein Rappen
  und 1999 Rappen bleiben exakt; Beschreibung und Bestand erhalten.
- Jahreswechsel mit 2500 Rappen Eingang, 2000 Rappen Forderungsanteil und bewusst
  gewählten 500 Rappen Aufrundung. Echter SQLite-DBAPI-Fehler durch SELECT auf
  fehlende synthetische Tabelle im finalen BankTransaction-before_update-Hook.
  Vollständiger Spaltenvergleich von Konten, Importkopf/-zeile, Buchungen,
  Budgeteinträgen, Jahren, Zahleraliasen, Forderungen und BankPaymentAllocation
  nach Rollback. Kein neues Jahr/Teilbetrag/Zuordnung bleibt zurück. Gültiger
  Retry erzeugt zwei Buchungen, zwei Zuordnungen und einen normalisierten Alias;
  erneute Verbuchung abgewiesen, erfolgreicher Zustand danach vollständig gleich.

Bestehende Tests umfassen echte Originalformulare/CSRF, Rappenbruchteil-/Nichtzahl-/
Integergrenzen, Kalenderjahrwechsel, Import-Serviceumgehung, späte Validierung,
fehlendes Zweitkonto, NOT-NULL-Verletzung nach beiden Buchungen, Fehler nach
Claim-/Alias-Flush und beim Commit, Ignorieren/Wiederaufnahme und Rechte/Jahressperre.
Neue Fälle ergänzen diese Nachweise. Keine Produktiv-, Template-, Asset-, ENV-
oder Migrationsänderung; Anchor-Docs beschreiben die unveränderten Regeln bereits.
PWA bleibt 3.16.89 / pwa.8cd4f56f.js. Keine Aussage zu PostgreSQL-Parallelität
oder echten Bankdaten/Browsern; kein neuer automatischer Retry bei unklarem Commit.

## Frische lokale Prüfungen

run_existing_tests.py als audit_bootstrap; pytest -q --disable-warnings
--tb=short -p no:cacheprovider: **99 bestanden, 1321 Warnungen, 92.30 s, Exit 0**.
Auswahl: services/test_booking_import_contract.py, test_bank_booking_atomicity.py,
test_bank_import.py, test_accounting_year_guards.py; routes/test_booking_values.py,
test_finance_area_permissions.py und test_upload_selection_permissions.py.
Synthetisches SQLite, dotenv und ausgehende Sockets gesperrt.

node --test tests/js/*.test.cjs: **241 bestanden**, Exit 0.
python scripts/check_assets.py erfolgreich. Keine neue Gesamtsuite-/PostgreSQL-/
Browser-/Geräteabnahme oder reale Bank-/Driveaktion; keine Migration.

Abschlussprüfung: 141 eindeutige Register-IDs, genau eine bereite Paketzeile,
lokale Steuerungslinks und Branchvorfahr geprüft. git diff --check ohne Fehler.
