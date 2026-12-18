# UX-5 Buchhaltung: Übersicht der Seitensteckbriefe

Stand: 18.12.2026. **Bestätigt 18.12.2026: B1–B18 wie empfohlen. Umgesetzt 18.12.2026** (Abweichungen siehe «Umsetzung» am Ende). Branch
`claude/ux5-buchhaltung` (von master `3db231f`, PWA 3.19.1). Form wie
[UX-4](UX4_UEBERSICHT.md).

So liest man ihn: Die Kernaussagen sagen in wenigen Sätzen, was sich ändert. Die
Fragen B1–B18 unten haben je eine Empfehlung; du antwortest nur dort, wo du anders
entscheiden willst. Details je Seite stehen in den sechs Steckbriefen.

**Grenze dieses Pakets:** reine Oberfläche. Buchungslogik, Bankabgleich,
Forderungen, Geschäftsjahre und alle Berechnungen bleiben unverändert. Was mir
dabei fachlich aufgefallen ist, steht unten unter «Fachliche Hinweise» und wird
nicht still mitbehoben.

## Seiten des Bereichs

| Seite | Adresse | Ebene / Seitentyp | Steckbrief |
|---|---|---|---|
| Buchhaltung (heute 9 Tabs) | `/accounting/` | 2 / Arbeitsbereich | [BUCHHALTUNG](BUCHHALTUNG.md) |
| Tab Planen (Budget und Auswertung) | `/accounting/?tab=planen` | 2 / Auswertung im Tab | [BUCHHALTUNG_PLANEN](BUCHHALTUNG_PLANEN.md) |
| Tab Abschluss, Prüffassungen | `/accounting/?tab=abschluss`, `/accounting/year/<id>/revisions` | 2 bzw. 3 | [BUCHHALTUNG_ABSCHLUSS](BUCHHALTUNG_ABSCHLUSS.md) |
| Buchung, Buchung erfassen / bearbeiten | `/accounting/booking/…` | 3 / Detail, 4 / Formular | [BUCHUNG](BUCHUNG.md) |
| Kontoauszug prüfen, Zahlung zuordnen, Zuordnung zurücknehmen | `/accounting/import/…` | 4 / Warteschlange bzw. Formular | [KONTOAUSZUG](KONTOAUSZUG.md) |
| Beleg einreichen, Meine Belege, Kontenplan, Konto bearbeiten | `/accounting/receipt/upload`, `/member/receipts`, `/accounting/accounts…` | 4 / Formular, 2 / Liste | [BELEGE_KONTENPLAN](BELEGE_KONTENPLAN.md) |

Wer was sieht: Schatzmeister (und Bereichsfreigabe «Buchhaltung bearbeiten»)
arbeitet überall; Revisor (und Freigabe «Buchhaltung lesen») liest, kommentiert
und bestätigt das Jahr; Admin wie Schatzmeister plus stellvertretende
Bestätigung; Mitglieder sehen nur «Beleg einreichen» und «Meine Belege».

Nicht in UX-5: «Verein übernimmt aus Budget» bei BillBro (Konzept offen), Merch
(UX-6), BillBro-Seiten mit Buchhaltungsbezug (Zahlungsstand, Korrektur; in UX-2
umgesetzt).

## Kernaussagen

**Vier Tabs statt neun.** Die im Oktober bestätigten drei Arbeitsbereiche
werden zu den Tabs **Buchen · Journal · Planen · Abschluss**. «Buchen» ist die
Arbeitsliste (Kontoauszug, offene Belege, offene Posten) mit den Kennzahlen
oben, «Journal» die Liste aller Buchungen, «Planen» Budget und Auswertung,
«Abschluss» die Revision. Der Kontenplan wird eine eigene Seite. Alte Links
(`?tab=import`, `?tab=statistik` …) führen auf den passenden Tab.

**Jahr und Hauptaktion sichtbar.** Statt der Klappe «Geschäftsjahr» steht das
Jahr als Auswahlfeld über den Tabs (wie die Saison in der GGL), der Status in
der Statuszeile («Geschäftsjahr 2026 · Offen»). Der Schatzmeister hat oben
einen Knopf: «3 Bewegungen prüfen», wenn welche offen sind, sonst
«Kontoauszug importieren».

**Handy ohne kaputte Tabellen.** Der Budget-Fehler ist gefunden und wird
behoben (siehe unten). Listen zum Finden und Öffnen (Journal, Belege, Meine
Belege) werden auf dem Handy zu Zeilen, Vergleichstabellen (Budget, Ergebnis je
Jahr) bleiben Tabellen mit fester erster Spalte.

**Abläufe nach Konzept.** Kontoauszug prüfen wird eine Warteschlange (eine
Bewegung im Fokus), Buchung und Beleg sind je ein Formular statt
Klick-Schritte, «Bearbeiten» einer Buchung öffnet eine eigene Seite,
Rücknahmen stehen unter «Weitere Aktionen».

## Ohne Frage umgesetzt (Muss: Regel, Fehler oder Barriere)

- **Budget auf dem Handy (Auftrag):** Ursache ist die Regel
  `.accounting-budget-table td:first-child { overflow-wrap: anywhere; max-width:
  min(9.5rem, 40vw) }`. Weil ein Wort an jeder Stelle umbrechen darf, ist die
  kleinste Breite der Kontospalte ein einziges Zeichen. Der Browser drückt die
  Tabelle deshalb auf Bildschirmbreite zusammen, statt sie seitlich wischbar zu
  machen; die Kontospalte schrumpft auf einen Buchstaben, das Formular in jeder
  Zeile frisst den Rest. Derselbe Fehler trifft die «Ergebnis-Übersicht» der
  Statistik (Spalte «Jahr» senkrecht) und den Kontenplan. Behoben über eine
  Mindestbreite der ersten Spalte und den Baustein «Werte vergleichen».
- **A-123:** Lange Dateinamen in der fixierten ersten Spalte verdecken auf dem
  Handy alle anderen Spalten (Import-Historie, ebenso Tab Belege und Meine
  Belege). Diese Listen werden auf dem Handy zu Zeilen; die Tabelle am Computer
  kürzt den Dateinamen.
- **Gruppenzeilen rechtsbündig:** «Mitgliederbeiträge · Einnahmen» und die
  Namen bei Offene Posten stehen rechts und werden auf dem Handy abgeschnitten
  (die Regel «letzte Spalte rechtsbündig» greift auf die einzige Zelle). Links.
- **Ringdiagramm** «Ausgaben nach Kontengruppe» und **Vollbild-Knöpfe** der
  Diagramme widersprechen den Diagrammregeln vom 13.12. (keine Kuchen/Ringe,
  kein Vergrössern): Balken in HTML bzw. Linie ohne Vollbild.
- **Browser-Rückfragen** (`confirm()`) bei Geschäftsjahr eröffnen, Beiträge
  anlegen, Posten begleichen, Import löschen, Bewegung ignorieren, Jahr
  freigeben/bestätigen: Bestätigungsdialog mit Folgensatz (Baustein vom 13.12.).
- **Seitenköpfe:** Prüffassungen und «Zuordnungen zurücknehmen» bauen den Kopf
  von Hand; Rückwege uneinheitlich («Zurück zum Journal», «Zur Buchhaltung»,
  «Zurück zum Kontoabgleich»). Künftig Makro und «Zur Buchhaltung» bzw. «Zur
  Buchung».
- **Beträge** rechtsbündig, Tausendertrennzeichen wie sonst in der App
  (`CHF 11'355.00`); Gruppen gleichen Namens (Essen, Merch, Reisen gibt es als
  Einnahme und Ausgabe) mit Zusatz «Einnahmen»/«Ausgaben».
- **Prüffassungen** zeigen gespeicherte Unterlagen heute roh («Konto 12: 4200
  Rp»): als Tabelle mit Kontonummer und CHF (gleiche Werte, nur lesbar).
- **A-072** (Beleg-Upload endet für Mitglieder auf gesperrter Seite): mit dem
  heutigen Code nachgeprüft, erledigt. Mitglieder können keine Buchung wählen
  und landen nach dem Einreichen bei «Meine Belege».

## Rechte (bleiben unverändert)

Beleg: `tests/routes/test_ux5_access_matrix.py`. Die Vorher-Tabelle ist auf
master `3db231f` aufgenommen: 25 Seitenadressen und 25 Formularadressen, je
Gast, Mitglied, Revisor, Schatzmeister, Freigabe «lesen», Freigabe «bearbeiten»
und Admin. Nach UX-5 laufen dieselben Prüfungen; nur diese Adressen ändern
sich, jeweils mit denselben Rollen:

| Adresse | Heute | Danach |
|---|---|---|
| `/accounting/?tab=uebersicht, import, posten, belege, budget, statistik` | Tabs | führen auf Buchen bzw. Planen; `tab=import` bleibt für Lesende 403 |
| `/accounting/?tab=kontenplan` | Tab (nur Schreibende) | Weiterleitung auf die Seite Kontenplan; für Lesende weiter 403 |
| `/accounting/accounts` (GET) | Weiterleitung auf den Tab | eigene Seite Kontenplan, gleiche Rollen |
| `/accounting/accounts/new` | – | Formular «Konto anlegen» (neu), gleiche Prüfung wie `/accounts` |
| `/accounting/booking/<id>/edit` (GET) | 405 (nur Formular-Ziel) | Formularseite «Buchung bearbeiten», gleiche Prüfung wie das Speichern |

Keine Migration. Keine Änderung an Bereichsfreigaben, Step-up oder Revision.

## Wo die Bausteine herkommen

| Baustein | Stand | Einsatz in UX-5 |
|---|---|---|
| Seitenkopf mit Statuszeile und Hauptaktion | entschieden 13.12. | alle Seiten |
| Tabs (höchstens 4, Handy Icon über Text) | entschieden 13.12. | Buchhaltung |
| Jahreswahl sichtbar `.stats-filter` | entschieden 18.12. (Musterseite 23) | über den Tabs |
| Kennzahlen `.metric-tiles` | entschieden 13.12. | Tab Buchen |
| «Zu erledigen» als `.item-list` | entschieden 18.12. (Musterseite 22) | «Jetzt zu tun» im Tab Buchen |
| Listenzeile / `.list-switch` | entschieden 13.12. | Journal, Belege, Meine Belege, Importe |
| Filterleiste kompakt `.filter-bar` | entschieden 13.12. | Journal, Belege |
| Aufklapper-Gruppe, `.summary-list`, `.more-actions`, Bestätigungsdialog | entschieden | überall |
| Schrittleiste `.stepper`, «Jetzt zu tun» `.next-step` | entschieden 13.12. | Abschluss |
| Warteschlange `.queue-head` / `.queue-actions` | entschieden 13.12. | Kontoauszug prüfen |
| Diagramme `.chart-panel` (Linie), `.bar-list` | entschieden 13.12. | Planen |
| **Budget als Vergleichstabelle mit Bearbeiten** | **neu, Musterseite 27** | Planen |
| **Prüfanmerkungen (Kommentarliste mit Status)** | **neu, Musterseite 28** | Abschluss, Buchung |
| **Buchhaltung als Ganzes** (Jahreswahl, Kacheln, Tabs, Jetzt zu tun) | **neu, Musterseite 29** | Tab Buchen |

## Fragen mit Empfehlung

| # | Frage | Empfehlung |
|---|---|---|
| B1 | Vier Tabs **Buchen · Journal · Planen · Abschluss**. Buchen = Kennzahlen, «Jetzt zu tun», offene Belege, offene Posten, Kontoauszüge. Journal = alle Buchungen. Planen = Budget und Auswertung (heute Statistik). Abschluss = Revision. «Übersicht», «Import», «Belege», «Offene Posten», «Statistik» und «Kontenplan» sind keine eigenen Tabs mehr. (Alternative: drei Tabs wie im Oktober-Entwurf, Journal unten in Buchen; wird bei 50–100 Buchungen im Jahr lang.) | Vier Tabs |
| B2 | Seitenkopf: Statuszeile «Geschäftsjahr 2026 · Offen»; Jahr als sichtbares Auswahlfeld über den Tabs (wie GGL-Saison), die Klappe «Geschäftsjahr» entfällt. Hauptaktion nur Schatzmeister: «3 Bewegungen prüfen», wenn offene Bankbewegungen da sind, sonst «Kontoauszug importieren» (springt zum Upload im Tab Buchen). Revisor ohne Hauptaktion. | Ja |
| B3 | Kennzahlen im Tab Buchen als vier Kacheln: **Jahresergebnis**, Einnahmen, Ausgaben, **Budget genutzt** (Ausgaben, «28 % von CHF 12'750»). «Buchungen» und «Offene Belege» sind keine Kachel mehr, sondern Zahl in der jeweiligen Zeile. «Saldo» heisst «Jahresergebnis», weil es Einnahmen minus Ausgaben des Jahres ist und nicht der Kontostand. | Ja |
| B4 | «Jetzt zu tun» im Tab Buchen als Liste wie auf dem Dashboard: «Bankbewegungen prüfen 3», «Belege verbuchen 2», «Beitrags-Posten 2026 anlegen» (nur wenn sie fehlen), «Prüfanmerkungen offen 1». Ohne Aufgaben «Alles erledigt.». Revisor sieht nur die Anmerkungen. | Ja |
| B5 | Journal als Liste «Finden und öffnen»: Handy Zeilen (Beschreibung, Betrag rechts mit +/−, darunter Datum · Konto), Computer Tabelle (Datum als Link, Beschreibung, Konto, Betrag rechtsbündig, Beleg). Filterleiste kompakt mit Konto und Richtung in der Klappe, **ohne Suchfeld** (eine Suche bräuchte eine neue Abfrage; bei Bedarf eigenes Paket). «Buchung erfassen» als Nebenknopf über der Liste. | Ja |
| B6 | Belege im Tab Buchen: offene Belege als Zeilen mit «Verbuchen» als Ziel der Zeile (Schatzmeister); verbuchte Belege zugeklappt («Verbucht 12»). Filter nach Event entfällt (zeigt heute alle Jahre gemischt, siehe Fachliche Hinweise). | Ja |
| B7 | Offene Posten im Tab Buchen: je Mitglied ein Aufklapper «Otter Nico · CHF 600.00 offen», darin die Posten als Werteliste. Beglichene und erlassene Posten zugeklappt darunter. «Als beglichen markieren» bleibt beim Posten, mit Bestätigungsdialog («Normalerweise erledigt das der Kontoabgleich»). | Ja |
| B8 | Budget (Tab Planen) als Vergleichstabelle: Konto fix links, Budget, Ist, Abweichung rechtsbündig, «über Budget» als Text, Total je Gruppe. Bearbeiten über den Knopf «Budget bearbeiten»: dann steht in der Budgetspalte ein Feld mit «Speichern» je Zeile; nach dem Speichern bleibt man an derselben Zeile. Heute steht das Formular immer in jeder Zeile (auch für Revisor nicht, aber für den Schatzmeister bei jedem Blick). Muster auf der Musterseite 27. | Ja |
| B9 | Auswertung im Tab Planen: «Jahresergebnis im Verlauf» als Linie (heute «Saldo-Verlauf»; die Kurve beginnt jedes Jahr bei 0); «Budget genutzt je Gruppe» als Balken mit «Einnahmen»/«Ausgaben»; «Ausgaben nach Kontengruppe» als Anteilsbalken statt Ring; die Jahresvergleich-Balken entfallen, die Tabelle «Ergebnis je Jahr» bleibt (gleiche Zahlen). Kein Vollbild. | Ja |
| B10 | Liste «Mitgliederbeiträge 2026» der Statistik entfällt: Wer bezahlt hat und wer nicht, zeigt «Offene Posten» genauer (mit Teilzahlungen). | Ja |
| B11 | Kontenplan und «Geschäftsjahr 2027 eröffnen» unten im Tab Planen: Kontenplan als Zeile (eigene Seite), Jahr eröffnen unter «Weitere Aktionen» mit Folgensatz. | Ja |
| B12 | Abschluss: Schrittleiste Offen → In Prüfung → Abgeschlossen, darunter «Jetzt zu tun» mit genau einer Hauptaktion je Rolle (Schatzmeister «Jahr zur Prüfung freigeben», Revisor «Jahr bestätigen», sonst ein Satz, worauf man wartet). «Freigabe zurückziehen» und «Abschluss rückgängig» (mit Pflichtgrund) unter «Weitere Aktionen». Prüfanmerkungen als Liste mit Status «offen/erledigt» und «Beanstandung/Hinweis» (Musterseite 28). Unterlagen: CSV, PDF, Prüffassungen als Zeilen. | Ja |
| B13 | Buchung (Detail): Statuszeile «Ausgabe · 10.10.2026 · Jahr offen», Hauptaktion «Bearbeiten» öffnet eine eigene Seite (Regel 6). Card «Buchung» mit Werteliste; Belege als Zeilen mit «Beleg verknüpfen» und «Beleg hochladen»; Prüfanmerkungen wie im Abschluss. Bei Import-Buchungen ein Satz, warum Bearbeiten gesperrt ist, und Zeile «Bankbewegung». | Ja |
| B14 | «Buchung erfassen» und «Buchung bearbeiten» als **ein** Formular (Konzept 2.7) statt drei Klick-Schritten; Gruppen «Buchung» und «Zuordnung», «Buchung erfassen»/«Speichern» am Ende. Ein Beleg aus der Inbox steht oben als Werteliste. | Ja |
| B15 | «Beleg einreichen» (alle Mitglieder) als ein Formular statt zwei Schritten: Foto/Datei, Name, Kommentar, Aufklapper «Event, Kategorie, Buchung (optional)», am Ende «Beleg einreichen». Der Prüfschritt entfällt (Konzept: Vorschau nur bei Geld, Rechten, Zugängen). | Ja |
| B16 | Kontoauszug prüfen als **Warteschlange**: oben «Bewegung 1 von 3», eine Bewegung im Fokus (Datum, Betrag, Buchungstext, Zahlungszweck, Zuordnungsstand nur mit Werten ≠ 0), Formular wie heute, Knöpfe «Verbuchen und weiter», «Überspringen», «Vorherige». Teilbetrag, Rückzahlung und «Ignorieren» unter «Weitere Möglichkeiten». Import löschen unter «Weitere Aktionen». Gebuchte Logik und Formularfelder unverändert. | Ja |
| B17 | Kontenplan als eigene Seite: Tabelle (Nummer als Link zum Bearbeiten, Name, Art, Gruppe, Status), kein Knopf pro Zeile, Hauptaktion «Konto anlegen» auf eigener Formularseite (gleiches Formular wie Bearbeiten). | Ja |
| B18 | Meine Belege: Handy Zeilen (Name, Status rechts, darunter Datum · Vorschlag), Computer Tabelle; Leerzustand als Satz statt Card. Die Altseiten `accounting/accounts.html` und `stats.html` (seit Monaten unbenutzt) werden gelöscht. | Ja |

## Fachliche Hinweise (nicht in UX-5 geändert)

Beim Durchsehen aufgefallen; nur gemeldet, damit du entscheiden kannst:

1. **«Offene Belege» zählt alle Jahre.** Die Kachel steht beim gewählten
   Geschäftsjahr, zählt aber alle unverbuchten Belege, auch aus Vorjahren; der
   Tab Belege zeigt ebenfalls alle Jahre. In UX-5 heisst die Zeile deshalb
   ehrlich «Belege verbuchen 2» ohne Jahresbezug.
2. **Kein Kontostand.** Der Praxisabgleich (B01) wünscht «Kontostand mit Stand
   des letzten Auszugs». Die App rechnet nur das Jahresergebnis; die Kurve
   «Saldo-Verlauf» beginnt jedes Jahr bei 0. UX-5 benennt sie nur richtig.
3. **Budget genutzt** rechnet nur Ausgaben gegen das Ausgabenbudget; Einnahmen
   zählen nicht. Plausibel, aber nirgends erklärt; UX-5 schreibt «Ausgaben».
4. **Ziele aus dem Praxisabgleich ohne Umsetzung:** Beitragsausnahmen vor dem
   Anlegen, Budgetfassungen (Vorschlag/GV-Beschluss/Änderungen), Rechnungen vor
   der Zahlung erfassen. Das ist Fachlogik und gehört in ein eigenes Paket.
5. **Name des Revisors in alten Bestätigungen** ist als Text gespeichert
   (`reviewer_name`) und folgt deshalb nicht der Namensregel; UX-5 zeigt ihn
   unverändert.

## Umsetzung (18.12.2026)

Umgesetzt wie bestätigt, ohne Migration und ohne Änderung an Buchungslogik,
Abgleich, Forderungen, Geschäftsjahren oder Berechnungen. Kleine Abweichungen
von Steckbrief und Musterseite:

- **Budget:** keine Gesamtzeile «Ergebnis» unter der Tabelle (wäre eine neue
  Rechnung); es bleiben die Totalzeilen je Gruppe wie bisher.
- **Kontenplan:** Nummer und Name stehen zusammen in der festen ersten Spalte
  (ein Link), damit sie auf dem Handy lesbar bleibt; Art, Gruppe, Status rechts.
- **Zahlung zuordnen:** Rückweg «Zur Buchhaltung» statt zum Kontoauszug, weil die
  Revision die Seite lesen darf, die Prüfschlange aber nicht.
- **Statusanzeigen** in Listen als Text rechts («offen», «verbucht») statt Chip.

Rechte: dieselben Rollen wie vorher (`tests/routes/test_ux5_access_matrix.py`,
Vorher-Tabelle auf master `3db231f`). Geändert hat sich nur, wohin Berechtigte
gelangen: `?tab=kontenplan` leitet auf `/accounting/accounts` (jetzt eine Seite),
neu sind die Formularseiten `GET /accounting/accounts/new` und
`GET /accounting/booking/<id>/edit` mit derselben Prüfung wie das Speichern.

## Nächste Schritte

1. Staging-Test durch den Nutzer (Leitstelle).
2. Release.
