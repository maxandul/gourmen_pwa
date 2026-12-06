# ABS-03: Begrenzte Buchhaltungslisten A-105

## Vertrag vor Code (12.11.2026)

Index bleibt lokales Widget: alle freigegebenen Panels sofort bedienbar, kein
Wechsel auf native Tabs/partielle Ajaxinhalte. Journal, Belege, aktuelle Vereins-
posten, Importhistorie, Revisionskommentare und Mitgliederbeitragsliste je 25 Zeilen
mit eigener Page im URL-Kontext begrenzen. Widgetlinks erhalten denselben Kontext;
Paging lädt nativ seine Panel-/Filter-/Jahresauswahl, Filter/Reset/Jahr beginnen neu.
Keine Schemaänderung und keine neue CSS-Komponente. Übersichten/Finanzsummen,
Exportumfang, Zugriffsrechte und bisherige POST-/Step-Up-/Fehlerwege erhalten.

Read-only AccountingIndexService trennt Listen von bestehenden vollständigen
Service-APIs. Journal-Belegindikator gesammelt, Beleg-/Kommentarrelationen gebündelt.
Importzähler/Löschbarkeit aus gebündelten Status-/Zuordnungsdaten mit bestehenden
Bedingungen (auch zurückgenommene vorhandene Allocation sperrt wie zuvor).

Posten: vollständige Mitgliedssummen/Sortierung aus skalaren aktuellen Vereins-
claims plus gruppierten aktiven Rückflüssen. Originale MemberClaim-Properties
für net/open/is_open/status_display auf reinem Leseadapter verwenden, keine
abweichende Finanzlogik und kein Cache an ORM-Instanzen. Nur 25 detaillierte
Claimmodelle/Relationen laden und rendern. Gruppenüberschrift nennt ausdrücklich
Gesamtwerte, weil ein Mitglied über mehrere Seiten verteilt sein kann. Keine
private Forderung/ersetzte Historie neu aufnehmen; beide realen Rückflussarten,
Rücknahmen, Anrechnung und Erlass unverändert. Vollständige skalare Summierung
bleibt grössenabhängig; keine konstante CPU-/Speicher-/DB-Isolationsgarantie.

Tests: echte Seiten mit 40/80 Buchungen/Belegen und 40/80 Posten (auch ein Mitglied)
für SQL-/HTML-/ORMgrenzen, Paging aller IDs, Filter/Jahr/Widgetlinks, leere/ungültige
Pages, Rollen, Rückflüsse/Sortierung/Summen und vollständigen CSV-Export. Keine
Produktion, echten Drive-Dateien oder PostgreSQL-/Browserabnahme.

## Umsetzung und Messung

AccountingIndexService paginiert sechs Listen unabhängig. Einfache SQL-Zähler
bestimmen Seiten, IDs lösen stabile Sortierties auf. Beleganzeige liest nur eine
Menge von Booking-IDs; Importstatus/Zuweisungen und aktive Rückflüsse kommen aus
Sammelabfragen. Die Saldozeitreihe summiert nach Datum/Richtung in SQL statt alle
Buchungsmodelle zu laden. Bestehende vollständige Service-APIs bleiben verfügbar.

Vergleich gegen Originalservice, Route und Templates von HEAD 3c1f078, jeweils
frische identische synthetische SQLite-Fixtures, tatsächliche Indexantworten:

| Liste | Zeilen | SQL vorher | SQL nachher | HTML vorher (Bytes) | HTML nachher (Bytes) |
|---|---:|---:|---:|---:|---:|
| Journal | 40 | 65 | 33 | 195654 | 147829 |
| Journal | 80 | 105 | 33 | 325152 | 147847 |
| Belege | 40 | 25 | 32 | 148535 | 117524 |
| Belege | 80 | 25 | 32 | 232215 | 117524 |
| Vereinspositionen | 40 | 225 | 33 | 136957 | 110461 |
| Vereinspositionen | 80 | 425 | 33 | 208598 | 110462 |

Die zusätzliche feste Anzahl Seitenzähler erhöht beim Belegfall die SQL-Anzahl;
dafür bleibt das ausgelieferte Listen-HTML begrenzt. Keine allgemeine Laufzeit-
oder PostgreSQL-Plan-Garantie. Vollständige skalare Finanz-/Mitgliedssummen bleiben
bestandsabhängig; Kennzahlen, Auswahloptionen und Diagrammdaten sind keine neuen
paginierten Detailtabellen.

## Regression (12.11.2026)

- Neue 20 Routenfälle: alle sechs Listen mit 40/80 Zeilen, Query-/HTML-/ORMgrenzen,
  GET ohne DML, Paging aller IDs, ungültige/überlange Seitenwerte, Filter-/Jahres-/
  Widgetkontext, vollständiger CSV-Export und Summen/Sortierung/Anrechnung/Erlass.
- Originalvergleich im gemeinsamen Testhelfer: alle paginierten Postenwerte gegen
  AccountingService und Modellproperties, während echter Teilrückflüsse und
  Rücknahmen beider Finanzwege. Importzähler/Löschbarkeit ebenfalls gegen die
  Originalproperties, einschliesslich bestehender zurückgenommener Zuordnungen.
- Relevante gemeinsame Gruppe: **237 bestanden, 6576 Warnungen, 89.31 s**:
  list_scaling, booking_values, field_errors, tabs_contract, finance_area_permissions,
  import_history, chart_dialog_markup; bank_import, claim_refund_balance,
  merch_finance, accounting_revisions, accounting_frozen_reports, accounting_year_guards.
- Nach Assetbuild: tests/scripts plus list_scaling, primary_navigation,
  profile_event_field_errors: **147 bestanden, 2497 Warnungen, 19.46 s**.
- Nach letzter Testhelfer-Ergänzung: claim_refund_balance und merch_finance
  **51 bestanden, 2944 Warnungen, 30.34 s**. Gruppen überlappen, nicht addieren.
- Gemeinsame JS-Gruppe: **198 bestanden**, zusätzlicher echter Controllerfall
  für unabhängige Listenseiten, lokale History und native Seitennavigation.
- Isolierter Bootstrap run_existing_tests.py via runpy vor pytest, synthetisches
  SQLite ohne dotenv/Netz. Kein neuer vollständiger Gesamtsuitelauf; der frühere
  1421-Lauf stammt vor A-105.

Assetbuild mit scripts/build_assets.py --version 3.16.84, anschliessend
scripts/check_assets.py erfolgreich. PWA **3.16.84 / pwa.72f3cb19.js**;
CSS unverändert, keine Migration. Echte Browser-/Geräte-/PostgreSQLabnahme offen.
