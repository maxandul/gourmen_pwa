# ABS-02: Archiv-Seitennavigation A-122

## Vertrag vor Code (11.11.2026)

Historischer Quellrest aktuell bestätigt: Eventarchiv verwendet landing-pagination /
landing-pagination__status, lädt aber nur main-v2. Die zwei vorhandenen Regeln stehen
bisher ausschliesslich in public.css. Öffentliche Consumer erben ebenfalls base.html
und laden bereits main-v2. Bestehende beiden Regeln unverändert in components.css
übernehmen, lokale Kopie in public.css entfernen. Keine neue Klasse, Umbenennung,
Paging-/Filter-/Querylogik oder paralleles Design. Dadurch erhalten beide Familien
denselben vorhandenen Flex-/Umbruch-/Abstandsvertrag.

Echte erste/mittlere/letzte Archivseite mit Suche/Jahr/Organisator prüfen, inklusive
korrekter Zielseiten/Fragmente und tatsächlich geladenem Stylesheet mit den Regeln.
Öffentliche CSS-Verfügbarkeit gegenprüfen. Bestehende Assets/Navigation/JS regressieren.
Reversible kleine CSS-Verlagerung: keine spiegelnden Pixeltests; echte visuelle
320px-/Desktop-/Theme-/Touchabnahme separat offen (Chromium lokal socket-blockiert).

## Umsetzung und tatsächlicher Nachweis

Die zwei vorhandenen landing-pagination-Regeln wurden unverändert aus public.css
nach v2/components.css verschoben; beide aktiven Familien erben base.html mit
main-v2. Kein neues Klassensystem oder doppelte aktive Stilquelle, keine Änderung
an Query-/Link-/Filter-/Paginglogik. Component Registry um vorhandene Regeln ergänzt.

Drei neue echte Archivproben mit 25 synthetischen vergangenen Events prüfen erste,
mittlere und letzte Seite, richtige Vor-/Zurückziele, Suche/Jahr/Organisator und
Fragment. Jede Probe kontrolliert auch, dass die Regeln im tatsächlich eingebundenen
Stylesheet vorkommen. Vor Code schlugen genau diese drei Stilversorgungsproben fehl,
während Link-/Filtervertrag bereits bestand. Vierte Probe bestätigt weiterhin
verfügbare Regeln für öffentliche Consumer. Keine spiegelnden Pixel-/Layoutproben.
188 Python-/157 JavaScript-Prüfungen bestanden. Konkrete Auswahl/Zeiten unten.

Assetbuild/Checker: **3.16.77 / pwa.84b34204.js**, main-v2.63f67482.css,
components.c90314b9.css, public.b8e67142.css, offline.4e33d198.html.
Altdateien erhalten, keine Migration. Reale 320px-/Desktop-/Theme-/Touch-/Browser-
abnahme bleibt separat offen. Nächstes konkretes Paket A-123 laut Plan.

Isolierte Python-Gruppe: **188 bestanden, 1839 Warnungen, 33.74 s, Exit 0**:
archive_pagination, event_visibility, primary_navigation, tabs_contract,
shell_layout, chart_dialog_markup sowie tests/scripts. Gesamte JS-Gruppe:
157 bestanden; Assetcheck Exit 0.
