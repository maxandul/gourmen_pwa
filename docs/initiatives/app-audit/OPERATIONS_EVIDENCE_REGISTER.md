# Noch fehlende Betriebsnachweise

Stand 18.10.2026 (lokale U1-Nachweise ergaenzt). Dies ist eine offene Nachweisliste, keine Fehlerliste.
Keine Produktion abgefragt oder veraendert. Lokale Code-/Mock-Belege reichen
fuer die folgenden Aussagen nicht aus.

| Bereich | Lokaler Beleg | Noch benoetigt | Sichere Pruefform |
|---|---|---|---|
| Deployment | railway.json, start.sh, runtime.txt | aktiver Commit, Runtime, Service-/Environment-Zuordnung | explizit zugeordnetes read-only Deployment-Metadatum |
| Zielruntime separat | ABS-09: Neuinstallation Python 3.11.9, 82 Pakete, 19 Soll/Ist-GETs; Deploylock-Connectionvertrag korrigiert | Railway-Buildimage und echte Web-/Cronprozesse, PostgreSQL-Lockkonkurrenz | [lokaler Teilnachweis](ABS_09_RUNTIME_DEPLOY.md), keine Hostingabnahme |
| Cron | Runner und Auswahlproben | Zeitplan, Zeitzone, letzte echte Erfolge/Fehler, Ueberlappungen | Scheduler-Metadaten und redigierte Laufnachweise |
| Push | ersetzte Transporte, Fehler-/Subscription-Proben | reale Plattformzustellung und installierte Bibliothek | spaeter vereinbarter Testempfaenger; kein unaufgeforderter Versand |
| Mail | U1y/R05c: persistierte Ausgabe, kontrollierte Annahme-/Fehlerstatus | Providerannahme, Zustellung, Neustart bei Hintergrundversand | redigierte Statusbelege; Shutdown-Szenario auf isolierter Testumgebung |
| Datenbank | SQLite-Reproduktionen | PostgreSQL-Plaene, Indizes, realistische Laufzeiten, Schema-Head | separate Testbasis; aktuelle Migrationsrevision read-only |
| Isolierte PostgreSQL-Abnahme ABS-12 | 13/13 vorbereitete Faelle auf PG16.16; Originalkette bis d0120261206 und acht echte Konkurrenzfaelle, Artefakte gesichert | PG17, volle Modell-/Migrationskongruenz, Altbestand, weitere PG-03–06-Faelle | [echter Teilnachweis](ABS_12_POSTGRES_AUSFUEHRUNG.md); produktive Deployments unveraendert |
| Vollvergleich ABS-13 | 13 bisherige Faelle auch auf PG17.12 bestanden; neuer 14. Schemafall rot mit zwei fehlenden Spalten und drei Enumabweichungen; alle Katalogbereiche inventarisiert | Konkrete datenvertraegliche Korrektur, Default-/Namensbewertung und Altbestand; weitere PG-/BR-/OP-Faelle | [Befunde](ABS_13_SCHEMABEFUNDE.md), Produktion unveraendert |
| Backup/Restore | noch kein gepruefter Betriebsbeleg | Umfang, Aufbewahrung, letzte erfolgreiche Wiederherstellung | vorhandene Metadaten; Restore nur in separater Testumgebung |
| Monitoring | /health und /health/db getrennt | externe Alarme, Empfaenger, Ausfallnachweis | Konfiguration und redigiertes Alarmprotokoll |
| Drive/Zugriff | U1s/R04c: lokale Rechte-/Fehlerproben, Altbestand admin-only | reale Freigaben, Quoten, Retry-/Timeout-Budget | gezielte Metadaten ohne Dateien oder private Inhalte auszulesen |
| PWA/Geraete | U1v/z: versionierte Anmeldung und statische Cache-Zulassung | echter Update-/Offline-/Kontowechsel auf relevanten Plattformen | isolierte Testkonten und vereinbarte Geraetematrix |

Kein Punkt ist allein wegen fehlender Evidenz als bestanden oder fehlerhaft
gewertet. Vor einem spaeteren Zugriff Projekt, Umgebung, Dienst und konkreten
Nachweis festlegen; keine pauschale Ausgabe von Variablen oder Secrets.

Admin-Notfall: [lokaler CLI-/Wiederherstellungsnachweis](U1_R07_ADMIN_NOTFALL.md)
vorhanden; echte Hostingidentitaet und autorisierte Ausfuehrung offen.
Gesamte U1-Abgrenzung: [R08](U1_R08_ABGLEICH.md).

Lokaler Nachtrag 11.11.2026: [ABS-03/A-112/A-115](ABS_03_VERSANDSTATUS_TIMEOUT.md)
belegt synthetisch Cron-HTTP 500/CLI Exit 1 bei Teil-/Totalfehlern, erfolgreiche
begründete Skips sowie expliziten Webpush-Transporttimeout 10 s. Echte Scheduler-
Konfiguration, externe Alarmierung, Zustellung und Laufzeitmessung bleiben offen.
