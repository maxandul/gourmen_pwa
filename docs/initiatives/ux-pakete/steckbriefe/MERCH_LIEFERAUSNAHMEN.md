# Steckbrief UX-6b: Lieferausnahmen bei Merch-Bestellrunden

Stand: 24.12.2026, **bestätigt** (alle Empfehlungen L1–L12 angenommen, L7 = R1) und
**umgesetzt** auf `claude/vigorous-meninsky-d799c0` (PWA 3.22.0, Migration
`u60220261224`). Musterseite Abschnitte 34–35. Gehört zu
[UX-6 Übersicht](UX6_UEBERSICHT.md) (M4, M9) und baut auf
[Datenmodell UX-6a](MERCH_DATENMODELL.md) auf. Fachregeln bestätigt 10/2026
([Verwaltungsentwurf, Abschnitt «Bestätigter Abschluss und Lieferausnahmen»](../../app-audit/MERCH_VERWALTUNG_ENTWURF.md)).
So liest man ihn: Abschnitte 1–6 beschreiben, was gebaut wird; die Fragen
L1–L12 in Abschnitt 8 haben je eine Empfehlung. Du antwortest nur, wo du
anders willst.

## 1. Kurzfassung

Heute (UX-6a) kennt eine Runde nach «Beim Lieferanten bestellt» keine
Korrektur: Fällt ein Artikel aus, regelt die Verwaltung das ausserhalb der App
(M9). UX-6b bringt vier Werkzeuge **je Bestellung**, alle mit Vorher/Nachher
und Grund, nie als Rückschritt der ganzen Runde (M4):

| Fall | Was die Verwaltung tut | Wer zustimmt |
|---|---|---|
| **Position stornieren** (nicht lieferbar, oder nach Klärung mit dem Lieferanten auf Wunsch des Mitglieds) | Menge einer Position ganz oder teilweise streichen | niemand (Grund Pflicht) |
| **Ersatz anbieten** (andere Ausführung oder anderer Artikel) | Ersatz mit Preis vorschlagen | **das Mitglied**, in der App |
| **Teillieferung** | Menge als «fehlt noch» markieren; Vorhandenes übergeben; später «Nachlieferung übergeben» oder fehlende Menge stornieren | niemand |
| **Lieferantenausfall** | eine Ausführung für alle Bestellungen auf einmal stornieren, mit Vorschau je Person | niemand (Grund Pflicht) |

Jede Änderung rechnet Warenwert, Zuschuss und Eigenanteil neu und passt den
Offenen Posten an. Bereits bezahlte Beträge bleiben erhalten; was zu viel
bezahlt ist, wird **Rückzahlungsbedarf** (keine automatische Überweisung).
Die Runde schliesst erst ab, wenn auch alle Ausnahmen erledigt sind.

## 2. Rechenregeln (bestätigt 10/2026, keine neue Regel)

- Warenwert = Summe der **verbleibenden** Mengen × Preis (vor «Preise
  festlegen» vorläufig, danach definitiv).
- Zuschuss = kleiner von (Zuschuss je Mitglied, neuer Warenwert). Einmal je
  Mitglied und Runde; was nicht gebraucht wird, verfällt (nie ausbezahlt).
- Eigenanteil = Warenwert − Zuschuss.
- Bereits geleistete Zahlungen bleiben; was sie den neuen Eigenanteil
  übersteigt, ist Rückzahlungsbedarf. Fehlt etwas, ist es Nachzahlung auf
  demselben Offenen Posten.

**Beispiel (synthetisch, wie 10/2026 bestätigt):** Nina bestellt Shirt Navy M
CHF 32.00 und Hoodie Navy L CHF 60.00, Zuschuss CHF 20.00 → Eigenanteil
CHF 72.00.

| Fall | Warenwert | Zuschuss | Eigenanteil | Posten nicht bezahlt | Posten bezahlt (72.00) | teilweise bezahlt (40.00) |
|---|---|---|---|---|---|---|
| Ausgang | 92.00 | 20.00 | 72.00 | 72.00 offen | beglichen | 32.00 offen |
| Hoodie nicht lieferbar | 32.00 | 20.00 | 12.00 | 12.00 offen | **60.00 Rückzahlung** | **28.00 Rückzahlung** |
| Nur noch Shirt CHF 15.00 (Beispiel Alex) | 15.00 | 15.00 | 0.00 | Soll 0, erledigt | **55.00 Rückzahlung** (die 5.00 Zuschuss verfallen) | 40.00 Rückzahlung |
| Ersatz Hoodie Grau CHF 65.00 | 97.00 | 20.00 | 77.00 | 77.00 offen | **5.00 Nachzahlung** | 37.00 offen |
| Hoodie fehlt (Teillieferung) | unverändert | unverändert | unverändert | unverändert | unverändert | unverändert |

## 3. Wirkung auf den Offenen Posten (`MemberClaim`, Typ Merch)

| Lage vor der Änderung | Was passiert |
|---|---|
| Runde vor «Preise festlegen» (Schritt 3–4) | Kein Posten. Nur die vorläufigen Beträge der Bestellung ändern sich. «Preise festlegen» rechnet danach mit den verbleibenden Positionen. |
| Posten offen, nichts bezahlt | Soll wird auf den neuen Eigenanteil gesetzt. Fällt er auf 0, bleibt der Posten mit Soll 0 als erledigt stehen (nachvollziehbar, nicht gelöscht). |
| Posten teilweise oder ganz bezahlt (auch über eine Kontoauszug-Zuordnung) | Zahlungen und Zuordnungen bleiben unverändert. Soll = neuer Eigenanteil. Mehr bezahlt als Soll → Rückzahlungsbedarf; weniger → wieder offen (Nachzahlung, normal im Kontoauszug zuzuordnen). Vorher prüft die App, dass die Zahlungen sauber durch Bankzuordnungen belegt sind (wie bei der BillBro-Korrektur), sonst «Zuerst in der Buchhaltung klären». |
| Kein Posten, weil der Eigenanteil 0 war | Steigt der Eigenanteil (Ersatz teurer), entsteht jetzt ein Posten. |
| Posten **erlassen** | Änderungen mit Geldfolge sind gesperrt: «Der Posten ist erlassen. Zuerst in der Buchhaltung klären.» Teillieferung und Nachlieferung gehen. |
| Rückzahlung erledigt | Erst wenn der Schatzmeister den Bankausgang im Kontoauszug dieser Forderung zuordnet (Konto 6710), wie heute bei der BillBro-Korrektur (Frage L7). |

Buchungen macht Merch weiterhin keine. Die Aufteilung 6650/6660 auf der Runde
rechnet mit den verbleibenden Beträgen; die Differenz zur Rechnung zeigt sie
wie bisher (N6).

## 4. Wann welches Werkzeug

| Schritt der Runde | Position stornieren | Ersatz anbieten | Teillieferung | Lieferantenausfall |
|---|---|---|---|---|
| 1–2 Vorbereiten, Sammeln | – (Mitglied ändert selbst) | – | – | – |
| 3 Beim Lieferanten bestellen | ja | ja | – | – |
| 4 Effektive Preise | ja | ja | – | ja |
| 5 Beleg | ja | ja | – | ja |
| 6 Wareneingang | ja | ja | ja | ja |
| 7 Verteilung | ja | ja | ja | ja |
| 8 Abgeschlossen, abgebrochen | – | – | – | – |

Hinzufügen von Artikeln nach Rundenschluss gibt es nicht (dafür «Wieder
öffnen» in Schritt 3). Rückschritte der Runde bleiben ausgeschlossen (M4).

## 5. Verwaltung: wo sie es sieht und macht

1. **Runde** (`/admin/merch/rounds/<id>`):
   - Personenzeile zeigt Ausnahmen als Text rechts bzw. darunter:
     «Ersatz angefragt», «1 Artikel fehlt», «CHF 60.00 zurückzahlen»,
     «Nachzahlung CHF 5.00 offen».
   - Aufgeklappte Zeile: Positionen wie heute, dazu der Link **«Bestellung
     korrigieren»**.
   - Kennzahl «Ausnahmen offen 2» ab Schritt 3, sobald es welche gibt.
   - «Jetzt zu tun» in Schritt 7 nennt offene Ausnahmen («3 von 6
     übergeben, 4 von 6 bezahlt, 1 Ersatz wartet auf Zustimmung, CHF 60.00
     Rückzahlung offen»). Schritt 8 erst, wenn alles erledigt ist.
   - **Weitere Aktionen:** «Ausführung fällt aus» (Lieferantenausfall, ab
     Schritt 4).
2. **Bestellung korrigieren** (neu, `/admin/merch/rounds/<id>/orders/<order_id>`),
   Ebene 4: Kopf «[Spirit-Animal] [Rufname] · Winter 2027», Positionen als
   Tabelle mit Menge, Preis, «fehlt», Beträge und Zahlungsstand (Soll,
   bezahlt, offen bzw. zurückzuzahlen). Darunter die Werkzeuge als Formulare:
   - «Position stornieren»: Position, Menge, Grund (Auswahl «Nicht lieferbar»
     oder «Auf Wunsch, mit Lieferant geklärt», dazu Text) → **Vorschauseite
     Vorher/Nachher** (Warenwert, Zuschuss, Eigenanteil, bezahlt, Folge:
     «CHF 60.00 Rückzahlungsbedarf, keine Überweisung ausgelöst») →
     «Storno bestätigen».
   - «Ersatz anbieten»: Position, Ersatz-Ausführung aus dem Sortiment, Preis
     (vor Preisfestlegung der Einkaufspreis, danach Feld «effektiver Preis»),
     Nachricht an das Mitglied → Vorschau mit Folgen → «Angebot senden».
     Offenes Angebot lässt sich zurückziehen.
   - «Fehlt noch» (ab Schritt 6): Menge je Position; später «Nachlieferung
     übergeben» oder fehlende Menge stornieren.
   - **Verlauf** der Änderungen (Datum, Art, Grund, Betrag vorher → nachher,
     wer).
3. **Ausführung fällt aus** (neu, `/admin/merch/rounds/<id>/outage`):
   Ausführung wählen (aus der Sammelliste), Grund → Vorschau je Person
   (Eigenanteil vorher → nachher, Rückzahlung) und Summe → «Für alle
   stornieren». Ganze Runde fällt aus = alle Ausführungen nacheinander.
4. **Übergabe** bei Teillieferung: «Übergeben» übergibt, was da ist; die
   Zeile zeigt «Teilweise übergeben · 1 fehlt». Ganz übergeben ist eine
   Bestellung erst ohne fehlende Menge. Bestellungen ohne verbleibende
   Artikel brauchen keine Übergabe.

## 6. Mitglied: wo es das sieht

1. **Runde** (`/member/merch/rounds/<id>`):
   - **Ersatzangebot** oben als Hinweisbox: «Hoodie Navy L ist nicht
     lieferbar. Angebot: Hoodie Grau L, CHF 65.00 statt 60.00. Dein
     Eigenanteil steigt von CHF 72.00 auf 77.00; bezahlt sind 72.00, du
     zahlst CHF 5.00 nach.» Knöpfe «Ersatz annehmen» und «Ablehnen»
     (Bestätigungsdialog). Nachricht der Verwaltung, falls vorhanden.
   - «Deine Bestellung» zeigt die verbleibenden Positionen, fehlende Menge
     («1 fehlt noch») und gestrichene Positionen durchgestrichen mit Grund.
   - **Änderungen an deiner Bestellung**: Liste mit Datum, was, Grund,
     Eigenanteil vorher → nachher.
   - Stand Zahlung: «CHF 60.00 bekommst du zurück» bzw. «CHF 5.00 offen»;
     zurückgezahlt erst, wenn der Ausgang in der Buchhaltung zugeordnet ist.
2. **Merch-Liste und Dashboard-Kachel:** Stand wie heute, ergänzt um
   «Ersatz bestätigen», «Rückzahlung folgt», «1 Artikel fehlt noch».
3. **Dashboard «Zu erledigen»:** «Merch: Ersatz bestätigen» mit Link zur
   Runde, solange ein Angebot offen ist (L9).

## 7. Daten und Migration

Eine Migration (eigener Commit), nur neue Tabelle und neue Spalten; keine
bestehende Zeile wird geändert:

| Neu | Zweck |
|---|---|
| Tabelle `merch_round_order_changes` | Verlauf und offene Ersatzangebote: Bestellung, Art (Storno, Ersatz, Fehlt, Nachlieferung, Ausfall), Stand (erledigt, angeboten, angenommen, abgelehnt, zurückgezogen), Grund, Position (Kopie der Bezeichnung), Menge, Ersatz-Ausführung und -Preis, Beträge vorher/nachher, bezahlt zum Zeitpunkt, wer und wann. |
| Spalte `merch_round_order_items.missing_quantity` (Standard 0) | fehlende Menge bei Teillieferung |
| Audit-Aktionen | eine für Änderungen an Rundenbestellungen (Art im Detail) |
| nur mit L7 = R1: `claim_refund_payments.merch_change_id` (leer erlaubt), `correction_id` wird optional | Bankausgang einer Merch-Rückzahlung zuordnen. Bestehende Zeilen behalten ihre BillBro-Korrektur; eine Prüfung verlangt genau einen der beiden Verweise. |

## 8. Offene Fragen

| # | Frage | Empfehlung |
|---|---|---|
| L1 | Genügen die vier Werkzeuge (Position stornieren, Ersatz, Teillieferung, Lieferantenausfall)? «Änderung nach Rundenschluss» läuft über dieselben Werkzeuge; Artikel hinzufügen nur über «Wieder öffnen» in Schritt 3. | Ja |
| L2 | Zeitfenster wie Tabelle Abschnitt 4 (Storno und Ersatz ab Schritt 3, Teillieferung ab 6, Ausfall ab 4; nach Abschluss nichts mehr, Rückgaben danach ausserhalb der App). | Ja |
| L3 | Ersatz: Die **Zustimmung des Mitglieds wirkt sofort** (Position wird ersetzt, Beträge neu), ohne zweiten Klick der Verwaltung. Bei «Ablehnen» bleibt die Position, und die Verwaltung entscheidet (neues Angebot oder Storno). Der Entwurf 10/2026 hatte nach der Zustimmung noch «Übernehmen» durch die Verwaltung. | Sofort wirksam (ein Schritt weniger, Zustimmung ist der Entscheid) |
| L4 | Ersatzpreis: vor «Preise festlegen» vorläufig = Einkaufspreis aus dem Sortiment (wird dann mit den anderen definitiv), danach erfasst die Verwaltung den effektiven Preis im Angebot. | Ja |
| L5 | Grund Pflicht bei Storno und Ausfall; das Mitglied sieht ihn. Teillieferung ohne Grund. | Ja |
| L6 | Posten mit Soll 0 bleibt stehen (erledigt), statt gelöscht zu werden; erlassene Posten sperren Änderungen mit Geldfolge. | Ja |
| L7 | Rückzahlung erledigt: **R1** Schatzmeister ordnet den Bankausgang im Kontoauszug der Merch-Forderung zu (Konto 6710), wie heute bei BillBro. Braucht eine kleine Erweiterung der Buchhaltung (Tabelle `claim_refund_payments`, siehe Abschnitt 7). **R2** Die Merch-Verwaltung setzt von Hand «Rückzahlung erledigt»; der Schatzmeister bucht den Ausgang frei auf 6710. Einfacher, aber der Posten bleibt in der Buchhaltung dauerhaft «zu viel bezahlt». | **R1** (ein Weg für alle Rückzahlungen, Abschluss automatisch) |
| L8 | Runde «Abgeschlossen» erst, wenn zusätzlich kein Ersatzangebot offen, keine Menge fehlt und kein Rückzahlungsbedarf besteht; Bestellungen ohne verbleibende Artikel brauchen keine Übergabe. | Ja |
| L9 | Mitglied informieren: Änderungen stehen auf der Rundenseite; ein **Ersatzangebot** zusätzlich unter «Zu erledigen» auf dem Dashboard und **eine Push-Mitteilung nur an diese Person**. Storno und Teillieferung ohne Push. | Ja |
| L10 | Ganze Runde fällt nach der Lieferantenbestellung aus: kein «Abbrechen» (M4), sondern alle Ausführungen über «Ausführung fällt aus»; die Runde läuft bis zum Abschluss weiter (Rückzahlungen). | Ja |
| L11 | Sammelliste und CSV zeigen die aktuellen Mengen (nach Stornos, mit Ersatz). Nachbestellen beim Lieferanten macht die Verwaltung ausserhalb der App. Gutschriften des Lieferanten bucht der Schatzmeister wie heute. | Ja |
| L12 | Im selben Paket aufräumen: alter Bearbeitungsdienst (`MerchOrderEditService`), `merch_catalogue`, `static/js/v2/merch-order-edit.js` samt Test (ohne Aufrufer), Beleg-Upload nur in passenden Schritten (heute prüft er den Stand nicht), «Wieder öffnen» sperrt die andere offene Runde sauber. | Ja |

## 9. Neue Bausteine für die Musterseite (vor der Umsetzung)

| Baustein | Warum neu |
|---|---|
| Vorher/Nachher einer Bestellung mit Zahlungsfolge (Rückzahlung/Nachzahlung) | ähnlich BillBro-Korrektur und Preisvorschau, aber je Person mit «bezahlt» |
| Ersatzangebot für das Mitglied mit Annehmen/Ablehnen | gibt es noch nicht |
| Änderungsverlauf einer Bestellung | gibt es noch nicht |
| Personenzeile mit Ausnahme («1 fehlt», «Rückzahlung offen») | Erweiterung der entschiedenen Personenzeile |

## 10. Rechte

Unverändert: alle neuen Verwaltungsseiten mit `merch_manage`; Annehmen und
Ablehnen eines Ersatzes nur durch das Mitglied der Bestellung (andere: 404);
Rückzahlung zuordnen nur mit den heutigen Buchhaltungsrechten (Schatzmeister).
Vor dem Ändern der Routen wird der heutige Stand im Test festgehalten.

**Umgesetzt:** `tests/routes/test_ux6_access_matrix.py` hält die UX-6a-Adressen als
`UX6A_GET`/`UX6A_POST` fest und prüft sie unverändert; die neuen Adressen stehen in
derselben Matrix.

## 11. Umsetzung (24.12.2026)

- Dienst `MerchExceptionService` (`backend/services/merch_exceptions.py`): Vorschau und
  Ausführung je Werkzeug, Sperre der Runde, Audit `MERCH_ROUND_ORDER_CHANGE`, Offener
  Posten auf den neuen Eigenanteil (`expected`, dann Zahlstatus neu). Bezahlt und keine
  gültigen Banknachweise oder erlassen: blockiert mit «Zuerst in der Buchhaltung klären».
- Seiten Verwaltung: `/admin/merch/rounds/<id>/orders/<order_id>` (Bestellung korrigieren),
  `/admin/merch/rounds/<id>/outage` (Ausführung fällt aus); Runde zeigt Hinweise je Person,
  «Ausnahmen offen» und «Jetzt zu tun» mit Ersatz, fehlenden Artikeln und Rückzahlung.
- Seiten Mitglied: Ersatz annehmen/ablehnen auf der Runde
  (`/member/merch/rounds/<id>/offers/<change_id>/accept|decline`), gestrichene Positionen,
  Rückzahlung, «Änderungen an deiner Bestellung»; Dashboard «Merch: Ersatz bestätigen».
- Rückzahlung (R1): `ClaimRefundPayment.merch_change_id`; im Kontoauszug wählt der
  Schatzmeister «Merch <Runde>» und ordnet den 6710-Ausgang zu.
- Befunde aus UX-6a erledigt: Beleg erst ab «Beim Lieferanten bestellt»;
  Wiedereröffnen sperrt die anderen Runden beim Prüfen. Alter Bearbeitungscode
  (`MerchOrderEditService`, `merch_catalogue`, `merch-order-edit.js`) entfernt.
