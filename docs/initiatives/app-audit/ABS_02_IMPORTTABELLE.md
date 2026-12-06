# ABS-02: Schmale Importtabelle A-123

## Vertrag und Umsetzung (12.11.2026)

Aktueller Consumer bestätigt: Importhistorie in accounting/index hatte eine
unbegrenzte fixierte Dateispalte mit nowrap-Link. Nur dort Sticky entfernen und
die bestehende accounting-budget-table wiederverwenden: erste Zelle begrenzt auf
min(9.5rem, 40vw), Umbruch, andere Spalten einzeilig und horizontal scrollbar.
Neuer kleiner Linkmodifier data-table__link--wrap erlaubt Umbruch auch innerhalb
langer Wörter; min-width: 0 am Flexlabel lässt Platz für das erhaltene Chevron.
Kein Abschneiden, Ellipsis oder alleiniger Tooltip als Zugang zum ganzen Namen.
Andere Journal-/Beleg-/Budgettabellen und Rechte/Importdaten bleiben erhalten.

Component Registry ergänzt. Assetbuild auf PWA **3.16.78 / pwa.814937fd.js**,
CSS **main-v2.6a9c8009.css / components.d5a8c2d5.css**, Offline dcf9dbf1.
Altdateien erhalten; keine Migration oder reale Importdatei.

## Nachweis und Grenzen

Vier neue echte Seitenproben mit synthetischen Daten: 247 Zeichen ohne
Umbruchstellen, Name mit Abständen/Umlauten, HTML-/Attributsonderzeichen sowie
leere Historie. Vollständiger sichtbarer/zugänglicher Name, escaped Text, echte
Review-/POST-Löschziele mit CSRF-Feld, Zähler und unverändertes Sticky im gefüllten
Journal. Die ersten Läufe deckten zwei falsche Testannahmen auf (URL-Schema und
nicht gerenderte leere Journaltabelle); Fixtures/Erwartungen korrigiert.
Keine behauptete Rot-Grün-Geometrieprobe.

Gemeinsame isolierte Gruppe: import_history, booking_values, bank_import,
tabs_contract und tests/scripts. Gesamte JavaScript-Gruppe: **157 bestanden**.
Assetcheck Exit 0. **169 Python-Prüfungen bestanden, 1211 Warnungen, 30.37 s, Exit 0**.

Reale 320px-/Zoom-/Theme-/Touch-/Tastatur-Scrollabnahme bleibt ABS-06; diese
Quell-/Seitenproben messen keine Browsergeometrie. Kein normaler Appstart,
Produktionszugriff, Versand, Push/Merge/Deploy oder PostgreSQL-Nachweis.
