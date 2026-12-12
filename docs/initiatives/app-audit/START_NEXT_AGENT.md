# Reproduzierbarer Einstieg nach Rekonstruktion

## Aktuell nach ABS-14

[Schemaausgleich e1420261211 und isolierte Abnahme](ABS_14_SCHEMA_AUSGLEICH.md).
Beide Spalten sind in der laufenden Datenbank bestätigt. Vor einem Release
die produktive Alembic-Revision, Enum-Wertelisten und die erwartete
Nullbarkeit prüfen. Rohdifferenzen des strikten Abgleichs separat bewerten.
Produktionsmigration und Release bleiben offen.

## Aktuelle Fortsetzung ABS-13 (massgeblich vor aelteren Abschnitten)

[PG17-Vollvergleich ausgefuehrt](ABS_13_POSTGRES17_SCHEMAVERGLEICH.md),
[konkrete Befunde](ABS_13_SCHEMABEFUNDE.md). Auf PostgreSQL 17.12 bestehen die
bisherigen 13 Faelle; neuer 14. Schema-Test bleibt rot. Zwei Spalten und aktuelle
Werte in drei Enums fehlen im Migrationsschema; 316 exakte Detaileintraege sind
keine 316 Funktionsfehler. Rohdaten und Namens-/Layoutklassifikation erhalten.
Naechstes Paket: datenvertraegliche Ausgleichsmigration fuer members.beitritt,
events.billbro_closed sowie Funktion-/Event-/Auditvertraege, mit Altbestandsguards.
Keine alten Daten, Sequenzen oder Tabellen fuer optische Kongruenz neu aufbauen.
45 lokale Steuerungs-/Migrationsguards bestanden, letzter getesteter Quellstand
06c4d1a und inhaltsgleicher CI-Snapshot 66a31cf. Isolierter Testbetrieb bleibt
freigegeben; aktuelle App/master/Deployments unveraendert. Keine Produktion.

## Aktuelle Fortsetzung ABS-12

[Echter PostgreSQL-Nachweis](ABS_12_POSTGRES_AUSFUEHRUNG.md): 13/13 vorbereitete
Faelle auf PostgreSQL 16.16 bestanden, ohne Skips. Fehlende historische Enum-
Anlage separat in 3f8dcb0 korrigiert. 28 lokale Zusatztests bestanden.
User hat isolierten Testbetrieb unter Bedingung unveraenderter aktueller App
freigegeben; Web/Cron bleiben master, produktive Deployment-IDs unveraendert.
CI-Snapshots 62db3a5/2f835e6 haben exakt denselben Dateibaum wie die jeweiligen
lokalen Quellen f5361e2/3f8dcb0; lokale Historie nicht auf Snapshots umstellen.
Der Freigabe-/Nichtausfuehrungsstand der aelteren ABS-10/11-Absaetze unten ist
damit Geschichte. Kein Merge/Deploy/Produktionsdatenbankzugriff beauftragt.
Naechstes begrenztes Paket PG-01: volle Modell-/Migrationskongruenz inklusive
Enumwerten und passende isolierte Testversion PostgreSQL 17, siehe ABS-12.

## Bewahrter Ausgang und bisherige Pakete

Stand 06.12.2026. Repository maxandul/gourmen_pwa.
Aktuelle Arbeitsbranch **recovery/app-audit-20261206**, Basis 1bda9a5 mit Vorfahr
5b6d28d. Die ursprüngliche codex/app-audit-implementation-plan bleibt erhalten.
Nicht auf master wechseln, keine verlorenen Commit-IDs voraussetzen.

AGENTS.md, AGENT_HANDOFF.md, IMPLEMENTATION_PLAN.md, README.md und
[Rekonstruktionsnachweis](RECOVERY_2026_12_06.md) lesen. Branch/HEAD/Status prüfen,
fremde Dateien erhalten. Vor Code relevante Anchor-Docs und konkrete Quellen lesen.

A-052, A-011/A-012/A-013, A-019, A-040, Icon-Sammler und private PostgreSQL-
Vorbereitung neu aufgebaut. D-01 bestätigt und lokal umgesetzt: pro normalisierter
nichtleerer Google-Adresse nur ein Konto, auch bei inaktiven/unverifizierten
Konten; bestehende Dubletten stoppen Migration ohne Datenänderung. D-02 bestätigt:
bisherige Reminder-Zeitfenster für diesen Release beibehalten, kein Nachholen.

Aktuelle Werte: PWA **3.16.93 / pwa.6a906ba6.js**, Schema-Head **d0120261206**,
64 Revisionen, zwei historische Basen/Merge. Migrationen separat committet:
7536f3f (a05220261129), 819c028 (d0120261206). Keine live angewandt.
Frische Testauswahl/Ergebnisse/Grenzen ausschliesslich im Rekonstruktionsnachweis;
frühere 2947-Ergebnisse des verlorenen Standes nicht übernehmen.

Fortsetzung nach bb6d2d4: [ABS-09](ABS_09_RUNTIME_DEPLOY.md) ergaenzt die
Zielruntime-/Installationsabnahme auf Python 3.11.9. chardet-Version gebunden,
Pre-Deploy-Lockverbindung bis Upgrade-Ende gehalten, authentifizierter
Runtimecheck mit Soll/Ist und Fehlerexit. Aktuelle zusaetzliche Ergebnisse und
Grenzen dort; Rekonstruktionszahlen nicht als neuer Lauf lesen.

Nächster Schritt: konkrete externe Abnahmen PG-01–06/BR-01–05/OP-01–06 aus dem
[Release-Entwurf](ABS_08_RELEASE_ENTWURF.md). Keine neue allgemeine lokale
Refactoringfolge. PostgreSQL-Socket-Sperre nicht erneut ausprobieren/umgehen;
vorbereiteten privaten Runner erst in passender isolierter Umgebung ausführen.
Aktuell keine weitere Fachentscheidung zu D-01/D-02 erfragen.

ABS-10 nach e220715: [PostgreSQL-Konkurrenzpaket](ABS_10_POSTGRES_KONKURRENZ.md)
mit nun neun Online-/vier nativen Pflichtfaellen vorbereitet. Exakter
Blockierer-PID, begrenzte Worker und Fehlerexit bei Pflicht-Skip; 67 lokale
Pruefungen bestanden, 13 PG-Skips. Kein PostgreSQL ausgefuehrt. Naechster Schritt
ist die echte Ausfuehrung in separater geeigneter Umgebung, keine weitere
ersatzweise Simulationsfolge. PostgreSQL hier nicht installiert.

ABS-11: [separate GitHub-Actions-Ausfuehrung](ABS_11_POSTGRES_CI.md) lokal
vorbereitet; Workflow nur auf ci/gourmen-pg-acceptance, zwei frische Jobs fuer
neun/vier Faelle. YAML/Bash geprueft, nichts gepusht/gestartet. Naechster Schritt
ist Benutzerfreigabe fuer einmaligen Testzweigpush und dadurch gestarteten Lauf;
die bisherige Pushsperre gilt bis dahin. Keine weitere Simulationsfolge.

Nur synthetische Daten, kein dotenv/ausgehendes App-Netz. App nicht normal starten,
keine vorhandene DB migrieren oder Secrets beschaffen. Kein Push ausserhalb des
freigegebenen isolierten Testbetriebs; kein Merge/Deploy,
Produktionszugriff, echter Versand, Schlüsselwechsel oder Start weiterer Agenten.
U1 und Gesamtinitiative bleiben bis relevanter externer Abnahme offen.

Letzte volle ABS-09-Auswahl auf **Python 3.11.9: 2925 bestanden, keine Fehler, acht
PG-Skips** (197 disjunkte Dateien, vier Prozesse), 247 JS und Assetcheck gruen.
19 Runtime-GETs bestanden; aktueller Nachweis in ABS_09_RUNTIME_DEPLOY.md.
