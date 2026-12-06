# Bestätigte Releaseentscheidungen vom 06.12.2026

Vom Benutzer ausdrücklich bestätigt:

- D-01: Pro Google-Adresse nur ein Mitgliedskonto zulassen.
- D-02 / A-114: Bisherige Reminder-Zeitfenster für diesen Release beibehalten.
  Keine zusätzliche Nachholfrist oder verspätete Remindertexte beauftragt.

D-02 ist damit fachlich für diesen Release entschieden; reale Scheduler-/
Zustellabnahmen bleiben davon getrennt. D-01 ist fachlich entschieden und in der Rekonstruktion technisch lokal umgesetzt
und geprüft; externe PostgreSQL-/Drive-Abnahmen bleiben offen. Bestehende doppelte
Zuordnungen nicht automatisch verändern oder löschen.

## Fehlender Ausgangsstand

Am 06.12.2026 endet der vorhandene Checkout auf
`1bda9a5` (codex/app-audit-implementation-plan). Der zuletzt in diesem Chat
lokal erstellte Stand `f66f064` ist nicht vorhanden. Auch `624e884`, die
ABS-08a/08b-Unterlagen und weitere vorausgehende Änderungen fehlen gegenüber
dem zuletzt dokumentierten Stand.

Geprüft: beide vorhandenen Gourmen-Checkouts, lokale unerreichbare Commits,
verfügbare Bundle-/Abnahmedateien sowie GitHub. GitHub enthält einen älteren
Übergabestand und kennt f66f064 nicht. Keine Sicherung des neueren Codes gefunden.

Nach erfolgloser Suche hat der Benutzer ausdrücklich die neue Rekonstruktion
nach eigenem fachlichem Ermessen beauftragt. Neue Branch recovery/app-audit-20261206
auf Basis 1bda9a5, ursprüngliche Branch unverändert. Neue Commit-IDs und frische
Nachweise verwenden; keine bytegleiche Wiederherstellung behaupten.
[Rekonstruktionsnachweis](RECOVERY_2026_12_06.md).

Dieses neue Dokument hält die Entscheide fest, ohne einen bestehenden Nachweis
als umgesetzt oder bestanden umzudeuten. Lokale Commits und synthetische Tests sind beauftragt. Kein Push, Merge, Deploy,
Produktionszugriff oder Versand.
