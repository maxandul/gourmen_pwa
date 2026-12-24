# Seitensteckbrief: Buchhaltung, Tab Planen (Budget und Auswertung)

Stand: 18.12.2026. **UX-5, bestätigt 18.12.2026 (wie empfohlen), umgesetzt 18.12.2026.**
Seite: `/accounting/?tab=planen` (heute Tabs `budget` und `statistik`, Templates
`index.html`, `_tab_statistik.html`). Ebene 2, Seitentyp **Auswertung im Tab**
(Konzept 2.5). Fragen: [Übersicht UX-5](UX5_UEBERSICHT.md).

## 1. Zweck

Budget festlegen und sehen, wie das Jahr gegenüber Budget und Vorjahren läuft.

**Hauptfrage Schatzmeister:** Wo sind wir über Budget, und was setze ich fürs
Jahr ein?
**Hauptfrage Revisor/Vorstand:** Wie steht das Jahr gegenüber Budget und Vorjahr?

## 2. Hauptaktion je Zustand

| Zustand | Anzeige |
|---|---|
| Schatzmeister, Jahr offen | «Budget bearbeiten» über der Budgettabelle (B8) |
| Bearbeitungsmodus | Feld + «Speichern» je Zeile, oben «Fertig»; darüber Feld «Jahresbeitrag» (seit 24.12.2026) |
| Jahr abgeschlossen, Revisor | keine Aktion |

## 3. Aufbau (Ziel)

1. **Budget** als Vergleichstabelle (`.data-table`, Baustein «Werte
   vergleichen»): Konto fix links (Mindestbreite, Umbruch nur zwischen Wörtern),
   Budget, Ist, Abweichung rechtsbündig; «über Budget» als Text; Gruppenzeile
   linksbündig mit Zusatz «Einnahmen»/«Ausgaben»; Total je Gruppe und gesamt.
   Auf dem Handy seitlich wischbar, erste Spalte bleibt stehen.
2. **Jahresergebnis im Verlauf** (`.chart-panel`, Linie, B9), ohne Vollbild.
3. **Budget genutzt je Gruppe** (`.bar-list`), getrennt Einnahmen/Ausgaben.
4. **Ausgaben nach Kontengruppe** (`.bar-list--share`) statt Ringdiagramm.
5. **Ergebnis je Jahr** als Tabelle (Jahr, Einnahmen, Ausgaben, Ergebnis);
   Balkendiagramm Jahresvergleich entfällt.
6. **Verwaltung** (Schatzmeister): Zeile «Kontenplan» (`nav_row`) und unter
   «Weitere Aktionen» «Geschäftsjahr 2027 eröffnen» mit Folgensatz (B11).

## 4. Infoliste

| # | Information heute | Empfehlung | Begründung / Ziel |
|---|---|---|---|
| 1 | Budgettabelle mit Formular in jeder Zeile, Kontospalte auf dem Handy 1 Zeichen breit | **Ändern:** Vergleichstabelle, Formular nur im Bearbeitungsmodus (B8, Musterseite 27) | Auftrag (Handyfehler), Konzept 2.5. |
| 2 | Spalten Budget, Ist, Differenz, % | Sofort; % in Abweichung zusammengefasst | Weniger Spalten auf dem Handy. |
| 3 | Gruppenzeilen rechtsbündig | Links | Fehler. |
| 4 | Statistik: Saldo-Verlauf (Linie) mit Vollbild | **Umbenennen** «Jahresergebnis im Verlauf», ohne Vollbild | Diagrammregeln 13.12.; Hinweis 2. |
| 5 | Jahresvergleich (Balken, Chart.js) | **Weg**, Tabelle «Ergebnis je Jahr» bleibt | Gleiche Zahlen doppelt (B9). |
| 6 | Ausgaben nach Kontengruppe (Ring) | **Ändern** in Anteilsbalken | Keine Ringe. |
| 7 | Budget-Auslastung (Balken, Gruppen doppelt benannt) | Sofort, mit «Einnahmen»/«Ausgaben» | Eindeutig. |
| 8 | Ergebnis-Übersicht (Spalte «Jahr» senkrecht auf dem Handy) | Sofort, Fehler behoben | Gleicher Fehler wie Budget. |
| 9 | Mitgliederbeiträge-Liste | **Weg** (B10) | Steht genauer bei Offene Posten. |
| 10 | Tab Kontenplan | **Verschieben** als Zeile «Kontenplan» → eigene Seite | B17. |
| 11 | «Geschäftsjahr eröffnen» in der Jahresklappe | **Verschieben** unter «Weitere Aktionen» | B11. |

## 5. Rollen

Lesen wie heute alle Finanzrollen; «Budget bearbeiten», Kontenplan und Jahr
eröffnen nur Schreibende. Das Speichern geht an dieselbe Adresse wie heute.

## 6. Offene Fragen

B8–B11.

## 7. Befunde

- Budget genutzt rechnet nur Ausgaben (Fachlicher Hinweis 3).
- Linie beginnt jedes Jahr bei 0, kein Kontostand (Fachlicher Hinweis 2).
