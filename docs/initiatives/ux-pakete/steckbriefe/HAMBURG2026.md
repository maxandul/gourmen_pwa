# Seitensteckbrief: Vereinsreise Hamburg 2026

Stand: 13.12.2026. **UX-2, bestätigt 13.12.2026** (Empfehlungen angenommen). Kurzform, weil die Seite nicht mehr erreichbar ist.
Seite: `/events/hamburg2026` (Route `events.hamburg2026`, Template
`templates/events/hamburg2026.html`, 1443 Zeilen, eigenes Layout ohne App-Rahmen).
Ebene 2, Seitentyp **Sonderseite**. Sichtbar bis 1.6.2026 06:00
(`HAMBURG2026_VISIBLE_UNTIL`), seither 404.

## 1. Zweck

Reise-Tool für das Jubiläumswochenende 29.–31.5.2026. Der Anlass ist vorbei.

## 2. Hauptaktion je Zustand

Keine mehr. Die Seite und der Dashboard-Hero sind serverseitig abgeschaltet.

## 3. Aufbau (Ziel)

Entfällt.

## 4. Infoliste

| # | Information heute | Empfehlung | Begründung / Ziel |
|---|---|---|---|
| 1 | Route und Template (liefert 404) | Weglassen: Route, Template und Sichtbarkeitsprüfung entfernen (F13) | Toter Code; Konzept: «nach Reise archivieren». |
| 2 | Dashboard-Hero `.dashboard-trip-hero` mit Countdown-Skript (abgeschaltet) | Weglassen samt CSS und Skript; der Baustein Hero für künftige Reisen kommt mit UX-3 neu | Hero-Regel (Konzept 2.3) wird in UX-3 einheitlich gebaut. |
| 3 | Inhalte der Reise (Programm, Unterkünfte, Kontakte) | Verschieben: falls gewünscht als PDF in den Vereins-Drive, bevor gelöscht wird | Git-Verlauf behält das Template ohnehin. |

## 5. Rollen

Alle Mitglieder (bis 1.6.2026).

## 6. Offene Fragen

F13 (entfernen in UX-2). Text in der [Übersicht](UX2_UEBERSICHT.md).

## 7. Befunde

Keine. Seitenkarte Konzept 1.1: «zeitlich begrenzt, nach Reise archivieren».
