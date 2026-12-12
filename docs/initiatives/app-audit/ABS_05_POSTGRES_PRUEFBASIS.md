# ABS-05 – Rekonstruierte private PostgreSQL-Prüfbasis

Aktuell ABS-13: [PostgreSQL 17.12 und kompletter Anwendungsschemavergleich](ABS_13_POSTGRES17_SCHEMAVERGLEICH.md)
ausgefuehrt. 13 bisherige Faelle bestanden; neuer 14. Fall weist Schemaabweichungen
nach und bleibt rot. [Befunde](ABS_13_SCHEMABEFUNDE.md). Korrekturpaket noch offen,
Produktionsdeployments unveraendert. Aeltere Aussagen zu offener PG17-Ausfuehrung
unten sind Verlauf.

Aktuelle Ausfuehrung siehe [ABS-12](ABS_12_POSTGRES_AUSFUEHRUNG.md): neun Online-
und vier native Faelle auf PostgreSQL 16.16 erfolgreich. Die folgenden aelteren
Vorbereitungs-/Nichtausfuehrungsangaben sind Verlauf; volle Kongruenz/PG17 offen.

Stand 06.12.2026. Neue Vorbereitung, kein aktueller nativer oder Online-Erfolgsbeleg.
Frühere 17.12-Ergebnisse vom verlorenen Stand werden nicht übernommen.

Aktueller Nachtrag [ABS-10](ABS_10_POSTGRES_KONKURRENZ.md): neun Online- und
vier native Pflichtfaelle vorbereitet. 67 lokale Steuerungs-/Fachpruefungen
bestanden, 13 PG-Skips. Kein PostgreSQL installiert/ausgefuehrt; private Modi
zaehlen Pflicht-Skips als Fehler und waehlen nur ihre jeweiligen Dateien.

```text
python scripts/run_postgres_checks.py --pg-bin /pfad/zu/postgresql/bin --pg-share /pfad/zu/share/postgresql/17
python scripts/run_postgres_checks.py --pg-bin /pfad/zu/postgresql/bin --pg-share /pfad/zu/share/postgresql/17 --single-user
```

Nur eigener temporärer Cluster, keine bestehende DB und keine DATABASE_URL als
Argument. Umgebungs-/Providerwerte verworfen, dotenv und ausgehende Python-Sockets
gesperrt; TCP abgeschaltet, Onlineverbindungen nur über den privaten Unix-Socket.
Kein Download/Installer. Keine normalen App-Factory oder HTTP-Server. PostgreSQL-
Binär-/Sharedateien und Projektabhängigkeiten müssen vorher installiert sein.
Unter einem Nicht-root-Benutzer ausführen. Fehlerbereinigung betrifft nur den
frisch erzeugten Cluster. Hier keine erneute Socketprobe oder Umgehung.

Vier native Fälle vorbereitet: aktuelles Modell-DDL, ursprüngliche A-052-/A-111-
Upgrades mit Unique-/Statusprüfung und Erkennung absichtlich fehlerhaften SQLs.
Single-user kann keine Transaktionsrennen oder reale Alembic-Verbindung beweisen.
Mehrzeiliges SQL wird unverändert mit postgres --single -j und explizitem
Befehlsabschluss übergeben; kein Ersetzen von Zeilenumbrüchen in SQL-Literalen.
[PostgreSQL-Dokumentation](https://www.postgresql.org/docs/current/app-postgres.html)
beschreibt diesen Modus und seine fehlende realistische Prozesskommunikation.

Neun Onlinefaelle vorbereitet: Original-Alembic bis d0120261206, drei
Bestellrennen (gleicher Versuch, verschiedene Versuche, abweichende Auswahl),
Adress-Unique-Rennen, Google-Link-/Backup-Code-Einmalverbrauch und zwei
Deploy-Advisory-Lock-Rennen (Erfolg/Fehler). Zweiter Backendprozess muss mit
pg_blocking_pids nachweislich auf den ersten warten, bevor dessen Lock
freigegeben wird. Zeitbegrenzte Barrieren/Futures und DB-seitige Workerzeitlimits;
keine behauptete Parallelitaet aus seriellen Aufrufen oder Threadsimulationen.
Keine echten Auftraege oder Empfaenger.

Die volle Standardregression ueberspringt diese 13 Faelle ohne privaten Runner.
Runnerguards prüfen Konfigurationsisolation, fehlende Binaries, uninitialisierte
Cluster, unveränderte SQL-Eingabe und den aktuellen Migrationsgraphen. Diese
Pythonprüfungen sind keine PostgreSQL-Ausführung.

Offen: Ausfuehrung aller 13 Proben, vollstaendige Schema-/Constraintkongruenz,
repraesentative Altstaende, Reminderreservation, weitere Einmalverbrauchsfaelle,
letzter Admin, Widerruf, Onboarding und Finanz-/Jahres-/Merch-Korrektursperren,
echte Service-Rollbacks und Queryplaene. Separate Zielruntime-Installation siehe
ABS-09; echter Hostingruntime-Nachweis offen. [Release-Entwurf](ABS_08_RELEASE_ENTWURF.md).
