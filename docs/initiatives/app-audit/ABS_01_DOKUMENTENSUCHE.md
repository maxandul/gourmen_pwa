# ABS-01/ABS-03: Dokumentensuche A-131/A-132/A-133

## Vertrag vor Code (12.11.2026)

Liste kompatibel halten, begrenzte Metadaten für Unvollständigkeit ergänzen.
Pro Suche maximal 50 sichtbare Treffer nach Unterbaum-/Rechtefilter, zehn Drive-
Ergebnisseiten mit je 50 Kandidaten und 200 Ordner-Metadatenabfragen; Pfadtiefe
maximal 80. Keine rekursive Auflistung des gesamten Drives, keine echten Requests.
Requestlokaler Cache je Ordner/Elternpfad, keine Aufbewahrung über Requests oder
Mitglieder hinweg. Identische Treffer-IDs nicht mehrfach ausgeben. Root-Scope
umfasst auch verschachtelte Ordner, andere Scopes nur den tatsächlichen Unterbaum.

Ergebnislimit, Seiten-/Pfadbudget oder Tiefe bedeutet möglicherweise unvollständig;
Hinweis auch bei null sichtbaren Treffern, keine falsche vollständige Leermeldung.
Ungültige Transportdaten, wiederholte Seitentoken und Netz-/API-/Pfadfehler liefern
Fehlerzustand statt scheinbarer Leerliste. Keine neue automatische Wiederholung.
Normaler leerer Suchwert zeigt ursprüngliches Listing. Ein Zeichen, Suchfehler,
vollständig erfolglos und möglicherweise unvollständig sind unterscheidbar.
Suchtext bleibt für korrigierten/erneuten nativen Submit erhalten. Rechte- und
Eventfilter bleiben massgebend, keine versteckten Treffer-/Ordnerzahlen ausgeben.

Synthetische mehrseitige Antworten, Rechte, gemeinsame Pfade/Requestgrenzen,
leere/kurze/fehlgeschlagene/begrenzte Root-/Ordnersuche und HTML-Escaping prüfen.
Echte Drive-/Browser-/Geräte- und PostgreSQLabnahmen bleiben separat offen.


## Umsetzung und gemessene Abgrenzung

SearchResults bleibt als Listenunterklasse für vorhandene APIs/Mocks kompatibel.
DocumentBrowserService übergibt ein requestlokal gemerktes can_read-Prädikat,
behält abschliessenden Datei-/Event-/Receipt- und Segmentfilter bei. Suchtransport
holt nur Pfade erlaubter Kandidaten, prüft dann Scope vor Trefferaufnahme.
Root-Scope schliesst verschachtelte Ordner ein. Gemeinsame Vorfahren und Eltern
werden innerhalb des Suchlaufs geteilt, pro Treffer eine eigene Pfadliste.
Bestehender get_folder_breadcrumb bleibt für andere Aufrufer unverändert.

Messprobe mit 40 Treffern in zwei Nachbarordnern unter einem gemeinsamen Eltern:
vorheriger Einzelpfadhelfer unverändert 40-mal aufgerufen = **80** fake metadata
execute-Aufrufe; aktueller echter Suchservice für dieselben Eltern = **3**.
Keine echte Googleanfrage oder SQL-/allgemeine Laufzeitmessung. Rechteprüfung kann
weiter bestandsabhängige DB-Abfragen erfordern. Feste Transportobergrenze betrifft
Suchservice, nicht umgebende Listings, Authentifizierung oder SDK-Latenzen.

## Regression (12.11.2026)

38 neue Prüfungen am Service und an echten Root-/Ordnerantworten:

- Mehrseitige Suche nach 50 global fremden oder verborgenen Kandidaten, Scope-/
  Root-Rekursion, unveränderte Board-/Event-/unbekannte Dokumentgrenzen.
- Gemeinsame Vorfahren/gleicher Elternordner, zweiter Suchlauf ohne Cacheübernahme,
  separate Trefferpfadlisten, entdoppelte IDs und korrekt escaped Drive-Suchliteral.
- Vollständig genau 50 Treffer, weitere Kandidaten, zehn Seiten ohne sichtbaren
  Treffer, echtes 200er-Metadatenlimit sowie direkte/gecachte Tiefenbegrenzung.
- Zyklen, wiederholte Token, Listen-/Pfadtransportfehler und ungültige Antworten
  liefern Fehler statt falscher Leerergebnisse. Kurze Suche ohne Transport.
- Beide Seiten mit idle/short/error/empty/limited-empty/found/limited-found,
  erhaltener Suchtext/Reset, escaped Namen, keine Transportdetails oder versteckten
  Ordnernamen. Login und gesperrter Scope stoppen vor Suchtransport.

Breite isolierte Gruppe (vor letzter zusätzlicher 200er-Grenzprobe): **360 bestanden,
3643 Warnungen, 47.98 s**. Gruppen: document_search (Service/Routes),
document_permissions, drive_access, drive_storage, drive_membership_transport,
document_access, docs_smoke, docs_upload_recovery, docs_folder_picker,
merch_docs_return_target, tabs_contract, primary_navigation und tests/scripts.
Anschluss mit beiden document_search-Dateien nach letzter reiner Testergänzung:
**38 bestanden, 524 Warnungen, 3.73 s**. Gruppen überlappen, nicht addieren.
Ganze JS-Gruppe: **226 bestanden**. Keine neue Gesamtsuiteabnahme.

Python über isolierten run_existing_tests.py-Bootstrap via runpy vor pytest,
synthetisches SQLite ohne dotenv/ausgehendes App-Netz; `-q --disable-warnings
--tb=short -p no:cacheprovider`. Echter Assetbuild und Checker erfolgreich:
PWA **3.16.87 / pwa.e6c8f78b.js**, CSS-/Offlinehash unverändert. Keine Migration,
neue Dependency oder echte Drive-Anfrage. Reale Browser-/Screenreader-/Geräte-/
Drive- und PostgreSQLabnahmen bleiben separat offen.
