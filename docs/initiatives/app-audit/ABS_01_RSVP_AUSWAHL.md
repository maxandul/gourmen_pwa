# ABS-01: RSVP-Empfängerauswahl A-044

## Vertrag vor Code (11.11.2026)

Aktuelle Versandquery zählt jede Teilnahmezeile als Antwort. Statistik zählt
auch inaktive/audiencefremde Zeilen im Zähler. Organisationsreminder behauptet
vor dem Mitgliederaufruf bereits erfolgte Zustellung. Wochenerinnerung verwendet
keine gemeinsame Audience-Auswahl. Direkte BillBro-Angaben überschreiben bzw.
löschen responded_at trotz dokumentierter Trennung von Antwort und Anwesenheit.

Antwort für Reminder/Statistik bedeutet ausdrückliches teilnahme=True/False mit
vorhandenem responded_at. Keine Zeile, NULL-Antwort oder fehlende Antwortzeit
bleiben offen; Anwesenheits-/Schätzungsaktionen erzeugen keine RSVP-Antwort und
ändern deren Zeitstempel nicht. Keine Bestandswerte oder historischen Antworten
erfinden. Dashboard-/Bereinigungsauswahl folgt derselben Antwortprüfung.

Gemeinsamer lesender Snapshot nur aktiver berechtigter Eventmitglieder;
Zusage/Absage/offen partitionieren denselben Nenner. RSVP-Reminder an offene
Personen, Wochenreminder an ausdrücklich Zugesagte, unabhängig von tatsächlicher
späterer Anwesenheit. Nur aktive Gerätesubscriptions; Orgreminder nur aktives Konto.
Transportannahme ist keine Geräte-Zustellgarantie. Fehlgeschlagene Geräteversuche
und fehlende Subscriptions unterscheiden, keine erfundene Empfangsbehauptung.
Bestehende Verarbeitung-success-Semantik zunächst erhalten; Cron-Gesamtstatus und
persistente Wiederholungssicherheit sind A-112/A-111, kein stilles Exactly-once.

Tests ersetzen den Transport vollständig. Echte Routen/Statistik/Cron, Board-/All-
Audience, inaktive Konten/Geräte, unbeantwortete Zeilen, ausdrückliche Absagen,
Schätzung trotz unbekanntem RSVP, Wiederholung und Fehler mit synthetischen Daten.
Keine echten Nachrichten/externen Zugriffe, keine Migration oder Veröffentlichung.

## Umsetzung und Nachweis

EventRsvpService liest einen gemeinsamen audience-/aktivitätsgeprüften Snapshot
per Member/Participation-Outerjoin. Antwortprüfung verlangt expliziten Boolwert
und Antwortzeit. Statistiknenner und akzeptiert/abgesagt/offen partitionieren genau
denselben Bestand. Dashboard-/Bereinigungsaufforderung nutzt denselben Prädikatskern.
BillBro compute/record_guess/update_guess verändern die ursprüngliche Antwortzeit
nicht mehr. R13-Anwesenheit und bestehende Abschlussguards erhalten.

Offene Personen und ausdrücklich Zugesagte verwenden denselben Gerätesender mit
sent_count, total_subscriptions, failed_count und sent_members_count. Ein Gerät-
fehler stoppt weitere Versuche nicht. Die Formularroute verwendet die konkrete
Nachricht mit Warnstatus bei Fehlern; keine Behauptung fehlender Subscriptions bei
vorhandenen, fehlgeschlagenen Geräten. API-success bleibt zunächst Verarbeitungs-
status, keine Zustellungsgarantie. Orgmeldung behauptet keine bereits erfolgte
Mitgliederzustellung und zählt nur berechtigte offene Antworten.

Vor Fix **12 Fehler / 1 bestanden** in den ersten neuen Prüfungen. Nach Fix und
Erweiterung **193 bestanden, 5190 Warnungen, 45.95 s, Exit 0**:
services/test_rsvp_reminder_selection.py (19 Fälle), routes/test_reminder_permissions,
services/test_rating_reminders, routes/test_rating_input_preservation,
services/test_cleanup_undo, routes/test_cleanup_event_context,
services/test_billbro_attendance, routes/test_ggl_mutation_consistency,
routes/test_billbro_finalization_boundary.

Alle Transportaufrufe in den neuen Fällen vollständig ersetzt; echte Auswahl und
Routen/Cron-Aufrufer laufen in synthetischem SQLite. run_existing_tests.py als
audit_bootstrap, pytest -q --disable-warnings --tb=short -p no:cacheprovider.
Kein dotenv/ausgehendes App-Netz, kein echter Versand oder DB-Migrationslauf.
Keine PostgreSQL-/Geräte-/Zustell-/Schedulerabnahme. Kein Schema-/Assetwechsel,
PWA bleibt 3.16.66 / pwa.5295a0c7.js.

Nächster belegter Rest: A-112/A-115. Cron-Batches melden auch nach Geräte-/
Senderfehlern success=True; webpush erhält weiterhin keinen endlichen Timeout.
Ergebnisstatus bis HTTP/Prozess erhalten, absichtliche Null-Empfänger-Laeufe nicht
als Fehler werten und keine automatische Wiederholung/Deduplication erfinden.
