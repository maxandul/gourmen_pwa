# Schemaabgleich PostgreSQL 17 – Befunde und Einordnung

Stand 06.12.2026. **Der Vergleich ist ausgefuehrt; die Schemata sind nicht identisch.**
Die Befunde betreffen zwei frisch erzeugte, isolierte Testdatenbanken. Das
laufende Produktionsschema wurde nicht abgefragt oder veraendert. Produktions-
Deployments und master blieben unveraendert.

Referenz: aktuelle SQLAlchemy-Modelle ueber create_all. Gegenstand: Original-
Alembic-Kette bis d0120261206. Beide auf PostgreSQL 17.12/Python 3.11.9.
Alle 61 Anwendungstabellen/Relationen vorhanden; Modell 616 Spalten,
Migrationsschema 614. Unterstuetzte Katalogbereiche vollstaendig abgefragt,
keine unerkannten Aggregate/Fremdtabellen/weiteren Schemas.

## Zuerst zu behebende strukturelle Luecken

| Objekt | Befund im Migrationsschema | Bedeutung fuer diese frisch aufgebaute DB |
|---|---|---|
| members.beitritt | Datumsspalte fehlt; Modell erwartet sie nullable | ORM-Abfragen auf das aktuelle Mitgliedermodell koennen bereits beim SELECT scheitern. Keine unbekannten Eintrittsdaten aus einem blossen Jahr erfinden. |
| events.billbro_closed | Boolspalte fehlt; Modell erwartet NOT NULL | Aktuelles Eventmodell/BillBro-Abschlusszustand nicht vollstaendig abbildbar. Fuer Altbestand keinen geschlossenen/bezahlten Zustand unbesehen auf offen setzen. |
| Enum funktion | VEREINSPRAESIDENT, MARKETINGCHEF, REISEKOMMISSAR fehlen; PRAESIDENT und MARKETINGKOMMISSAR sind historische Labels | Aktuelle Vereinsfunktionen sind nicht vollstaendig speicherbar. Historische Bezeichnungen brauchen eine explizite, datenvertraegliche Umstellung. |
| Enum eventtype | MONATSESSEN und GENERALVERSAMMLUNG fehlen; historisches ESSEN vorhanden | Aktuelle Eventtypen sind nicht vollstaendig darstellbar. Historische Typen nicht blind entfernen oder Events umklassifizieren. |
| Enum auditaction | 21 aktuelle Aktionen fehlen; gemeinsame Reihenfolge weicht ab | Auditaktionen koennen in diesem neu aufgebauten Schema abgewiesen werden. Erweiterung getrennt von einer bedeutungslosen kosmetischen Umordnung beurteilen. |

Die Folgen sind aus den gemessenen Katalogluecken und den aktuellen ORM-
Definitionen abgeleitet; dies ist kein Nachweis eines Fehlers der laufenden App.
Alle fehlenden Auditlabels stehen maschinenlesbar im vollstaendigen Vergleich.

## Weitere Unterschiede differenziert behandeln

Der strikte Vergleich liefert **316 Detaileintraege**, nicht 316 bestaetigte
Funktionsfehler. Einzelzaehlungen unten ueberlappen teilweise und werden nicht
zu einer vermeintlichen Fehlerzahl addiert.

| Art | Ergebnis | Konsequenz |
|---|---|---|
| Spaltenreihenfolge | 196 Positionsunterschiede | Physisches Layout ist historisch gewachsen. Kein Tabellenneubau allein fuer optische Gleichheit; Verbraucher mit positionsabhaengigem SQL gesondert beurteilen. |
| Constraints | 26 namensverschiedene Paare mit identischer Definition, Deferrierbarkeit und Validierung | Nicht allein wegen des Namens umbenennen/entfernen. Keine fehlende Modell-PK-/FK-/Checkdefinition nach dieser Paarung. |
| Indizes | 15 namensverschiedene Paare mit gleicher Definition und gleichen Eigenschaften | Praedikate, Eindeutigkeit und Gueltigkeit wurden mitverglichen; diese Namen sind keine automatisch bestaetigte Funktionsluecke. |
| Sequenzen | Acht namensverschiedene Paare mit gleicher Definition und Spaltenbindung; acht entsprechende nextval-Referenzen | Erwartete Folge der Legacy-Tabellenumbenennung. Zaehlerstaende wurden nicht gelesen oder zurueckgesetzt; historische Sequenzen nicht fuer einen gruenen Test neu aufbauen. |
| Serverseitige Defaults | Elf weitere Abweichungen; Migrationsschema besitzt Defaults, die im Modell nicht als server_default deklariert sind | Gegen die beabsichtigten Insertvertraege pruefen. Modelle verwenden teils Python-Defaults; keine automatische Loeschung der DB-Defaults. |
| Bank-Line-Key | Zusaetzliche UNIQUE-Constraint uq_bank_transactions_line_key samt Index | Modellreferenz hat bereits einen eindeutigen Line-Key-Index. Zusaetzliche Absicherung/Consumer vor einer Bereinigung pruefen; nicht blind entfernen. |

Es wurden keine Regeln zur Beschaffung eines gruenen Ergebnisses aufgestellt:
Die Klassifikation aendert **passed=false** nicht. Beide Rohinventare, alle Namen,
Ausdruecke, Enumreihenfolgen und Abweichungen bleiben erhalten. Auch eine
spaeter begruendet akzeptierte Differenz muss nachvollziehbar dokumentiert werden.

## Nachweise

[GitHub-Lauf](https://github.com/maxandul/gourmen_pwa/actions/runs/47672942008):
Online neun Tests bestanden, neuer vollstaendiger Schema-Test fehlgeschlagen;
nativ vier Tests bestanden, keine Skips. Die bisherigen 13 Pruefungen bleiben
also erfolgreich; der neue 14. Fall macht die zuvor nicht geprueften Luecken sichtbar.

- [Vollstaendiger Vergleich samt reproduzierbarer Klassifikation](evidence/pg17_run_47672942008/online/schema-comparison.json)
- [Schemareferenz aus Modellen](evidence/pg17_run_47672942008/online/schema-model.json)
- [Schema aus Migrationen](evidence/pg17_run_47672942008/online/schema-migrated.json)
- [Online-Prueflog](evidence/pg17_run_47672942008/online/postgres.txt)
- [Versionen und Commit](evidence/pg17_run_47672942008/online/metadata.json)
- [Produktionsabgrenzung](ABS_13_PRODUKTIONSABGRENZUNG.json)

Naechstes begrenztes Umsetzungspaket: datenvertraegliche Ausgleichsmigration fuer
die zwei fehlenden Spalten und die drei Enumvertraege, mit Altbestandstests und
Abbruch bei unklaren Bestandswerten. Namens-/Layoutunterschiede getrennt davon
beurteilen; keine Produktionsmigration oder Releasefreigabe aus diesem Bericht.
