# Seitensteckbrief: Event-Statistik

Stand: 13.12.2026. **UX-2, bestätigt 13.12.2026** (Empfehlungen angenommen). Form wie [Eventdetail](EVENTDETAIL.md).
Seite: `/events/?tab=stats` (Tab im Template `templates/events/index.html`, Daten aus
`backend/services/monatsessen_stats.py`, Diagramme `static/js/v2/events-monatsessen-stats.js`).
Die Route `/events/stats` ist eine Weiterleitung. Ebene 1, Seitentyp **Auswertung (Tab)**.
Ausgewertet werden nur vergangene **Monatsessen**.

## 1. Zweck

Rückblick auf die Monatsessen: wie oft, wie teuer, wie gut, und wie ich selbst dastehe.

**Hauptfrage Mitglied:** Wie lief das Jahr, und wie oft war ich dabei?
**Hauptfrage Vorstand:** Wie entwickeln sich Teilnahme und Kosten?

## 2. Hauptaktion je Zustand

Keine. Auswerten ändert nie Daten (Konzept 2.5). Einzige Bedienung: Jahr und
Organisator wählen, Diagramme vergrössern, Werte als Tabelle aufklappen.

| Zustand | Anzeige |
|---|---|
| Daten vorhanden | Kacheln, Diagramme, Tabellen |
| Keine Monatsessen im gewählten Jahr | ein Satz «Für 2027 gibt es noch keine vergangenen Monatsessen.», Auswahl bleibt |
| Laden der Diagrammbibliothek scheitert (offline) | Tabellen bleiben sichtbar, Satz «Diagramme konnten nicht geladen werden» |

## 3. Aufbau (Ziel)

1. Seitenkopf und Tabs wie [Events](EVENTS.md).
2. **Auswahl sichtbar oben** (keine Klappe, Konzept 2.5): «Jahr» (Standard: laufendes
   Jahr, Option «Alle Jahre») und «Organisator» (Standard: alle) nebeneinander. Keine
   Filterleiste mit Suche, weil es nichts zu suchen gibt (F10).
3. **Vier Kacheln:** Monatsessen (mit «davon n mit BillBro») · Ø Teilnahmequote ·
   Ø Kosten pro Person · Ø Trinkgeld.
4. **Dein Überblick:** drei kurze Zeilen (Teilnahme, Ess-Typ-Verteilung, Ø bezahlt).
5. **Diagramme**, je mit «Werte als Tabelle» (aufklappbar) und Vergrössern:
   Teilnahmequote je Mitglied (eigener Balken «Du» markiert) → Entwicklung Ø Kosten →
   Ø Kosten je Organisator.
6. **Bewertungen:** Ranglistentabelle der Restaurants (sortierbar), darunter
   Ø Gesamtbewertung je Organisator.
7. **Küchen** und **Top & Flop** als Nachfrage (aufklappbar) am Ende.

## 4. Infoliste

| # | Information heute | Empfehlung | Begründung / Ziel |
|---|---|---|---|
| 1 | Kontextzeile «Jahr 2026 · Alle Organisatoren» | Weglassen | Die sichtbare Auswahl (Aufbau 2) zeigt dasselbe. |
| 2 | Filter Jahr/Organisator in der gemeinsamen Klappe über den Tabs | Verschieben: sichtbare Auswahl im Tab (F10) | Konzept 2.5: Zeitraum nie in einer Klappe. |
| 3 | Kachel Monatsessen + «n mit BillBro» | Sofort | – |
| 4 | Kachel Ø Teilnahmequote | Sofort | – |
| 5 | Kachel Ø Kosten / Person (oder «—») | Sofort; ohne Daten «Noch keine Anteile» statt Strich | Konzept 4: keine getarnten Leerwerte. |
| 6 | Kachel Ø Trinkgeld in % | Sofort | – |
| 7 | «Dein Überblick»: x von y Monatsessen, eigene Quote | Sofort | Persönlich, kurz. |
| 8 | Ess-Typ-Verteilung als Fliesstext (all-in/normal/sparsam in %) | Sofort, als eine Zeile «All-In 40 % · Normal 50 % · Sparsam 10 %» | Lesbarer als Satz; Beschriftung wie BillBro. |
| 9 | Ø bezahlt pro Essen | Sofort | – |
| 10 | «Top & Flop» (Klappe): teuerstes, günstigstes Essen, höchstes Trinkgeld, bestes/schlechtestes Restaurant, häufigste Küche | Nachfrage, bleibt aufklappbar, ans Ende | Unterhaltsam, aber nicht die Hauptfrage. |
| 11 | Diagramm Teilnahmequote je Mitglied | Sofort; **eigener Balken «Du»**; Werte als Tabelle | Konzept 2.5 und 5. |
| 12 | Diagramm Entwicklung Ø Kosten (Linie mit Gesamtdurchschnitt) | Sofort; Werte als Tabelle | – |
| 13 | Diagramm Ø Kosten je Organisator | Sofort; Werte als Tabelle | – |
| 14 | Tabelle Bewertungen je Restaurant (Gesamt, Essen, Getränke, Service, n; sortierbar per Spaltenkopf) | Sofort; Handy: Restaurant + Gesamt + n, Rest auf Nachfrage | Rangliste-Muster (Konzept 5); 6 Spalten sind zu breit. Bewertungen deaktivierter Events nach F8. |
| 15 | Diagramm Ø Gesamtbewertung je Organisator | Sofort; Werte als Tabelle | – |
| 16 | Diagramm Küchen (absolute Anzahl) | Nachfrage, aufklappbar am Ende | Nebensächlich. |
| 17 | Vollbild je Diagramm (Dialog mit Tastaturführung) | Sofort | Seit UX-1b-1 in Ordnung. |
| 18 | Leerzustand «Keine vergangenen Monatsessen für den gewählten Filter — hier erscheinen …» | Sofort, kürzer (Abschnitt 2) | – |
| 19 | Diagrammbibliothek von externem CDN (`cdn.jsdelivr.net`) | Verschieben: lokal ausliefern (eigener technischer Schritt, nicht UX-2) | Offline und PWA; heute ohne Fehleranzeige. |
| 20 | Hinweistexte unter den Diagrammtiteln | Sofort, gekürzt | – |

## 5. Rollen

Alle Mitglieder sehen dieselbe Statistik. Vorstands-Events zählen nur für den
Vorstand mit (A-042, erledigt in U1). Keine Rolle hat Aktionen.

## 6. Offene Fragen

F8 (zählen Bewertungen von Events mit «Bewertungen aus»?), F10 (Jahr sichtbar,
Standard laufendes Jahr). Texte in der [Übersicht](UX2_UEBERSICHT.md).

## 7. Befunde

A-047 (deaktivierte Bewertungen zählen intern weiter), A-016 (Diagramm-Dialog,
erledigt UX-1b-1), A-042 (erledigt U1, beim Umbau nicht zurückdrehen).
