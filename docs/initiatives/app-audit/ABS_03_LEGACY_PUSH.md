# ABS-03: Legacy-Push und BillBro-Ergebnis A-116/A-117

## Vertrag vor Code (11.11.2026)

NotifierService sendet an inaktive Abonnements und löscht bei jedem negativen
Transportergebnis die Zeile. Der sogenannte Mailfallback schreibt nur ins Log,
liefert aber True. BillBro-Start/-Reminder zeigen die gesamte Zielgruppe als
benachrichtigt, sobald wenigstens ein boolescher Versand erfolgreich ist.

Legacy-Senden an gemeinsamen aktiven Gerätesender/Lifecycle anbinden. Timeout,
503 und sonstige temporäre Fehler erhalten ID/Endpoint/Schlüssel/Aktivität;
bestätigtes 410 deaktiviert, löscht keine Zeile. Inaktive Geräte/Mitglieder nicht
ansprechen. Private _send_to_subscription bleibt kompatibler boolescher Wrapper,
besitzt keinen separaten pywebpush-Aufruf mehr. Vorhandenes 10-s-Zeitlimit dadurch
zentral erhalten. Kein Mailfallback, Logeintrag oder fehlendes Gerät als Erfolg.

Bestehende boolesche öffentliche Methoden für Aufrufer erhalten; zusätzliche
Detailresultate für BillBro-Formularrouten. Konkrete Geräteversuche/Annahmen/Fehler
und Personen mit mindestens einer Annahme anzeigen und auditieren. Kein
«gestartet/gesendet an alle» aus einem Teilresultat ableiten. Pushdaten kompatibel
im bisherigen Rootformat und in data samt registriertem BillBro-Tabziel liefern.

BillBro-Auswahl vor Transport gegen vorhandene tatsächliche Anwesenheit, aktives
Konto und Event-Audience prüfen; Reminder nur ohne Tipp, gleiche Personen nicht
mehrfach senden. Abgeschlossene/geschlossene Runden nicht mit Schätzaufforderung
erneut bewerben. Keine RSVP-/Finanzdaten oder Phasen mutieren. Routenrechte erhalten.
Registrierung/Widerruf A-118 bleibt der folgende separate Block.

Nur synthetische Daten und ersetzte Transportgrenze. Keine echten Nachrichten,
Keys, E-Mails, Produktion, Migration oder neue Retry-/Zustellgarantie.

## Umsetzung und Nachweis

Notifier-Service behält boolesche Einstiege für bestehende Aufrufer und ergänzt
Detailresultate. Generischer Versand prüft aktives Konto/Eventleserecht und nutzt
PushNotificationService._send_member_reminders; _send_to_subscription ist ein
aktivitätsgeprüfter Wrapper auf dessen Cleanup-Grenze, kein zweiter Webpush-Stack.
Der wirkungslose Fallback bestätigt nichts und verschickt keine Ersatzmail.
Payloaddaten bleiben am Root kompatibel und werden zusätzlich in data für den
aktuellen SW geliefert. BillBro nutzt registriertes Tabziel auch bei APPLICATION_ROOT.

BillBro-Details wählen tatsächliche anwesende aktive Audience-Mitglieder, Reminder
nur ohne Tipp; angegebene doppelte IDs werden dedupliziert. Geschlossene bzw.
finanziell abgeschlossene Runden liefern begründeten Skip, keine Einladung zum
Ändern. Formularroute zeigt exakte Annahmen/Fehler und auditiert tatsächliche
Benachrichtigten-/Gerätezahlen statt nur angefragter Teilnehmer. Keine fachliche
BillBro-/RSVP-/Finanzmutation. Accounting-/Testnotification-Caller bleiben boolesch.

Neue erste Grenzgruppe vor Änderung 14 fehlgeschlagen; nach Umstellung 14 bestanden
(867 Warnungen, 3.37 s). Nach Ergänzungen gemeinsame Auswahl **258 bestanden,
6152 Warnungen, 49.39 s, Exit 0**:
services/test_legacy_push_lifecycle (18 Fälle), services/test_reminder_batch_outcomes,
services/test_rsvp_reminder_selection, services/test_rating_reminders,
services/test_accounting_revisions, routes/test_billbro_finalization_boundary,
routes/test_billbro_amount_validation, routes/test_event_visibility,
routes/test_reminder_permissions, routes/test_cron_test_access.

Geprüft: Timeout/503/404 erhalten ID/Endpoint/Schlüssel/Aktivität, 410 deaktiviert
statt zu löschen, inaktive/fehlende Geräte oder Mitglieder ohne Transport, keine
Fallback-Erfolgsbehauptung, echte BillBro-POSTs mit gemischten Geräten und Audit,
Routenrechte/Audience/Anwesenheit, geschlossene Runden, Zielprefix und kompatible
Accounting-/boolesche Aufrufer. Der bisherige Legacy-Timeouttest wurde auf den
neuen gemeinsamen Adapter umgestellt: echtes Wrapper-/Cleanup-/Webpush-Verhalten,
Netz und VAPID-Grenzen mit Dummywerten/Mocks ersetzt; weiterhin timeout=10 bewiesen.

run_existing_tests.py als audit_bootstrap; pytest -q --disable-warnings --tb=short
-p no:cacheprovider, synthetisches SQLite. Kein dotenv/ausgehendes App-Netz,
keine echten Keys/E-Mails/Pushes, keine Migration oder Betriebs-/Geräteabnahme.
Kein Assetwechsel, PWA bleibt 3.16.66. Keine persistierte Retry-/Zustellgarantie.
Nächster bestätigter Rest A-118: Legacy-Registrierung löscht vor Neuanlage weiter
alle vorhandenen Geräte des Kontos. Separat durch gemeinsamen Endpoint-Upsert ersetzen.
