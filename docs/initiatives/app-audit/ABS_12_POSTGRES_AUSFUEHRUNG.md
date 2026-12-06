# ABS-12 – PostgreSQL-Abnahme ausgefuehrt, historische Typanlage korrigiert

Stand 06.12.2026. Arbeitsbranch recovery/app-audit-20261206 erhalten;
Originalbranch codex/app-audit-implementation-plan unveraendert auf 1bda9a5.
**13/13 vorbereitete Faelle auf PostgreSQL 16.16 bestanden, keine Skips.**
Keine Gesamtfreigabe von U1/Release oder Produktionsmigration daraus ableiten.

## Benutzerfreigabe und Produktionsabgrenzung

Benutzerantwort auf den vorbereiteten isolierten Testzweig-/Laufauftrag:
«wenn damit die aktuelle app für die user nicht beeinträchtigt wird, dann ja».
Die Bedingung wurde vor der Veroeffentlichung anhand ausschliesslich lesender
Railway-Metadaten geprueft: Projekt bubbly-essence, production; Web und
cron-reminders deployen maxandul/gourmen_pwa@master. Testzweig ist ausschliesslich
ci/gourmen-pg-acceptance. Keine neue Railway-Umgebung oder Dienstkonfiguration.

Vor dem Test, nach Veroeffentlichung und nach dem erfolgreichen Korrekturlauf
waren dieselben produktiven Deployment-IDs aktiv, alle mit Status SUCCESS:

| Dienst | Unveraenderte Deployment-ID |
|---|---|
| web | c59dea3e-1f25-4449-ac43-c0cb88e7caec |
| cron-reminders | 7305751f-e60c-48c8-ad83-489128159130 |
| Postgres | 4d320cd5-14c5-4e49-93db-e1e4fa3f03ec |
| Redis | 351fc65d-4dab-45ff-ace1-7c529c7d5380 |

Remote master blieb d5aa4d53a043bbd54ad4928ed599d9dcb48fbd23. Kein Merge,
Deploy, Restart, Konfigurations-/Rechtewechsel, Produktionsdatenbankzugriff oder
Versand. Keine Produktionsschluessel gelesen. [Metadatennachweis](ABS_12_PRODUKTIONSABGRENZUNG.json).
Die laufende Produktions-DB nutzt laut Image-Metadaten PostgreSQL 17; der
GitHub-Runner 16.16. Die Versionsgleichheit ist daher weiterhin offen.

## Veroeffentlichung ohne Aenderung der lokalen Historie

Direkter git push und gh hatten hier keine CLI-Schreibanmeldung. Daher ueber
die bereits verbundene GitHub-App einen inhaltsgleichen Snapshot erstellt:
alle 1293 Dateien, exakt identischer Git-Dateibaum, anschliessend isolierten
Testzweig per Ref-Update aktiviert. Keine Zusammenfuehrung auf master.
Der erste vollstaendige Tree-API-Aufruf hatte einen ReadTimeout; read-only 404
zeigte den Baum noch nicht. Aufbau ueber den bestehenden Basisbaum lieferte
anschliessend den exakten erwarteten Hash. Keine Branchaktivierung vor Vergleich.

| Lauf | Lokaler Quellcommit | GitHub-Testcommit | Identischer Dateibaum |
|---|---|---|---|
| 1 | f5361e28ed9b90113efcdac9a14b614844c62555 | 62db3a5feb70b1c7323062a629ec5233680beea3 | 1bfdd39165cc47ac569a06fbffbaf4d83adccd51 |
| 2, Korrektur | 3f8dcb079d586bf4f9435e1000c9533effd3fe45 | 2f835e66622673cd1aae2cdafa3917808cf40ba6 | a626c3e0cc14aa8f6fb6701f947f4aa4c3c7bf68 |

Die API-Commits sind Test-Snapshots mit Quellenverweis, kein Ersatz der bewahrten
lokalen Commitkette. Lokaler ci/gourmen-pg-acceptance bleibt als urspruengliche
Vorbereitung auf f5361e2 erhalten; origin/ci/gourmen-pg-acceptance verfolgt den
tatsaechlichen Test-Snapshot. Nicht erzwingen, umbenennen oder gegenseitig resetten.

## Befund und begrenzte Korrektur

[Lauf 1](https://github.com/maxandul/gourmen_pwa/actions/runs/47668984750): vier
native Faelle bestanden; online acht bestanden/einer fehlgeschlagen. Die
Originalmigration b09d3e9b4b86 aenderte members.funktion zu einem PostgreSQL-
Enum, ohne den benannten Typ anzulegen: UndefinedObject, type funktion does
not exist. Die restlichen acht echten Konkurrenzfaelle bestanden bereits.

Separate Migrationskorrektur **3f8dcb0**: sa.Enum mit denselben historischen
Werten vor dem ALTER explizit/checkfirst anlegen; PostgreSQL mit
USING funktion::text::funktion konvertieren. Downgrade explizit zu Text casten,
vorhandenen benannten Typ erhalten. Keine Enumwerte erfinden, keine Daten
bereinigen oder IDs umschreiben. SQLite-Weg bleibt ohne PostgreSQL-DDL.
Revisions-ID, Eltern, Anzahl und Head der Migrationen unveraendert. Die alte
Revision wird bei bereits darueber liegenden Datenbanken nicht erneut ausgefuehrt.
Keine Migration auf einer vorhandenen/produktiven DB angewandt.

## Tatsaechliche Nachweise

[Erfolgreicher Lauf 2](https://github.com/maxandul/gourmen_pwa/actions/runs/47669345690),
beide Jobs terminal SUCCESS, Python 3.11.9, PostgreSQL 16.16, Linux-Runnerimage
20261129.29.1. Je ein eigener temporaerer Cluster, kein TCP oder vorhandene DB.

| Auswahl | Ergebnis | Dauer | Job |
|---|---|---:|---|
| Original-Alembic-Kette plus acht Konkurrenzfaelle | 9 bestanden, keine Skips, 2 Warnungen | 3.85 s | 146144575003 |
| Natives Model-DDL, A-052/A-111-Guards, SQL-Fehlererkennung | 4 bestanden, keine Skips | 0.71 s | 146144575315 |

Beide Artefakt-ZIPs heruntergeladen, SHA-256 gegen GitHub-Digest geprueft und
Metadaten/Dependencies/Installations-/Pruefprotokolle hier aufgenommen:

- [Online-Prueflog Lauf 2](evidence/pg_run_47669345690/online/postgres.txt)
- [Native-Prueflog Lauf 2](evidence/pg_run_47669345690/single-user/postgres.txt)
- [Online-Metadaten](evidence/pg_run_47669345690/online/metadata.json)
- [Fehlgeschlagener erster Migrationslauf](evidence/pg_run_47668984750/online/postgres.txt)

Artefakt-Digests Lauf 2: online
1def2bfdcd6057dc04ddf925cf28749714abdb4c20e0406fe77bb510d05c7cbe;
nativ f24634c1b9642acc3ea524fe8ecf233aa530e601ca4fcc182905bfece39e8e34.
Der gesicherte lokale Dateistand enthaelt diese Nachweise unabhaengig von der
14-taegigen GitHub-Artefaktaufbewahrung.

Lokale Zusatzregression nach der Migrationskorrektur: **28 bestanden, 0.13 s**
unter Python 3.11.9 und isoliertem Audit-Bootstrap. Auswahl:
tests/models/test_historical_funktion_bootstrap.py sowie
 tests/scripts/test_postgres_runner.py,
 tests/scripts/test_postgres_race_helpers.py,
 tests/scripts/test_migrate_deploy.py.
Vier neue Faelle pruefen PostgreSQL-SQL-Reihenfolge/Casts, Downgrade ohne
Typverlust, SQLite-Upgrade/Downgrade/Upgrade mit erhaltenen Werten/IDs und
unveraenderte Revision/Eltern. Kein neuer voller Python-/JS-/Browserlauf behauptet.

## Verbleibende konkrete Arbeit

PG-01/06: Vollstaendige Modell-/Migrationskongruenz und repraesentativer Altbestand,
nicht nur Tabellenmenge/Head/Google-Index. Insbesondere native Enumwerte,
Constraints und Defaultwerte gezielt vergleichen; die alten Funktion-Enumwerte
und das aktuelle Modell sind noch kein Kongruenzbeleg. Isolierte Abnahme auf
PostgreSQL 17 passend zur produktiven Hauptversion steht ebenfalls aus.

PG-03–05: weitere Tokenzwecke/Bestaetigungen, letzter Admin, Widerruf/Onboarding/
Geraete-Upsert, Finanz-/Jahres-/Merch-Sperren, Reminderreservation und Queryplaene
bleiben ohne passende Probe offen. Echte Geraete-/Dienste-/Backup-/Restoreabnahmen
und konkrete Veroeffentlichungsfreigabe bleiben getrennt. Naechstes begrenztes
Paket: PG-01-Modell-/Migrationsabgleich im isolierten Testbetrieb, keine erneute
allgemeine lokale Simulations-/Refactoringfolge.
