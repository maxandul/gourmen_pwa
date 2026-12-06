# U3-02: GGL-Dashboard-Rangabgleich

## Vertrag vor Code (10.11.2026)

Dashboard uebernimmt den von GGLService.get_season_ranking berechneten Rang
statt der Listenposition. Gleiche Gesamtpunkte und gleicher Durchschnitt
bedeuten denselben Saisonrang (1, 1, 3); Eventraenge bleiben davon getrennt.
Halbe Punkte unverkuerzt erhalten. Keine Neuberechnung historischer Ergebnisse,
keine Migration oder Aenderung der Saison-/Nullpunkte-Regel: aktive Mitglieder
ohne Wertung bleiben in der bestehenden Saisonrangliste mit null Punkten.
Fehlt eine Ranglistenzeile, bleibt der Dashboardrang None (Rang TBD).

Regression ueber die originale Dashboardroute und das originale Template mit
synthetischen Mitgliedern: Gleichstand an Spitze und Folgerang, normaler Rang,
keine Schaetzung, noch nicht ausgewertete Schaetzung und fehlende Ranglistenzeile.
Gespeicherte Teilnahme-/Punktwerte nach GET unveraendert. Ausfuehrung nur mit
isoliertem Runner ohne dotenv/ausgehende Sockets. Cache-Buster nach UI-Vertrag.

## Lokal geprueft

Neue Dashboardregression vor Korrektur: 4 fehlgeschlagen, 2 bestanden,
251 Warnungen, 2.46 s. Danach Dashboard, fractional_display,
invoice_correction, event_visibility, private_reminders und static_caching:
**61 bestanden, 2209 Warnungen, 18.92 s**, Exit 0. Isolierter audit_bootstrap,
synthetisches SQLite, kein dotenv/ausgehende App-Verbindungen.
Node Worker/Bestell-Edit: **24 bestanden**, Exit 0.

Originales Dashboardtemplate rendert Saisonrang/Punkte fuer alle drei Personen;
Gleichstand an Spitze und Folgerang, normale Rangfolge, fehlende/unausgewertete
Tipps und fehlende Ranglistenzeile abgedeckt. GET veraendert gespeicherte
Schaetzungen/Raenge/Punkte nicht. PWA 3.16.46 / pwa.ce37939a.js, Templateverweis
nachgefuehrt. Fingerprintlauf erzeugte zwei bereits an der Ausgangsbasis
abweichende CSS-Kopien; diese nicht uebernommen, bisherige CSS-Manifesteintraege
bewahrt. Keine neuen Klassen, Migration oder historische Neuberechnung.

Testumgebung frisch aus requirements.txt aufgebaut; Python 3.12.14 statt
Architekturziel 3.11. Browser/Geraete, PostgreSQL und Python 3.11 bleiben ohne
neuen Nachweis. Kein aktueller Gesamtsuite-Nachweis. Kein Push/Merge/Deploy.

## Anschluss

Unabhaengiges U3-03a: Schreibberechtigung fuer Bewertungen nach bestaetigtem
F8-Vertrag (nur tatsaechlich Anwesende, nach dem Anlass, ohne nachtraegliche
Frist) angleichen. G1 benoetigt ein eigenes Ausnahme-/Ausgleichsmodell; keine
Umdeutung bestehender Vereinsentwuerfe oder blinde Erweiterung der Zahlwegauswahl.
