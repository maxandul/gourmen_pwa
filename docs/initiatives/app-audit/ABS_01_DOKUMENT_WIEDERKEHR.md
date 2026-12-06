# A-093 – Dokumentzuordnung bei Wiederherstellung

Lokale Umsetzung vom 18.11.2026 auf Basis `ddd460d`. Der passive Drive-Abgleich
behält die Dokumentzeile, wenn Drive die Datei als im Papierkorb meldet oder
sie bei einem direkten Lookup bzw. in einer vollständigen Liste fehlt. Die
additive Spalte `unavailable_since` wird in der separaten Migration `20c9181`
angelegt. Bestehende Zeilen behalten ihre IDs und Verknüpfungen.

- Dieselbe Drive-ID reaktiviert die bisherige Zeile. Uploader, Event,
  Erstellungszeit, Detail-URL und Klassifikation bleiben erhalten. Ein geänderter
  Elternordner wird übernommen. Tatsächlich neue Drive-Dateien werden weiterhin
  als externe Dokumente ohne lokale Uploader- oder Eventzuordnung eingelesen.
- Lokale Event-, Datei- und Ordnerrechte gelten auch für zurückgekehrte Dateien.
  Das Detail gleicht den Drive-Stand ab. Live-Listen behalten die Zuordnung und
  bieten Pflegeaktionen erst nach bestätigter Wiederkehr im App-Abgleich an.
  Der Download prüft Live-Metadaten und Elternordner, bevor er Bytes anfordert.
- Bei einem unvollständigen Abgleich bleiben fehlende Einträge unverändert.
  Erfolgreich gespeicherte Seiten bleiben erhalten. Neuere direkte
  Beobachtungen sind gegen die Abwesenheitsermittlung eines älteren
  Listenlaufs geschützt. Wiederholte Beobachtungen derselben Verfügbarkeit
  erzeugen keine weiteren Übergangs-Audits.
- Der Abgleich speichert Verfügbarkeitswechsel und Audit gemeinsam. Das
  bisherige Journal für ausdrückliche Löschung bleibt bestehen. Ein
  bereits gelöschter lokaler Altbestand wird durch die Migration nicht
  rückwirkend rekonstruiert.

Siehe den [Drive-Vertrag](../../capabilities/drive.md#9-sync-modell-drive-browser-modell)
für den Unterschied zwischen temporärer Abwesenheit, Archiv und bewusstem Löschen.

## Lokale Prüfung

180 Python-Prüfungen im isolierten Runner mit synthetischem SQLite und
ersetztem Drive-Transport. Darin sechs neue Fälle für Papierkorb/HTTP 404,
Rückkehr derselben Datei, Eventrechte, unvollständige Listen und
Migration. Downgrade und erneutes Upgrade bewahren den Dokumentdatensatz;
der Downgrade entfernt die Ausfallmarkierung. 241 JavaScript-Prüfungen
und Assetcheck bestanden. Produktive Migration und echte Drive-,
PostgreSQL- und Browserabnahmen stehen aus.
