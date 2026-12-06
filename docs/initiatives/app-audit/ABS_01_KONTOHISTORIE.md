# A-067/A-068 – Kontohistorie und Richtungssummen

Frischer lokaler Abgleich vom 18.11.2026 auf Basis `a942cf0`. Die Korrektur
`d123fa4` und der [U2-05-Vertrag](U2_05_KONTOAUSWERTUNG.md) decken beide Befunde
ab. Vier neue Prüfungen in `tests/services/test_accounting_direction_contract.py`
verbinden die bisher separat geprüften Lese-, Schreib- und Revisionswege.

- **A-067**: Die offene Jahresauswertung und die gerenderte Budgetansicht
  enthalten bebuchte und nur budgetierte inaktive Konten. Der Service enthält
  auch aktive unbenutzte Konten und lässt inaktive unbenutzte Konten weg.
  Filter und Buchungsdetail zeigen die historischen Richtungen.
- **A-068**: Gegenläufige Altbuchungen auf beiden Kontoarten ergeben netto
  −1509 Rp. auf dem Ausgabenkonto und 203 Rp. auf dem Einnahmenkonto. Die
  gleichnamigen Gruppen bleiben nach Kontoart getrennt. Ihr Ergebnis von
  1712 Rp. entspricht dem Journal bei 2621 Rp. Bruttoeinnahmen und 909 Rp.
  Bruttoausgaben. Der Vorjahresvorschlag rundet −1509 Rp. zu −2000 Rp. und
  die Jahreseröffnung legt dafür keinen positiven Budgetposten an.
- **Schreibwege**: Je ein vollständiger POST für Erstellen und Bearbeiten
  mit inaktivem Konto oder unpassender Richtung wird abgewiesen.
  Eingaben bleiben im Formular, Betrag, Beschreibung, Konto und Richtung
  des Originals bleiben gespeichert.
- **Prüffassungen**: Eine synthetisch gespeicherte Altfassung ohne
  Berechnungskennzeichen ergibt 2509 Rp. Nach begründeter Wiederöffnung
  ergibt die neue Fassung mit `direction_net` 1491 Rp. Ihre Kontobezeichnung
  bleibt nach einer weiteren Umbenennung eingefroren. Nach simuliertem
  Antwortverlust beim Upload übernimmt der erneute Berichtslauf der
  alten Fassung die gespeicherten PDF-Bytes ohne neues Rendering und ohne
  zweiten Upload. Die Revisionshistorie zeigt die Namen beider Fassungen.

## Lokale Prüfung

`run_existing_tests.py` als Bootstrap mit synthetischem SQLite, gesperrtem
dotenv und ausgehenden Sockets. Pytest mit `-q --disable-warnings --tb=short
-p no:cacheprovider` über `test_accounting_direction_contract.py`,
`test_accounting_account_history.py`, `test_accounting_frozen_reports.py`,
`test_accounting_year_guards.py`, `test_accounting_revisions.py`,
`test_accounting_report_retry.py`, `test_revision_lifecycle_contract.py`,
`test_booking_values.py` und `test_accounting_list_scaling.py`.
**120 bestanden, 2844 Warnungen, 102.68 s, Exit 0.** Die vier gezielten Fälle
sind darin enthalten. Im ersten gezielten Lauf fehlte ein Pflichtargument der
Konten-Fixture, danach bestanden alle vier Fälle.

`node --test tests/js/*.test.cjs`: **241 bestanden**.
`python scripts/check_assets.py`: erfolgreich. Produktivlogik, Datenbankschema
und Assets erfordern für den abgeglichenen Umfang keine Änderung. Browser- und
PostgreSQL-Abnahme sowie realer Drive-Berichtslauf bleiben offen.
