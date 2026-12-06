# ABS-02: Formularlabels A-017

## Vertrag vor Code (11.11.2026)

Event-Erstellen/Bearbeiten: WTForms-Labels müssen die tatsächlich gerenderten
Select-IDs event-typ-select/event-audience-select adressieren, IDs und vorhandene
JS-Consumer erhalten. Merch-Consumer über registrierte GETs bestätigt: /member/merch,
/member/merch/order und /member/merch/order/<id>/edit rendern die drei alten Vorlagen
weiterhin. Kein deaktivierter Weg wird neu aktiviert.

Farbe/Grösse/Anzahl erhalten eindeutige IDs mit Artikel und Zeilenindex samt for am
sichtbaren Label, in allen drei Servertemplates und den drei dynamischen Renderwegen.
Name-/Listen-/POST-/Preis-/Auswahlvertrag unverändert. Native Grösse-Beschriftung in
Schweizer Schreibweise. Zeilenindex nach Entfernung aus maximalem vorhandenen Index
ableiten, nicht aus Anzahl; keine ID-Dopplung bei Lücken. Keine neue Feldkomponente,
Formular-/CSS-Neugestaltung oder Änderung der historischen Bestell-/Preisdaten.

Echte synthetische GET-/Fehlersubmitantworten und Original-JS-Renderer mit mehreren
Artikeln/Zeilen prüfen. Bestehende Edit-/Katalog-/Eventregression plus Assets/PWA.
Label-Klick und Screenreader in realem Browser bleiben externe Abnahme.

## Umsetzung und tatsächlicher Nachweis

Eventlabels überschreiben for ausdrücklich mit der vorhandenen Select-ID; die
Selects/JS-IDs selbst bleiben erhalten. Alle drei aktiven Merch-Servertemplates
und deren dynamische Renderer verwenden merch-<Feld>-<Artikel-ID>-<Zeilenindex>.
Vorgefüllte Editzeilen und leere Standardzeile getrennt berücksichtigt. Neue Indizes
werden aus maximalem noch vorhandenem Zeilenindex abgeleitet. Namen/Listen-/Preis-
und Auswahlvertrag unverändert; bestehende Katalog-/Editregression grün.
Kein Merchweg wieder aktiviert, registrierte Consumer vorher konkret bestätigt.

Sieben neue echte Routenfälle: Event-Erstellen/Bearbeiten jeweils GET und explizit
ungültiger Datumsubmit, drei Merch-GETs mit vorhandenem Katalog/Altbestellung.
Auf dem alten Quelltext scheiterten alle sieben Labelproben. Nach Umsetzung
Label-for auf tatsächlich vorhandene eindeutige ID geprüft. Drei neue VM-Proben
führen originale dynamische Render-/Addfunktionen über zwei Artikel und Zeilen mit
Entfernungslücke aus. Sowohl Labelziele/IDs als auch bestehende POST-Namen geprüft;
inline Listenerinstallation im Renderunit durch leeren Stellvertreter abgegrenzt.
Keine echte Label-Klick-/Fokus-/Screenreaderabnahme oder Browserkonformitätszusage.

**205 Python-Prüfungen bestanden, 2625 Warnungen, 43.04 s, Exit 0** über isolierten
Runner: field_labels, merch_read_only, services/test_merch_order_edit,
event_location_edit, event_location_validation, tabs_contract und tests/scripts.
**157 JavaScript-Prüfungen bestanden**, darunter die drei neuen Render-/ID-Proben
und bestehende Bestellbearbeitungs-/Preis-/Eingabeerhaltproben.

Assetbuild/Checker: **3.16.74 / pwa.3faaf436.js**, CSS unverändert.
Zusätzlich lokale Script-Cachebuster Shop 2.0.2 und Bearbeitung 2.0.4. Alte
Fingerprints erhalten, keine Migration. Nächster gezielter Rest A-018 laut Plan.
