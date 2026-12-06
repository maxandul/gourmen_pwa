# ABS-02: Public-Drawer A-100

## Vertrag vor Code (11.11.2026)

Historischer Browserfehler im aktuellen Quelltext weiter vorhanden: CSS versteckt
Drawer und mobilen Trigger ab 1024px, public-drawer.js schliesst das mit showModal
geöffnete Dialogelement nicht. Unsichtbare Modalität kann Desktopnavigation sperren.

Vorhandenen nativen Dialog und Navigation behalten. MatchMedia derselben Desktop-
grenze beobachten, beim Eintritt in Desktop den offenen Dialog tatsächlich schliessen,
aria-expanded abgleichen. Fokus bei Desktop auf aktiven sichtbaren Navigationslink,
sonst ersten sichtbaren Link; mobil auf den sichtbaren Trigger. Geschlossener Drawer
übernimmt bei blossem Resize keinen Fokus und öffnet beim Zurückdrehen nicht automatisch.
Öffnungsversuch bei Desktop unterbinden. Escape/Backdrop/Close/Links nutzen denselben
Schliesspfad, native Linknavigation und Modifier erhalten. Verspätetes close-Event
nach Wiederöffnung darf Expandedzustand nicht zurücksetzen. MediaQuery-Legacylistener
und Initialzustand berücksichtigen; keine neue Fokusfalle/Modal-/CSS-Komponente.

Originalcontroller mit synthetischer Native-Dialog-/MediaQuery-/Fokusoberfläche
prüfen, echte Public-Routen/Template gegen bestehende Struktur. Assetbuild/PWA und
Regression. Reale Browser-/Touch-/Tablet-Drehungsabnahme separat: lokales Chromium
konnte bei A-014 wegen gesperrter Socket-Aufrufe nicht starten.

## Umsetzung und tatsächlicher Nachweis

Gemeinsame MatchMedia-Grenze min-width:1024px mit change-/Legacy-addListener-Pfad,
Initialabgleich und Öffnungsschutz am Desktop. closeDrawer schliesst das native
Dialogelement, setzt aria-expanded und fokussiert ein tatsächlich verbundenes,
gerendertes Ziel (mobil Trigger, Desktop aktiver/erster Link). Kein Resizefokus
bei bereits geschlossenem Dialog. Escape nutzt denselben Closeweg; Links behalten
native Navigation samt Modifiern. Native Close-Events lesen den aktuellen
Dialogzustand, so dass alte Events keine neue Öffnung als geschlossen markieren.
Keine neue CSS-Klasse oder neue UI-/Berechtigungspolitik.

Fünf neue Originalskript-VM-Verträge decken Desktopübergang/Fokusrückkehr, geschlossene
und initiale Zustände, moderne/Legacy-MediaQuery, Escape/Close/Backdrop/Link,
Fallbacklink, Wiederöffnung/stale Close sowie showModal-Fehler und externes Close ab.
Vor Code schlugen diese auf dem konkreten alten Zustand fehl; nach Code bestanden.
Zwei neue echte Public-Routenproben prüfen identische Desktop-/Drawerziele,
Trigger-/Dialog-/Titelzuordnung und native Schliessenbuttons.
197 Python-/149 JavaScript-Prüfungen bestanden. Konkrete gemeinsame Auswahl/Zeiten unten.

Assetbuild/Checker: 3.16.71 / pwa.04441191.js; CSS main-v2.87c5aff3.css unverändert,
Altdateien erhalten, keine Migration. Kein erfolgreicher Browserstart in dieser
Umgebung (Socket-Sperre aus A-014), keine reale Modalitäts-/Fokus-/Touch-/Tablet-
Drehungsabnahme behaupten. JS-Probe bestätigt den eigenen Controller und Aufruf der
nativen Close-API, nicht die Browserimplementierung von inert/Top-Layer.

Isolierte Python-Gruppe: 197 bestanden, 1825 Warnungen, 34.03 s, Exit 0:
shell_layout (neun Fälle), primary_navigation, tabs_contract, chart_dialog_markup,
disclosures_contract, event_visibility sowie tests/scripts. Gesamte JS-Gruppe:
149 bestanden, darin fünf neue Public-Drawer-Verträge. Assetcheck Exit 0.
