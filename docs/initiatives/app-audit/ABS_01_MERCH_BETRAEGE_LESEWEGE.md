# A-049/A-051/A-053: Merch-Beträge, Forderungen und Lesewege

## Vertrag vor Abgleich (18.11.2026)

U2-11/U2-13/U2-16a gegen aktuelle Originalrouten frisch zuordnen. Exakte
nichtnegative Rappen und Keine-Marge-Regel vor Katalogmutation; Null erlaubt.
Shop-/Bestell-/Edit-GETs lesen getrennte Variantenprojektionen ohne Fachmutation.
Beide Admin-Statusendpunkte verwenden einen atomaren Status-/Forderungswechsel;
passende bestehende Forderung, Teilzahlung und Lieferzeitpunkt erhalten. Gleicher
Status ohne DML; Altinkonsistenzen und Rückschritte brauchen eigene Klärung.
Null-Mitgliederbetrag erzeugt keine künstliche Forderung.

Vorhandene Einzeltests um verkettete Rappenpreis-/Bestell-/GET-/Liefer-/
Teilzahlungs-/Retrywege und tatsächlichen SQLite-Fehler bei Forderungsanlage
für beide Endpunkte ergänzen. Nur belegte Produktivlücken korrigieren.
Keine neue Preis-/Runden-/Zahlungsregel, Bestandskorrektur oder Migration.
A-052 und reale PostgreSQL-/Browserabnahme bleiben getrennt offen.

## Quellabgleich und ergänzte Nachweise

A-053: MerchPriceService.form_prices wird vor Varianten-/Artikelmutation verwendet;
MoneyService übernimmt exakte Integer-Rappen, auch Komma-/Gruppierungsnotation.
Null wird ausdrücklich erlaubt, negative/zu grosse/nichtendliche Werte und
Rappenbruchteile werden abgelehnt. Keine-Marge-Prüfung bleibt erhalten.
A-051: catalogue_context lädt aktive Artikel und Varianten in getrennte Container;
keine Zuweisung an persistente article.variants. Historische Bestellvarianten
werden nur im separaten Edit-Kontext ergänzt, niemals aus dem Bestand entfernt.
A-049: MerchOrderStatusService sperrt Bestell-/Positions-/Forderungsstand, prüft
Summen/Altinkonsistenzen und verwendet create_claim_for_merch_order(commit=False).
Status, Lieferzeitpunkt und Forderung teilen einen Commit. Gleicher Status bleibt
Nulloperation und repariert keine widersprüchlichen Altposten.
Für diese begrenzten Befunde war keine weitere Produktivkorrektur nötig.

Sechs neue Fälle in tests/services/test_merch_amount_read_contract.py:
- Für beide Originalstatusendpunkte: Artikel mit CHF 19.99 Einkauf und CHF 9.99
  Mitgliederpreis, echte Bestellung von drei Stück, exakte 5997/2997 Rappen.
  Drei GET-Wege hinterlassen weder DML noch eine Änderung im vollständigen
  Katalog-/Bestell-/Positions-/Forderungszustand. Lieferwechsel erhält dieselbe
  Forderung und 137 Rappen Teilzahlung; Wiederholung schreibt nichts.
- Derselbe verkettete Ablauf für beide Endpunkte mit Mitgliederpreis Null:
  5997 Rappen Einkauf, Null Mitgliederbetrag, Lieferung ohne künstliche Forderung.
- Für beide Endpunkte: Im Forderungs-Flush führt der vorhandene SQLAlchemy-
  before_insert-Hook einen SELECT auf eine absichtlich fehlende synthetische
  Tabelle aus. SQLite selbst erzeugt den DBAPI-Fehler innerhalb derselben
  Transaktion. Bestell-/Liefer-/Forderungszustand danach vollständig unverändert,
  neutrale Fehlermeldung ohne SQL-Detail; Retry nach Entfernen des Hooks erfolgreich.

Bestehende Fälle ergänzen Preis-/Eingabegrenzen, Vorschau/Preisbindung,
Altinkonsistenzen, Rückschritte, doppelte/falsche Forderungen, Nullbetrag,
Commitfehler, Rechte/CSRF/Rückkehrziele und 3-/30-Artikel-Abfrageskalierung.
Keine Produktivdatei, Migration oder neue UI-/ENV-Konvention geändert;
Anchor-Docs enthalten die unveränderten Verträge bereits. PWA bleibt
3.16.89 / pwa.8cd4f56f.js. Kein neuer Rundencutover oder Buchhaltungsabgleich.

## Frischer lokaler Testlauf

run_existing_tests.py als audit_bootstrap; pytest -q --disable-warnings
--tb=short -p no:cacheprovider: **210 bestanden, 3122 Warnungen, 160.83 s, Exit 0**.
Auswahl: services/test_merch_amount_read_contract.py, test_merch_history_contract.py,
test_merch_order_status.py, test_merch_order_edit.py, test_merch_variant_integrity.py;
routes/test_merch_order_creation.py, test_merch_read_only.py, test_merch_prices.py,
test_merch_area_permissions.py und test_merch_docs_return_target.py.
Synthetisches SQLite, dotenv und ausgehende Sockets gesperrt.

node --test tests/js/*.test.cjs: **241 bestanden**, Exit 0.
python scripts/check_assets.py erfolgreich. Keine neue Gesamtsuite-/PostgreSQL-/
Browser-/Geräteabnahme. Keine echten Nachrichten, Produktion oder reale Migration.
Der bestehende Migrationszyklus-Test verwendet nur temporäres synthetisches SQLite.

Abschlussprüfung: 141 eindeutige Register-IDs, genau eine bereite Paketzeile,
lokale Steuerungslinks und Branchvorfahr geprüft. git diff --check ohne Fehler.
