# U4-01 / A-002: gemeinsame Bereichsnavigation

## Vertrag vor Code (11.11.2026)

Quellen: A-002 in FINDINGS.md, bestätigter App-Rahmen in
RESTABDECKUNG_GESAMTVORLAGE.md und SEITENGELTUNG_GESAMTVORLAGE.md, aktuelle Sidebar/
Bottom-Nav und registrierte Flask-Endpunkte. Keine neue Navigation oder Berechtigung.

Ein gemeinsames daten-/endpunktbasiertes Modell für Dashboard, Events, GGL und Verein.
Sidebar und Bottom-Nav verwenden dieselben Links/Reihenfolge/Bereichsauflösung und
geteiltes Link-/Iconmarkup mit vorhandenen Klassen. Exakte Aufgaben-Ausnahmen vor
Blueprint-Regel: admin.create_event und BillBro/Bewertungen gehören zu Events;
Dokumente, Buchhaltung, Merch-Runden sowie allgemeine Mitglieder-/Verwaltungsaufgaben
zu Verein. Profil, Sicherheit, Technik, Google-/Kalendereinstellungen und Authwege
sind Kontokontext ohne aktiven Hauptbereich. Öffentliche Seiten bleiben ohne App-
Navigation; anonyme Anfragen ebenfalls. Unbekannte Endpunkte/404 ohne erfundene Auswahl.

Aktiver Hauptlink mit aria-current=page bei seinem tatsächlichen Einstiegsendpunkt,
sonst aria-current=location für zugehörige Unterseiten. Nur eine aktive Auswahl pro
Navigationsfläche, gleiche Ziel-URLs in beiden. Reine Darstellung: keine Queryparameter
oder next-URLs als Autorität für Bereich/Rechte. Keine neuen Klassen/Styles/Assets ausser
PWA-Version, keine Session-/DB-/Fachmutation. Nicht jeden Admin-Endpunkt zu Verein
zwingen, wenn seine Aufgabe ein anderes bestätigtes Gebiet ist.

Prüfung: explizite Zuordnung aller registrierten Blueprints und wesentlichen Endpunkte,
reale tiefe Beleg-/Bank-/Merch-/Event-/Bewertungsseiten und gebundene Fehlerformulare,
Kontomenü/öffentliche/Anonym-/403-/404-Fälle. Funktionale DOM-/Link-/ARIAprüfung beider
Varianten, keine behauptete visuelle Browser-/Geräteabnahme.

## Umsetzung und gezielter Nachweis

NavigationService, globaler Templatekontext und gemeinsamer _primary_nav_links-
Partial ersetzen die voneinander unabhängigen Prefix-Bedingungen in beiden Flächen.
Vorhandene Linkziele, Icons, Klassen und Reihenfolge erhalten. Aufgaben-Ausnahme
admin.create_event -> Events; Finanz-/Dokument-/Merchseiten -> Verein. Profil/
Sicherheit/Technik/Google-/Kalendereinstellungen sowie Authwege -> kein Hauptbereich.
Alle tatsächlich registrierten Blueprints besitzen eine explizite Politik.

Isolierter Runner/Bootstrap wie in [U2-18](U2_18_MERCH_RUNDEN.md), synthetisches SQLite,
kein dotenv oder ausgehendes App-Netz; Auswahl:

```text
tests/routes/test_primary_navigation.py
tests/routes/test_rating_input_preservation.py
tests/routes/test_document_access.py
tests/routes/test_docs_smoke.py
```

Pytest-Optionen `-q --disable-warnings --tb=short -p no:cacheprovider`:
**76 bestanden, 1428 Warnungen, 14.55 s, Exit 0**. Tests prüfen zentrale Zuordnung,
registrierte Blueprints, tatsächliches Sidebar-/Bottom-Markup, gleiche URLs/Reihenfolge,
pro Fläche höchstens eine Auswahl, aria-current page/location, tiefe Beleg-/Bank-/
Merchseiten und deren Fehler, Event-Erstellung trotz admin-Prefix, Kontoseiten und
öffentliche/anonyme/403-/404-Antworten. Dokumenttransport vollständig ersetzt;
kein echter Drive-Zugriff. Bestehende Bewertungs- und Dokumentrechte mitgeprüft.

Zwei Testannahmen korrigiert: tatsächliche Event-Erstellungsroute ist
/admin/events/new; angemeldeter Zugriff auf / führt bestehend zum Dashboard weiter,
daher öffentliche Darstellung angemeldet auf /ueber-uns geprüft. Keine App-Routen
oder Zugriffskontrollen für Tests verändert.

PWA **3.16.60 / pwa.47bc60b7.js**, Quelle/Hashkopie/Manifest/Template nachgeführt,
CSS-Hashes erhalten. Keine neue Klasse oder Inlineformatierung. Keine Migration,
Produktions-/Browser-/Geräteabnahme und kein Push/Merge/Deploy. U1 bleibt offen.
Breite gemeinsame Abschlussregression zusammen mit U2-18e wird unten nachgetragen.

## Nächstes Paket

U4-02 / A-003: gemeinsamer Tab-Controller und Browser-Zurück/Vorwärts einschliesslich
URL ohne tab, unbekannten Werten, bedingten Tabs und forceNavigation. Bestätigten
Rahmen und konkrete bestehende Controller/Templates vor Änderung prüfen; keine
Rechte-/Authprüfung durch clientseitiges Umschalten umgehen. A-004 Tastaturmodell
und zusätzliche ARIA-Zuordnung bleibt eigenes Folgepaket, nicht als erledigt markieren.


## Breite gemeinsame Abschlussregression U2-18e / U4-01

Frischer isolierter Python-Prozess mit dem breiten Auswahlbefehl unter
[U2-18a](U2_18_MERCH_RUNDEN.md#reproduzierbare-prüfung), ergänzt um folgende Routen:

```text
tests/routes/test_primary_navigation.py
tests/routes/test_rating_input_preservation.py
tests/routes/test_optional_rating_forms.py
tests/routes/test_document_access.py
tests/routes/test_docs_smoke.py
tests/routes/test_required_password_change.py
tests/routes/test_auth_revocation.py
```

Die test_merch*.py-Auswahl erfasst die neue test_merch_invoice_classification.py
mit. Gleiche Optionen/Bootstrap, kein dotenv und keine ausgehenden App-Verbindungen.
**1236 bestanden, 47590 Warnungen, 476.11 s, Exit 0**. Python 3.12.14/SQLite.
Keine Code-/Templateänderungen während dieses Abschlusslaufs. Dies ist eine breite
gezielte Regression, keine neue vollständige Gesamtsuite oder PostgreSQL-Abnahme.

Zusätzlich **26 JS bestanden, Exit 0** mit dem Befehl in START_NEXT_AGENT.md und
`node --check static/js/pwa.js` bestanden. AST geprüft, PWA-Quelle/Hashkopie/
Manifest/Template und Version 3.16.60 konsistent. Genau U4-02 ist als nächstes Paket
bereit; alle lokalen Links in Einstieg/Plan/Register vorhanden. Handgeschriebener
Diff ohne Whitespacefehler, generierte PWA-Hashkopie bewahrt alten Quell-Whitespace.
CSS-Hashes bleiben erhalten. Beide Pakete lokal committet, ohne neue Migration,
Push/Merge/Deploy oder Produktionszugriff. Reale Browser-/Geräte-/Screenreader-
und PostgreSQL-Nachweise bleiben separat; U1 und Gesamtinitiative nicht abgeschlossen.
