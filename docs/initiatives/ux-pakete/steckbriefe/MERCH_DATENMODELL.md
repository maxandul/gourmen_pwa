# Steckbrief: Merch-Bestellrunden, Datenmodell und Regeln (UX-6a)

Stand: 20.12.2026. **Bestätigt 20.12.2026 (wie empfohlen, N1–N12); umgesetzt 20.12.2026** (Migration `u60120261220`, Dienst `backend/services/merch_rounds.py`). Gehört zu
[UX-6 Übersicht](UX6_UEBERSICHT.md) (Weg C, M1–M15 wie empfohlen). Fragen N1–N12
stehen dort.

Dieser Steckbrief beschreibt **Logik und Daten**, nicht das Aussehen. Er ist die
Grundlage für die eine Migration von UX-6a und wird vor der Umsetzung bestätigt
(Auftrag: keine Logik- oder Datenmodelländerung ohne ausdrücklichen Entscheid).

## 1. Grundsatz

- Die heutigen Tabellen `merch_articles`, `merch_variants`, `merch_orders`,
  `merch_order_items` bleiben **unverändert**, ebenso ihre Daten (9 gelieferte
  Bestellungen, 7 Artikel, 60 Varianten). Das Sortiment (Artikel und Varianten)
  wird für die Runden weiterverwendet (M10).
- Neu kommen nur **Runden** und **Rundenbestellungen** dazu, dazu je ein neuer,
  leerer Verweis an `member_claims` und `receipts`.
- Zahlungen laufen wie heute über Offene Posten und Kontoauszug (M5). Merch
  bucht nichts selbst.

## 2. Neue Tabellen

| Tabelle | Inhalt |
|---|---|
| `merch_rounds` | Runde: Titel, Beschreibung, Lieferant (Text, M11), Frist (Datum, nur Anzeige, M2), Zuschuss je Mitglied in Rappen (Pflicht, 0 erlaubt, M7), Status, Zeitpunkte je Schritt, Betrag der Lieferantenrechnung (optional), erstellt von. |
| `merch_round_items` | Welche Ausführungen (Varianten aus dem Sortiment) in der Runde bestellbar sind: Verweis auf `merch_variants`, **vorläufiger Preis** (Einkaufspreis der Ausführung beim Öffnen, als Kopie), **effektiver Preis** (leer bis «Preise festlegen»), Bezeichnung als Kopie (Artikel, Farbe, Grösse). Eine Ausführung höchstens einmal je Runde. |
| `merch_round_orders` | Bestellung eines Mitglieds in einer Runde (**höchstens eine je Runde und Mitglied**, M3): Status, Warenwert, Zuschuss, Eigenanteil (Rappen), eingereicht am, übergeben am und von wem, storniert am. |
| `merch_round_order_items` | Positionen: Verweis auf `merch_round_items`, Menge, Preis beim Einreichen, definitiver Preis. Eine Ausführung höchstens einmal je Bestellung. |

## 3. Neue Spalten an bestehenden Tabellen

| Spalte | Zweck | Bestehende Zeilen |
|---|---|---|
| `member_claims.merch_round_order_id` (leer erlaubt) | Offener Posten gehört zu einer Rundenbestellung | bleiben leer, keine Zeile wird geändert |
| `receipts.merch_round_id` (leer erlaubt) | Lieferantenbeleg gehört zu einer Runde | bleiben leer, keine Zeile wird geändert |

Der bestehende Verweis `member_claims.merch_order_id` (v1) bleibt, wie er ist.

**Migration (eigener Commit):** legt vier Tabellen und zwei leere Spalten an,
dazu die Audit-Aktionen für Runden. Sie liest und ändert **keine** bestehenden
Daten. Nachzählen vor dem Release (Leitstelle): Anzahl und Summen von
`merch_orders`, `merch_order_items`, `merch_articles`, `merch_variants`,
`member_claims` und `receipts` vorher = nachher; neue Tabellen leer.

## 4. Runde: Schritte und Status

Die acht Schritte der Verwaltung (bestätigt 10/2026) mit dem gespeicherten
Status:

| # | Schritt (Anzeige) | Status | Was die Verwaltung tut | Weiter mit |
|---|---|---|---|---|
| 1 | Vorbereiten | `entwurf` | Titel, Lieferant, Frist, Zuschuss; Ausführungen aus dem Sortiment wählen | «Runde öffnen» (Bestätigung) |
| 2 | Bestellungen sammeln | `offen` | Bestellungen sehen; Mitglieder bestellen selbst | «Runde schliessen» (Bestätigung mit Anzahl Bestellungen) |
| 3 | Beim Lieferanten bestellen | `geschlossen` | Sammelliste (Menge je Ausführung), CSV | «Lieferantenbestellung aufgegeben» (Bestätigung) |
| 4 | Effektive Preise | `bestellt` | Effektiven Einkaufspreis je Ausführung erfassen, Vorschau je Mitglied | «Preise festlegen» (Vorschauseite, ausdrückliche Bestätigung) |
| 5 | Beleg | `preise_fest` | Lieferantenrechnung hochladen (eine oder mehrere), Rechnungsbetrag | «Beleg erledigt» (auch ohne Datei möglich, N5) |
| 6 | Wareneingang | `beleg_erledigt` | Ware prüfen | «Ware ist da» |
| 7 | Verteilung | `geliefert` | Je Bestellung «Übergeben» (mit Rücknahme); Zahlungsstand aus der Buchhaltung | – |
| 8 | Abgeschlossen | *berechnet* | – | – |

- **Wieder öffnen** (M4, Zielregel): nur aus `geschlossen` zurück auf `offen`.
  Eingereichte Bestellungen **bleiben eingereicht**; Mitglieder dürfen ändern.
- **Keine Rückschritte** ab `bestellt` (M4). Korrekturen je Bestellung folgen in
  UX-6b.
- **Runde abbrechen:** bis und mit `geschlossen`, mit Pflichtgrund; alle
  Bestellungen werden storniert (Status, nicht gelöscht). Ab `bestellt` nicht
  mehr (dann UX-6b).
- **Runde löschen:** nur im `entwurf`.
- **Höchstens eine Runde offen** (M8): «Runde öffnen» ist gesperrt, solange eine
  andere `offen` ist. Vorbereiten parallel ist erlaubt.
- **Abgeschlossen** wird **nicht gespeichert, sondern berechnet**: Eine Runde
  im Status `geliefert` gilt als abgeschlossen, sobald jede nicht stornierte
  Bestellung übergeben ist und ihr Posten beglichen oder erlassen ist (oder kein
  Posten nötig war, weil der Eigenanteil 0 ist). So schliesst die Runde
  «automatisch» (Zielregel F7), ohne dass das Anschauen einer Seite Daten
  schreibt (Lehre U2-13). Wird ein Posten in der Buchhaltung wieder geöffnet,
  ist die Runde wieder in «Verteilung».

## 5. Bestellung eines Mitglieds

| Status | Bedeutung |
|---|---|
| `eingereicht` | Verbindlich eingereicht (F7: verbindlich trotz vorläufigem Preis). Solange die Runde `offen` ist, kann das Mitglied ändern oder stornieren. |
| `storniert` | Vom Mitglied (offene Runde) oder durch Abbruch der Runde. Kann in offener Runde neu eingereicht werden (dieselbe Zeile). |
| `verrechnet` | Definitive Preise festgelegt, Betrag mitgeteilt, Offener Posten angelegt. |

- **Kein gespeicherter Warenkorb (M1):** Die Auswahl ist ein Formular; gespeichert
  wird erst mit «Bestellung einreichen». Was nicht eingereicht ist, existiert
  nicht und verfällt damit von selbst.
- **Prüfen vor dem Einreichen:** Positionen, vorläufiger Warenwert, Zuschuss,
  vorläufiger Eigenanteil, Satz «Die Bestellung ist verbindlich. Der definitive
  Preis wird dir mitgeteilt, wenn die Rechnung des Lieferanten da ist.»
- **Leere Bestellung (A-048)** wird abgelehnt («Wähle mindestens einen
  Artikel»); unbekannte oder nicht mehr bestellbare Ausführung → Fehler am Feld,
  nichts gespeichert.
- **Doppeltes Absenden (A-052):** eine Bestellung je Runde und Mitglied; ein
  zweites Absenden mit derselben Auswahl ändert nichts (Meldung «unverändert»),
  ein zweites mit anderer Auswahl ist eine Änderung.
- **Ändern in offener Runde:** dasselbe Formular, vorausgefüllt; der
  eingereichte Stand gilt, bis «Änderung einreichen» bestätigt ist (F7: lokale
  Änderungen ersetzen den bestätigten Stand nicht unbemerkt).
- **Übergeben** und **bezahlt** sind getrennt sichtbar (F7). Bezahlt heisst:
  der Offene Posten ist beglichen (bzw. erlassen) oder es gab keinen.

## 6. Preise und Beträge (keine neue Rechenregel)

Alles in Rappen, ganzzahlig. Bestätigte Regeln (10/2026), übernommen aus
`MerchOrderService.subsidy_and_member_due_rappen` von v2:

- **Vorläufiger Preis** einer Ausführung = Einkaufspreis aus dem Sortiment
  (`merch_variants.supplier_price_rappen`) beim Öffnen der Runde, als Kopie.
  Spätere Sortimentsänderungen ändern eine offene Runde nicht.
- **Effektiver Preis** = von der Verwaltung erfasster tatsächlicher
  Einkaufspreis je Ausführung (0 erlaubt). Keine Marge (Mitglied zahlt den
  Einkaufspreis).
- **Warenwert** einer Bestellung = Summe Menge × Preis.
- **Zuschuss** = kleiner von (Zuschuss je Mitglied der Runde, Warenwert).
  Einmal je Mitglied und Runde, nie ausbezahlt.
- **Eigenanteil** = Warenwert − Zuschuss (nie negativ).
- Vor «Preise festlegen» zeigt die App die vorläufigen Werte, danach die
  definitiven.

**Beispiel (synthetisch):** Shirt Navy M vorläufig CHF 32.00, effektiv
CHF 32.00; Hoodie Navy L vorläufig CHF 58.00, effektiv CHF 60.00; Zuschuss
CHF 20.00 → Warenwert CHF 92.00, Zuschuss CHF 20.00, Eigenanteil CHF 72.00.

## 7. Anbindung an die Buchhaltung

- **«Preise festlegen»** setzt in einem Zug (alles oder nichts): definitive
  Preise je Position, Beträge je Bestellung, Status `verrechnet`, und für jede
  Bestellung mit Eigenanteil > 0 **einen Offenen Posten** (Art Merch, Betrag =
  Eigenanteil, Notiz «Merch <Runde>», Verweis auf die Rundenbestellung).
  Eigenanteil 0 → kein Posten. Ein zweites Auslösen legt keine weiteren Posten
  an.
- Bezahlung: Kontoauszug-Zuordnung wie heute (Konto 3400/3410). Auf dem
  Dashboard erscheint der Betrag unter «Zu erledigen» wie andere Vereinsposten.
- **Lieferantenbeleg:** Die Verwaltung lädt ihn an der Runde hoch; er wird ein
  normaler Beleg in der Buchhaltung (Ordner des Geschäftsjahres, wie «Beleg
  einreichen») mit Verweis auf die Runde. Buchen und Aufteilen macht der
  Schatzmeister wie heute (M6).
- **Aufteilung zum Abschreiben** zeigt die Runde (nur Anzeige): Lieferantenkosten
  gesamt (Rechnungsbetrag bzw. Summe effektiver Preise), davon Mitgliederanteile
  (6650) und Zuschuss (6660); Differenz zur Rechnung (z.B. Versand) separat
  ausgewiesen (N6).

## 8. Was ausdrücklich nicht in UX-6a ist

Teillieferung, Position nicht lieferbar, Ersatz mit Zustimmung,
Lieferantenausfall, Rückzahlungsbedarf, Ändern nach Rundenschluss (alles UX-6b,
M9). Bis dahin klärt die Verwaltung solche Fälle ausserhalb der App; der
Schatzmeister passt den Posten in der Buchhaltung an oder erlässt ihn.
Push nur einmal beim Öffnen einer Runde (N9), sonst keine. Keine
Artikelbilder (M13), keine Statistik über Runden hinweg.

## 9. Altbestand (v1)

- Die 9 Bestellungen bleiben unverändert und lesbar (Mitglied: «Frühere
  Bestellungen»; Verwaltung: Tab «Frühere Bestellungen»).
- Der alte Bestellweg (`/member/merch/order`, Bearbeiten) wird abgeschaltet:
  Aufruf führt zur Merch-Seite mit Hinweis (M12). Die Adressen bleiben
  bestehen, mit denselben Rechten.
- Für die alten Bestellungen werden keine Posten nachträglich angelegt.
