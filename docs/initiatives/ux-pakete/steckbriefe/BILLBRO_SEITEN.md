# Seitensteckbriefe: BillBro-Seiten im Event-Kontext

Stand: 13.12.2026. **UX-2, bestätigt 13.12.2026** (Empfehlungen angenommen). Form wie [Eventdetail](EVENTDETAIL.md),
hier fünf kleine Seiten in einer Datei. Der BillBro-Ablauf am Abend selbst ist der
Tab BillBro im [Eventdetail](EVENTDETAIL.md) (#15–#30).

Alle fünf Seiten entstanden in U2-17 schnell und funktional: Fliesstext, eigener
Zurück-Absatz im Inhalt statt im Seitenkopf, keine Gruppen. **Die Fachlogik
(Vorschau, Bestätigung, Verlauf, Zahlungsbilanz nach `DOMAIN.md`) bleibt
unverändert.** UX-2 ändert nur Darstellung, Rückwege und Texte.

| Seite | Adresse | Template | Ebene / Typ | Wer |
|---|---|---|---|---|
| A Abrechnung korrigieren | `/billbro/<id>/correction` | `events/billbro_correction.html` + `_billbro_correction_form.html` | 4 / Assistent (Eingabe → Vorschau → Bestätigung) | Organisation des Events, Admin |
| B Vereinskorrektur vorbereiten | `/billbro/<id>/correction-drafts` | `events/billbro_drafts.html` + `_billbro_draft_summary.html` | 4 / Assistent mit Entwurfsliste | vorbereiten: Organisation; lesen: Finanzrollen |
| C Finanzkorrektur prüfen | `/billbro/<id>/correction-drafts/<d>/approve` | `events/billbro_approval.html` | 4 / Vorschau mit Bestätigung | Schatzmeister, Admin (`accounting_write`) |
| D Zahlungs- und Rückzahlungsstand | `/billbro/<id>/correction-balances` | `events/billbro_balances.html` | 3 / Detail (nur lesen) | eigenes Mitglied (nur eigener Posten); Organisation und Finanzrollen alle |
| E Betrag prüfen | Fehlerantwort von BillBro-Eingaben ohne JavaScript | `events/billbro_amount_error.html` | 4 / Formular (Korrektur eines Betrags) | wer den Betrag eingegeben hat |

Gemeinsam für alle fünf (Muss, ohne Frage):

- Seitenkopf über das Makro mit Zurück-Link oben: A, B, E «Zum Event» (öffnet Tab
  BillBro), C «Zurück zu Entwürfen», D «Zum Event» bzw. für Finanzrollen «Zurück zu Entwürfen».
  Heute steht der Rückweg als Absatz im Inhalt, bei D nur «Zurück».
- **Kaputte Umlaute reparieren:** B und die Zusammenfassung (genutzt in B und C)
  zeigen seit 18.10.2026 «ZurÃ¼ck», «EntwÃ¼rfe», «â†’» usw. (doppelt kodiert).
- Sichtbare Texte mit «ae/oe/ue» korrigieren (Meldungen von C: «zurueckgegeben»,
  «bestaetigt», «Ueberweisung»; Zusammenfassung: «Eingaenge», «zurueckgezahlt»).
- Vorher/Nachher als **Tabelle** (Person · vorher · nachher) statt langer
  Semikolon-Zeilen; auf dem Handy je Person ein Block.
- Statuszeile mit dem Event: «Monatsessen, 14.11.2026 · abgeschlossen».

---

## A. Abrechnung korrigieren

> **Nachbesserung 15.12.2026 (gilt vor dem Text unten):** Die Seite ist ein
> Assistent in drei Schritten, **Ändern → Prüfen → Gespeichert**. Alle
> bisherigen Angaben sind eingetragen. Je Person steht eine einzige Auswahl
> (Sparsam, Normal, All-In, Abwesend) in einer Personenliste; Abwesende stehen
> im Aufklapper «Nicht anwesend». «Zurück zum Ändern» behält alle Eingaben.
> Die Klärung zu privaten Zahlungen (A5, Kontrollkästchen und Vermerk)
> **entfällt**; an ihrer Stelle steht ein Hinweissatz. «Prüfen» zeigt nur, was
> sich ändert («vorher → nachher»), und eine Tabelle Person · Ess-Typ · Anteil.

**Zweck:** Eine abgeschlossene, noch unbezahlte Abrechnung nachvollziehbar
korrigieren. **Hauptfrage Organisation:** Was ändert sich für wen, bevor ich bestätige?

**Hauptaktion je Zustand:** Eingabe → **Vorschau prüfen**; Vorschau → **Korrektur
bestätigen** (Nebenaktion «Vorschau verwerfen»); bereits bezahlt → keine Eingabe,
Satz mit Verweis auf B.

**Aufbau (Ziel):** Seitenkopf → ein Satz, was korrigierbar ist → Schrittleiste
«Werte · Vorschau · Bestätigt» → Formular in Gruppen (Beträge · Zahlweg · Anwesenheit
und Ess-Typen als Tabelle mit je zwei Auswahlfeldern pro Person · Grund) → Vorschau →
unten Verlauf (aufklappbar).

| # | Information heute | Empfehlung | Begründung / Ziel |
|---|---|---|---|
| A1 | Absatz, was korrigierbar ist und was nicht | Sofort, auf zwei Sätze gekürzt | – |
| A2 | Link «Bei erfassten Zahlungen: Vereinskorrektur als Entwurf vorbereiten» (Vereinskonto) | Sofort, nur wenn Zahlungen erfasst sind | Heute auch ohne Zahlungen. |
| A3 | «Restaurantrechnung: CHF … Es werden keine Benachrichtigungen oder Zahlungen ausgelöst.» | Sofort, zweiter Teil als Hinweis bei der Bestätigung | – |
| A4 | Felder Restaurantrechnung, Gesamtbetrag, Zahlweg, auslegende Person | Sofort, Gruppe «Beträge und Zahlweg» | – |
| A5 | Privat ausgelegt: Klärung (Kontrollkästchen + Vermerk) | Sofort, nur bei privatem Zahlweg | U2-17c0, unverändert. |
| A6 | Pro Person: Satz «ursprüngliche Antwort», Auswahl Anwesenheit, Auswahl Ess-Typ (Label nur der Name) | Sofort, als Tabelle Person · Antwort · Anwesenheit · Ess-Typ; Label «Ess-Typ <Name>» | Heute lange Liste ohne Struktur. |
| A7 | Grund (Pflicht) | Sofort | – |
| A8 | Vorschau Vorher/Nachher: Rechnung, Gesamt, Empfänger, Grund, Klärung, Zeilen je Person, GGL-Ränge | Sofort als Tabellen (Gemeinsam) | – |
| A9 | Verlauf: je Korrektur aufklappbar mit Vorher/Nachher, Forderungen, GGL | Nachfrage, unten, aufklappbar wie heute | – |
| A10 | Fehlermeldung oben (rot) | Sofort, Fehlerzusammenfassung (UX-1b-3) | – |

---

## B. Vereinskorrektur vorbereiten (Entwürfe)

**Zweck:** Bei schon erfassten Zahlungen eine Korrektur als Entwurf vorschlagen,
ohne die Abrechnung zu ändern. **Hauptfrage Organisation:** Welche Mehrforderung
oder Rückzahlung entstünde? **Hauptfrage Finanz:** Welcher Entwurf wartet auf mich?

**Hauptaktion je Zustand:** Organisation: Eingabe → **Vorschau prüfen** → **Entwurf
speichern**; Entwurf offen → «Entwurf zurückziehen» (unter Weitere Aktionen des
Entwurfs). Finanzrolle: offener Entwurf → **Entwurf prüfen** (führt zu C).

**Aufbau (Ziel):** Seitenkopf → Satz «Ein Entwurf ändert die Abrechnung noch nicht»
→ offene Entwürfe zuerst (Status, Ersteller, Datum, Ausgangsstand aktuell/veraltet)
→ Formular für neuen Entwurf (nur Organisation, aufklappbar wenn schon ein offener
existiert) → erledigte Entwürfe aufklappbar.

| # | Information heute | Empfehlung | Begründung / Ziel |
|---|---|---|---|
| B1 | Zwei Absätze Erklärung | Sofort, ein Satz; Rest Nachfrage | – |
| B2 | Formular (wie A, Zahlweg fest Vereinskonto) | Sofort für Organisation, unter den offenen Entwürfen | – |
| B3 | Vorschau mit Knopf «Entwurf speichern – noch keine Änderung der Abrechnung» | Sofort, Knopf «Entwurf speichern», Folge als Satz darüber | Knopftext benennt das Ergebnis, nicht die Einschränkung. |
| B4 | Link «Aktuellen Zahlungs- und Rückzahlungsstand ansehen» | Sofort, als Nebenaktion im Seitenkopf | – |
| B5 | Gespeicherte Entwürfe (aufklappbar): Datum, Ersteller, Status, Ausgangsstand, Zusammenfassung, Grund der Rückgabe | Sofort für offene, Nachfrage für erledigte | – |
| B6 | Link «Finanziell prüfen oder zur Bearbeitung zurückgeben» | Sofort als Knopf «Entwurf prüfen» | – |
| B7 | Rückzug mit Grund (Formular im Entwurf) | Nachfrage, unter dem Entwurf | Seltene Aktion. |
| B8 | Kaputte Umlaute | Muss, reparieren | siehe Gemeinsam. |

---

## C. Finanzkorrektur prüfen

**Zweck:** Einen Entwurf finanziell bestätigen oder mit Grund zurückgeben.
**Hauptfrage Schatzmeister:** Stimmen die neuen Beträge, und was löst die Bestätigung aus?

**Hauptaktion:** **Finanzkorrektur bestätigen**; Nebenaktion «Zur Bearbeitung
zurückgeben» (aufklappbar mit Grund).

| # | Information heute | Empfehlung | Begründung / Ziel |
|---|---|---|---|
| C1 | «Vorbereitet von …», Satz zu Folgen | Sofort, in Statuszeile «Entwurf von Max, 12.12.2026» und ein Satz Folgen | – |
| C2 | Zusammenfassung (gleich wie B) | Sofort als Tabelle | – |
| C3 | Knopf «Finanzkorrektur verbindlich bestätigen» | Sofort, «Finanzkorrektur bestätigen» | – |
| C4 | Klappe «Zur Bearbeitung zurückgeben» mit Grund | Nachfrage, wie heute | – |
| C5 | Meldungen mit «ae/ue» | Muss, Umlaute | Grundsatz UI.md. |

---

## D. Zahlungs- und Rückzahlungsstand

**Zweck:** Für jede Forderung des Events sehen, was gefordert, eingegangen,
zurückgezahlt und noch offen ist. **Hauptfrage Mitglied:** Was schulde ich noch,
oder bekomme ich etwas zurück?

**Hauptaktion:** keine (nur lesen). Finanzrolle: Nebenaktion «Bankausgänge abgleichen».

| # | Information heute | Empfehlung | Begründung / Ziel |
|---|---|---|---|
| D1 | Erklärsatz zu Eingängen und Rückzahlungen | Nachfrage (Hinweis unter der Tabelle) | – |
| D2 | Je Person: Soll, Eingang brutto, zurückgezahlt, verbleibend netto | Sofort als Tabelle; Mitglied sieht nur die eigene Zeile hervorgehoben («Du») | Heute Fliesstext pro Person. |
| D3 | Je Person: Forderung offen, Rückzahlung offen | Sofort, als eigene Spalten; offener Betrag hervorgehoben | Wichtigste Zahl. |
| D4 | Einzelne Eingänge/Rückzahlungen mit Datum (Link zur Zuordnung für Finanzrollen), «zurückgenommen» | Nachfrage, aufklappbar je Person | – |
| D5 | Link «Bankausgänge in der Buchhaltung abgleichen» | Sofort für Schatzmeister im Seitenkopf | – |
| D6 | Leer «Keine Forderungen vorhanden.» | Sofort | – |

---

## E. Betrag prüfen

Fehlerseite, wenn ein BillBro-Betrag (Schätzung, Rechnung, Gesamtbetrag) ohne
JavaScript ungültig abgeschickt wurde. **Ziel: entfällt.** Der Fehler erscheint
direkt am Feld im Tab BillBro, Eingabe erhalten (Konzept 4). Bis dahin gilt:

| # | Information heute | Empfehlung | Begründung / Ziel |
|---|---|---|---|
| E1 | Titel «Betrag prüfen», Absatz «Zurück zu BillBro» | Weglassen mit dem Umbau (Fehler am Feld im Event) | Eine Seite weniger. |
| E2 | Ein Feld mit Fehlermeldung, Knopf «Korrigierten Betrag speichern» | Verschieben ins Event (Feldfehler) | – |

---

## Rollen (alle fünf)

Siehe Tabelle oben. Fehlende Rechte: Links und Knöpfe erscheinen nicht; Direktaufruf
→ 403 mit Rückweg (heute so umgesetzt).

## Offene Fragen

Keine eigenen. Abhängig von Eventdetail #15 und #23 (Einstieg unter «Weitere Aktionen»).

## Befunde

A-001 (U6: Routen `/billbro/`, `/billbro/<id>/calculator` rufen fehlende Templates
auf; nicht Teil von UX-2, Altlast bleibt U6), keine weiteren UX-2-Befunde. Kodierfehler
B/C ist neu (nicht im Befundregister).
