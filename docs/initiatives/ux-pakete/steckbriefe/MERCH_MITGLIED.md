# Seitensteckbrief: Merch für Mitglieder (Merch, Runde, frühere Bestellung)

Stand: 20.12.2026. **UX-6a, bestätigt 20.12.2026 (wie empfohlen, N1–N12); umgesetzt 20.12.2026 (Branch `claude/ux6-merch`, Staging-Test offen).**
Seiten: `/member/merch` (heute `member/merch/index.html` mit Tabs Shop und
Meine Bestellungen), neu `/member/merch/rounds/<id>` (Runde: bestellen,
prüfen, Stand), `/member/merch/order/<id>` (frühere Bestellung, heute
Weiterleitung in den Tab). Heute zusätzlich `order.html`, `order_edit.html`,
`orders.html` (alter Bestellweg, entfällt).
Fragen: [Übersicht UX-6](UX6_UEBERSICHT.md), Regeln: [Datenmodell](MERCH_DATENMODELL.md).

## 1. Zweck

**Hauptfrage Mitglied:** Läuft gerade eine Merch-Runde, und was ist mit meiner
Bestellung (eingereicht, was kostet es mich, bezahlt, abgeholt)?

## 2. Merch (`/member/merch`)

Ebene 2, Seitentyp **Liste** (ohne Tabs: es gibt höchstens eine offene Runde).

| Zustand | Hauptaktion im Seitenkopf |
|---|---|
| Runde offen, noch nicht bestellt | «Jetzt bestellen» |
| Runde offen, bestellt | «Bestellung ansehen» |
| Keine Runde offen | keine |

**Aufbau (Ziel)**

1. **Seitenkopf** «Merch», «Zurück zu Verein», Statuszeile z.B. «Runde
   Winter 2027 · bestellen bis 15.01.2027» bzw. «Zurzeit keine Bestellrunde».
2. **Meine Bestellungen** als Liste (Baustein Listenzeile): je Runde eine Zeile
   «Winter 2027» rechts der Stand («Eingereicht · Preise folgen», «CHF 72.00
   offen», «Bezahlt · Abholung offen», «Abgeschlossen»), darunter
   «3 Artikel · eingereicht 04.01.2027». Antippen öffnet die Runde.
3. **Frühere Bestellungen** (Altbestand) zugeklappt als Aufklapper «Frühere
   Bestellungen 1»: Zeile «Bestellung vom 14.11.2025 · Geliefert · CHF 64.00».
4. **Leer:** «Zurzeit läuft keine Bestellrunde. Sobald die Merch-Verwaltung
   eine öffnet, kannst du hier bestellen.»

**Infoliste**

| # | Information heute | Empfehlung | Begründung / Ziel |
|---|---|---|---|
| 1 | Tabs «Shop» und «Meine Bestellungen» | **Weglassen:** eine Liste | Bestellt wird in der Runde. |
| 2 | Shop: alle Artikel als zugeklappte Karten mit Farbe/Grösse/Anzahl je Zeile, «Weitere Variante hinzufügen» | **Verschieben** in die Runde (Abschnitt 3) | Bestellen nur in offener Runde. |
| 3 | «Bestellzusammenfassung» (Anzahl, Gesamtbetrag), «Bestellung aufgeben» | **Ändern:** in der Runde mit Zuschuss und Eigenanteil, «Weiter zur Prüfung» | F7. |
| 4 | Meine Bestellungen: Auswahlklappe «Bestellung vom:» mit «Filtern» | **Weglassen:** Liste | Filterklappe für eine Auswahl widerspricht Abschnitt 5 des Konzepts. |
| 5 | Zusammenfassung: Bestellt am (mit Uhrzeit), Letzte Aktualisierung, Anzahl Artikel, Gesamtbetrag, Status als Chip | **Sofort** in der Zeile: Datum, Anzahl, Stand als Text; «Letzte Aktualisierung» weglassen | Ruhiger. Status als Text (Konzept 4). |
| 6 | Positionen als zugeklappte Karten (Artikel, Variante, Anzahl, Einzelpreis, Gesamtpreis) | **Auf Nachfrage:** auf der Detailseite als Tabelle | Card in Card (Bestandsaufnahme). |
| 7 | «Bearbeiten» bei Status Offen | **Ändern:** «Bestellung ändern» in der Runde, solange sie offen ist | F7. |
| 8 | Leer: «Erste Bestellung aufgeben» | **Ändern:** Leersatz ohne Knopf, wenn keine Runde offen | Kein toter Knopf. |

## 3. Runde (`/member/merch/rounds/<id>`)

Ebene 3, Seitentyp **Detail** mit Bestellformular im Zustand «offen». Rückweg
«Zurück zu Merch».

| Zustand der eigenen Bestellung | Hauptaktion |
|---|---|
| Runde offen, nichts eingereicht | «Weiter zur Prüfung» (am Formularende), danach «Bestellung verbindlich einreichen» |
| Runde offen, eingereicht | «Bestellung ändern»; «Bestellung stornieren» unter «Weitere Aktionen» (Bestätigungsdialog) |
| Runde geschlossen, Preise folgen | keine |
| Verrechnet, Posten offen | keine (Hinweis «Aufs Vereinskonto überweisen …» wie auf dem Dashboard) |
| Bezahlt und übergeben | keine |

**Aufbau (Ziel)**

1. **Seitenkopf** Titel der Runde, Statuszeile «Bestellen bis 15.01.2027 ·
   Zuschuss CHF 20.00».
2. **Schrittleiste** der eigenen Bestellung (Baustein `.stepper`, 4 Schritte,
   bestätigt 10/2026): Bestellen → Eingereicht, Preise folgen → Bezahlen →
   Abgeschlossen. Im Schritt «Bezahlen» Bezahlt und Übergeben getrennt
   («Bezahlt · Abholung offen»).
3. **Bestellen (Runde offen):** je Artikel eine Gruppe mit Beschreibung; je
   Ausführung eine Zeile «Navy · M — CHF 32.00 (vorläufig)» mit Mengenfeld
   (0–10). Keine Klappkarten, keine «Weitere Variante»-Knöpfe: jede bestellbare
   Ausführung steht da (bei vielen Ausführungen je Artikel ein Aufklapper).
   Darunter **Betrag** als Werteliste: Warenwert (vorläufig), Zuschuss,
   Eigenanteil (vorläufig). Am Ende «Weiter zur Prüfung».
4. **Prüfen:** Positionen als Tabelle (Artikel, Ausführung, Menge, Preis),
   Werteliste der Beträge, Satz zur Verbindlichkeit, «Bestellung verbindlich
   einreichen» und «Auswahl ändern».
5. **Nach dem Einreichen / später:** «Deine Bestellung» als Tabelle,
   Beträge (vorläufig bzw. definitiv, mit Hinweis, wenn der definitive Preis
   vom vorläufigen abweicht: «Hoodie Navy L: CHF 60.00 statt 58.00»), Stand
   Zahlung und Übergabe.
6. **Weitere Aktionen** (nur offene Runde, eingereicht): «Bestellung
   stornieren».

**Mobil:** Mengenfeld rechts in der Zeile, Beträge darunter; Hauptknopf volle
Breite. **Computer:** Formular etwa 786 px breit, Beträge rechtsbündig.

## 4. Frühere Bestellung (`/member/merch/order/<id>`)

Ebene 3, **Detail**, nur lesen. Heute leitet die Adresse in den Tab weiter;
künftig eine eigene ruhige Seite: Seitenkopf «Bestellung vom 14.11.2025»,
Statuszeile «Geliefert», Positionen als Tabelle (Artikel, Ausführung, Menge,
Preis), Gesamtbetrag. Kein Bearbeiten. Nur die eigene Bestellung (wie heute,
andere bekommen 404).

## 5. Dashboard und Verein-Hub

- **Hero** (M15, Konzept 2.3): «Merch-Runde Winter 2027 · bestellen bis
  15.01.» mit «Zum Shop», solange eine Runde offen ist und man noch nicht
  eingereicht hat. Serverseitig ein- und ausgeschaltet.
- **Kachel «Merch»** unter «Zur Info»: Stand der jüngsten eigenen
  Rundenbestellung (wie Zeile in Abschnitt 2), sonst «Keine offene Bestellung».
  Heute zeigt sie den Status der jüngsten v1-Bestellung.
- **Offener Betrag** erscheint wie heute unter «Zu erledigen» (Offener Posten).
- **Verein-Hub:** Zeile «Merch-Shop · Artikel bestellen, eigene Bestellungen»
  wird «Merch · Runde Winter 2027 offen» bzw. «Bestellungen ansehen».

## 6. Rollen

Alle angemeldeten Mitglieder wie heute. Jede Person sieht nur die eigene
Bestellung. Keine Änderung an Rechten (Test `test_ux6_access_matrix.py`).

## 7. Befunde

A-048 (leere Bestellung) und A-052 (doppeltes Absenden): erledigt durch das
neue Formular (eine Bestellung je Runde, Prüfung vor dem Speichern, siehe
Datenmodell Abschnitt 5). Alter Bestellweg wird abgeschaltet.

## 8. Offene Fragen

N1, N2, N8, N9, N10 in der Übersicht.
