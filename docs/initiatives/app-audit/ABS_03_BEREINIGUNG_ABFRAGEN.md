# ABS-03: Bereinigungsabfragen A-030

## Vertrag vor Code (12.11.2026)

Aktuelle get_progress/list_open_cleanup_events fragen je Event Teilnahme/Bewertung
ab; Cleanup rendert beide Bestände nochmals. Globaler Contextprocessor berechnet
Fortschritt auf allen authentifizierten Templates, Consumer ist nur Dashboard.

get_cleanup_state lädt Kandidaten mit bisherigen Beitritts-/Sichtbarkeits-/Datums-
regeln, Teilnahmen und eigene Bewertungs-IDs gesammelt; leitet Fortschritt und
offene Liste mit unverändertem _is_completed ab. Reihenfolge bleibt jüngstes zuerst.
Cleanup rendern und ausgewählte Teilnahme/Bewertungsstatus aus demselben Zustand;
kein Request-/Prozesscache, damit Mutation oder neuer Request nichts Veraltetes
übernimmt. Bestehende get_progress/list_open-APIs bleiben Wrapper. Dashboard lädt
Fortschritt weiter; andere Contextprocessor-Aufrufe liefern nur den ungenutzten
Default, keine historische Auswertung. RSVP-/Bewertungs-/Undo-/Fokuswege erhalten.

1/21 sichtbare vergangene Events mit frischen Sessions: feste Zahl gebündelter
Abfragen statt Einzelqueries je Event. Bekannte Zustände Absage/fehlende Antwort/
Teilnahme/Ratings-off/Bewertung/BillBro-Anwesenheit, eigene versus fremde Bewertung,
Beitritt/Sichtbarkeit und Reihenfolge prüfen. Kein pauschales History-/Browser-/
PostgreSQL-/Latenzversprechen. Vollständiger Kandidatenbestand bleibt im Speicher;
dieses Paket begrenzt SQL-Wachstum und nicht benötigte globale Arbeit, keine neue
fachliche Historienfrist oder Löschung.

## Umsetzung und erste Nachweise

Vertrag umgesetzt. Cleanup verwendet denselben Zustand auch für aktuelle
Teilnahme/Bewertungsflags statt nochmals nachzuladen. Contextprocessor arbeitet
nur auf dashboard.index; bestehende get_progress/list_open-Wrapper bleiben frisch
und ungespeichert, Undo-Rückkehr nutzt weiterhin die aktuelle offene Queue.
Eine ältere Fehler-Rückkehrprobe injiziert die leere Queue nun am neuen gemeinsamen
State-Einstieg statt am ersetzten Renderer-Wrapper. Fachliche Erwartung unverändert.

Zwölf neue Fälle in test_cleanup_scaling: 1/21 Events und begrenzte SQL-/keine
DML-Proben, sieben Antwort-/Bewertungs-/Ratings-off-/effektive-Anwesenheitsfälle,
Beitritt/Boardfilter/fremde Bewertung, neuer Zustand nach Mutation und einmalige
Cleanup-/Dashboardberechnung ohne GGL-Auswertung. Erste gemeinsame Gruppe
**52 bestanden, 1149 Warnungen, 13.41 s, Exit 0**: cleanup_scaling,
cleanup_event_context, rating_input_preservation, cleanup_undo.

Separater kontrollierter Vorher/Nachher-Lauf mit alter Originalklasse aus git show
(HEAD vor A-030), denselben Seeds und frischen Kontexten bestätigte gleiche
Fortschrittswerte/offene IDs. Bei **1 Event: 8 → 4 SQL**, bei **21 Events: 88 → 4**
(altes Servicepaar → neuer gemeinsamer Rendererzustand). Neue separate Wrapper
können denselben Zustand jeweils neu laden; sie sind keine verdeckte Cache-API.
Unterschied zu älteren historischen 7/87-Zahlen ist die konkrete frische Fixture/
Session; keine übertragene Produktionsmessung.

Abschliessend **1421 bestanden, 22641 Warnungen, 444.35 s, Exit 0**: gesamte
Gruppe tests/routes plus test_cleanup_undo und test_ggl_fractional_display.
Dies ist eine breite aktuelle Routengruppe, keine vollständige Service-/
Migrations-/PostgreSQL-/Browser-Gesamtsuite. Assetcheck danach unverändert grün;
JS-Quellen seit dem aktuellen 197er-Lauf unverändert.
Keine Template-/Asset-/Schemaänderung; PWA bleibt 3.16.83. Frühere GGL-SQLzahlen
im A-104-Nachweis stammen vor dieser Entfernung globaler Bereinigungsarbeit.
Kein echter Versand/Provider-/Produktionszugriff, PostgreSQL/Browser bleiben offen.
