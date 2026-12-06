# ABS-01: GGL-Abgleich A-021/A-022/A-032

## Vertrag vor Umsetzung (11.11.2026)

A-021 ist bereits durch project_points, test_billbro_invoice_correction und
test_dashboard_ggl_rank gezielt abgedeckt: Exakttipp, Nullabweichung, halbe
Gleichstände, fehlende Schätzung/Abwesenheit, Rechnungseingabe und Vorschau.
A-032 hat vorhandene Belege in test_ggl_fractional_display und Dashboardtests:
berechneter Saisonrang statt Listenposition, halbe Punkte und Abstände erhalten.
Diese Belege frisch ausführen und zuordnen, keine neue Fachfunktion erfinden.

A-022 hat noch konkrete Lücken: reset_bill löscht points nicht; compute und
record_guess aktualisieren nur Einzelabweichungen; update_guess lässt die Ränge
der anderen stehen. record_guess berücksichtigt billbro_closed vor Finalisierung
nicht. Diese direkten Tippwege berechnen alle abgeleiteten Eventwerte zusammen
im bestehenden Commit neu, ohne Rechnung werden sie vollständig ungültig.
Rechnungsreset erhält Tipps/Ess-Typ/RSVP, löscht aber alle abgeleiteten Werte.
Geschlossene Runde sperrt auch die direkte Organisations-Tippeingabe; Öffnen ist
der vorhandene ausdrückliche Weg. Bestehende Abschluss-/Finanzkorrekturguards bleiben.

Keine Bestandsneuberechnung, keine Änderung historischer Mitgliedschaftspolitik
(A-040), keine Schema-/PWA-Änderung. Frische gezielte Erfolgs-/Fehler-/Wiederholungs-
und Abschlussregression mit synthetischen Daten; keine echte PostgreSQL-Abnahme.

## Ergänzter enger Mutationsumfang

RSVP vor Abschluss kann bei fehlendem explizitem Anwesenheitswert noch den
GGL-Teilnehmerkreis ändern. Auch dieser vorhandene Weg aktualisiert bei bestehender
Rechnung alle Ergebnisse im selben Commit. Explizite tatsächliche Anwesenheit
bleibt massgeblich; eine RSVP-Änderung überschreibt sie und den Tipp nicht.
Bereinigungsapply/-undo sperren bereits bei Rechnung, geschlossenem BillBro oder
vorhandenen Fachwerten; ihr geschützter Undo-Vertrag wird nicht verändert.
Anwesenheitsverwaltung und ausdrückliche Korrekturen rechnen bereits zusammen neu.

Refresh verwendet dieselbe pure project_points-Projektion wie Rechnung/Korrektur,
committet selbst nicht und verändert nur das angefragte Event. Der bestehende
calculate_event_points-Einstieg behält seinen bisherigen Commit. Kein laufender
Batch zur Reparatur historischer Punkte, keine Änderung der Saison-Mitgliederpolitik.

## Tatsächliche Prüfungen

Vor Fix: 5 reproduzierte Fehler, 6 bestehende Schutzfälle bestanden. Danach erste
gezielte GGL-/Exakttipp-/Gleichstandsauswahl: 31 bestanden, 1063 Warnungen, 11.27 s.
Erweiterte Auswahl aller test_billbro*.py unter routes/services plus neue GGL-Tests,
Dashboard, beide fractional-Dateien, Sichtbarkeit, private Erinnerungen, Bankimport,
Cleanup-Undo: **495 bestanden, 19858 Warnungen, 210.15 s, Exit 0**. Dieser Lauf
wurde vor der letzten RSVP-Ergänzung gestartet und ist kein Beleg genau dafür.

Frisch nach RSVP-Ergänzung: test_ggl_mutation_consistency (17 Fälle),
test_billbro_finalization_boundary, test_billbro_attendance und test_cleanup_undo:
**95 bestanden, 2337 Warnungen, 27.78 s, Exit 0**. Geprüft: Gesamtrangfolge nach
Tippänderung/-rücknahme, ungültiger/duplizierter Tipp ohne Mutation, geschlossene
Runde, Reset ohne Saison-/Rennen-Restpunkte, Wiederholung ohne Punktakkumulation,
fehlende Rechnung, Ereignisgrenze und Rollback ohne versteckten Refresh-Commit,
RSVP bei impliziter/ausdrücklicher Anwesenheit und unveränderte Finanzguards.

Alle Läufe über run_existing_tests.py als audit_bootstrap und pytest -q
--disable-warnings --tb=short -p no:cacheprovider im vorhandenen Testinterpreter.
Nur synthetische SQLite-Daten, kein dotenv/Netz, keine reale Datenbank/Produktion.
Keine Gesamtsuite-/PostgreSQL-/Geräteabnahme. A-040 (Historien-/Mitgliederbestand)
bleibt gesondert offen; diese Belege ändern seine Produktentscheidung nicht.

Nächster lokaler Schritt: A-028, Bereinigungszusage an nicht erster Queueposition.
