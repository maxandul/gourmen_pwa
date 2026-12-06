# ABS-03: Versandstatus und Transporttimeout A-112/A-115

## Vertrag vor Code (11.11.2026)

Alle drei Cron-Batches liefern bislang success=True, auch bei erfolglosem Sender
oder fehlgeschlagenen Geräten. Dadurch melden reguläre Cron-HTTP-Wege 200 und
run_all_reminders Exit 0. Der aktive webpush-Aufruf übergibt keinen Timeout;
installierte pywebpush-Signatur hat timeout=None. Keine produktive Wartezeit gemessen.

Bestehendes Sender-success bedeutet erfolgreiche Verarbeitung; Gerätestatus wird
separat sent/partial/failed/skipped. Batch-success bedeutet ohne Sender-/Gerätefehler,
processing_success unterscheidet abgeschlossenen Durchlauf von Verarbeitungsfehler.
Versuchs-/Annahme-/Fehlerzahlen und Teilresultate bleiben erhalten. Leere Zielgruppe,
fehlende aktive Geräte, deaktivierte Organisation oder Nicht-Montag sind begründete
Skips, keine Transportfehler. Org-Detailresultat zusätzlich zum booleschen kompatiblen
Einstieg, damit false wegen keiner Geräte nicht mit fehlgeschlagenem Versuch verwechselt
wird. Bei Gerätefehlern weitere Empfänger/Events verarbeiten.

Batchfehler müssen über bestehende CronService-/HTTP-500-/CLI-Exit-1-Wege sichtbar
werden. Keine automatische Wiederholung ergänzen; manuelle/äussere Wiederholung
kann erfolgreiche Empfänger erneut erreichen. A-111/A-114 separat offen. Keine
Zustellgarantie aus Transportannahme und keine persistierte Versandhistorie erfinden.

Explizit zehn Sekunden Requests-Transporttimeout je webpush-Aufruf übergeben.
Kein neues ENV-Feld, keine echten VAPID-Keys oder HTTP-Aufrufe im Test. Zeitlimit
ist Connect-/Read-Timeout der Bibliothek, kein hartes Gesamtjob-/DNS-Zeitbudget.
Originaler run_all_reminders wird nur mit ersetzter App-Factory auf der synthetischen
Test-App ausgeführt; keine normale App starten oder Bestands-Token bereinigen.

## Umsetzung und tatsächlicher Nachweis

Gemeinsamer Gerätesender liefert Verarbeitung-success und konkreten status;
Zähler behalten Annahmen, Versuche, Fehler und Personen mit erfolgreichem Versuch.
Ratingversand nutzt nun denselben Gerätekern; F8-Auswahl/Linkrechte unverändert.
Org-Resultat existiert zusätzlich zum alten booleschen Einstieg. Drei Cron-Batches
aggregieren Detailreports: success=False bei Sender-/Gerätefehlern, processing_success
bleibt bei reinem Gerätefehler True. status trennt sent/partial/failed/skipped.
Null-Empfänger/Nicht-Montag/keine Geräte bleiben erfolgreiche Skips. Teilreports und
bereits gezählte Annahmen bleiben bei Batchfehlern erhalten, Fehler nicht als Versand
verschleiern. Bestehende CronService-/HTTP-/CLI-Auswertung erreicht damit 500/Exit 1.
Kein Scheduler, Retry oder Empfänger wird durch den Patch tatsächlich aufgerufen.

Aktiver und alter Notifier-webpush-Aufruf erhalten denselben expliziten Wert
PUSH_TIMEOUT_SECONDS=10. Der alte Notifier hat dadurch noch keine korrigierte
Subscription-/Fallback-Logik: A-116/A-117 bleiben als nächste aktive Reste offen.
Keine gleichartige Timeout-Lücke in diesem alten Aufruf stehen lassen.

Vor Fix neun HTTP-Vertragsfälle fehlgeschlagen (feste Uhr in Auswahl, Eventmodell
und Ratingberechtigung). Erster gemeinsamer Nachlauf **56 bestanden, 2635 Warnungen,
9.13 s, Exit 0**. Nach Ergänzungen gemeinsame Auswahl **289 bestanden, 6652 Warnungen,
65.85 s, Exit 0**:
services/test_reminder_batch_outcomes, services/test_rsvp_reminder_selection,
services/test_rating_reminders, routes/test_reminder_permissions,
routes/test_cron_test_access, routes/test_rating_eligibility,
routes/test_billbro_amount_validation, routes/test_ggl_mutation_consistency,
services/test_cleanup_undo, routes/test_cleanup_event_context,
services/test_billbro_attendance, routes/test_billbro_finalization_boundary.

Nach zusätzlichem Timeout am Legacy-Aufruf frische Grenzgruppe
services/test_reminder_batch_outcomes: **17 bestanden, 1181 Warnungen, 3.20 s, Exit 0**.
Diese Fälle führen echte Batch-/Cron-HTTP-Wege und originalen run_all_reminders
auf der ersetzten synthetischen App aus. Total-/Teilfehler, Queryfehler, keine Geräte,
leere Zielgruppe/Nicht-Montag, Exit 0/1, endlicher Timeout an beiden pywebpush-Grenzen
und Fortsetzung nach Timeout belegt. Bestehender Ratingtest wurde bewusst auf den
neuen Batchvertrag aktualisiert: processing_success True, success False bei Gerätefehler.

Isolierter run_existing_tests.py-Bootstrap, pytest -q --disable-warnings --tb=short
-p no:cacheprovider, synthetisches SQLite. VAPID-/Netzgrenzen durch Dummywerte/Mocks
ersetzt; keine echten Keys beschafft und keine Nachricht versandt. CLI-Tokenbereinigung
betraf ausschliesslich die in-memory Testdatenbank. Keine echte Scheduler-/Monitoring-/
Zustell-/PostgreSQL-/Geräteabnahme. Kein neues ENV/Schema/Asset, PWA bleibt 3.16.66.
A-111 Wiederholungs-/A-114 Nachholpolitik bleiben offen; ein äusserer/manueller Retry
kann bereits erfolgreiche Geräte nochmals erreichen. Kein Exactly-once behauptet.
