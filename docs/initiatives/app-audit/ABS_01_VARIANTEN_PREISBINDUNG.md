# A-050/A-054/A-055: Variantenhistorie und Preisbindung

## Vertrag vor Abgleich (18.11.2026)

Vorhandene U2-14-/U2-15-Korrekturen frisch belegen, keine zweite Implementierung.
Artikelpflege erhält referenzierte Varianten/Preise, deaktiviert abgewählte und
reaktiviert dieselben IDs. Unicode NFC, Leerraum und casefold deduplizieren
Auswahlen; mehrdeutige Altduplikate bleiben ausdrücklich gesperrt.
Bestellbezeichnungen sichern Herkunft order/legacy_catalogue ohne Umdeutung.
Mengenänderung behält gebundene Stückpreise, neue Position verwendet aktuelle
angezeigte Preise. Unverändertes Speichern ohne DML; geänderter Vorschaukontext
sperrt Änderung. Bestehende Forderungen/Zahlungen und Preisgeschichte erhalten.

Vorhandene Einzeltests ergänzen um verketteten Neuanlage-/Katalog-/Editablauf,
Unicode-Reaktivierung und tatsächliche Fehler beim späten INSERT nach bereits
begonnenen Änderungen. Ganzer Zustand muss nach Rollback identisch sein und
korrektes erneutes Speichern funktionieren. Nur konkrete Lücken korrigieren.
Keine neue Preis-/Rundenregel, Migration, Bestandskorrektur oder Wiederholschutz
für Neuanlage; reale PostgreSQL-/Browserabnahme bleibt separat offen.

## Ergebnis des Quellabgleichs

A-050: MerchVariantService.save erhält Varianten und Positionsreferenzen. Vor
Katalogänderung werden fehlende Bestellbezeichnungen mit legacy_catalogue gesichert;
bestehende order-Snapshots bleiben unverändert. Aktivierung verwendet dieselbe ID.
A-054: choices normalisiert NFC/Whitespace/casefold vor dem Kombinationsprodukt;
mehrdeutige Bestandsvarianten sperren Änderungen ohne automatische Zusammenlegung.
A-055: MerchOrderEditService.context projiziert gebundene Preise, save vergleicht
Mengen für eine echte Nulloperation und prüft den Versionsstand vor Änderungen.
Vorhandene Forderungen und widersprüchliche Altbeträge bleiben eigene Sperrgründe.
Keine weitere Produktivkorrektur war für diese drei abgegrenzten Befunde nötig.

## Ergänzte Nachweise

Vier neue Fälle in tests/services/test_merch_history_contract.py:
- Echte Neuanlage, Katalogumbenennung/Deaktivierung/Reaktivierung und Mengenänderung.
  Getrennte Herkunft order/legacy_catalogue, gleiche Varianten-ID, alte Stückpreise
  trotz geändertem Katalogpreis; anschliessende Wiederholung ohne DML.
- Zusammengesetztes/zerlegtes ü, Grossschreibung und geschütztes Leerzeichen:
  äquivalente Auswahlen ergeben genau zwei neue Varianten; Reaktivierung erhält
  IDs, Schreibweisen und alte Preise trotz neuer Basispreise.
- Beim Flush injizierter OperationalError vor Varianten-INSERT nach Artikel-/Snapshotbearbeitung: vollständiger
  Zustandsvergleich nach Rollback, korrigierbarer Fehler und erfolgreicher Retry.
- Beim Flush injizierter OperationalError vor Positions-INSERT während kombinierter Mengenänderung plus neuer
  Ausführung: keine Teiländerung an Bestellungen, Positionen, Katalog oder Claims;
  gleicher gültiger Retry speichert anschliessend die korrekten gebundenen Summen.

Vorhandene Einzeltests prüfen daneben alle OrderStatus-Werte bei Artikelpflege,
mehrdeutige Altduplikate, Eingabegrenzen, neue Positionspreise, veralteten
Vorschaukontext, Forderungen/Teilzahlung, inaktive Varianten, Summengrenzen und
Commitfehler. Neue Tests ergänzen diese Fälle, ersetzen sie nicht.

Keine Produktivdateien, Templates, Assets, ENV oder Migrationen geändert.
PWA bleibt 3.16.89 / pwa.8cd4f56f.js. Anchor-Docs beschreiben die unverändert
verwendeten Verträge bereits; kein neuer Service, Begriff oder UI-Baustein.
PostgreSQL-Parallelität, reale Browser und Produktionsmigration bleiben offen.
A-052 (Wiederholschutz Neuanlage) ist damit nicht abgeschlossen.

## Frische lokale Prüfungen

Isolierter audit_bootstrap über run_existing_tests.py, pytest -q
--disable-warnings --tb=short -p no:cacheprovider:
**142 bestanden, 2474 Warnungen, 116.82 s, Exit 0**.
Auswahl: services/test_merch_history_contract.py, test_merch_variant_integrity.py,
test_merch_order_edit.py und test_merch_order_status.py; routes/
test_merch_order_creation.py, test_merch_read_only.py, test_merch_prices.py und
test_merch_area_permissions.py. Synthetisches SQLite, dotenv/ausgehende Sockets gesperrt.

node --test tests/js/*.test.cjs: **241 bestanden**, Exit 0.
python scripts/check_assets.py erfolgreich. Keine neue Gesamtsuite-/PostgreSQL-/
Browser-/Geräteabnahme; kein Versand, Netz-/Produktionszugriff oder reale Migration.
Historische Migrationsprobe läuft ausschliesslich auf temporärem synthetischem SQLite.

Abschluss: 141 eindeutige Register-IDs, genau eine bereite Paketzeile und lokale
Steuerungslinks geprüft; verschriebener historischer TEST_RESULTS.txt-Link im
README korrigiert. git diff --check ohne Fehler. Branchkette erhalten.
