# Gourmen PWA in Cursor fortsetzen

## Startauftrag für Cursor

> Arbeite an Gourmen PWA (`maxandul/gourmen_pwa`, Flask, Alembic, PostgreSQL,
> Railway). Verwende den GitHub-Branch
> `handoff/gourmen-cursor-20261212`. Der Branch baut auf dem isolierten
> CI-Commit `621a365` auf. Der lokale Stand `e10603a` mit vollständiger
> Quellhistorie bleibt separat im Wiederherstellungspaket erhalten. Lies zuerst `AGENTS.md`
> und unter `docs/initiatives/app-audit/` die Dateien `START_NEXT_AGENT.md`,
> `ABS_14_SCHEMA_AUSGLEICH.md` und `ABS_08_RELEASE_ENTWURF.md`. Für
> Detailfragen nutze den [isolierten CI-Lauf](https://github.com/maxandul/gourmen_pwa/actions/runs/48873415326).
>
> **Ziel und Phase.** Der Verbesserungsplan aus dem App-Audit ist in der
> Abnahme und Releasevorbereitung. Viele Funktions-, Rechte-, UX- und
> Robustheitspakete sind auf der Arbeitsbranch umgesetzt. Der aktuelle
> Arbeitsschritt ist die Abnahme des Upgrades für die tatsächlich laufende
> Datenbank (PG-06), danach folgen noch offene Browser-/PWA- und
> Betriebsabnahmen gemäss Release-Entwurf. Ziel ist ein überprüfbarer
> Release, der Vereinsdaten, Rechte und bestehende Fachabläufe erhält.
> Arbeite in zusammenhängenden Paketen mit Tests, Dokumentation und
> lokalen Commits. Migrationsdateien gehören in separate Commits.
>
> **Getesteter Stand.** Migration `e1420261211` nach `d0120261206`
> ergänzt fehlende Spalten und Enum-Werte, erhält vorbestehende Spalten
> und Werte und bricht bei unklaren Altbeständen ab. Auf PostgreSQL 17.12
> bestanden im isolierten GitHub-Lauf `48873415326` 17 Tests. Der
> strikte Schemaabgleich bleibt rot (316 exakte Unterschiede, u. a.
> Reihenfolgen, Objektnamen, Defaults und zusätzliche Bank-Unique-Constraint).
> Die beiden Spalten und alle erwarteten Enum-Werte sind im Test-Neuaufbau
> vorhanden. Beurteile verbleibende funktionale Unterschiede, statt sie
> pauschal auszublenden oder Tabellen für kosmetische Gleichheit umzubauen.
>
> **Produktionsstand.** Railway-Metadaten bestätigen `members.beitritt`
> als `date`, `events.billbro_closed` als `boolean` und
> `uq_bank_transactions_line_key`. Die Tabellen `drive_access_tasks`,
> `reminder_deliveries` und `merch_order_attempts` fehlen laut
> Katalogabfrage. GitHub-`master` stand zuletzt bei `d5aa4d5`, dessen
> Migrations-Head `a4b7c2d9e015` ist. Das ist ein Kandidat, kein verifizierter
> Datenbankstand. Von dieser Revision wären es 35 Schritte bis
> `e1420261211`. Das Deployment der laufenden App wurde durch die
> Tests nicht verändert.
>
> **Dein erster Auftrag.** Verwende das lokale Cursor-Terminal auf meinem
> privaten Rechner. Prüfe CLI, `railway whoami` und die Erreichbarkeit von
> `ssh.railway.com`. Falls Auth fehlt, starte den offiziellen
> Railway-Login und lass mich nur die Anmeldung bestätigen. Liefere mir
> die bestätigte Alembic-Revision, die Spaltentypen samt Nullbarkeit und
> die geordneten Werte von `funktion`, `eventtype`, `auditaction`.
> Die SQL-Abfrage unten ist dafür vorbereitet. ChatGPTs Cloud-Terminal
> scheiterte an der DNS-Auflösung für den SSH-Endpunkt, auch nach einer
> früher erfolgreich bestätigten CLI-Anmeldung. Vor Ort kann das anders sein.
>
> Railway-Ziel ist Projekt `bubbly-essence`, Environment `production`,
> Dienst `Postgres`. Verifiziere die Zuordnung im Railway-Konto und
> verwende anschliessend explizite IDs für den Zugriff.

> Probiere anschliessend den Upgrade-Pfad von der **bestätigten** Revision
> bis zum Ziel auf einem isolierten PostgreSQL-17-System mit synthetischen
> Altdaten. Bilde die bestätigten Schemaeigenschaften ab. Prüfe den
> Erhalt von Eintrittsdatum, BillBro-Abschluss, relevanten IDs,
> Finanzsummen und Constraints sowie den Abbruch bei unklaren Daten.
> Berichte, welche Abnahmepunkte noch fehlen. Fachentscheide bleiben
> bestehen: eine normalisierte Google-Adresse pro Mitgliedskonto,
> bisherige Reminder-Zeitfenster für diesen Release.
>
> **Produktionsgrenze.** Die Freigabe umfasst lesende Metadatenabfragen
> und isolierte Tests. Produktionsmigration, Deploy, Merge auf `master`,
> Restart und Änderungen an Railway-Diensten brauchen einen späteren
> ausdrücklichen Auftrag. Keine Mitgliederdaten, Zugangsdaten oder
> Verbindungs-URLs in Chat, Logs oder Git übernehmen. Die Datenbank
> bleibt privat. Bei einem erneuten Zugriffsfehler den konkreten
> Fehler nennen und die Releaseentscheidung offen lassen.

## Produktionsprüfung für den Agenten

Setze die drei PowerShell-Variablen auf die in Railway bestätigten IDs
und öffne die SSH-Verbindung zum PostgreSQL-Dienst.

```powershell
railway ssh --project $projectId --environment $environmentId --service $postgresServiceId
```

Im Dienst `psql -X -v ON_ERROR_STOP=1 -U "$POSTGRES_USER" -d "$POSTGRES_DB"`
öffnen. Die Variablen werden erst im Dienst ausgewertet. Danach:

```sql
BEGIN READ ONLY;
SET LOCAL statement_timeout = '5s';
SET LOCAL lock_timeout = '1s';
SET LOCAL idle_in_transaction_session_timeout = '15s';

SELECT current_setting('server_version') AS postgres_version,
       current_setting('transaction_read_only') AS read_only;

SELECT version_num FROM public.alembic_version ORDER BY version_num;

SELECT table_name, column_name, data_type, is_nullable
FROM information_schema.columns
WHERE table_schema = 'public'
  AND (table_name, column_name) IN
      (('members', 'beitritt'), ('events', 'billbro_closed'))
ORDER BY table_name, column_name;

SELECT t.typname, array_agg(e.enumlabel ORDER BY e.enumsortorder) AS labels
FROM pg_catalog.pg_type AS t
JOIN pg_catalog.pg_enum AS e ON e.enumtypid = t.oid
JOIN pg_catalog.pg_namespace AS n ON n.oid = t.typnamespace
WHERE n.nspname = 'public'
  AND t.typname IN ('funktion', 'eventtype', 'auditaction')
GROUP BY t.typname
ORDER BY t.typname;

ROLLBACK;
```

Der SQL-Block ist auf die vereinbarten Metadaten begrenzt. Seine Ausführung
gegen Produktion steht noch aus.
