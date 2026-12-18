# UX-3 Dashboard und GGL: Übersicht der Seitensteckbriefe

Stand: 18.12.2026. **Empfehlungen G1–G13 vom Nutzer bestätigt (18.12.2026, «wie empfohlen»).**
Branch `claude/ux3-dashboard-ggl`. Neu dazu: Teilnahmepunkte ab 2027 (x offen) und
Diagrammwahl GGL über die Musterseite (G11 wieder offen, Abschnitt 24).

## Seiten des Bereichs

| Seite | Adresse | Ebene / Seitentyp | Steckbrief |
|---|---|---|---|
| Dashboard | `/dashboard/` | 1 / Startseite | [DASHBOARD](DASHBOARD.md) |
| GGL mit Performance / Tabelle / Verlauf | `/ggl/` | 1 / Auswertung | [GGL](GGL.md) |

Nicht in UX-3: «Private Betragserinnerungen» (`/member/private-reminders`, Ebene 2,
unverändert).

## Wertung (entschieden 18.12.2026, schon umgesetzt)

Ein gemeinsamer Bestand für Tabelle, Performance, Verlauf und Dashboard: nur
Monatsessen mit erfasster Rechnung; «BillBro zurücksetzen» löscht auch die Punkte;
Gleichstand wie bisher in der Tabelle (Punkte, dann Schnitt), das Dashboard übernimmt
diesen Rang; Ausgetretene mit Punkten bleiben in der Tabelle; exakter Tipp seit
12.12. korrekt, ältere Events bleiben. Keine Migration. Commit `cf22df7`,
Regeln in `docs/DOMAIN.md`.

**Was Mitglieder merken:** Das Dashboard zeigt bei Gleichstand denselben Rang wie die
Tabelle. Ein ausgetretenes Mitglied mit Punkten in der Saison steht wieder in der
Tabelle; wer hinter ihm liegt, rückt einen Rang nach hinten. Die übrigen Werte
ändern sich nur, falls 2026 ein Event zurückgesetzt und nie neu abgerechnet oder vom
Monatsessen zu einem anderen Typ umgestellt wurde.

**Teilnahmepunkte (Entscheid 18.12.2026):** Ab Saison 2027 erhält jeder gewertete Tipp
zusätzlich zu den Platzpunkten fix x Punkte, damit kleine Runden nicht viel weniger
geben. x ist offen, bis die Leitstelle die Anzahl Tippender je Monatsessen 2026
lesend geliefert hat. Code vorbereitet (`PARTICIPATION_POINTS_FROM_SEASON`, leer = 0),
Commit `5655dcd`.

## Kernaussagen je Seite

**Dashboard.** Am Eventtag steht oben derselbe Hero wie auf Events. «Zu erledigen»
zeigt alle eigenen fälligen Aufgaben, auch den offenen Betrag und die Bewertung,
sonst «Alles erledigt.». Die vier Info-Kacheln bleiben, aber ohne «TBD». Die
GGL-Kachel zeigt «Rang 3 von 11» und die Punkte.

**GGL.** Die Saison ist ein sichtbares Auswahlfeld statt einer Klappe. Performance
zeigt vier Kacheln und eine kurze Geschichte (zuerst du, dann Saisonrekorde). Die
Tabelle wird die Rangliste der Musterseite (Pokal, wischen, sortieren). Der Verlauf
zeigt zwei ruhige Linien-Diagramme: du in Orange, die Spitze kräftig, alle anderen
dünn grau, ohne Card und ohne Vollbild, mit «Werte als Tabelle».

## Wo die Bausteine herkommen

| Baustein | Stand | Einsatz in UX-3 |
|---|---|---|
| Hero `.hero` | entschieden 13.12. | Dashboard am Eventtag (gemeinsames Makro mit Events) |
| Kennzahl-Kacheln `.metric-tiles` | entschieden 13.12. | GGL Performance |
| Geschichte aus den Zahlen `.number-story` | entschieden 13.12. | GGL Performance (löst `.metrics-insight-panel` ab) |
| Rangliste mit vielen Spalten (Musterseite 17) | entschieden 13.12. | GGL Tabelle (löst `.ggl-ranking-table` ab) |
| Diagramm «viele Personen» `.chart-panel`, `.chart-legend` | entschieden 13.12. | GGL Verlauf (löst Cards und Vollbild ab) |
| Sichtbare Auswahl `.stats-filter` | im Einsatz seit UX-2 (Event-Statistik), nicht auf der Musterseite | GGL Saison; **neu als Beispiel auf die Musterseite** (Abschnitt 23) |
| «Zu erledigen» und «Zur Info» des Dashboards (`.dashboard-intent-tile`, `.dashboard-info-tile`) | nie auf der Musterseite entschieden | **neu als Beispiel auf die Musterseite** (Abschnitt 22) mit allen Zuständen |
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
| G5 | «Private Betragserinnerungen» nur zeigen, wenn es welche gibt; Link «Alle Erinnerungen» unter «Erkunden»? | Ja |
| G6 | «Erkunden»: Merch, Statistik der Monatsessen, Private Erinnerungen | Ja |
| G7 | GGL-Saison als sichtbares Auswahlfeld über den Tabs, wechselt sofort, gilt für alle Tabs (wie Jahr in der Event-Statistik)? | Ja |
| G8 | Tab «Spielverlauf» heisst künftig «Verlauf»? | Ja |
| G9 | Performance: vier Kacheln (Rang, Punkte, Ø Punkte, gewertet) und Geschichte «Du» / «Saison» mit Saisonrekorden? | Ja |
| G10 | Tabelle als Rangliste nach Musterseite 17; Ausgetretene ohne Zusatz; Mitglieder ohne Punkte am Ende mit «–»? | Ja |
| G11 | **Wieder offen (18.12.):** wegen der Teilnahmepunkte Auswahl auf der Musterseite, Abschnitt 24. Ursprüngliche Frage: Verlauf mit zwei Diagrammen («Punkte im Verlauf», «Ø daneben im Verlauf») nach Musterseite 11, ohne Card und Vollbild, je «Werte als Tabelle»? Kein Rangdiagramm (Rang 1 oben), weil die Punktelinie auch die Abstände zeigt | Ja |
| G12 | Eine **Vergleichsperson** wählen können (dritte hervorgehobene Linie)? | Nein, vorerst nicht: die Werte-Tabelle zeigt alle; bei Wunsch später als Auswahl über dem Diagramm |
| G13 | Diagrammbibliothek weiter vom CDN laden (lokal ausliefern als eigener technischer Schritt für Events, GGL und Buchhaltung)? | Ja, nicht in UX-3 |

## Nächste Schritte

1. Durchsicht dieser Übersicht und der beiden Steckbriefe durch den Nutzer.
2. Musterseite: Abschnitte 22 (Startseite: Zu erledigen und Zur Info, Varianten A/B),
   23 (Saisonwahl sichtbar) und 24 (GGL-Diagramme A–D) als Beispiele; Entscheid.
3. Umsetzung auf dem Branch, Tests, Vorher/Nachher (Handy, Computer, hell, dunkel).
4. Übergabe an die Leitstelle (Staging, Release).
