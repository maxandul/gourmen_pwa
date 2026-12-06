# ABS-03: Offline-Antwort und Worker-Lebensdauer A-101/A-102

## Vertrag vor Code (12.11.2026)

Gezielter Registerabgleich gegen U1z und aktiven Worker. A-102 bereits im aktiven
staleWhileRevalidate durch event.waitUntil(network) gedeckt: Cachetreffer wartet
nicht auf Transport, Refresh schreibt später in aktuellen Cache. Bestehender
JS-Nachweis frisch ausführen und Fehler-/Wiederholungsfall ergänzen; keine zweite
Cachearchitektur bauen.

A-101 im Standardfall durch U1z JSON/503 bereits gedeckt. Konkreter Randrest:
networkOnly prüft Accept text/html vor offlineFailure. Eine /api/-Anfrage mit
text/html (oder ein JSON-Consumer mit gemischtem JSON/HTML-Accept) erhält daher
bei vorhandenem Offlineasset weiterhin HTML/200. JSON-Erwartung (API-Pfad oder
application/json) muss vor HTML-Fallback Vorrang haben. Sonstige HTML-Navigation,
Textdownload, Cachegrenzen und private network-only-Wege erhalten.

Nur synthetischer Cache/Transport, keine App-/Netzverbindung. Originalworker
prüfen: API mit/ohne gemischtem Accept, JSON-Consumer ausserhalb /api/, HTML-
Navigation sowie fehlgeschlagener Hintergrundrefresh mit späterem Retry.
Echte Browser-/PWA-/Kontowechselabnahme bleibt offen; VM ist kein Workerabbruchtest.

## Umsetzung und Nachweis

Gemeinsame kleine expectsJson-Funktion versorgt offlineFailure und verhindert
HTML-Fallback für denselben JSON-Consumer. Keine Cache-/Auth-/Updatearchitektur
geändert. A-102 brauchte keinen weiteren Produktcode: vorhandenes waitUntil
aus U1z frisch zugeordnet. Vier neue synthetische Workerfälle: drei JSON-/HTML-
Accept-Kombinationen mit tatsächlich vorhandenem Offlineasset und erhaltener
normaler HTML-Navigation; ein Hintergrundfehler mit Cacheerhalt und erfolgreichem
Retry. Vor Änderung **3 fehlgeschlagen, 20 bestanden** (A-102-Fall bereits grün),
nach Korrektur gesamte JS-Gruppe **161 bestanden**, auch nach Versionsbuild.

PWA **3.16.79 / pwa.9ed0dab7.js**; CSS main-v2.6a9c8009.css und Offlineasset
dcf9dbf1 unverändert. Assetcheck Exit 0. Keine Migration. Der aktuelle gemeinsame
Python-Anschlusslauf (tests/scripts, calendar_contract, calendar_feed HTTP/Service,
auth_revocation) ergab **149 bestanden, 1041 Warnungen, 28.05 s, Exit 0**. Keine neue Gesamtsuiteabnahme.

Nächster bestätigter Quellrest A-103: controllerchange lädt bei vorhandenem
Controller weiterhin sofort neu. Eigener Folgevertrag muss Bearbeitung/Dateiauswahl,
Erstinstallation, leere Seite und mehrere Tabs behandeln; keine Erledigtwertung
durch diesen Offlineblock. Echte Geräte-/Update-/Workerabnahme bleibt offen.
