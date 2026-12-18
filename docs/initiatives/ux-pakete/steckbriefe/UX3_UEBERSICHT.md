# UX-3 Dashboard und GGL: Übersicht der Seitensteckbriefe

Stand: 18.12.2026. **Bestätigt.** Empfehlungen G1–G13 vom Nutzer «wie empfohlen»
(18.12.2026); Musterseite Abschnitte 22–24 «wie empfohlen» (18.12.2026): «Zu erledigen»
als Liste (Variante B), Saisonwahl sichtbar, GGL-Verlauf mit den Diagrammen A und B.
Teilnahmepunkte ab 2027: 3 Punkte. Branch `claude/ux3-dashboard-ggl`.

## Seiten des Bereichs

| Seite | Adresse | Ebene / Seitentyp | Steckbrief |
|---|---|---|---|
| Dashboard | `/dashboard/` | 1 / Startseite | [DASHBOARD](DASHBOARD.md) |
| GGL mit Performance / Tabelle / Verlauf | `/ggl/` | 1 / Auswertung | [GGL](GGL.md) |

Nicht in UX-3: «Private Betragserinnerungen» (`/member/private-reminders`, Ebene 2,
unverändert). **Nachtrag 18.12.2026:** nach dem Release von UX-3 auf Wunsch des
Nutzers ganz entfernt (Dashboard, eigene Seite, Event); G5 und der dritte Punkt
von G6 sind damit überholt, siehe [U3-01](../../app-audit/U3_01_PRIVATE_ERINNERUNG.md).

## Wertung (entschieden 18.12.2026, schon umgesetzt)

Ein gemeinsamer Bestand für Tabelle, Performance, Verlauf und Dashboard: abgerechnete
Events mit Punkten, ohne Typfilter beim Lesen («2024 bleibt», Nutzerentscheid 18.12.2026);
das Umstellen eines Monatsessens auf einen anderen Typ löscht dessen Punkte;
«BillBro zurücksetzen» löscht auch die Punkte;
Gleichstand wie bisher in der Tabelle (Punkte, dann Schnitt), das Dashboard übernimmt
diesen Rang; Ausgetretene mit Punkten bleiben in der Tabelle; exakter Tipp seit
12.12. korrekt, ältere Events bleiben. Keine Migration. Commit `cf22df7`,
Regeln in `docs/DOMAIN.md`.

**Was Mitglieder merken:** Das Dashboard zeigt bei Gleichstand denselben Rang wie die
Tabelle. Laut lesender Prüfung der Leitstelle gegen Production (18.12.2026) sind alle
Saisontabellen danach gleich wie heute: Es gibt keine zurückgesetzten Events mit
Punkten, das ausgetretene Mitglied hat keine Punkte, und der abgerechnete Ausflug vom
12.10.2024 zählt weiter zur Saison 2024.

**Teilnahmepunkte (Entscheid 18.12.2026):** Ab Saison 2027 erhält jeder gewertete Tipp
zusätzlich zu den Platzpunkten fix **3 Punkte**, damit kleine Runden nicht viel weniger
geben (Grundlage: 2026 im Schnitt 6.8 Tippende). Saison 2026 unverändert.

## Kernaussagen je Seite

**Dashboard.** Am Eventtag steht oben derselbe Hero wie auf Events. «Zu erledigen»
zeigt alle eigenen fälligen Aufgaben als Liste (Listenzeile wie bei Events), auch den
offenen Betrag (Einzelposten aufklappbar darunter) und die Bewertung, sonst
«Alles erledigt.». Die vier Info-Kacheln bleiben, aber ohne «TBD». Die
GGL-Kachel zeigt «Rang 3 von 11» und die Punkte.

**GGL.** Die Saison ist ein sichtbares Auswahlfeld statt einer Klappe. Performance
zeigt vier Kacheln und eine kurze Geschichte (zuerst du, dann Saisonrekorde). Die
Tabelle wird die Rangliste der Musterseite (Pokal, wischen, sortieren). Der Verlauf
zeigt zwei Diagramme ohne Card und ohne Vollbild: «Punkte im Verlauf» als Linie (du in
Orange, die Spitze kräftig, alle anderen dünn grau, mit «Werte als Tabelle») und
«Ø daneben je Schätzung» als Balken je Person (kleiner ist besser).

## Wo die Bausteine herkommen

| Baustein | Stand | Einsatz in UX-3 |
|---|---|---|
| Hero `.hero` | entschieden 13.12. | Dashboard am Eventtag (gemeinsames Makro mit Events) |
| Kennzahl-Kacheln `.metric-tiles` | entschieden 13.12. | GGL Performance |
| Geschichte aus den Zahlen `.number-story` | entschieden 13.12. | GGL Performance (löst `.metrics-insight-panel` ab) |
| Rangliste mit vielen Spalten (Musterseite 17) | entschieden 13.12. | GGL Tabelle (löst `.ggl-ranking-table` ab) |
| Diagramm «viele Personen» `.chart-panel`, `.chart-legend` | entschieden 13.12. | GGL Verlauf (löst Cards und Vollbild ab) |
| Sichtbare Auswahl `.stats-filter` | im Einsatz seit UX-2 (Event-Statistik), entschieden 18.12. (Musterseite 23) | GGL Saison |
| «Zu erledigen» und «Zur Info» des Dashboards | entschieden 18.12. (Musterseite 22): Aufgaben als `.item-list`, offene Posten in `.disclosure-group`, Info weiter `.dashboard-info-tile` | Dashboard; `.dashboard-intent-tile` entfällt |
| Vergleichsperson im Verlauf | offen seit 13.12. («kann dazukommen») | nur nach G12 |

## Ohne Frage umgesetzt (Muss: Regel, Fehler oder Barriere)

«TBD»-Platzhalter, «Geschuetztes Event», englische Monatsnamen und Hinweistexte,
Punkte mit «.0», Leerzustand der Performance (erschien nie), Farben als einzige
Information in der Tabelle, Card um Filter und Diagramme (Grundsatz 19), Vollbild
ohne Bedarf (A-016).

## Offene Fragen mit Empfehlung

| # | Frage | Empfehlung |
|---|---|---|
| G1 | Dashboard-Hero am Eventtag: derselbe wie auf Events (Zusagen/Absagen, BillBro oder Zum Event); dafür entfällt die Kachel «BillBro – Heutiges Event»? | Ja |
| G2 | Hero für eine laufende Merch-Runde (Konzept 2.3)? | Nicht jetzt: Merch v1 kennt keine Bestellrunde, kommt mit UX-6 |
| G3 | «Zu erledigen» ergänzen um **offenen Betrag** (statt eigenem Abschnitt «Offene Posten», Einzelposten aufklappbar darunter) und **Bewertung** des letzten Events; ohne Aufgaben «Alles erledigt.»? | Ja |
| G4 | «Zur Info»: vier Kacheln bleiben; statt «TBD» kurze Sätze («Keines geplant», «Noch keiner», «Noch keine Punkte», «Noch keine Bestellung»); GGL «Rang 3 von 11 · 34 Punkte»; «Nächstes Event» am Eventtag das nächste nach heute? | Ja |
| G5 | «Private Betragserinnerungen» nur zeigen, wenn es welche gibt; Link «Alle Erinnerungen» unter «Erkunden»? | Ja (überholt 18.12.2026: entfernt) |
| G6 | «Erkunden»: Merch, Statistik der Monatsessen, Private Erinnerungen | Ja (Private Erinnerungen überholt 18.12.2026: entfernt) |
| G7 | GGL-Saison als sichtbares Auswahlfeld über den Tabs, wechselt sofort, gilt für alle Tabs (wie Jahr in der Event-Statistik)? | Ja |
| G8 | Tab «Spielverlauf» heisst künftig «Verlauf»? | Ja |
| G9 | Performance: vier Kacheln (Rang, Punkte, Ø Punkte, gewertet) und Geschichte «Du» / «Saison» mit Saisonrekorden? | Ja |
| G10 | Tabelle als Rangliste nach Musterseite 17; Ausgetretene ohne Zusatz; Mitglieder ohne Punkte am Ende mit «–»? | Ja |
| G11 | **Entschieden 18.12. auf der Musterseite (Abschnitt 24, A und B):** «Punkte im Verlauf» (Linie) und «Ø daneben je Schätzung» (Balken je Person), weil ab 2027 die Punkte auch durch Dabeisein steigen. Ursprüngliche Frage: Verlauf mit zwei Diagrammen («Punkte im Verlauf», «Ø daneben im Verlauf») nach Musterseite 11, ohne Card und Vollbild, je «Werte als Tabelle»? Kein Rangdiagramm (Rang 1 oben), weil die Punktelinie auch die Abstände zeigt | Ja |
| G12 | Eine **Vergleichsperson** wählen können (dritte hervorgehobene Linie)? | Nein, vorerst nicht: die Werte-Tabelle zeigt alle; bei Wunsch später als Auswahl über dem Diagramm |
| G13 | Diagrammbibliothek weiter vom CDN laden (lokal ausliefern als eigener technischer Schritt für Events, GGL und Buchhaltung)? | Ja, nicht in UX-3 |

## Nächste Schritte

1. ~~Durchsicht dieser Übersicht und der beiden Steckbriefe durch den Nutzer.~~ Erledigt 18.12.
2. ~~Musterseite: Abschnitte 22, 23 und 24 als Beispiele; Entscheid.~~ Erledigt 18.12.
3. ~~Umsetzung auf dem Branch, Tests, Vorher/Nachher (Handy, Computer, hell, dunkel).~~
   Erledigt 18.12.2026, PWA 3.18.0, ohne Migration.
4. Übergabe an die Leitstelle (Staging, Release).

## Was Mitglieder nach dem Release sehen

- **Dashboard:** am Eventtag oben derselbe Hero wie auf Events (Zusagen/Absagen,
  BillBro oder Zum Event); «Zu erledigen» als Liste mit offenem Betrag (Posten
  aufklappbar), Zu-/Absage, Restaurant ergänzen, Bereinigung und Bewertung, sonst
  «Alles erledigt.»; «Zur Info» ohne «TBD», GGL «Rang 2 von 12 · 57 Punkte»;
  private Erinnerungen nur, wenn es welche gibt.
- **GGL:** Saison als sichtbares Feld (bei nur einer Saison als Text); Tab «Verlauf»
  statt «Spielverlauf»; Performance mit vier Kacheln und kurzen Sätzen; Tabelle als
  sortierbare Rangliste, Punkte ohne «.0», Mitglieder ohne Punkte am Ende mit «–»;
  Verlauf mit «Punkte im Verlauf» (Linie, Werte als Tabelle) und «Ø daneben je
  Schätzung» (Balken), ohne Vollbild.
- **Ränge** bleiben in allen Saisons wie heute (Prüfung der Leitstelle gegen
  Production); nur das Dashboard zeigt bei Gleichstand jetzt den Tabellenrang.
  Teilnahmepunkte gelten erst ab Saison 2027.
- Bewusst offen: Vergleichsperson im Verlauf (G12), Merch-Hero (G2, mit UX-6),
  Diagrammbibliothek lokal ausliefern (G13).
