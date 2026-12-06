# ABS-01: aktive BillBro-Altwege (A-001)

Stand 11.11.2026. Bestehende lokale Branchkette, keine Veröffentlichung.

## Befund und begrenzter Vertrag

Beide registrierten GET-Einstiege rendern fehlende Vorlagen. Heutige interne
Seiten verwenden events.detail?tab=billbro; alte record_guess-Erfolgs-/Fehlerpfade,
share_whatsapp ohne Rechnung und toggle_status-Ablehnung verwenden noch die Aliase.
Die Endpunkte bleiben erhalten, mit unveränderten Login-, Event-Sichtbarkeits-,
Teilnahme-/Organisationsprüfungen. Berechtigte Aufrufe leiten zum bestehenden
Event-Tab weiter. Ohne gültige event_id bleibt der Index-Rückweg zur Eventliste.
Fremde tab-/next-Parameter ersetzen das feste interne Ziel nicht.

Im direkt benachbarten registrierten export_pdf-Platzhalter war zusätzlich ein
url_for auf das entfernte billbro.results konkret belegt. Derselbe kompatible
Rückweg ersetzt ihn; der Hinweis «PDF-Export noch nicht implementiert» bleibt.
Kein PDF-Erfolg behauptet, keine neue Exportfunktion und keine Datenkorrektur.
Überflüssige Abfragen vor dem Redirect entfernt; keine fehlenden Templates neu
aufgebaut. Keine Template-/CSS-/JS-Änderung, daher PWA unverändert 3.16.65.

## Tatsächlicher Nachweis

Isolierter run_existing_tests.py-Bootstrap, synthetische SQLite-Daten, dotenv und
Netz gesperrt. Neue Datei tests/routes/test_billbro_legacy_entrypoints.py:
23 Tests bestanden. Echte registrierte GETs/Redirectketten und POST-Rückkehrketten;
Organisation ohne Teilnahme, Admin, Teilnehmer, unbeteiligtes Mitglied/Vorstand,
fehlende/ungültige Query-ID, unbekanntes/geschütztes Event, Loginpflicht,
fester Tab trotz fremder Query, keine Änderungen an Angaben/Finanzdaten/Audit.

Gemeinsame Auswahl: neue Altwegetests sowie test_event_visibility,
test_billbro_amount_validation, test_billbro_finalization_boundary,
test_billbro_shares, test_billbro_invoice_correction, test_dashboard_ggl_rank,
test_ggl_fractional_display. **182 bestanden, 3231 Warnungen, 41.30 s, Exit 0**.
pytest -q --disable-warnings --tb=short -p no:cacheprovider im vorhandenen
Testinterpreter; keine normale App gestartet, keine echte DB migriert.

A-001 lokal gezielt behoben; keine Gesamtabnahme aus diesem Teilbeleg ableiten.
Reale Browser-/Geräte-, PostgreSQL- und Betriebsabnahmen bleiben offen.
Nächster begrenzter ABS-01-Abgleich: vorhandene GGL-Belege A-021/A-032 zuordnen,
A-022 gegen aktuelle Mutationswege prüfen. A-040-Mitgliederpolitik nicht erfinden.
