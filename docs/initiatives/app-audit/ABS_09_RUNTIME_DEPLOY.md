# ABS-09 – Zielruntime und Migrationssperre

Stand 06.12.2026. Fortsetzung auf recovery/app-audit-20261206 nach bb6d2d4.
Begrenztes Abnahmepaket fuer OP-06 und den offenen Pre-Deploy-Vertrag aus ABS-08;
keine neue allgemeine Refactoringfolge, keine Produktion oder PostgreSQL gestartet.

## Vertrag und konkrete Befunde

Neuinstallation der unveraenderten Zielruntime Python 3.11.9 in eine frische,
separate Umgebung; Installation aus requirements.txt, Abhaengigkeitspruefung,
Importe und synthetische App-/GET-Pruefungen. Kein normaler Serverstart,
kein dotenv, keine bestehenden Datenbanken, Providerkonfiguration oder Nachrichten.
Downloads nur fuer Interpreter und Pakete, App-Regression ohne ausgehendes Netz.

Drei konkrete Korrekturen aus dieser Abnahme:

- scripts/migrate_deploy.py gab die Verbindung mit der sessiongebundenen
  PostgreSQL-Advisory-Sperre vor upgrade() an den Pool zurueck und versuchte die
  Freigabe mit einem neuen Checkout. Gleiche DB-Session war damit nicht
  garantiert; Poolrueckgabe beendet einen Session-Lock nicht. Nun bleibt genau
  diese Verbindung waehrend des gesamten Upgrades reserviert. Freigabe und
  Commit auf derselben Verbindung, auch bei Upgradefehler/Unterbrechung.
  Bei unklarem Erwerbs-/Freigabezustand Verbindung invalidieren; falsche
  Unlock-Rueckmeldung ist ein Fehler. Exit 0 erst nach erfolgreicher Freigabe.
- Frische requirements-Installation zog ueber reportlab 4.0.9 das unbeschraenkte
  chardet 7.7.0 ein. requests 2.32.4 prueft zur Importzeit chardet >=3.0.2,<6
  und warnte trotz erfolgreichem Metadatencheck. chardet==5.2.0 explizit
  festgelegt, keine bestehenden direkten Bibliotheken aktualisiert. Importe
  danach auch mit Warnungen als Fehler erfolgreich.
- check_runtime.py verwendete eine alte numerische Loginidentitaet und bewertete
  Statuscodes nicht. Jetzt auth_id() aus dem bestehenden Testvertrag verwenden;
  geschuetzte Seiten muessen tatsaechlich 200 liefern, Legacy-Weiterleitungen
  muessen genau zum BillBro-Tab fuehren, Buchhaltung ist fuer die synthetische
  Mitgliedsrolle 403. Interpreter gegen runtime.txt pruefen und bei Abweichung
  oder fehlerhaftem GET Exit 1. Kein gegruenter Loginredirect. Ausgabeziel ist
  mit --output waehlbar; statische Templateinventur getrennt von ausgefuehrten GETs.

Keine Schema-, Fach-, Rechte- oder UI-Aenderung; PWA 3.16.93/pwa.6a906ba6.js und
Schema d0120261206 bleiben erhalten. Neue Sperrlogik aendert weder Alembic-Graph
noch Migrationsinhalte. Keine Live-Anwendung von Migrationen.

## Ausgefuehrte Pruefungen

Frische Linux-x86_64-Umgebung, CPython 3.11.9; 82 Pakete installiert.
[Installierter Abhaengigkeitsstand](ABS_09_RUNTIME_DEPENDENCIES.txt).
`uv pip check` erfolgreich. Importe requests/reportlab/psycopg/Pillow/
googleapiclient/icalendar/gunicorn unter `python -W error` erfolgreich.

[App-/GET-Protokoll](ABS_09_RUNTIME_CHECKS.json): 202 registrierte Routen,
19/19 erwartete Antworten einschliesslich authentifizierter Seiten und
beabsichtigter Ablehnung/Weiterleitung. Zwei statisch referenzierte fehlende
Templates gehoeren zu den weiterhin nicht registrierten Blueprints demo/stats;
kein aktiver GET betroffen. Erster Smoke-Lauf meldete erwartungsgemaess Exit 1:
Die zuerst angenommenen 200 fuer / und den Legacy-Rechner waren falsch. Gegen
bestehende Routevertraege korrigiert (Dashboard-/BillBro-Weiterleitung), erneut
alle 19 erfolgreich; App-Verhalten dafuer nicht geaendert.

Zehn neue isolierte Deploytests: gleiche gehaltene Session beim Upgrade,
Freigabe nach Fehler und anschliessender Retry, Fehler bei Lock/Commit/Unlock,
fehlender Lockbesitz, Unterbrechung und Nicht-PostgreSQL-Skip ohne Appstart.
Alle zehn bestanden; dies ist ein Controller-/Connectionpool-Vertragsnachweis,
kein PostgreSQL-Parallelitaetsbeleg.

Vollstaendige Zielruntime-Regression: **2925 bestanden, acht PostgreSQL-Skips,
keine Fehler, 6168 Warnungen**, alle vier Prozesse Exit 0. 2933 gesammelte Faelle
in 197 disjunkten Dateien, einschliesslich der zehn neuen Deploytests; keine
Addition ueberlappender Zwischenlaeufe. [Auswahl](ABS_09_TESTAUSWAHL.csv),
[Ergebnisse](ABS_09_TESTERGEBNISSE.txt).

| Gruppe | Bestanden | PG-Skips | Warnungen | Dauer |
|---|---:|---:|---:|---:|
| 1 | 727 | 4 | 1518 | 267.54 s |
| 2 | 728 | 3 | 1572 | 274.24 s |
| 3 | 730 | 1 | 1536 | 255.67 s |
| 4 | 740 | 0 | 1542 | 282.94 s |

Ausfuehrung mit `/workspace/scratch/81bb835e5d29/runtime-311/bin/python`,
run_existing_tests.py als audit_bootstrap geladen, danach pytest mit den Dateien
der jeweiligen CSV-Gruppe und `-q --tb=short --disable-warnings -p no:cacheprovider`.
**247 JavaScript-Pruefungen bestanden, Assetpruefung erfolgreich.**

Reproduktion nach Abhaengigkeitsinstallation mit Python 3.11.9:

```text
python docs/initiatives/app-audit/check_runtime.py --output /tmp/gourmen-runtime.json
python docs/initiatives/app-audit/run_existing_tests.py
node --test tests/js/*.test.cjs
python scripts/check_assets.py
```

## Verbleibende Abnahmen

OP-06 nur hinsichtlich separater Zielruntime-Installation/Import/SSR ergaenzt;
Railway-Buildimage, echter Web-/Cronprozess, Bild-/Inhaltsrechte und alte Clients
bleiben offen. Fuer die Migrationssperre weiterhin echte PostgreSQL-Verbindungen
und konkurrierende Prozesse pruefen: zweiter Deploy muss bis zur Freigabe warten,
auch nach erstem Upgradefehler; pg_stat_activity/pg_locks und erfolgreicher Retry
als Beleg. Keine erneute Socketprobe, keine bestehende externe DB als Ersatz.
PG-01–06, BR-01–05 und OP-01–06 bleiben im jeweils noch unbelegten Umfang offen.
Keine Veroeffentlichungsfreigabe aus lokalem Teststand ableiten.
