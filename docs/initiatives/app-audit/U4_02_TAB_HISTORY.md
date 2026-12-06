# U4-02 / A-003: Tab-URL und Browserhistorie

## Vertrag vor Code (11.11.2026)

Quellen: FINDINGS A-003/A-004, bestätigter Rahmen in RESTABDECKUNG_GESAMTVORLAGE,
aktuelle sieben Standard-Tab-Templates, tabs.js und Hamburg-Programmsteuerung.
Standard/zulässige Tabs serverseitig normalisieren und data-default-tab unabhängig
vom gerade ausgewählten Tab ausgeben (Events heute/kommend bleibt dynamisch).
Explizite data-tab-Schlüssel verbinden Links mit Panels statt Positionsgleichheit:
alte Merch-Verwaltung hat zwei Links und drei Panels (supplier bleibt Legacyseite).
Ungepaarte bestehende Serveransicht nicht clientseitig verstecken; dieses Ziel
weiter serverseitig navigieren. Andere unbekannte Tabs auf echten Standard auflösen.

Initial gerenderte Auswahl erhalten, besonders gebundene Bewertungs-/Profilfehler
mit anderer Request-URL. Kein automatisches Neuladen sensibler Tabs beim Start.
Popstate stellt URL ohne tab, leeren/unbekannten/bedingt fehlenden Tab und konkrete
Auswahl wieder her, ohne neue Historienzeile. Fremder Pfad/Origin oder geänderter
Nicht-Tab-Querykontext verlangt Servernavigation statt alter Daten/Filter. Sensible
forceNavigation-Ziele auch in gemischter History vor Anzeige erneut serverprüfen.
Rein servernavigierte Events-/GGL-Leisten nicht nachträglich clientseitig behandeln.

Normale unveränderte Linkklicks nur bei gleichem Origin/Pfad/Nicht-Tab-Querykontext
abfangen. Modifier, andere Targets, Downloadlinks und forceNavigation nativ lassen.
Vor erfolgreichem pushState keine UI-Mutation/Verhindern des nativen Links; vorhandenen
history.state erhalten. Query/Hash nicht umschreiben, keine Werte/Formulare verlieren.
Zurück/Vorwärts verschiebt keinen Tastaturfokus und erzwingt kein Dokument-Scrolling.
Scroll-Fades bleiben, keine neue Klasse/Styles/Abhängigkeit. Hamburg-Tagesbuttons
bleiben URL-unabhängige lokale Auswahl; ihre eigene Steuerung wird nicht überlagert.

A-004 Tastaturmodell/ARIA-Verknüpfung eigenes Folgepaket. Keine Fach-/Rechteänderung,
keine Produktion/externen Verbindungen oder behauptete Browser-/Geräteabnahme.

## Lokale Umsetzung und gezielter Nachweis

Gemeinsamer Controller paart anhand expliziter Schlüssel, erhält Startauswahl und
history.state, stellt fehlende/ungültige Standardwerte bei popstate ohne History-/
Fokus-/Scrollmutation wieder her. Andere Kontexte und sensible Ziele erneut server-
prüfen; modifizierte/fremde/native Links bleiben native Navigation. Legacy-supplier
nicht versehentlich mit Artikelpanel verwechseln, verschachtelte Panels nicht ändern.
Sieben Templates mit expliziten Standards/Schlüsseln; unbekannte Serverparameter in
Events, GGL, Profil und Legacy-Merch normalisiert. Rechte-/Step-Up-Prüfungen unverändert.

Isolierter Bootstrap wie START_NEXT_AGENT.md; Auswahl test_tabs_contract.py,
test_rating_input_preservation.py und test_step_up_session.py (tests/routes),
Optionen -q --disable-warnings --tb=short -p no:cacheprovider:
**62 bestanden, 1062 Warnungen, 20.50 s, Exit 0**. Rechnungsansicht benötigt in
Testfixtures Geschäftsjahr UND aktives Konto; die anfänglich unvollständige Fixture
wurde ergänzt, keine App-Sperre gelockert.

`node --test tests/js/tabs_history.test.cjs tests/js/rating_statistics.test.cjs tests/js/sw_cache_isolation.test.cjs tests/js/merch_order_edit.test.cjs`:
**55 bestanden, Exit 0**, davon 29 neue echte Controller-Simulationen. Reale Handler
unter vm mit synthetischem DOM/History, ohne Netz: Back/Forward, Standard ungleich
erstem/initialem Tab, fehlend/leer/bedingt/ungültig, Panelreihenfolge/Legacy-Orphan,
verschachtelte Panels, sensitive Wiedereinstiege/volle Serverleisten, geänderte
Origin/Pfad/Filter, Query-Reihenfolge/Hash/Stateerhalt, Modifier/Download/Zielfenster,
Historyfehler, echte Nulloperation und Scroll-Fades. Kein echter Browsernachweis.

PWA **3.16.61 / pwa.675933ad.js**, keine Klasse/Styles/Migration; CSS-Hashes erhalten.
Hamburg-Programm unverändert URL-unabhängig, Tastatursteuerung folgt U4-03/A-004.
Gemeinsame Schlussregression: 1289 Python-/72 JS-Prüfungen bestanden; genaue Auswahl,
zeitliche Abgrenzung der letzten Profilkorrektur und deren erneuter gezielter Nachweis
siehe [U4-03](U4_03_TAB_ACCESSIBILITY.md).
