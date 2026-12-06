# A-111/A-114 – Cron-Wiederholung und bestehende Zeitfenster

Lokale Umsetzung vom 19.11.2026 auf Basis `751e4ae`.

## A-111 – Schutz vor doppelten Reminder-Versuchen

Die drei geplanten Reminder-Läufe speichern je Event, Reminderart, Mitglied
und Push-Subscription eine Reservation vor dem Transport. Der eindeutige
Schlüssel und das bedingte Upsert sorgen dafür, dass ein überlappender Lauf
keinen zweiten Transportaufruf für dieselbe Reservation startet. Organizer-,
Teilnahme-, Wochen- und Bewertungsreminder sind unterschiedliche Arten.
Eine Datumsänderung am selben Event erzeugt keinen neuen Schlüssel. Bewusst
manuell ausgelöste Reminder behalten ihren eigenen Ablauf.

- Als angenommen gespeicherte Geräte werden übersprungen. Bestätigte Meldungen
  zu ungültigen Endpoints (404/410) werden ebenfalls übersprungen. Der bisherige
  Cleanup deaktiviert weiterhin nur bei 410.
- Ein erneuter Lauf im Zeitfenster kann eindeutige HTTP-Ablehnungen (andere
  4xx ausser 408) erneut versuchen. Die berechtigten Empfänger werden bei
  jedem Lauf aus dem aktuellen Event- und Gerätestand bestimmt.
- Kein Status, Timeout, 5xx und nach Transport fehlgeschlagene Speicherung
  können einen unbestätigten Ausgang hinterlassen. Stille automatische
  Wiederholung unterbleibt in diesen Fällen ebenso wie bei einer nach einem
  Prozessabbruch stehen gebliebenen Reservation. HTTP und CLI geben solche
  Fälle im aktiven Batch als Fehler mit der Anzahl unbestätigter Geräte weiter.
  Der persistierte Status bleibt auch nach Ablauf des Zeitfensters verfügbar.
- Die Zähler für Geräteversuche und Transportannahmen beziehen sich auf den
  aktuellen Lauf. Übersprungene und unbestätigte Geräte sind separat zählbar.
  Transportannahme ist kein Zustellnachweis.

Die separate Alembic-Migration `d1ea2be` legt die Tabelle ohne Backfill an.
Beim ersten Betrieb mit der neuen Version gilt der Schutz für anschliessend
reservierte Aufträge. Downgrade entfernt das Register samt gespeicherten
Ergebnissen. Migration und Produktivbetrieb sind getrennte Freigaben.

## A-114 – Nachholregeln offen

Synthetische Prüfungen eines verpassten Laufs am Folgetag bestätigen das
Verhalten für alle drei bestehenden Zeitfenster. Der Lauf wählt das Event
nicht mehr aus, selbst wenn keine Reservation existiert. Ausstehend ist die
fachliche Festlegung, wie lange je Reminder nachgesendet werden soll und wie
die Formulierungen bei Verspätung lauten. Bis dahin gelten die vorhandenen
UTC-Zeitfenster. Der Wiederholungsschutz dient als Grundlage für ein
späteres Nachholfenster.

## Lokale Prüfung

159 Python-Prüfungen über Cron-HTTP/CLI, RSVP, Rating, Legacy-Push,
Mehrgeräte-Registrierung, Versandresultate und Migration. Danach 12 gezielte
Prüfungen inklusive der Variante eines tatsächlich ausgelassenen Laufs.
Die Parallelprobe verwendet zwei getrennte SQLite-Verbindungen auf einer
isolierten Testdatei und überlappt die Läufe während des simulierten
Transports. 247 JavaScript-Prüfungen und Assetcheck bestanden.

Der SQLite-Test prüft die Buchung einer Reservation, den Parallelfall,
serielle Wiederholung, Teilfehler und unbestätigte Ausgänge. Reale
PostgreSQL-Nebenläufigkeit, echte Zustellung und produktive Migration
stehen separat aus.

## Entscheid 06.12.2026

A-114/D-02 für diesen Release entschieden: bisherige Reminder-Zeitfenster
beibehalten, kein Nachholen und keine verspäteten Texte ergänzen. Die bisherigen
technischen Zeitfensterproben bleiben erhalten. Reale Scheduler-/Zustellabnahme
und PostgreSQL-Reservation bleiben separat offen. [Rekonstruktion](RECOVERY_2026_12_06.md).
