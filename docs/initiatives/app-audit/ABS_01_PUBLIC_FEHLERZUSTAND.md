# A-095 – Öffentliche Fehlerzustände und Suchkontext

Lokale Umsetzung vom 18.11.2026. Schlägt eine Datenabfrage fehl, liefern
Landingpage und Hitlist HTTP 503 mit `Cache-Control: no-store`. Die Landingpage
ersetzt Kennzahlen und den nächsten Termin durch einen Verfügbarkeitshinweis.
Die Hitlist hält die Filter sichtbar und zeigt eine Wiederholungsmöglichkeit.
Echte leere Abfragen liefern weiterhin HTTP 200 und die jeweilige
Leerstandsmeldung.

- Der Wiederholungslink erhält Suchbegriff, gültige Sortierung und angefragte
  Seite. Die Seite wird erst nach erfolgreicher Abfrage an die Zahl verfügbarer
  Seiten angepasst.
- Der Suchcontroller zeigt den HTTP-503-Hinweis der Anwendung im Ergebnisblock
  an. Bei einer Antwort ohne Ergebnisblock lädt er die Zielseite vollständig.
  Eine verspätete Antwort überschreibt keine neuere Suche.
- Logs enthalten den betroffenen Seitenbereich und die Fehlerklasse. Rohtext,
  Suchparameter und Stacktrace bleiben aus der Fehlermeldung und dem Log.

## Lokale Prüfung

10 bestandene Python-Prüfungen mit synthetischer DB, darunter beide
Ausfall-/Wiederholungsfälle, der Zürcher Eventtag und die Paginierung.
244 JavaScript-Prüfungen, darunter drei neue für Inline-503,
Vollseiten-Fallback und verspätete Antworten. Asset-Build und Assetcheck
für PWA 3.16.90 bestanden. Browserabnahme bleibt offen.
