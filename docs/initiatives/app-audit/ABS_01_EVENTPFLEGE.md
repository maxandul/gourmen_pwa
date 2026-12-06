# ABS-01: Eventpflege A-027/A-038/A-039

## Vertrag vor Code (11.11.2026)

Aktuell bestätigt: edit überspringt leere optionale Werte, behält veraltete
Places-Daten und überschreibt einen DateTime-Termin mit einem DateField.
create konvertiert ungeprüfte verborgene Places-Zahlen/JSON direkt; edit
ersetzt fehlerhafte Werte still durch None. Beide Formulare besitzen dieselben
Ortsfelder. Der ohnehin anschliessende A-039-Abgleich gehört deshalb in diesen
zusammenhängenden Block, keine allgemeine Formular-/Templateumschreibung.

Explizit leere Restaurant-/Küche-/Website-/Notizwerte speichern als None.
Restaurant entfernen löst auch die zusammengehörigen Places-Daten; manuell
geänderter Name darf nicht die unveränderte alte Places-Identität behalten.
Erneut ausgewählter Ort und unveränderte bestehende Ortsdaten bleiben erhalten.
Die sichtbare Website ist massgeblich; explizites Entfernen darf keinen versteckten
Google-Website-Fallback wieder sichtbar machen. Kein Places-Netzaufruf beim POST.

Gemeinsame Form-/Parsegrenze für beide Wege vor ORM-Mutation: modelkonforme
Textlängen, endliche Koordinaten in -90..90/-180..180 (beide oder keine), Preislevel
0..4 als Integer, Kategorien als JSON-Liste von Texten, HTTP(S)-Links mit Host.
Teilweise gewählte Places-Identität verlangt ID und Namen. Ohne Ortsauswahl sind
manuelle Angaben zulässig. Leere/ungültige Rohwerte samt Namen/Notizen im Fehlerfall
behalten; gemeinsame sichtbare Fehler für verborgene Felder, keine stillen Defaults.
Gespeicherte JSON-Kategorien auf GET korrekt serialisieren, damit unverändertes
Bearbeiten die Liste nicht in Python-Repr oder None umwandelt.

Bearbeiten kombiniert den ausgewählten Tag mit der bisherigen Uhrzeit inklusive
Mikrosekunden. Erstellung behält 23:59:59, Kalender behält seine eigene 18–23-Uhr-
Darstellung. Keine neue Zeitzonen-/Tagespolitik oder Bestandskorrektur. Reine
Textänderung ohne Kalenderbezug darf weder zeitliche Einordnung noch Sequenz ändern;
kalenderrelevante Orts-/Datumsänderung bumpen die bestehende Sequenz genau einmal.

Rechte/Organisations-/Finanzdaten unverändert. Synthetische echte Routenregression
für Leeren, manuelle Änderung, echten Formularroundtrip, Datenfehler/Retry,
Tages-/Sommerzeitwechsel und Commitrollback. Reale Browser-/Google-/Geräteabnahme
bleibt offen. Neue Templatefehleranzeige über vorhandene Klassen; PWA bump/build.

## Umsetzung und Nachweis

EventLocationForm besitzt gemeinsame Orts-/Notizfelder für beide EventForm-Klassen;
EventLocationService prüft rein und liefert Werte/Fehler vor jeglicher ORM-Mutation.
Routen übernehmen nur den validierten Snapshot. Ein bestehender Google-only-
Websitelink wird auf GET sichtbar vorbefüllt und bleibt bis zur ausdrücklichen
Entfernung erhalten. Kategorien als JSON vorbefüllen; keine stillen None-Ersatzwerte.

Gemeinsames Fehlerpartial mit bestehenden form-field-Klassen und role=alert.
Die beiden aktiven Inline-Places-Controller ersetzen auch fehlende neue Details
mit leeren Werten, damit kein alter Adress-/Websiterest im Formular bleibt.
Preisniveau 0 und Koordinaten 0 bleiben erhalten; Hausnummer aus street_number,
Strasse aus route. Keine weitere Autocomplete-/Templatekonsolidierung vorgenommen.

Vor Umsetzung 9 reproduzierte Fehler / 2 bestandene Fälle in den Edit-Routentests.
Danach 90 gemeinsame Python-Prüfungen (1725 Warnungen, 28.38 s, Exit 0):
test_event_location_validation, test_event_location_edit, test_organizer_change_history,
test_event_visibility, test_calendar_feed (services), test_calendar_feed_http.
Nach letzter Google-only-Website-Ergänzung test_event_location_edit erneut ausgeführt;
genaues Ergebnis siehe folgende Ergänzung. Breiter Routenlauf zusätzlich gestartet.

Alle 117 JS-Prüfungen bestanden (darunter sechs neue Ausführungsproben der echten
Inline-Controller für beide Templates). Neuer Assetbuild mit --version 3.16.66 und
anschliessender read-only check_assets.py erfolgreich, Exit 0. PWA **3.16.66 /
pwa.5295a0c7.js**, alte Hashdateien erhalten, CSS unverändert. Keine Migration.

Testinterpreter /workspace/scratch/e59ce96a375b/test-venv/bin/python, isolierter
run_existing_tests.py-Bootstrap und pytest -q --disable-warnings --tb=short
-p no:cacheprovider; synthetisches SQLite, dotenv/Netz gesperrt. Keine echte
Google-/PostgreSQL-/Browser-/Geräte-/Darstellungsabnahme. Sommerzeitdaten testen
nur Erhalt bestehender naiver Zeitanteile; kein neuer DST-/Zeitzonenvertrag.

A-027/A-038/A-039 lokal gezielt korrigiert. Nächster bestätigter lokaler Rest A-034:
Jahresplanung vergleicht DateTime mit Date und dupliziert Monatsessen bei Wiederholung.

Letzte Website-Anschlussprüfung: **12 bestanden, 198 Warnungen, 4.41 s, Exit 0**.

## Breite Anschlussprüfung

Alle tests/routes plus services/test_calendar_feed.py und
services/test_event_deletion_atomicity.py: **1220 bestanden, 19365 Warnungen,
435.66 s, Exit 0**. Gestartet auf Eventpflege-Stand 42bbe0a vor den nachfolgenden
A-034-Routenänderungen; kein Beleg für die spätere Jahresplanung daraus abgeleitet.
Nach deren Abschluss gemeinsame aktuelle Event-/Planungs-/Kalenderauswahl:
**99 bestanden, 2026 Warnungen, 30.48 s, Exit 0** (genaue Auswahl im
[Planungsnachweis](ABS_01_JAHRESPLANUNG.md)).

## Anschluss A-125 (12.11.2026)

Der damalige Test behandelte geänderte Notizen noch als kalenderfremden Text.
Da Notizen in DESCRIPTION ausgegeben werden, ersetzt ABS_03_KALENDERVERTRAG.md
diese historische Annahme: Text-/Datumsänderung erhält die Uhrzeit und erhöht
die Sequenz einmal, auch bei ausschliesslicher Notizänderung. Küche/Website
ausserhalb des Kalenderinhalts bleiben ohne Sequenzbump.
