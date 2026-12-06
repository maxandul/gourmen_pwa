# ABS-02: Desktop-Shell A-014

## Vertrag vor Code (11.11.2026)

Aktueller Quellrest entspricht dem historischen Browserbefund: main-content bleibt
width:100%/max-width:1200px, erhält ab 1024px aber zusätzlich margin-left:200px.
Überlauf wird abgeschnitten. Anonyme Nicht-Public-Seiten erhalten denselben Abstand,
ohne dass _sidebar.html eine Sidebar rendert. Public-Seiten zentrieren bereits.

Bestehende Shell behalten. Nur angemeldete Nicht-Public-Seiten mit tatsächlich
vorhandener App-Navigation erhalten Sidebarabstand und um deren Breite reduzierte
Inhaltsbreite. Gemeinsamer Token für vorhandene Sidebarbreite und Inhaltsabzug,
keine neue UI-Klasse. Prozentbasis des verfügbaren Bodybereichs statt 100vw, damit
Scrollbar und Safe-Area-Padding nicht zusätzlichen rechten Überlauf erzeugen.
Maximalbreite, mobile Bottomnav, Public-Zentrierung und internes Tabellenscrollen
erhalten. Clipping nicht als Breitenkorrektur verwenden.

Synthetische echte Seitenantworten aus isoliertem Flask-Testclient, App nicht normal
starten. Chromium rendert diese Antworten mit Originalassets und gesperrtem externem
Netz. Prüfen: Auth-Event/Buchhaltung/Profil, Login/404 und öffentliche Seiten mit/ohne
Anmeldung; 1023/1024/1280/1440 und Zwischenbreiten, schmaler Zoom-Viewport, beide Themes,
Scrollbarrand und erreichbare rechte Controls. Das ist lokaler Headless-Nachweis,
keine reale Phone-/Tablet-/Screenreader-/Zoomabnahme.

## Umsetzung und tatsächlich ausgeführte Prüfung

main-content erhält ab Desktop nur noch allgemeines Bottompadding. Nur die bereits
im Template markierte angemeldete Nicht-Public-Shell reserviert Sidebarbreite und
reduziert die Inhaltsbreite entsprechend; kein Template-/Berechtigungsumbau.
Vorhandene Sidebarbreite 200px in --sidebar-width zentralisiert, Sidebar verwendet
denselben Token. Keine neue Klasse, neue Navigation oder allgemeine Layoutneufassung.

Sieben echte synthetische Antworten (Event mit nächstem Event, Buchhaltung, Profil,
Login, 404, anonyme Landingpage und angemeldete Über-uns-Seite) prüfen Bodymarker
und tatsächlich gerenderte Sidebar. Landingpage leitet Angemeldete um, deshalb
öffentliche angemeldete Shell über den realen Über-uns-Einstieg geprüft.
195 Python-/144 JavaScript-Prüfungen bestanden, Auswahl/Resultat unten.

Optionaler reproduzierbarer Chromiumprüfer: tests/browser/shell_layout.cjs liest
nur synthetische exportierte Seiten, entfernt App-Scripts und beantwortet externe
Requests ausschliesslich aus lokalen Static-Dateien. Matrix mit sieben Seiten,
beiden Themes und neun CSS-Viewportbreiten, Scrollbargutter und rechten Controls.
Keine Abhängigkeit installiert und keine echte App/DB gestartet.
**Hier kein erfolgreicher Browserlauf**: Chromium scheitert vor dem ersten Render an
process_singleton_posix.cc: socket() failed: Operation not permitted.
Daher keine erfolgreichen Geometriemessungen, Screenshots, Zoom- oder Geräteabnahme.
Syntax des Prüfskripts separat geprüft; es ist ein Wiederholungswerkzeug, kein
bestehender Browsernachweis. Enger Viewport ersetzt später keinen echten Browserzoom.

Wiederholung in einer Browserumgebung:
1. Isolierten Runner mit tests/routes/test_shell_layout.py und
   --basetemp=/tmp/gourmen-shell-pages ausführen.
2. node tests/browser/shell_layout.cjs /tmp/gourmen-shell-pages /tmp/shell-geometry.json
   mit vorhandenen Playwright/Chromium ausführen. Kein App-Server/Netz erforderlich.

Assetbuild/Checker: 3.16.70, pwa.b4913659.js, main-v2.87c5aff3.css,
components.ec10d73e.css, offline.93a6378d.html. Altdateien erhalten, keine Migration.

Isolierte Python-Gruppe: 195 bestanden, 1808 Warnungen, 37.70 s, Exit 0:
shell_layout, primary_navigation, tabs_contract, chart_dialog_markup,
disclosures_contract, event_visibility sowie tests/scripts. Gesamte JS-Gruppe:
144 bestanden. Assetcheck und node --check des optionalen Browserprüfers Exit 0.
