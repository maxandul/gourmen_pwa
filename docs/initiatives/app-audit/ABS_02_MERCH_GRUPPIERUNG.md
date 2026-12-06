# ABS-02: Merch-Gruppierung A-056

## Vertrag vor Code (12.11.2026)

Gezielter Registerabgleich, kein neuer Audit: Der alte Befund ist noch aktiv in
admin.merch, erreichbar über den erhaltenen Legacy-Einstieg. Artikelgruppierung
setzt bei fehlendem/ungültigem Status zusätzlich BESTELLT. Die Mitgliedsansicht
zeigt unter derselben Auswahl alle Status. Der separate Lieferanten-Tab trägt
bereits ausdrücklich «Ausstehende Bestellungen» und bleibt auf BESTELLT begrenzt.

Nur im Bestellungen-Tab den zusätzlichen impliziten Statusfilter entfernen.
Expliziter gültiger Status, Mitglied-ID/Textsuche und bestehende Aggregation
bleiben erhalten. Keine Status-/Preis-/Forderungsänderung, keine Übernahme alter
Bestellungen ins Rundenmodell und kein Cutover. Beide Gruppierungen müssen bei
denselben Filtern dieselben Bestell-IDs und Stück-/Rappensummen enthalten.
Routen-/Templatekontext und gerenderte Filterwahl anhand gemischter synthetischer
BESTELLT/WIRD_GELIEFERT/GELIEFERT-Bestellungen prüfen; Lieferantenvertrag erhalten.

## Umsetzung und Nachweis

Nur drei Zeilen impliziter Statusverengung im Bestellungen-Artikelzweig entfernt.
Die frühere Verengung erzeugte nach Member-Join ausserdem InvalidRequestError
(Member hat kein status-Feld); derselbe entfernte Zweig beseitigt diesen Fehler.
Die explizite Statusprüfung vor dem Join bleibt unverändert. Lieferantenzweig,
Berechtigungen, historische Daten und Rundensystem unverändert. Keine Template-/
Assetänderung, daher PWA weiterhin 3.16.78. Keine Migration.

21 neue Routenproben: alle/drei gültige/ungültiger Status, je ohne Mitglied, mit
Mitglied-ID, Textsuche oder ohne Treffer, jeweils Member → Artikel → Member.
Vergleich von Bestellzahl, Stückzahl und Mitglied-/Lieferantenrappen sowie Status
im Kontext/gerenderten Select und unveränderten DB-Statuswerten. Vier gemischte
Bestellungen, inklusive inaktiver historischer Variante; im unbeschränkten Fall
4 Bestellungen/10 Stück/19000 Mitglied-/25000 Lieferantenrappen. Ein separater
Lieferantentest behält 1 ausstehendes Stück.

Vor Korrektur **8 fehlgeschlagen, 13 bestanden**: zwei Summen-/Statusabweichungen
und sechs Member-Join-Abbrüche. Danach gemeinsame Gruppe **196 bestanden,
3602 Warnungen, 45.10 s, Exit 0**: merch_grouping, merch_read_only,
merch_area_permissions, merch_prices, merch_docs_return_target,
merch_order_status, merch_order_edit, import_history und bank_import.
Danach nur zusätzliche Select-Erwartung in den 21 neuen Fällen ergänzt;
frischer Anschlusslauf: **21 bestanden, 822 Warnungen, 31.32 s, Exit 0**. Keine neue Gesamtsuiteabnahme.

Keine echte Browser-/Geräteabnahme oder Produktion. Kein Cutover, Push/Merge/Deploy
oder Versand. Nächster gezielter Registerblock: ABS-03/A-124/A-125 Kalendercache
und Änderungsvertrag; aktuelle Quellen bestätigen weiterhin flüchtiges DTSTAMP
sowie fehlende Notizen/audience im Snapshot. Profilabhängige Anzeigenamen im
selben begrenzten Feld-/Mutationsvertrag berücksichtigen, keine blosse ETag-Kosmetik.
