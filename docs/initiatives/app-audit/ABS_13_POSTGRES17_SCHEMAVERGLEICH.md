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
