# Seitensteckbrief: Buchhaltung (Rahmen, Tab Buchen, Tab Journal)

Stand: 18.12.2026. **UX-5, bestätigt 18.12.2026 (wie empfohlen), umgesetzt 18.12.2026.** Form wie [Mitglieder](MITGLIEDER.md).
Seite: `/accounting/` (Template `templates/accounting/index.html`, Route `accounting.index`).
Ebene 2, Seitentyp **Arbeitsbereich mit Tabs**. Fragen tragen die Nummern der
[Übersicht UX-5](UX5_UEBERSICHT.md).

## 1. Zweck

Die laufende Buchhaltung eines Geschäftsjahrs führen und prüfen.

**Hauptfrage Schatzmeister:** Was muss ich jetzt erledigen (Kontoauszug, Belege,
offene Posten), und wie steht das Jahr?
**Hauptfrage Revisor:** Wie steht das Jahr, und wo finde ich eine Buchung?

## 2. Hauptaktion je Zustand

| Zustand | Anzeige im Seitenkopf |
|---|---|
| Schatzmeister, offene Bankbewegungen | «3 Bewegungen prüfen» → Kontoauszug prüfen (B2) |
| Schatzmeister, keine offenen Bewegungen | «Kontoauszug importieren» → Upload im Tab Buchen |
| Schatzmeister, kein Geschäftsjahr | «Geschäftsjahr eröffnen» (Formular wie heute) |
| Revisor, Freigabe «lesen» | keine Hauptaktion |
| Jahr abgeschlossen | keine Hauptaktion; Statuszeile «Abgeschlossen» |

## 3. Aufbau (Ziel)

1. **Seitenkopf** «Buchhaltung», «Zurück zu Verein», Statuszeile «Geschäftsjahr
   2026 · Offen» (bzw. «In Prüfung», «Abgeschlossen»), Hauptaktion nach Tabelle.
2. **Jahreswahl** als sichtbares Auswahlfeld (`.stats-filter`), ersetzt die
   Klappe «Geschäftsjahr» (B2).
3. **Tabs** Buchen · Journal · Planen · Abschluss (B1). Alte Tab-Adressen werden
   auf den passenden Tab umgeleitet.

### Tab Buchen

1. **Kennzahlen** (`.metric-tiles`, B3): Jahresergebnis, Einnahmen, Ausgaben,
   Budget genutzt («28 % von CHF 12'750»).
2. **Jetzt zu tun** (`.item-list`, B4): Bankbewegungen prüfen *n*, Belege
   verbuchen *n*, Beitrags-Posten 2026 anlegen (nur wenn sie fehlen),
   Prüfanmerkungen offen *n*. Ohne Aufgaben «Alles erledigt.».
3. **Belege** (B6): offene Belege als Zeilen (Name, Betrag/Vorschlag rechts,
   darunter Datum · eingereicht von [Spirit-Animal] [Rufname]); Zeile öffnet
   «Buchung erfassen» mit diesem Beleg. Verbuchte Belege als Aufklapper mit Anzahl.
4. **Offene Posten** (B7): je Mitglied ein Aufklapper («[Spirit-Animal]
   [Rufname] · CHF 600.00 offen»), darin die Posten als Werteliste mit
   «Als beglichen markieren» (Bestätigungsdialog). Beglichen/erlassen zugeklappt.
5. **Kontoauszüge**: Upload-Formular (Datei, «Importieren»), frühere Importe als
   Aufklapper mit Liste (Datum, Datei gekürzt, Zahl Bewegungen); «Import löschen»
   nur über «Weitere Aktionen» der Zeile bzw. im Prüfablauf.

Für den Revisor zeigt der Tab Buchen nur Kennzahlen, offene Belege (ohne
Verbuchen), offene Posten (ohne Knopf) und offene Prüfanmerkungen. Den Import
sieht er wie heute nicht.

### Tab Journal

1. **Filterleiste** kompakt (`.filter-bar`): Konto, Richtung (B5). Kein Suchfeld.
2. «Buchung erfassen» als Nebenknopf über der Liste (Schatzmeister).
3. **Liste** (`.list-switch`): Handy Zeilen (Beschreibung, Betrag rechts mit
   Vorzeichen, darunter Datum · Konto · Beleg-Symbol); ab 650 px Tabelle Datum
   (Link), Beschreibung, Konto, Betrag (rechtsbündig), Beleg. Zeile öffnet die
   Buchung. Leer: «Noch keine Buchungen in 2026.»

## 4. Infoliste

| # | Information heute | Empfehlung | Begründung / Ziel |
|---|---|---|---|
| 1 | Klappe «Geschäftsjahr» mit Jahresauswahl, CSV/PDF, Jahr eröffnen | **Ändern:** Jahr sichtbar über den Tabs; CSV/PDF in Abschluss «Unterlagen»; Jahr eröffnen in Planen unter «Weitere Aktionen» (B2, B11) | Konzept 2.5: Jahreswahl sichtbar. |
| 2 | 9 Tabs, auf dem Handy seitlich scrollend | **Ändern:** 4 Tabs (B1) | Konzept: höchstens 4 Tabs. |
| 3 | Tab Übersicht: 6 Kennzahlen (`.metrics-spotlight`) | **Ändern:** 4 Kacheln im Tab Buchen (B3) | Konzept 2.5: 2–4 Kacheln. |
| 4 | «Saldo» | **Umbenennen** «Jahresergebnis» | Ist Einnahmen minus Ausgaben, nicht Kontostand. |
| 5 | Kennzahl Buchungen, Offene Belege | **Verschieben** in «Jetzt zu tun» bzw. Journal-Statuszeile | Zahl dort, wo man handelt. |
| 6 | «Mitgliederbeiträge anlegen» (Knopf mit `confirm()`) | **Ändern:** Zeile in «Jetzt zu tun», Bestätigungsdialog | Muster vom 13.12. |
| 7 | Tab Import: Karte mit Upload + Tabelle Historie mit Löschen je Zeile | **Ändern:** Abschnitt «Kontoauszüge» im Tab Buchen, Historie zugeklappt, Löschen unter «Weitere Aktionen» | A-123, Gefahrenaktion versteckt. |
| 8 | Tab Belege: Filterkarte (Status, Event) + Tabelle mit 2 Knöpfen je Zeile | **Ändern:** offene oben, verbuchte zugeklappt; Zeile als Ziel; Event-Filter weg (B6) | Konzept 2.4, A-123. |
| 9 | Tab Offene Posten: Tabelle mit Gruppenzeilen (rechtsbündig) | **Ändern:** Aufklapper je Mitglied (B7) | Gruppenzeilen-Fehler, Handy. |
| 10 | Tab Journal: Filterkarte, Tabelle mit fixer 1. Spalte, Betrag auf dem Handy abgeschnitten | **Ändern:** Filterleiste kompakt, `.list-switch` (B5) | Handy-Lesbarkeit. |
| 11 | Knopf «Buchung erfassen» im Journal | Sofort, als Nebenknopf | Manuelle Buchung ist Sonderfall (Okt.-Entscheid). |
| 12 | Tabs Budget, Statistik, Kontenplan, Abschluss | **Verschieben** nach Planen, Planen, eigene Seite, Abschluss | Siehe [Planen](BUCHHALTUNG_PLANEN.md), [Abschluss](BUCHHALTUNG_ABSCHLUSS.md), [Kontenplan](BELEGE_KONTENPLAN.md). |
| 13 | Namen der Mitglieder | Sofort als [Spirit-Animal] [Rufname] | DOMAIN.md. |
| 14 | Fehlt: Jahresstatus auf einen Blick | **Neu** in der Statuszeile | Konzept: Seitenkopf mit Status. |

## 5. Rollen

Unverändert: Lesen Schatzmeister, Revisor, Admin, Freigaben «lesen» und
«bearbeiten»; Import und Kontenplan nur Schreibende (heute schon 403 für
Lesende). Knöpfe zum Ändern sieht nur, wer schreiben darf.

## 6. Offene Fragen

B1–B7 in der Übersicht.

## 7. Befunde

- Budget-Handyfehler, A-123, Gruppenzeilen: siehe Übersicht «Ohne Frage».
- «Offene Belege» zählt alle Jahre (Fachlicher Hinweis 1).
