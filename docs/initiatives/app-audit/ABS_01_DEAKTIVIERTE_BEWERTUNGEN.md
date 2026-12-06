# ABS-01: Deaktivierte Bewertungen A-047

## Vertrag vor Code (18.11.2026)

Aktueller Quellrest in get_monatsessen_statistics: Ratings sichtbarer vergangener
Events werden ohne allow_ratings gelesen. Nur diese Bewertungsmenge auf aktivierte
Events begrenzen. Alle davon abgeleiteten Restaurant-/Organisatoraggregate,
Bewertungsrekorde und Bewertungsannotation beim Trinkgeldrekord erhalten dieselbe
Auswahl. Andere Event-, Teilnahme-, Ess-/Finanz- und Küchenstatistiken unverändert.

Gespeicherte Ratings/Kommentare/optionale Kategorien bleiben erhalten und werden
nach Wiederaktivierung wieder einbezogen. Keine Löschung, Migration, neue Gewichtung,
Nullsterne, Identitäts-/Rechtepolitik oder allgemeiner Statistikumbau. Öffentliche
Hitlist filtert bereits, Event-API und Ratingtab besitzen bereits ihre Gates;
keine Modellhelper global verändern, die gespeicherte Ratings für andere Zwecke lesen.

Synthetisch gemischte aktive/deaktivierte Besuche desselben Restaurants und
alleiniges deaktiviertes Restaurant, alles deaktiviert, Wiederaktivierung, Jahr/
Organisator/Sichtbarkeit sowie tatsächliches Statistik-JSON prüfen. Finanz-/
Teilnahmebestand und gespeicherte Zeilen vor/nach Read vergleichen. Reale Browser-/
Geräte-/PostgreSQL-Abnahmen separat; keine Bestandsneuberechnung oder echten Daten.


## Umsetzung und Rot-Grün-Nachweis

Eine zusätzliche Join-/Flagbedingung in der internen Ratingabfrage, keine Änderung
der sichtbaren Event-/Teilnahme-/Finanzabfragen. Alle Ratingconsumer dieser
Statistik basieren bereits auf ratings_rows/ratings_by_event/restaurant_rating_vals
und erhalten dadurch denselben freigegebenen Bestand. Öffentliche Hitlist bereits
gefiltert; Rating-API und Ratingtab haben bereits aktive Freigabegates. Reine
Event-Modellhelper weiterhin unverändert, damit keine Historien-/Cleanupdaten
verloren gehen oder allgemeine Löschsemantik eingeführt wird.

Acht neue Service-/echte Routenprüfungen reproduzierten vor Codeänderung **6 Fehler,
2 bestanden, 334 Warnungen, 3.43 s**. Die sechs Fehler zeigen tatsächlich weiter
verwendete deaktivierte Bewertungen, nicht veränderte Sollregeln. Nach Korrektur
gezielte gemeinsame Gruppe **76 bestanden, 1488 Warnungen, 49.98 s**.

Gemischte Besuche desselben Restaurants mit optionalen Kategorien, eigenes nur
deaktiviertes Restaurant, alles deaktiviert, Organisator-/Jahresfilter und
Board-Sichtbarkeit geprüft. Echte Deaktivierungs-/Aktivierungsrouten: vollständiger
Statistikkontext nach Wiederaktivierung identisch mit Ausgangsstand. Kategorie-
Counts/Gewichtung, leere Bewertungskurven und Bewertung der finanziellen Rekorde
stimmen; sämtliche anderen Statistikfelder/Charts sowie Rating-/Teilnahmezeilen
bleiben erhalten. Echte Statistikantwort enthält korrekt gefiltertes Chart-JSON,
während Kostenkurven weiterhin alle drei Besuche enthalten. Rating-API/Detail und
öffentliche Liste behalten ihre Gates, Kommentare gelangen nicht nach aussen.
Read-only-Proben beobachten keine INSERT/UPDATE/DELETE bei Service-/GET-Lesewegen.


## Breite Regression und Grenzen

**277 bestanden, 4005 Warnungen, 121.17 s**: disabled_rating_statistics,
optional_rating_summary, rating_reminders, cleanup_undo, event_visibility,
optional_rating_forms, rating_eligibility, rating_input_preservation,
rating_return_target, chart_dialog_markup, cleanup_event_context,
primary_navigation, tabs_contract. Die vorherigen 76 Prüfungen überlappen;
nicht addieren. Ganze JS-Gruppe: **239 bestanden**.

Python über isolierten run_existing_tests.py-Bootstrap via runpy vor pytest,
`-q --disable-warnings --tb=short -p no:cacheprovider`; synthetisches SQLite,
kein dotenv/ausgehendes App-Netz. Kein aktueller vollständiger Gesamtsuitelauf.
Read-only Assetcheck erfolgreich. Keine Template-/CSS-/JS-/SW-Änderung, kein
Assetbuild/PWA-Bump; weiterhin **3.16.88 / pwa.3c0bf86b.js**. Keine Migration,
Bestandsneuberechnung oder neue Dependency. Reale Browser-/Geräte-/PostgreSQL-
abnahmen offen; keine Behauptung einer gemessenen Produktionsperformance.
