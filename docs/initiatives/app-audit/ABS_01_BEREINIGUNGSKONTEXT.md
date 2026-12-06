# ABS-01: Bereinigungskontext A-028

## Vertrag vor Umsetzung (11.11.2026)

Zwei aktuelle Routentests reproduzieren den alten Befund: Zusage an Position 1/2
verliert den Eventbezug und springt zum ersten offenen Anlass. Bestehende Queue,
Ratingfehler-Eingabeerhalt und geschützter Teilnahme-Undo sind bereits vorhanden.

Nach erfolgreicher Zu-/Absage die Event-ID im internen Rückkehrziel erhalten.
GET löst sie ausschliesslich innerhalb der bereits sichtbarkeits-/beitrittsgeprüften
offenen Queue auf. Keine direkte DB-Abfrage anhand eines Queryparameters und kein
zusätzliches Leserecht. Bei geschlossenem/fehlendem/ungültigem Ziel bestehende
indexbasierte Navigation als Fallback verwenden. Ratingfehler behalten Vorrang
für ihr gebundenes Event. Vorhandene Zurück-/Weiter-Links und Undo erhalten;
keine neue Queuepolitik, nach Abschluss bleibt der bisherige erste offene Anlass.
Keine Template-/JS-/CSS-/Schemaänderung oder allgemeine Performanceumstellung.

## Umsetzung und tatsächlicher Nachweis

cleanup_rsvp führt event_id im internen Redirect mit. _render_cleanup bevorzugt
Ratingfehler-Event, dann die angefragte Event-ID innerhalb open_events, sonst den
bisher begrenzten i-Wert. Kein Laden eines fremden/geschlossenen Events; Sichtbarkeit,
Bewertungsrecht und Undo-Fingerprint unverändert. Nach Abschluss/Absage fällt das
entfernte Queueziel wie bisher auf den ersten offenen Anlass zurück. Keine Aussage
über echte Browserfokus-/Scrollabnahme; nur HTTP-/Formular-/Renderkontext belegt.

Vor Umsetzung **2 Fehler / 5 bestanden** in neuen Routentests. Danach gemeinsam
**108 bestanden, 2544 Warnungen, 24.84 s, Exit 0**: test_cleanup_event_context
(7 neue Fälle), test_cleanup_undo, test_rating_input_preservation,
test_rating_return_target, test_event_visibility, test_ggl_mutation_consistency.
Geprüft: Zusage an zweiter/dritter Position, passende Bewertung, gebundener Fehler
und Retry, erfolgreich gespeicherte Bewertung, Abschlussfallback, ungültige ID,
Sichtbarkeit, Zurück/Weiter, Absage und Undo. Bestehende Rechte-/GGL-Schutzfälle grün.

run_existing_tests.py als audit_bootstrap; pytest -q --disable-warnings --tb=short
-p no:cacheprovider im vorhandenen Testinterpreter. Nur synthetisches SQLite,
dotenv/Netz gesperrt. Keine Gesamtsuite-/Geräte-/PostgreSQL-/Produktionsabnahme.
PWA unverändert 3.16.65, keine Template-/Asset-/Schemaänderung.

Damit fünf Register-IDs in drei begrenzten Blöcken neu abgeglichen: A-001/A-022/
A-028 gezielt korrigiert, A-021/A-032 durch frische vorhandene Belege zugeordnet.
ABS-01 insgesamt bleibt offen. Nächste lokale Gruppe: Eventpflege A-027/A-038
(leerbare optionale Felder und keine unbemerkte Zeitverschiebung beim Bearbeiten).
A-039 Eingabevalidierung folgt nach Abgleich gemeinsamer Erstellen-/Bearbeitenfelder.
