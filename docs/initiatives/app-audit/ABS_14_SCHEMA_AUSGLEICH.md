# PostgreSQL 17: Spalten und Enum-Werte nachführen

Am 11.12.2026 hat Railway die produktiven Spalten `members.beitritt`
(`date`) und `events.billbro_closed` (`boolean`) sowie den eindeutigen
Index `uq_bank_transactions_line_key` bestätigt. Abgefragt wurden
Tabellen- und Indexmetadaten. Der Inhalt von `alembic_version`, die
produktiven Enum-Wertelisten und die Nullbarkeit der beiden Spalten sind
noch zu prüfen. Der [vorherige Neuaufbau](ABS_13_SCHEMABEFUNDE.md)
zeigte beide Spaltenlücken und fehlende Werte in drei Enums.

Revision `e1420261211` folgt auf `d0120261206`. Sie ergänzt fehlende
Spalten und akzeptiert vorhandene Spalten mit erwartetem Typ und
Nullbarkeit. Ist `billbro_closed` in einem befüllten Bestand nicht
vorhanden, bricht sie ab, weil der Abschlussstatus nicht ableitbar ist.
Ein unbekanntes Eintrittsdatum bleibt NULL.

Die Revision ergänzt die fehlenden Werte der Enums `funktion`,
`eventtype` und `auditaction`. Sie benennt ein ungenutztes historisches
Label um, wenn die aktuelle Schreibweise fehlt. Sind beide Schreibweisen
bereits im Typ definiert, bleiben sie erhalten, sofern das historische
Label in den betroffenen Anwendungszeilen ungenutzt ist. Verwendete
historische Labels stoppen das Upgrade zur fachlichen Klärung. Die
Revision prüft diese Fälle vor der ersten Schemaänderung und begrenzt
das Warten auf Sperren auf zwei Sekunden. Ein automatisches Downgrade
ist gesperrt, weil die Revision auch vorbestehende Objekte übernimmt und
deren Rückbau Daten verlieren könnte.

Die isolierte PostgreSQL-Prüfung enthält den kompletten Neuaufbau, einen
vorbefüllten Bestand mit beiden Spalten und teilweise aktuellen Enums
sowie zwei Abbruchfälle mit Prüfung des erhaltenen Bestands.
Der strikte Katalogvergleich bleibt unabhängig davon verbindlich und
protokolliert auch Reihenfolgen, Namen und Serverdefaults.

[Isolierter GitHub-Actions-Lauf](https://github.com/maxandul/gourmen_pwa/actions/runs/48872802195)
auf dem bestehenden Testzweig `ci/gourmen-pg-acceptance`.

## Abnahme

[Massgeblicher Lauf auf PostgreSQL 17.12](https://github.com/maxandul/gourmen_pwa/actions/runs/48873415326)
mit Snapshot `621a365`. Backend, Migrationen, Skripte, Testcode, Workflow
und Abhängigkeiten sind identisch zum lokalen Quellstand `05f1b8b`.
17 Prüfungen bestanden, davon 13 online und vier im Einzelbenutzermodus.
Der einzige fehlgeschlagene Test ist der strikte Vergleich. Beide
Schemata enthalten 616 Spalten. Alle erwarteten Enum-Werte sind
vorhanden, bei drei Enums weicht die Reihenfolge ab. Die weiterhin 316
exakten Differenzen umfassen unter anderem 198 Spaltenpositionen,
11 weitere Default-Ausdrücke und den zusätzlichen eindeutigen Bankindex
samt Constraint. Das vollständige Urteil bleibt rot.

Die beiden früheren Läufe bestätigten Neuaufbau und Datenerhalt; ihre
Abbruchtests scheiterten beim Abfangen des CLI-Fehlers bzw. beim
Log-Capture. Der letzte Lauf ruft dafür Alembic direkt auf und prüft
Fehlermeldung, Revisionsstand und Datenerhalt. Acht lokale Runner- und
Revisionsgraphprüfungen bestanden ebenfalls.

Prüfprotokolle und Kataloginventare sind als Artefakte des massgeblichen CI-Laufs
und im Wiederherstellungspaket verfügbar. Die Railway-Deployments blieben
während der Tests identisch.
