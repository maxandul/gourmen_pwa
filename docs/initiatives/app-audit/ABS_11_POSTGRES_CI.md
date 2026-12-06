# ABS-11 – Separate PostgreSQL-Abnahme auf GitHub Actions

Stand 06.12.2026, nach 88d78b5 auf recovery/app-audit-20261206.
**Workflow lokal vorbereitet; noch nicht gepusht oder ausgefuehrt.**

## Konkreter Ausfuehrungsweg

In dieser Arbeitsumgebung fehlen PostgreSQL und ein verfuegbarer Docker-/Podman-
Dienst. Die dokumentierte Socket-Sperre wird nicht erneut getestet oder umgangen.
Die aus ABS-10 bereitstehenden neun Online-/vier nativen Faelle sollen deshalb
auf zwei frischen GitHub-hosted Maschinen statt auf dieser Maschine laufen.

Vorbereitete Datei: `.github/workflows/postgres-acceptance.yml`.

- Ausloeser ausschliesslich Push auf **ci/gourmen-pg-acceptance**. Keine PR-,
  Schedule-, master- oder Produktionsausloeser in diesem Workflow. Kein Merge,
  Deploy, Nachrichtentransport oder Zugriff auf eine vorhandene Datenbank.
- Zwei getrennte Jobs auf ubuntu-24.04: online und single-user, beide maximal
  15 Minuten. Python exakt 3.11.9; vorhandene requirements.txt installieren und
  pruefen, installierte Pakete im Protokoll festhalten.
- Vorinstallierte PostgreSQL-Binaer-/Sharepfade mit pg_config ermitteln und
  pruefen; keinen Systemcluster starten und kein sudo/apt verwenden. Der
  vorhandene private Runner erzeugt je Job ausschliesslich einen eigenen
  temporaeren Cluster ohne TCP und mit privatem Unix-Socket im Online-Modus.
- Die aktuelle offizielle Ubuntu-24.04-Imageinventur nennt PostgreSQL 16.16;
  die tatsaechliche Version und Imageversion werden aufgezeichnet. Keine
  Behauptung einer Abnahme auf PostgreSQL 17 oder der unbekannten produktiven
  PostgreSQL-Version. Versionskongruenz vor Freigabe bleibt gesondert offen.
- Exakten gepushten Commit auschecken und gegen GITHUB_SHA pruefen. Drei
  offizielle GitHub-Actions auf per git ls-remote gepruefte Commit-SHAs binden,
  contents:read und persist-credentials:false. Keine Repository-/Umgebungs-
  Secrets in den Workflow uebernehmen.
- Commit, Python, PostgreSQL, Imageversion und erwartete Alembic-Heads als
  Metadaten; Installations-/Dependency-/Pruefausgabe als Artefakte fuer 14 Tage.
  Artefaktversuch auch nach Fehler; pipefail erhaelt den echten Fehlerexit bei tee.
  Beide Jobs duerfen unabhängig ihren Befund liefern, kein fail-fast.

## Geprueft und noch offen

YAML mit vorhandener PyYAML 6.0.3 gelesen; alle drei Shellbloecke mit bash -n
geprueft. Ausloeser, read-only-Berechtigung, feste Action-SHAs, beide Modi,
Runner und Timeout lokal kontrolliert. git diff --check erfolgreich.
Keine neue App-/Schema-/Frontend-Aenderung; keine erneute Fachregression fuer
eine reine CI-Konfiguration. Fruehere ABS-09-/10-Ergebnisse bleiben deren
Nachweise, kein neuer PostgreSQL-Erfolg aus dieser Konfiguration.

Der Remote-Testzweig war bei der lesenden Pruefung noch nicht vorhanden.
Vor Push erneut vergleichen; kein Force/Reset oder Ueberschreiben vorhandener
Arbeit. Bestehende lokale Branchkette und Originalbranch bleiben erhalten.

## Freigabe, die fuer den naechsten Schritt benoetigt wird

Die Projektuebergabe START_NEXT_AGENT.md schliesst Push/Merge/Deploy aus. Dieses
Paket erteilt selbst keine Ausnahme. Der konkrete naechste Auftrag benoetigt
Benutzerfreigabe fuer **einmaligen Push des gesicherten aktuellen Commits auf
ci/gourmen-pg-acceptance und den dadurch gestarteten GitHub-Actions-Prueflauf**.
Kein Pull Request oder Merge fuer diesen Trigger erforderlich. Zwei Testjobs
verbrauchen GitHub-Actions-Laufzeit.

Nach Freigabe: exakten finalen Commit und unveraenderte Ausgangsbranch pruefen,
Testzweig ohne Force anlegen/pushen, beide Jobs beobachten und deren Artefakte
herunterladen. Tatsächliche Fehler konkret beheben, erneut pruefen und jeden
weiteren noetigen Push vom Umfang der erhaltenen Freigabe abgleichen. Erst nach
wirklich ausgefuehrten neun/vier Faellen ohne Skips einen PG-Teilnachweis
festhalten. Kein automatisches Schliessen von PG-01–06, BR-/OP-Gruppen oder U1.

## Primaerquellen der CI-Ausfuehrungswahl

- [GitHub: push-Workflow auch ohne Merge auf Defaultbranch und Branchfilter](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows#push)
- [Offizielles Ubuntu-24.04-Runnerinventar](https://github.com/actions/runner-images/blob/main/images/ubuntu/Ubuntu2404-Readme.md)
- Action-SHAs am 06.12.2026 direkt aus den offiziellen Git-Repositories gelesen:
  checkout v4: 11d5960a326750d5838078e36cf38b85af677262;
  setup-python v5: a26af69be951a213d495a4c3e4e4022e16d87065;
  upload-artifact v4: ea165f8d65b6e75b540449e92b4886f43607fa02.
