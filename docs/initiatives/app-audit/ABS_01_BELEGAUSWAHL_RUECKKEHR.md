# A-071/A-072 – Belegauswahl und Upload-Rückkehr

Frischer lokaler Abgleich vom 18.11.2026. Die in
[ACCOUNTING_REVIEW.md](ACCOUNTING_REVIEW.md) aufgezeichnete Kombination aus
offengelegten Auswahloptionen und anschliessendem 403 ist mit der heutigen
Rechteprüfung im geprüften Umfang nicht mehr reproduzierbar.
Grundlage sind [U1-R03](U1_R03_BELEGAUSWAHL.md) und
[U1-R08](U1_R08_ABGLEICH.md).

- **A-071**: Eventoptionen folgen dem Eventzugriff. Buchungsoptionen brauchen
  zusätzlich Finanzschreibrecht, ein offenes Jahr und eine aktive Buchung.
  Der Service prüft die Zuordnung erneut vor dem Datei-Upload. Manipulierte
  Buchungs- und Event-IDs erzeugen weder einen Beleg noch einen Upload.
  Bestehende Regressionen für Dokumentauswahl, verborgene Ordner-/Eventkontexte
  und Leserechte bleiben Teil der Prüfung.
- **A-072**: Normale Mitglieder und reine Finanzlesende speichern einen
  ungebundenen Beleg und landen auf «Meine Belege». Schatzmeister und Mitglieder
  mit Finanzschreibfreigabe speichern die berechtigte Verknüpfung und landen auf
  dem Buchungsdetail. Das Finanzschreibrecht schliesst das Leserecht ein.
  Beide Ziele zeigen die Erfolgsmeldung und bieten den Beleg zum Öffnen an.

Vier neue Abläufe in `tests/routes/test_upload_selection_permissions.py` nutzen
das originale Multipart-Formular mit aktivem CSRF-Schutz, einen ersetzten
Drive-Transport, die echte Speicherung in SQLite sowie den vollständigen
Redirect bis HTTP 200. Sie prüfen Dateiinhalt, Uploader, Eventvorschlag und
Buchungsbezug. Die Mitgliederansicht zeigt den Anzeigenamen, das Buchungsdetail
den Dateinamen. Die zunächst für beide Ziele gleiche Test-Erwartung wurde
entsprechend präzisiert.

## Lokale Prüfung

`run_existing_tests.py` als Bootstrap mit synthetischem SQLite, gesperrtem
dotenv und ausgehenden Sockets. Pytest mit `-q --disable-warnings --tb=short
-p no:cacheprovider` über `test_upload_selection_permissions.py`,
`test_finance_area_permissions.py`, `test_event_visibility.py`,
`test_docs_smoke.py`, `test_drive_storage.py` und
`test_accounting_year_guards.py`.
**70 bestanden, 1140 Warnungen, 39.78 s, Exit 0.** Diese Auswahl überschneidet
sich mit A-067/A-068. Die 241 JS-Prüfungen und der erfolgreiche Assetcheck
aus jenem Paket gelten für dieselben Frontend-Bytes. Produktivlogik und Schema
erfordern für die beiden Befunde keine Änderung. Reale Drive-Rechte und
Browser-/PostgreSQL-Abnahmen bleiben offen.
