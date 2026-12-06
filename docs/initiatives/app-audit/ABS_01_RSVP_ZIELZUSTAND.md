# ABS-01: RSVP-Zielzustand A-138

## Vertrag vor Code (18.11.2026)

Aktive Selectformulare senden bereits teilnahme=true/false; Route ignoriert die
Wahl bisher und invertiert den Bestand. Genau einen expliziten Formwert true oder
false akzeptieren, andere/fehlende/mehrdeutige Werte mit 400 ohne Mutation ablehnen.
Native und bestehende AJAX-Erfolgsform erhalten, Fehler bei AJAX als JSON.

Neue oder abweichende Antwort setzt Ziel und responded_at; vorhandener Boolwert
mit fehlender Antwortzeit gilt beim ersten expliziten Submit als bestätigte Antwort.
Serielle Wiederholung derselben bereits bestätigten Antwort erhält Teilnahme,
Zeit, Tipps und abgeleitete Daten ohne erneuten Commit/GGL-/Auditaufruf. Eine spätere
bewusste andere Antwort bleibt möglich. Beim fachlichen Schreibfehler Rollback,
keine erfolgreiche Antwort; nach gespeichertem Fachzustand optionalen Audit wie
bisher behandeln, fehlendes Audit rechtfertigt keine erneute Teilnahmeänderung.
Audit nennt Zielzustand statt Toggle. Bestehende Event-/BillBro-Sperre, Sichtbarkeit,
UI-Beitrittsanzeige und native/AJAX-Rückkehr erhalten, keine neue Mitgliederpolitik.

Reale GGL-Ableitung bei Änderung und explizite BillBro-Anwesenheit/Schätzwerte
bewahren. Keine Bestandsneuberechnung, Migration, API-Fallback auf Toggle oder
automatische Wiederholung. Vorhandener Eventlock bleibt; PostgreSQL-Parallelität
und veraltete *abweichende* Requests sind keine neue Versions-/Exactly-once-Garantie.

Synthetische Erstzu-/absage, Wiederholungen, Änderungen, fehlende Zeit, ungültige
Werte, GGL-/Commit-/Auditfehler und Sichtbarkeits-/CSRF-/BillBro-/Rückkehrwege prüfen.


## Vorhandene Auditgrenze A-137 frisch zugeordnet

SecurityService.log_audit_event wurde in diesem Paket nicht umgeschrieben.
Die vorhandene U2-06-Isolierung des optionalen Audit-INSERTs über Savepoint wurde
mit den echten ORM-before_insert-/Flush-/Commitfehlerproben frisch geprüft.
Fachflushfehler und äusserer Commitfehler bleiben Fehler, keine stille Erfolgsmeldung;
ein bloss fehlender optionaler Auditdatensatz zerstört weder gespeicherten
Fachzustand noch weitere ORM-Abfragen. Bestehende transaktional verbindliche
Sicherheits-/Recovery-Audits bleiben unberührt. Keine Audit-Nachlieferung behaupten.
A-137 ist damit lokal neu abgeglichen, PostgreSQL-Savepoints weiterhin extern.


## Umsetzung und Nachweise

35 neue echte Routenfälle mit echten CSRF-Tokens: beide Zielwerte bei fehlender,
unbeantworteter, zu- und abgesagter Teilnahme; identische Wiederholung ohne DML,
Commit oder Refresh; anschliessende andere Wahl; Legacy-Bool ohne Antwortzeit;
14 native/AJAX-Fälle für fehlende/ungültige/mehrdeutige Formwerte. Zielzustand im
Audit, native Detail-/Dashboardrückkehr und Erfolgsmeldung erhalten. Login, CSRF,
Board-Sichtbarkeit und finanzielle Korrektursperre verhindern Mutation.

Fehlerproben: optionaler echter ORM-Audit-INSERT-Ausfall lässt Fachantwort erhalten;
simulierte Exception *nach* Fachcommit wird beim Replay nicht erneut ausgelöst,
weil kein neuer Fach-/Auditaufruf stattfindet. Fachcommit- und GGL-Fehler rollen
vollständig zurück. Fehlender Altclientwert erstellt keine Teilnahme. Der bestehende
reale GGL-Vertrag (explizite BillBro-Anwesenheit, Tipps, Rang-/Punkteableitung) wurde
auf ausdrückliche Zu-/Absage umgestellt und beidseitig um No-op-Replays mit kompletter
Bestandsgleichheit ergänzt. Keine Änderung des Punktealgorithmus.

Breite isolierte Gruppe: **288 bestanden, 5915 Warnungen, 110.99 s**. Auswahl:
rsvp_target_state, ggl_mutation_consistency, billbro_finalization_boundary,
audit_failure_boundary, event_visibility, cleanup_event_context, cleanup_scaling,
cleanup_undo, rsvp_reminder_selection, reminder_permissions, tabs_contract,
primary_navigation. Zuvor 100 gezielte Tests vor letzter Wiederholungsergänzung;
nicht addieren. Eine anfängliche breite Auswahl enthielt einen nicht existierenden
Dateinamen und führte keine Tests aus; die oben genannte tatsächlich vorhandene
Auswahl wurde danach vollständig erfolgreich ausgeführt.

Ganze JS-Gruppe: **239 bestanden**. Read-only `scripts/check_assets.py` erfolgreich.
Python mit isoliertem run_existing_tests.py-Bootstrap via runpy vor pytest,
`-q --disable-warnings --tb=short -p no:cacheprovider`; synthetisches SQLite,
kein dotenv oder ausgehendes App-Netz. Kein aktueller vollständiger Gesamtsuitelauf.

Keine UI-/CSS-/JS-/SW-Änderung und kein Assetbuild erforderlich; PWA bleibt
**3.16.88 / pwa.3c0bf86b.js**. Keine Migration oder Bestandsneuberechnung.
Die vorhandene Beitrittsanzeige wird nicht zur neu erfundenen Mitgliederpolitik;
Sichtbarkeit und bestehende BillBro-Gates bleiben unverändert. Reale Browser-/
Geräte- und PostgreSQL-Lock-/Savepointabnahme offen. Kein Schutzversprechen gegen
veraltete *abweichende* Requests, keine neue Versions-/Exactly-once-Garantie.
