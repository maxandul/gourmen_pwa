# Seitensteckbrief: GGL (Guessing League)

Stand: 18.12.2026. **UX-3, bestätigt 18.12.2026 (wie empfohlen; Diagramme nach Musterseite 24, A und B).** Form wie [Eventdetail](EVENTDETAIL.md).
Seite: `/ggl/` mit Tabs Performance / Tabelle / Spielverlauf (Template
`templates/ggl/index.html`, Route `ggl.index`, Daten `backend/services/ggl_rules.py`,
Diagramme `static/js/v2/ggl-season.js`). `/ggl/season/<jahr>` leitet um.
Ebene 1, Seitentyp **Auswertung** (Konzept 2.5). Fragen tragen die Nummern der
gemeinsamen Liste in der [Übersicht UX-3](UX3_UEBERSICHT.md).

Die Wertung selbst ist am 18.12.2026 entschieden und schon umgesetzt
(`docs/DOMAIN.md`, GGL «Was zählt»). Dieser Steckbrief ändert nur die Darstellung.

## 1. Zweck

Wie stehe ich in der Schätz-Liga, und wer liegt vorne?

**Hauptfrage Mitglied:** Welcher Rang, wie viele Punkte, wie weit nach vorne?
**Nebenfrage:** Wie hat sich die Saison entwickelt, und wer schätzt am besten?

## 2. Hauptaktion je Zustand

Keine. Auswerten ändert nie Daten (Konzept 2.5). Bedienung: Saison wählen, Tab
wählen, Tabelle sortieren, Werte als Tabelle aufklappen.

| Zustand | Anzeige |
|---|---|
| Saison mit Wertung, ich habe Punkte | Kacheln, Geschichte, Tabelle, Verlauf |
| Saison mit Wertung, ich habe keine Punkte | Performance: «Du hast in der Saison 2026 noch keine Punkte.» und der Abstand zur Spitze; Tabelle und Verlauf normal |
| Saison ohne gewertetes Monatsessen | ein Satz «In der Saison 2027 gibt es noch keine gewerteten Monatsessen.», Auswahl bleibt |
| Diagrammbibliothek lädt nicht (offline) | Tabelle unter dem Diagramm bleibt sichtbar, Satz «Diagramm konnte nicht geladen werden.» |

## 3. Aufbau (Ziel)

1. **Seitenkopf** «Guessing League» ohne Aktion.
2. **Saison** als sichtbares Auswahlfeld über den Tabs, wechselt sofort (wie Jahr in
   der Event-Statistik, `.stats-filter`), gilt für alle drei Tabs (G7). Keine Klappe,
   kein «Filtern», kein «Zurücksetzen».
3. **Tabs** Performance / Tabelle / Verlauf (G8).
4. **Performance:** vier Kacheln (Rang von n, Punkte, Ø Punkte je Monatsessen,
   gewertet x von y), darunter **Geschichte aus den Zahlen**: zuerst du (Abstand
   nach vorne, beste und schwächste Schätzung), dann Rekorde der Saison (G9).
5. **Tabelle:** Rangliste nach Musterseite 17 (Pokal, Name bleibt stehen,
   seitlich wischen, jede Wertspalte sortierbar, eigene Zeile mit Fläche) (G10).
6. **Verlauf:** zwei Diagramme ohne Card, je mit Titel und Einheit/Zeitraum, kein
   Vollbild (G11, G12): «Punkte im Verlauf» (Summe nach jedem Monatsessen, Linie, du
   Orange, die Spitze kräftig, alle anderen dünn grau, Legende, «Werte als Tabelle»)
   und «Ø daneben je Schätzung» (Balken je Person, sortiert, kleiner ist besser).

## 4. Infoliste

| # | Information heute | Empfehlung | Begründung / Ziel |
|---|---|---|---|
| 1 | Seitenkopf «Guessing League» mit Pokal | Sofort | – |
| 2 | Saison in einer Klappe (`card--filter`, Chip «2026», Auswahl, «Filtern», «Zurücksetzen») | **Ändern:** sichtbares Auswahlfeld «Saison», wechselt sofort (G7) | Konzept 2.5 und 5: Saisonwahl nie in einer Klappe. Grundsatz 19: keine Card um Filter. |
| 3 | Auswahl zeigt nur Saisons bis heute | Sofort | Keine leeren Zukunftssaisons. |
| 4 | Tabs mit Icon über Text; dritter Tab «Spielverlauf» | Sofort, Tab heisst **«Verlauf»** (G8) | Der Abschneide-Fehler ist seit UX-1b-3 behoben (alle drei Tabs sichtbar, 390 px geprüft); kürzerer Name passt auch auf 320 px. |
| 5 | Performance: Zeile «Saison 2026» | Weg | Steht im Auswahlfeld darüber. |
| 6 | Performance: zwei grosse Felder «Dein Rang 2 von 12», «Punkte 57.0» (`.metrics-spotlight`) | **Ändern:** vier Kennzahl-Kacheln (`.metric-tiles`): Rang «2 von 12», Punkte «57», Ø Punkte je Monatsessen «5.7», gewertet «10 von 10» (G9) | Konzept 2.5: 2–4 Kacheln. Punkte ohne «.0», halbe Punkte als «.5». |
| 7 | Abschnitt «Abstände»: gleichauf mit …, «Zum nächsten Rang (Name) fehlen dir n Punkte», «Zur Spitze (Namen) fehlen dir n Punkte», als Führender «Zum nächsten Rang (Namen) …» | Sofort, als Geschichte aus den Zahlen (`.number-story`), Abschnitt «Du» | Persönlich, kurz. Seit 18.12. mit korrektem Rang bei Gleichstand. |
| 8 | Abschnitt «Schätz-Differenzen»: beste und schlechteste eigene Schätzung mit Vorzeichen, «drittbeste Schätzung — Nice!», «Rang 18 von 97 vom schlechtesten her (alle Schätzungen der Saison)» | Sofort, gekürzt: «Deine beste Schätzung: 4.00 CHF zu tief, drittbeste der Saison.» «Deine schwächste: 98.00 CHF zu tief.» «Nice!/Buuh!» bleibt nur bei Platz 1–3 | Satz «Rang 18 von 97 vom schlechtesten her» ist schwer lesbar. Vorzeichen als Wort («zu hoch/zu tief») statt «−». |
| 9 | Abschnitt «Teilnahme an Events»: «Du hast an x von y Events dieser Saison mitgeschätzt», «Dir bleiben noch n Events für deine Aufholjagd» | Sofort, zählt seit 18.12. nur Monatsessen | War vorher mit Ausflügen und Sitzungen gerechnet. |
| 10 | Fehlt: Rekorde der Saison (beste Schätzung aller, meiste Punkte an einem Abend, Spitze) | **Neu**, Abschnitt «Saison», höchstens drei Sätze (G9) | Konzept 2.5: «zuerst du, dann Rekorde». |
| 11 | Leer: «Du hast in der ausgewählten Saison noch an keinem Event mit BillBro teilgenommen.» (erschien wegen eines Fehlers nie) | Sofort, korrigiert: «Du hast in der Saison 2026 noch keine Punkte.» | Abschnitt 2. |
| 12 | Tabelle: Spalten #, Member, Punkte, Events, durchschn. Punkte, durchschn. Differenz; Ränge 1–3 farbig, eigene Zeile farbig | **Ändern:** Rangliste nach Musterseite 17: Pokal statt «#», «Name», kurze Köpfe «Pkt · Ev. · Ø Pkt · Ø ±» mit Legende darunter, sortierbar (offizieller Rang bleibt), Rang und Name stehen beim Wischen, eigene Zeile mit Fläche, keine Farben für 1–3 (G10) | Konzept 5 «Rangliste»; Musterseite 17 ist genau dieses Beispiel. Farbe allein ist keine Information. |
| 13 | Tabelle: Punkte mit «.0», Differenz als «57.4 CHF» | Sofort: Punkte «57» bzw. «57.5», Differenz «57.40» (Einheit im Kopf) | Lesbar, Einheit einmal. |
| 14 | Tabelle: aktive Mitglieder ohne Punkte mit 0 und «0.0» | Sofort, am Ende, Werte «–» statt 0 | Konzept 5: keine erfundenen Nullwerte. |
| 15 | Tabelle: Ausgetretene mit Punkten (neu seit 18.12.) | Sofort, normal in der Liste | Entscheid 18.12. (A-040). Kein Zusatz «ausgetreten» (G10). |
| 16 | Leer: blaue Meldung «Noch keine Daten für Saison 2026 verfügbar.» | Sofort, als ruhiger Satz ohne Meldungskasten | Konzept 4. |
| 17 | Verlauf: Card «Ranking» mit Vollbild-Knopf, Linie «kumulierte Punkte», 15 bunte Farben, Zahlen an den Punkten, Diagramm auf dem Handy seitlich scrollbar (zeigt nur Feb/Mär) | **Ändern:** «Punkte im Verlauf», ohne Card, ohne Vollbild, feste Höhe, ganze Saison sichtbar, du Orange, Spitze stark, alle anderen dünn grau, Legende, «Werte als Tabelle» (G11) | Entscheid 13.12. (Musterseite 11, «viele Personen»); Grundsatz 19: keine Card um Diagramme. Erledigt A-016 für die GGL, weil der Dialog wegfällt. |
| 18 | Verlauf: Card «Differenz» (Entwicklung Ø Schätzdifferenz, umgekehrte Achse) | **Ändern:** «Ø daneben je Schätzung» als Balken je Person (`.bar-list`), sortiert, «kleiner ist besser» unter dem Titel | Entscheid 18.12. (Musterseite 24, B): beantwortet «Wer schätzt am genausten?», unabhängig von Teilnahmepunkten; elf Linien für einen Schnitt sind unruhig. |
| 19 | Hinweis «Mobile: Tippe auf eine Linie, um Tooltips zu togglen.» | Weg | Englisch; die Werte stehen in der Tabelle darunter. |
| 20 | Monatsnamen der Achse englisch («Mar», «May», «Oct») | Sofort: Datum «10.3.» | Deutsch. |
| 21 | Rang je Event im Verlauf (versteckt, nur für Sortierung) | Sofort, seit 18.12. der gespeicherte Event-Rang | Event, Tabelle und Verlauf stimmen überein. |
| 22 | Diagrammbibliothek und Zusatz «datalabels» vom CDN | Zusatz weg; Bibliothek bleibt vorerst vom CDN (G13) | Lokal ausliefern ist ein eigener technischer Schritt für alle Diagramme. |

## 5. Rollen

Alle Mitglieder sehen dieselben Werte. Keine Rolle hat Aktionen. Die eigene Zeile
ist farbig hinterlegt; für Screenreader steht «(du)».

## 6. Offene Fragen

G7–G13 in der [Übersicht UX-3](UX3_UEBERSICHT.md).

## 7. Befunde

A-021, A-022, A-032, A-040 (Wertung, entschieden und umgesetzt 18.12.2026),
A-016 (Chart-Dialog: entfällt mit dem Vollbild).
