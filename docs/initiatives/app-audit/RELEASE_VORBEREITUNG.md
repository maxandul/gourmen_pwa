# Release-Vorbereitung: lokale Kette live-faehig machen

Stand: 12.12.2026. **Nutzerentscheid:** Vor weiteren Paketen (U3-02 usw.) wird der
bestehende Stand von `codex/app-audit-implementation-plan` live-faehig gemacht.
Dieses Dokument ersetzt fuer die aktuelle Phase die Paketfolge im
[Umsetzungsplan](IMPLEMENTATION_PLAN.md); U3-02 ist zurueckgestellt, nicht verworfen.

## Ausgangslage

| | Stand |
|---|---|
| Live (Railway, Projekt `bubbly-essence`, nur Environment `production`) | `master` @ `d5aa4d5` (06.09.2026) |
| Arbeitsbranch | 110 Commits vor `origin/master`, baut linear darauf auf (Merge-Base `d5aa4d5`) |
| Live-DB | PostgreSQL **17.11**, Alembic **`a4b7c2d9e015`** (= Head von master) |
| Neue Migrationen | **22**, Head danach `u30120261021` |
| Neue ENV-Variablen / Abhaengigkeiten / Deploy-Konfiguration | **keine** (env.example, requirements.txt, runtime.txt, railway.json, start.sh, Procfile unveraendert) |

**Wichtig:** `railway.json` fuehrt bei jedem Deploy `scripts/migrate_deploy.py`
als `preDeployCommand` aus. Ein Merge auf `master` migriert also automatisch die
Live-DB. Schlaegt die Migration fehl, bricht das Deployment ab und die alte
Version laeuft weiter.

## Ergebnisse 12.12.2026

### 1. Live-DB, nur lesend

Zugang ueber `railway ssh` in den Postgres-Service (SSH-Schluessel
`gourmen-pc-claude` am 12.12.2026 mit Nutzerfreigabe registriert), Verbindung mit
`default_transaction_read_only=on`. Abgefragt: Version, Alembic-Stand, Schema ohne
Daten (`pg_dump --schema-only`), Anzahl Mailkollisionen. **Keine Personendaten
geholt, nichts geschrieben.**

- 0 doppelte Hauptmails nach Normalisierung: Migration `r05b20261018` bricht nicht ab.
- `members.beitritt` und `events.billbro_closed` existieren live wie im Modell.
- Die DB ist historisch nicht rein ueber Migrationen entstanden: auf leerer DB bricht
  die Alt-Migration `b09d3e9b4b86` ab (`type "funktion" does not exist`). Ein
  Migrationstest "von null" ist darum nicht moeglich; immer vom Live-Schema ausgehen.

### 2. Bekannter Schema-Drift (Altbestand, nicht durch diese Kette verursacht)

Live-Schema gegen Modelle von `master`: **26 Abweichungen**, alle schon heute live
und funktionsfaehig. Spaeterer Aufraeum-Kandidat (eigene Migration, eigener Auftrag):

- Indexnamen `idx_*` statt `ix_*` (merch_orders, merch_order_items, merch_variants),
  Unique als Constraint statt Index (bank_transactions.line_key, merch_orders.order_number)
- `members.funktion` und `merch_orders.status` als VARCHAR statt Enum-Typ
- `merch_*.updated_at` NOT NULL live, im Modell nullable
- `push_subscriptions`: `created_at/updated_at/last_used_at` als DATE statt
  TIMESTAMP, Schluessel VARCHAR(255) statt TEXT

### 3. Migrationstest auf echtem Live-Schema (lokal)

Live-Schema in eine lokale Wegwerf-PostgreSQL 16 eingespielt, Version
`a4b7c2d9e015` gesetzt, dann mit dem aktuellen Code: **22 × upgrade, 22 ×
downgrade, 22 × upgrade fehlerfrei**. Danach Vergleich Modell vs. DB: nur die 26
Altabweichungen plus ein Fehlalarm (`uq_members_primary_email_normalized`:
PostgreSQL normalisiert `trim()` zu `TRIM(BOTH ...)`, inhaltlich gleich). Die
neuen Migrationen fuehren keinen neuen Drift ein.

Grenzen: leere Tabellen (keine Live-Daten), lokal PG 16 statt 17. Die neuen
Migrationen sind fast ausschliesslich additiv; Datenumschreibung nur
`u204c220261018` (Berichtsstatus) und Typwechsel `participations.rank/points`
Integer→Float.

### 4. Lokaler Klicktest gegen migriertes Live-Schema

Synthetische Seed-Daten (`seed_test_data.py`, `seed_accounting_chart.py`,
`seed_merch_test_data.py`), App isoliert auf Port 5055. Als Mitglied und als
Admin rund 150 Seiten (Dashboard, Events, BillBro, GGL, Bereinigung, Profil,
Sicherheit, Merch, Belege, Admin, Mitglieder, Merch-Verwaltung, Buchhaltung und
alle dort verlinkten Unterseiten): **0 Serverfehler**. Schreibaktion
Bereinigung/Bewertung erfolgreich. Nicht geprueft: Bankimport mit CSV,
BillBro-Abschluss/Korrektur durch Organisator/Finanz, Mail/Drive/Push (lokal
blockiert), echte Geraete/PWA-Update.

`scripts/seed_test_data.py` hat einen eigenen Fehler (setzt `event_id` vor dem
Flush); `serve_local_postgres.py` umgeht ihn ohne Aenderung am Skript.

### 5. Gesamte Python-Regression

Auf HEAD `ecc7ab2` am 12.12.2026 mit `python docs/initiatives/app-audit/run_existing_tests.py`:
**1571 bestanden, 0 fehlgeschlagen**, 27771 Warnungen (ueberwiegend SQLAlchemy-2.0-
Deprecation `Query.get`), 923 s, Exit 0. JavaScript
(`node --test tests/js/sw_cache_isolation.test.cjs tests/js/merch_order_edit.test.cjs`):
**24/24 bestanden**. Damit ist der fehlende Gesamtnachweis nach c1b2/B02 erbracht
(SQLite, synthetische Daten).

## Reproduzieren

Wegwerf-Cluster ohne Passwort (PostgreSQL-16-Binaries sind lokal installiert):

```text
"C:\Program Files\PostgreSQL\16\bin\initdb" -D <tempdir>\pgdata -U postgres -A trust -E UTF8 --locale=C
"C:\Program Files\PostgreSQL\16\bin\pg_ctl" -D <tempdir>\pgdata -o "-p 55432 -c listen_addresses=localhost" -l <tempdir>\pg.log start
```

Live-Schema lesend holen (IDs: Projekt `8f18a3a2-e7fe-497c-8a10-05298062612e`,
Environment `075d495f-850c-46a8-99e1-9335ce342e0b`):

```text
railway ssh -p <projekt> -e <environment> -s Postgres 'PGOPTIONS="-c default_transaction_read_only=on" pg_dump -U "$PGUSER" -d "$PGDATABASE" --schema-only --no-owner --no-privileges' > prod_schema.sql
```

Vor dem Einspielen in PG 16 Zeilen `SET transaction_timeout`, `\restrict`,
`\unrestrict` entfernen, danach `insert into alembic_version values ('a4b7c2d9e015')`.
Dann [check_migrations_postgres.py](check_migrations_postgres.py)
`mig_prod up:head current compare down:a4b7c2d9e015 up:head` und
[serve_local_postgres.py](serve_local_postgres.py) fuer Seed und Klicktest.

Auswirkungen auf Mitglieder und Entscheide vor dem Release:
[RELEASE_AUSWIRKUNGEN.md](RELEASE_AUSWIRKUNGEN.md).

## Anpassungspaket 12.12.2026 (nach Nutzertest auf Staging)

Nutzer hat die Pflichtpunkte der [Testliste](STAGING_TESTLISTE.md) auf Staging
geprueft: "passt alles". Danach umgesetzt:

- **Keine erzwungene Neuanmeldung:** `AuthenticationService.load_user` uebernimmt
  rein numerische Alt-IDs, solange `auth_generation == '0'`, und schreibt die
  Session auf `id:0` um. Tests: `tests/routes/test_legacy_session_adoption.py`.
- **Dokumente offen:** `DocumentPermissionService` – nicht zugeordnet = alle
  aktiven Mitglieder lesen; Pflege Admin/`documents_manage`; Belege, Ordner-
  einschraenkungen und Eventsichtbarkeit gelten weiter (auch fuer Drive-Dateien
  ohne lokalen Datensatz). Bestehende Tests an die Regel angepasst.
- Login-Checkbox bewusst fuer die spaetere UX-Phase zurueckgestellt.

## Verbleibende Schritte bis Live (je mit ausdruecklicher Nutzerfreigabe)

0. ~~Config as Code fuer production umstellen~~ **erledigt 12.12.2026** (siehe unten).

1. ~~Aufraeumen~~ **erledigt 12.12.2026:** 42 verwaiste Bundles per `git rm` entfernt;
   `pwa.b29448bd.js` (heute live referenziert) bleibt fuer dieses Release, damit beim
   Deploy offene Seiten nicht ins Leere laden; im Folgerelease entfernen.
   Urspruenglich: 43 verwaiste `static/js/pwa.*.js` aus der Kette entfernen
   (nur `pwa.9af46541.js` ist im Manifest). Achtung:
   `scripts/prune_orphan_fingerprints.py` hat **keine Argumente und loescht sofort**,
   auch nicht versionierte fremde Dateien (`pwa.6af171c6.js`, `pwa.fa8699c7.js`
   muessen erhalten bleiben). Stattdessen gezielt `git rm` der versionierten Waisen.
2. **Optional:** Migrationstest auf einer lokalen Kopie der Live-Daten (enthaelt
   Mitgliederdaten; sensible Felder bleiben verschluesselt). Nur mit separater
   Nutzerfreigabe, Kopie danach loeschen.
3. ~~Backup der Live-DB~~ **erledigt 12.12.2026 22:17** (Nutzerfreigabe): voller
   `pg_dump` (Klartext-SQL, PG 17) ueber `railway ssh`, nur lesend, lokal unter
   `instance/` (gitignored, enthaelt Mitgliederdaten; nach dem Release sicher
   verwahren oder loeschen). Geprueft: Dump-Abschluss vorhanden, Zeilenzahlen
   aller 27 Tabellen identisch mit live. Wird zwischen Backup und Merge noch
   etwas in der Live-App erfasst, Backup erneuern.
4. **PR erstellt:** https://github.com/maxandul/gourmen_pwa/pull/28 (nicht gemergt).
4b. **Merge** von PR #28: Nutzer merged selbst oder gibt Merge frei.
5. **Nach Deploy:** `railway status`, Alembic-Stand `u30120261021` (lesend),
   `/health`, Logs, kurzer Klicktest durch Nutzer mit echtem Konto (Login, Event,
   BillBro, Buchhaltung). `CRYPTO_KEY` unveraendert lassen.
6. **Rueckweg:** Bei Problemen vorherigen Deploy in Railway erneut ausrollen.
   Ein DB-Downgrade ist lokal geprueft, aber einige neue Historien-Tabellen
   sperren ihren Downgrade, sobald sie Daten enthalten; im Zweifel Backup
   einspielen statt downgraden.

Danach mit dem Nutzer die weitere Richtung festlegen (restliche U3-Pakete oder
sichtbare U4-Arbeit) und den Dokumentationsaufwand pro Paket verringern.

## Staging-Umgebung (12.12.2026, Nutzerfreigabe)

Railway-Environment `staging` (ID `b07184e6-cc3f-416c-8b95-a5947dd2c61d`), leer
angelegt (keine Kopie von production): Service `web-staging` (ID
`3b9f75ab-2f38-4f5a-bb91-4ac4ecc6f345`, Branch `codex/app-audit-implementation-plan`)
und `Postgres-VuS8` (PostgreSQL 18, Template-Standard; live ist 17). Eigene neue
`SECRET_KEY`/`CRYPTO_KEY`; bewusst **keine** Mail-, Drive-, VAPID-, Maps-, Redis-
oder Cron-Variablen, kein Cron-Service. DB mit Live-Schema ohne Daten und
`alembic_version = a4b7c2d9e015` initialisiert, danach migriert der
preDeployCommand wie in production. Testdaten aus den Seed-Skripten, Passwort der
Testkonten zufaellig in `instance/staging_testlogin.txt` (Repo ist oeffentlich,
das Seed-Passwort also bekannt). Testablauf: [STAGING_TESTLISTE.md](STAGING_TESTLISTE.md).
Nach dem Test stoppen oder loeschen (laufende Kosten).

## Betriebsbefunde aus dem Staging-Aufbau

- **Config as Code laeuft aus:** production liest Build/Start/preDeploy aus
  `railway.json`. Railway meldet: veraltet, "Existing files keep working until
  2027-01-01"; fuer neue Services nicht mehr setzbar. Fuer staging wurden die
  Werte direkt als Service-Einstellungen gesetzt. **production umgestellt am
  12.12.2026 (Nutzerfreigabe):** `web` und `cron-reminders` tragen jetzt per
  `serviceInstanceUpdate` genau die bisher wirksamen railway.json-Werte (Builder
  NIXPACKS, Start `bash start.sh`, preDeploy `scripts/migrate_deploy.py`,
  Healthcheck `/health` 300 s); Cron-Zeitplan `0 9 * * *` und Restart `NEVER`
  unveraendert. Kein Deploy ausgeloest (letzter Deploy weiter 06.09.2026),
  `/health` live 200. Vorher-Zustand nur lokal gesichert. `railway.json` bleibt
  vorerst im Repo (identische Werte); nach dem 01.01.2027 entfernen oder durch
  `.railway/railway.ts` ersetzen. Dabei beachten: preDeploy laeuft in beiden
  Services; die Advisory-Lock in `migrate_deploy.py` serialisiert das.
- Neue Services starten mit Builder RAILPACK und dem Commit von master, nicht
  des angegebenen Branches; nach dem Anlegen `railway redeploy --from-source`.
- Ein Build scheiterte einmalig an `reportlab==4.0.9 (from versions: none)`; das
  Paket ist auf PyPI vorhanden und nicht zurueckgezogen (voruebergehende
  Indexstoerung). Bei Wiederholung im Release-Build erneut ausloesen.
- production-Service `web` hat einen eigenen Startbefehl in den Einstellungen
  (`gunicorn ... --workers=2`), der von `start.sh` (1 Worker, 8 Threads)
  abwich; durch die Umstellung ist dort jetzt `bash start.sh` gespeichert (das
  war schon vorher der wirksame Wert).

## Nach dem Release (12.12.2026)

**Live:** PR #28 als Merge-Commit `5795e37` (kein Squash, Migrationen bleiben
einzeln). `web` und `cron-reminders` SUCCESS, Alembic `u30120261021`, alle 12
Konten noch mit Zugangsversion `0` (Altsitzungen werden uebernommen), `/health`
200, keine Fehler in den Logs. Klicktest des Nutzers mit echtem Konto: "klappt alles".

**Aufraeumen (klein, je mit Nutzerfreigabe):**
- Backup `instance/prod_backup_2026-12-12_vor_release.sql` (echte Mitgliederdaten)
  sicher verwahren oder loeschen; Nutzer entscheidet.
- Railway-Umgebung `staging` loeschen oder stoppen, sobald nicht mehr gebraucht
  (laufende Kosten). Fuer kuenftige Releases ist sie nuetzlich.
- `static/js/pwa.b29448bd.js` im naechsten Release entfernen.
- `railway.json` nach dem 01.01.2027 entfernen (Werte stehen in den Service-Einstellungen).
- Offener Codex-Bot-Kommentar auf PR #28 ("Migrationen getrennt committen") ist
  unzutreffend: alle 22 Migrationen haben eigene Commits.

**Aufräumen erledigt (13.12.2026, nach UX-1):**
- 43 lokale und 14 GitHub-Branches gelöscht, die vollständig in master stecken
  (bzw. vollständig in einem behaltenen Branch). Behalten: siehe `AGENTS.md`, Abschnitt Branches.
- 14 verwaiste Hash-Dateien in `static/` entfernt (darunter `pwa.b29448bd.js`);
  die Dateien des vorherigen Live-Stands `0c54661` bleiben einen Release lang liegen.
- Lokale Prod-Backups: die drei älteren gelöscht, nur
  `instance/prod_backup_2026-12-13_vor_ux1b3.sql` bleibt.
- Offen bleiben: Railway-Umgebung `staging` (folgt derzeit `claude/ux-1b3-bausteine-e2019a`),
  `railway.json` nach dem 01.01.2027.

**Richtungsentscheid des Nutzers (offen):**
- (a) **Sichtbare UX-Phase:** u.a. Login-Checkbox "Angemeldet bleiben" vor die
  Felder (Autofill meldet sonst vorher an), weitere Verbesserungen, die Mitglieder merken.
- (b) **Restliche Audit-Pakete** gemaess [IMPLEMENTATION_PLAN.md](IMPLEMENTATION_PLAN.md),
  naechstes waere U3-02 (GGL-Rang im Dashboard bei Gleichstand).
- Lehre aus der Kette: kleinere Pakete, frueher releasen, Staging vor jedem Release
  vom Nutzer testen lassen, Dokumentationsaufwand pro Paket verringern.
