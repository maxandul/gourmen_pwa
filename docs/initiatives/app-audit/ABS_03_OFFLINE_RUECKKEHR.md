# ABS-03: Kontrollierte Offline-Rückkehr A-107

## Vertrag vor Code (12.11.2026)

Aktiver statischer Offlinefallback und bytegleiche Templatekopie navigieren bei
navigator.onLine nach 1.5 Sekunden auf /, wiederholen alle fünf Sekunden und nennen
die lokale Uhr einen letzten Zeitpunkt. Keine tatsächliche App-/Sync-Prüfung.
Zusätzlich widerspricht der Text gecachter Fachseiten dem vorhandenen U1z-Vertrag.

Kontrollierte manuelle Wiederholung statt unbelegter automatischer Rückkehr:
online/offline aktualisiert nur den beschrifteten Netzwerkstatus; keine Timer,
Healthabfragen, Weiterleitungen oder erfundene Synchronisationszeitpunkte. Der
Browserstatus allein bestätigt ausdrücklich keine App-Erreichbarkeit. «Erneut
laden» bleibt natives Reload der aktuellen URL (inklusive Pfad/Query/Fragment),
keine freie Rückkehrquery auswerten oder Token in JS/Logs übernehmen. «Startseite»
bleibt separate ausdrücklich gewählte Navigation. Server/Worker liefert bei
weiterem Fehler erneut die neutrale Offline-Seite, ohne Navigationsschleife.

Vorhandene Klassen/Icons/Buttons, keine neue CSS-Komponente. Beide Offlinequellen
konsistent pflegen, Build aktualisiert Hash-/Precacheverweise. VM prüft Online-
Start, wiederholte Online/Offlinewechsel, Zeitablauf ohne Navigation und manuellen
Reload mit unverändertem Ziel. Reale Offline-/Serverausfall-/PWAabnahme bleibt offen.

## Umsetzung und tatsächlicher Nachweis

Beide bytegleichen Quellen korrigiert: keine Redirect-/Intervalltimer, keine
erfundene Synczeit, keine Behauptung gecachter privater Seiten. Browser-onLine
aktualisiert nur role=status; Text erklärt die ungeprüfte App-Erreichbarkeit.
Bestehender nativer Reload/Startseitenlink und Klassen bleiben erhalten.

Sechs neue Originalscript-VM-Proben (je drei pro Quelle): Start mit/ohne Netz,
keine Timer/Syncbehauptung, wiederholte Übergänge und Zeitablauf ohne Navigation,
expliziter Retry erhält Pfad/Query/Fragment; Startseite ist eigene Wahl. Vor Code
**6 fehlgeschlagen**, nach Korrektur alle sechs grün. Der Test simuliert
Browserlocation und Netzstatus; kein echter Browser-/Serverausfallnachweis.

Gemeinsame aktuelle Gruppe nach Build: **108 Python-Prüfungen bestanden,
609 Warnungen, 16.75 s, Exit 0** (tests/scripts, icon_sprite, shell_layout,
auth_revocation), **181 JavaScript-Tests bestanden**, Assetcheck Exit 0.
PWA **3.16.81 / pwa.73cf9d9c.js**, Offline **offline.9df32521.html**, CSS
unverändert. Keine Migration. Alte Hashassets erhalten, kein Push/Merge/Deploy.
