# ABS-10 – Ausfuehrbare PostgreSQL-Konkurrenzabnahmen

Stand 06.12.2026, Fortsetzung nach e220715 auf recovery/app-audit-20261206.
**Vorbereitung und lokale Steuerungspruefung; keine PostgreSQL-Ausfuehrung.**

## Begrenzter Auftrag und Ergebnis

Das naechste Abnahmepaket erweitert die konkrete PostgreSQL-Pruefbasis aus
ABS-05/08 um fuenf Faelle fuer PG-03 und die in ABS-09 korrigierte Deploysperre.
Kein allgemeiner Audit, keine neue Fachfunktion und kein neuer externer Dienst.
PostgreSQL-Binaer-/Sharedateien sind in dieser Umgebung nicht vorhanden. Keine
Installation, Socketprobe, normale App oder bestehende Datenbank gestartet.

| Vorbereiteter Fall | Ausgefuehrter Originalweg und Soll |
|---|---|
| D-01-Adressrennen | Beide Original-Konfliktpruefungen passieren vor den konkurrierenden Updates. Der erste Schreiber reserviert die Adresse, der zweite wartet auf dessen Backend und wird am Unique-Index abgewiesen. Seine alte Adresse, sein alter unverbrauchter Link und seine Drive-Aufgaben bleiben erhalten; spaetere Korrektur moeglich. |
| Verifikationslink | Beide Aufrufe nutzen GoogleEmailVerificationService.consume. Zweiter wartet auf die Mitgliedssperre, danach used. Genau ein Linkverbrauch, ein verifiziertes Mitglied und eine noch nicht versandte Invite-Aufgabe. |
| Backup-Code | Originaler bedingter UPDATE in consume_backup_code. Zweiter wartet auf die erste Schreibtransaktion und erhaelt keinen Verbrauchserfolg. Hash unveraendert, eine gespeicherte Verwendung, kein zusaetzlicher Code. |
| Parallele Deploys: Erfolg | Originaler migration_lock-Context; zweiter Backendprozess wartet nachweislich auf den ersten. Geschuetzte Arbeit erfolgt zuerst im ersten, danach im zweiten Lauf. Anschliessend ist die Sperre erneut erwerbbar. |
| Parallele Deploys: Fehler | Gleicher echter Advisory-Lock-Weg; synthetischer Upgradefehler nach Erwerb. Der wartende zweite Lauf kann nach der Freigabe erfolgreich fortsetzen und gibt seine Sperre ebenfalls frei. Kein echter Alembic-Upgrade in diesem Teilfall; die Original-Migrationskette bleibt eigene Probe. |

Die drei vorhandenen Bestellrennen verwenden dieselbe verstaerkte Steuerung:
identischer Versuch, neuer Versuch und abweichende Auswahl. Die Originalservices,
DB-Locks, Konfliktpruefungen und Transaktionen werden nicht durch Fakes ersetzt.
Nur die sechs lokalen Tests der Steuerung verwenden simulierte Verbindungen;
sie sind ausdruecklich kein Datenbankbeleg.

## Pruefsteuerung

- Individuelle application_name pro Rennen und Prozess; pg_blocking_pids muss
  genau den PID des ersten Backends als Blockierer des zweiten ausweisen.
  Ein beliebiger Lockwait oder zwei serielle Aufrufe reichen nicht aus.
- Der erste Prozess haelt seinen tatsaechlichen Lock am SQL-Ausfuehrungspunkt.
  Der zweite darf erst nach dessen Erwerb die konkurrierende Lockanfrage senden.
  Beim Adressrennen erreichen zusaetzlich beide Original-Vorpruefungen eine
  Barriere vor dem ersten Update. Keine erzwungene false-Konfliktpruefung.
- Barrieren, Haltepunkt und Future-Ergebnisse sind zeitbegrenzt; Freigabe,
  Barrierenabbruch und Listenerentfernung auch bei Beobachtungs-/Workerfehlern.
- Auch die ORM-Verbindungen der privaten Fixture erhalten connect_timeout=3,
  statement_timeout=15000, lock_timeout=10000 und
  idle_in_transaction_session_timeout=20000. Vorher galten die Grenzen nur fuer
  die administrativen CREATE-/DROP-Verbindungen; ein Worker konnte laenger haengen.
- Privater Runner waehlt nur die zum Modus gehoerenden Pflichtdateien:
  **Online neun Faelle, Single-user vier Faelle**. Ein uebersprungener Pflichtfall
  fuehrt auch bei ansonsten erfolgreichem pytest-Lauf zu Exit 1; bestehende
  Fehlercodes bleiben erhalten. Die allgemeine Regression darf ohne privaten
  Runner weiterhin alle **13** PostgreSQL-Faelle ueberspringen.

Die echte Ausfuehrung bleibt ausschliesslich in einem neuen privaten Cluster,
ohne bestehende DB-URL, externe Empfaenger oder App-Providerkonfiguration.
Hier keine erneute Socketprobe und keine Umgehung der bisherigen Sperre.

## Frische lokale Nachweise

Python 3.11.9 aus ABS-09, bestehender isolierter Audit-Bootstrap:

```text
run_existing_tests.py als audit_bootstrap laden, danach pytest mit:
tests/scripts/test_postgres_race_helpers.py
tests/scripts/test_postgres_runner.py
tests/scripts/test_migrate_deploy.py
tests/postgresql
tests/routes/test_google_address_uniqueness.py
tests/routes/test_google_email_verification.py
tests/routes/test_backup_code_login.py
tests/routes/test_merch_order_attempts.py
-q --tb=short --disable-warnings -p no:cacheprovider
```

**67 bestanden, 13 PostgreSQL-Faelle uebersprungen, 43 Warnungen, 13.18 s,
Exit 0.** Darin sechs neue Steuerungsfaelle, drei neue Skip-/Exitstatusfaelle,
vorhandene Runner-/Deployguards und passende Fachregression. Der erste Aufruf
benannte die Bestelltestdatei faelschlich unter services statt routes und fuehrte
keine Tests aus; korrekter Pfad oben, danach erfolgreiche gesamte Auswahl.
[Ausgabe](ABS_10_TESTERGEBNISSE.txt).

Modusauswahl separat gesammelt: **neun Online-/vier Single-user-Faelle**, beide
Collection-Aufrufe Exit 0. Gesamte Testsammlung ebenfalls erfolgreich:
**2947 Faelle gesammelt**, Exit 0.
Dies ist eine Collection, kein voller neuer Regressionserfolg und kein Rueckgriff
auf die zufaellig gleiche fruehere Testzahl des verlorenen Standes. Letzter voller
Lauf bleibt ABS-09: 2925 bestanden/acht damalige PG-Skips. Keine Zahlen addieren.
Keine Frontend-/Assetaenderung, daher kein neuer JS-/Assetlauf fuer dieses Paket.

## Nächste tatsaechliche Abnahme

In einer separaten geeigneten Umgebung mit bereits bereitgestellten PostgreSQL-
Binaer-/Sharedateien und den Projektabhaengigkeiten:

```text
python scripts/run_postgres_checks.py --pg-bin /pfad/zu/postgresql/bin --pg-share /pfad/zu/share/postgresql/17
python scripts/run_postgres_checks.py --pg-bin /pfad/zu/postgresql/bin --pg-share /pfad/zu/share/postgresql/17 --single-user
```

Erwartet: neun Online- und vier Single-user-Faelle wirklich ausgefuehrt, keine
Skips, beide Exit 0; Version, Commit, Schritte/Soll/Ist und redigierte Ausgabe
sichern. Ausfuehrungsfehler sind anschliessend konkret zu beheben. Keine weiteren
Ersatznachweise aus SQLite-/Threadsimulation als PostgreSQL-Abnahme ausgeben.

Weiterhin nicht abgedeckt: letzter Admin, weitere Tokenzwecke/Bestaetigungen,
Widerruf/Onboarding/Geraete-Upsert, Finanz-/Jahres-/Merch-Sperren, Reminder-
Reservation, volle Schema-/Altbestandkongruenz und Queryplaene. PG-01–06 bleiben
im unbelegten Umfang offen, ebenso BR-/OP-Gruppen. U1 nicht abgeschlossen.
PWA und Schema unveraendert; kein Push/Merge/Deploy oder echter Versand.
