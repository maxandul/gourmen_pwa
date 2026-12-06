# ABS-03: Begrenzte Bestellliste A-106

## Vertrag vor Code (12.11.2026)

Aktiver Legacy-Memberzweig von admin.merch lädt unbeschränkt alle Bestellungen;
Template get_item_count summiert nachgeladenes order_items je Karte. Zähler ist
Summe quantity (nicht Anzahl Positionen). Vorhandene A-056-Filter-/Gruppierungs-
regeln und getrennte Artikel-/Lieferantenaggregation erhalten.

Nur Memberkartenliste auf 25 Bestellungen je Seite begrenzen, benötigte Positionen
mit selectinload je Seite gesammelt laden; stabile Sortierung created_at/ID absteigend.
Vorhandene landing-pagination/btn-Komponenten mit Seite/Gesamtzahl verwenden.
Vor-/Zurücklinks erhalten Tab, Gruppierung, Status und Member-ID/Textsuche.
Filter-Submit/Reset beginnt neu; Statusaktion erhält aktuelle Seite und Kontext.
Negative/ungültige Seite → erste, jenseits letzter Seite → Redirect zur letzten
nichtleeren (bei leerem Bestand ersten). Keine fehlenden Altbestellungen verbergen.
Artikelgruppierung bleibt Gesamtaggregat des gefilterten Bestands, keine Summen
nur aus aktueller Kartenpage. Kein neues Datenmodell/Cutover oder Preisänderung.

SQL-/Renderproben mit frischen Sessions bei 5/40 Bestellungen, mehreren Positionen
und quantity >1: eine Positions-SELECT pro nichtleerer Seite statt je Karte,
maximal 25 Karten und native Folgeseite zu allen Bestellungen. Mengensummen,
Filter, Seitenränder/fehlerhafte page, Status-Rückkehr und A-056 regressieren.
Keine produktive Latenz-/PostgreSQL-/Browserabnahme aus SQLitezahlen ableiten.

## Umsetzung und tatsächlicher Nachweis

Nur Memberkartenzweig paginiert (25), stabile created_at-/ID-Reihenfolge und
selectinload(order_items). Memberauswahl bleibt vorhandener Gesamtbestand im
Dropdown; keine neue Mitgliedersuche oder Rechtepolitik. Gesamtartikel-/
Lieferantenaggregation unverändert. Vorhandene Seitennavigationsklassen und
Seiten-/Gesamtzahl, Filter/Page in Links und Status-Rückkehr erhalten. Ungültige
Page auf erste, ausserhalb Bestand auf letzte, bei leerem Filter auf erste
umgeleitet. Keine neue CSS-Klasse oder Migration.

Acht neue echte Routenproben in test_merch_list_scaling: 5/40 Bestellungen mit
mehreren Positionen und quantity 2/3; genau eine Positions-SELECT pro Page, keine
GET-DML, höchstens 25 Karten und alle 40 IDs genau einmal über zwei Seiten.
Mengen sind Summe quantity, nicht Positionszahl. Bei 55 Bestellungen bleiben
Vor-/Zurück/Status-POST-Rückkehr auf Page 2 samt Filtern erhalten; Artikelgruppierung
fasst weiterhin alle 55 zusammen (271 Stück, 514900 Mitglied-/677500
Lieferantenrappen). Ungültige/negative/zu hohe Page und leere Filtermenge geprüft.

Vor Umsetzung **7 fehlgeschlagen**: 5/40 Positions-SELECTs und fehlende Begrenzung/
Seitennavigation. Danach erste Gruppe 28 bestanden; nach ergänztem echtem Status-
POST/Globalaggregat/Leerfall aktueller gemeinsamer Lauf **203 bestanden,
3785 Warnungen, 29.16 s, Exit 0**: merch_list_scaling, merch_grouping,
merch_read_only, merch_area_permissions, merch_docs_return_target,
merch_order_status, archive_pagination, tests/scripts. Dazu **197 JS-Prüfungen**
und Assetcheck Exit 0 nach Build. PWA **3.16.83 / pwa.1648cfbb.js**, CSS/Offline
unverändert. Keine globale HTML-/Mitglieds-/Artikelaggregat-Laufzeitschranke oder
Produktionslatenz daraus ableiten. Reale Browser-/PostgreSQL-Abnahme offen.
