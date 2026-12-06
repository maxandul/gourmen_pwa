# A-091/A-092 – Drive-Fehler und Upload-Zuordnung

Lokaler Abgleich vom 18.11.2026 auf Basis `f5b1941`.

## A-091 – Drive-Fehler im Dokumentbereich

Bei Umbenennung, Metadatenabruf, Upload und Admin-Abgleich konnten ungefilterte
API- oder Transportfehler an den bestehenden `DriveError`-Handlern vorbeigehen.
Betroffene Dokumentoperationen übersetzen jetzt HTTP- und Transportfehler mit
festen Meldungen. Bestehende Validierungs-, Quota- und Wiederholungsregeln werden
weiterverwendet. Der Fehlervertrag der Suche auf späteren Seiten und in
Trefferpfaden war bereits umgesetzt und ist erneut mitgeprüft.

- Umbenennung mit HTTP 403 führt zurück zum Ordner mit Fehlermeldung. Zeitstempel
  und Erfolgs-Audit bleiben unverändert.
- Scheitert nur der Abgleich, zeigt die Detailroute einen Hinweis, sofern die
  Metadaten danach lesbar sind. Scheitert auch ihr Abruf, antwortet die Route
  mit HTTP 503. Eine erneute Anfrage kann die Detailansicht wieder laden.
- Scheitert der Uploadtransport, öffnet die Route das vorhandene Korrekturformular
  mit HTTP 503. Quota bleibt eine eigene Meldung. Ist der Upload bereits
  gespeichert und scheitert nur der Namensabruf, folgt die Erfolgsbestätigung
  ohne Dateinamen.
- Scheitert das Lesen des Dateinamens vor dem Löschen, kehrt die Route mit
  Fehlermeldung zur Detailansicht zurück. Dokument und Löschhistorie bleiben
  erhalten und es wird kein Transport zur Löschung ausgeführt.
- Beim 403 auf der zweiten Abgleichseite bleibt die erste Seite gespeichert,
  die Bereinigung verwaister Einträge unterbleibt und das Admin-Dashboard
  meldet den Abbruch. Der erfolgreiche Wiederholungslauf übernimmt den
  bereits importierten Datensatz mit derselben ID.

Der [Drive-Vertrag](../../capabilities/drive.md#fehler-beim-drive-zugriff)
beschreibt die Status- und Wiederholungswege. A-093 prüft separat den Erhalt von
Uploader und Event, wenn eine Datei im Drive-Papierkorb verschwindet und später
wiederhergestellt wird.

## A-092 – Upload-Zuordnung

Zwei neue Multipart-Prüfungen mit gültigem CSRF bestätigen, dass unbekannte und
für das Mitglied unsichtbare Event-IDs mit HTTP 403 abgewiesen werden, bevor
eine Datei erstellt oder eine Dokumentzeile gespeichert wird. Bestehende
Regressionen belegen auch die Eventprüfung bei direktem Serviceaufruf und
den Erhalt eines gültigen älteren Events im Uploadformular. Für diesen
Befund war keine neue Validierungsregel nötig.

## Lokale Prüfung

Zehn neue Fälle in `test_document_transport_contract.py`. Synthetisches SQLite,
simulierte Google-API-Antworten, gesperrtes dotenv und ausgehende Sockets.
Auf der unveränderten Basis schlugen sechs von neun Prüfungen fehl.
Quota und die beiden Prüfungen der Eventzuordnung waren bereits grün.

`run_existing_tests.py` als Bootstrap. Pytest mit `-q --disable-warnings
--tb=short -p no:cacheprovider` über die neuen Fälle, Dokumentzugriff,
Dateiaktionen, Suche, Upload-Wiederherstellung, Ordnerauswahl, Docs-Smoke,
Beleg-/Upload-Berechtigungen sowie die Service-Regressionen zu Dokumentrechten,
Suche, Aktionen, Löschung und Drive-Storage.
**172 bestanden, 4026 Warnungen, 67.03 s, Exit 0.** Nach Einbindung der
Löschvorprüfung **28 bestanden, 882 Warnungen, 13.12 s, Exit 0** für
`test_document_transport_contract.py`, `test_document_deletion.py` und
`test_drive_membership_lifecycle.py`. Die Läufe überschneiden sich.

`node --test tests/js/*.test.cjs`: **241 bestanden**. Assetcheck erfolgreich.
Es wurden keine Frontend-Assets oder Migrationen benötigt. Reale Drive-,
PostgreSQL- und Browserabnahmen bleiben separat.
