# ABS-13 – PostgreSQL 17 und vollstaendiger Anwendungsschemavergleich

Stand 06.12.2026. Benutzerauftrag: PostgreSQL 17 und vollstaendiger Schemaabgleich;
laufende App darf nicht beeintraechtigt werden. Arbeit bleibt auf der bewahrten
lokalen Kette; Veroeffentlichung ausschliesslich auf ci/gourmen-pg-acceptance.

## Pruefvertrag

Zwei frisch angelegte private Datenbanken auf demselben PostgreSQL-17-Cluster:
eine ueber die Original-Alembic-Kette, eine ueber db.metadata.create_all. Keine
Bestands-/Produktionsdaten oder Providerkeys. Keine normalen Appstarts und keine
Socketprobe auf der lokalen Arbeitsmaschine. PostgreSQL 17 wird ausschliesslich
auf den kurzlebigen GitHub-hosted Testmaschinen installiert; create_main_cluster
ist false, start_conf disabled. Der eigene unprivilegierte Runner initialisiert
seinen isolierten temporaeren Cluster ohne TCP.

Inventar aus PostgreSQL-Katalogen fuer das Anwendungsschema public: Relationen,
Spalten inklusive Reihenfolge/Typ/Nullbarkeit/Default/Identity/Generated/Collation,
PK/Unique/FK/Check/Exclusion-Constraints inklusive Namen und Deferrierbarkeit,
Indexdefinitionen/Prädikate/Eindeutigkeit/Gueltigkeit, Enumlabels samt Reihenfolge,
Sequenzdefinitionen und Spaltenbindung (ohne Zaehlerstaende), Views, Funktionen,
Trigger, RLS-Policies, Domains und Extensions. Weitere benutzerdefinierte Schemas,
Aggregate/Rangetypen/Fremdtabellen werden als nicht unterstuetzte Objekte gemeldet
und koennen keinen gruenen Vergleich erzeugen. Systemkataloge/Rollen/Tablespaces
sind keine vom ORM modellierte Anwendungsschemadefinition.

Nur Alembics Buchhaltungstabelle wird ausgeschlossen. Keine pauschalen
Namens-/Enum-/Default-Ausnahmen und keine als Erfolg kaschierten Abweichungen.
Namen und physische Reihenfolge koennen harmlose Unterschiede produzieren;
sie werden trotzdem vollstaendig gespeichert und sind spaeter getrennt zu bewerten.
Inventare und jede exakte Abweichung werden vor dem Fehlerassert in drei JSON-
Dateien gesichert, auch bei rotem Vergleich. Dateninhalte werden nicht gelesen.

Zuerst alle Unterschiede erheben; keine automatische Datenbereinigung,
Typ-/Constraintloeschung oder nachtraegliche Sollanpassung fuer einen gruenen Test.
Fachlich relevante Abweichungen konkret pruefen und gegen bestehende Vertraege
abgleichen. Kein pauschales Release-Gruen aus einem erfolgreichen Teilvergleich.

Primaerquellen der Installation:
[offizielles PostgreSQL-Ubuntu-Repository](https://www.postgresql.org/download/linux/ubuntu/),
[postgresql-common Clusterkonfiguration](https://manpages.debian.org/testing/postgresql-common/pg_createcluster.1.en.html).

## Tatsaechliche Ausfuehrung und Ergebnis

Die bisherigen 13 Faelle bestehen auf **PostgreSQL 17.12**. Der zusaetzliche
vollstaendige Schema-Test ist **rot**: 316 exakte Detaileintraege, darunter zwei
fehlende Spalten und drei abweichende Enumdefinitionen. Keine Skips; keine
Produktionsauswirkungen. [Einordnung und konkrete Befunde](ABS_13_SCHEMABEFUNDE.md).
Der Auftrag zum Vergleich ist damit ausgefuehrt, die Schemaangleichung ist
bewusst nicht als erledigt oder freigegeben markiert.

| Lauf | Ergebnis |
|---|---|
| 47671971972 | Installation vor Tests gestoppt: PG17-Paketquelle fehlte. Offizielle PGDG-Quelle danach mit Fingerprintpruefung eingebunden. Kein DB-Nachweis aus diesem Lauf. |
| 47672184622 | PG17.12 installiert, beide Inventare erhoben. Online acht bestanden/ein erweiterter Schemafall fehlgeschlagen; nativ vier bestanden. Initiale Rohbefunde gesichert. |
| 47672942008 | Bestehende Migrationskettenpruefung und neuer Vollvergleich getrennt. Online neun bestanden/ein Vollvergleich fehlgeschlagen (4 Warnungen, 4.46 s); nativ vier bestanden (0.91 s). Alle 316 Rohdifferenzen erhalten, Namens-/Layoutklassifikation reproduzierbar, kein Gruen-Override. |

[Finaler Lauf](https://github.com/maxandul/gourmen_pwa/actions/runs/47672942008).
Artefakte der beiden DB-Laeufe heruntergeladen und gegen die GitHub-SHA256-
Digests geprueft, dann im Repository gesichert. Logdateien lokal als .txt
benannt, um sie ohne .gitignore-Ausnahmen dauerhaft aufzunehmen.

Finale Artefaktdigests: online
95ea1cf0bfad420857d83ae7e9eeea1a3d7186ca6e26319ebc3204c5de3a4cb1;
nativ 83c9f2ec09dd605c1a14a11b47da0e73ad99212983c47f19de6d293a9996fb8a.

Lokale Pruefsteuerung: **45 Tests bestanden in 0.12 s**, Python 3.11.9,
isolierter Audit-Bootstrap. Auswahl tests/scripts/test_schema_inventory.py,
test_postgres_runner.py, test_postgres_race_helpers.py, test_migrate_deploy.py
und tests/models/test_historical_funktion_bootstrap.py. Kein neuer voller
App-/JS-/Browserlauf behauptet. Workflow-YAML, Shellbloecke und eingebettetes
Python lokal geprueft. Zwischenlaeufe 42/44 nicht hinzuaddieren.

Der neue evidence-dir-Parameter des privaten Runners gibt den Pruefberichten ein
explizites Ausgabeziel; keine Provider-/DB-Konfiguration wird uebernommen.
Schema-Pruefung ist lesend gegen die beiden frisch erzeugten Referenzdatenbanken.
Versionen/Head, Constraints/Enums/Defaults/Indizes werden nicht durch pauschale
Autogenerate-Ausnahmen verdeckt. Teilvergleiche und erklaerte Namensunterschiede
ersetzen den fehlgeschlagenen exakten Gesamtvergleich nicht.

## Quellenidentitaet und Produktionsabgrenzung

Letzter getesteter lokaler Quellcommit: 06c4d1a35b4401f7c772262dacaec3c1d56bb0b5.
Inhaltsgleicher API-Snapshot: 66a31cfe86b91ae4730be8f9dd1a6db10a895020.
Git-Dateibaum beider Quellen: 93520feb931584bd47eb5f701b29206e27107be6.
Lokale Historie nicht auf die API-Snapshots umstellen.

Vor und nach diesen Tests wurden ausschliesslich lesende Railway-Metadaten
verglichen: alle vier produktiven Deployment-IDs und Quellen unveraendert,
Status jeweils SUCCESS, Web/Cron weiterhin master. Remote master unveraendert
d5aa4d53a043bbd54ad4928ed599d9dcb48fbd23.
[Metadatennachweis](ABS_13_PRODUKTIONSABGRENZUNG.json). Keine Live-DB-Abfrage,
Migration, Konfigurationsaenderung, Merge, Deployment oder Nachricht.
Die Installation mit sudo/apt betrifft ausschliesslich die frischen GitHub-VMs.
