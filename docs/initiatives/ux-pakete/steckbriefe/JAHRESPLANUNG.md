# Seitensteckbrief: Jahresplanung

Stand: 13.12.2026. **UX-2, bestätigt 13.12.2026** (Empfehlungen angenommen). Form wie [Eventdetail](EVENTDETAIL.md).
Seite: `/events/year-planning` (Routen `events.year_planning` und
`events.create_year_planning`, Template `templates/events/year_planning.html`).
Heute ein einmaliger Generator ohne Vorschau. **Zuordnung korrigiert:** Die
Seitenkarte im Konzept nennt «Ebene 2, Liste (Vergleichstabelle, direkt
bearbeiten)»; tatsächlich ist es eine Aufgabe → Ebene 4, Seitentyp **Formular mit
Vorschau**. Die Vergleichstabelle entsteht als Vorschau (F12).

## 1. Zweck

Einmal im Jahr die zwölf Monatsessen des Folgejahres anlegen (jeweils zweiter
Freitag), mit Organisatoren im Wechsel.

**Hauptfrage Admin:** Welche Termine entstehen, wer organisiert, und gibt es schon welche?

## 2. Hauptaktion je Zustand

| Zustand | Hauptaktion | Nebenaktion |
|---|---|---|
| Jahr wählen | **Vorschau anzeigen** | Abbrechen → Events |
| Vorschau | **9 Monatsessen anlegen** (Zahl = nur neue Termine) | Organisator je Zeile ändern; Zurück zur Jahreswahl |
| Alle zwölf existieren schon | keine; Satz «Für 2027 sind alle Monatsessen bereits angelegt.» mit «Zu Events» | – |
| Angelegt | zu Events, Tab Kommend gefiltert auf das Jahr, Meldung «9 Monatsessen angelegt» | – |

## 3. Aufbau (Ziel)

1. **Seitenkopf**: «Zurück zu Events», Titel «Jahresplanung», keine Aktion.
2. Ein Satz: «Legt für jeden Monat ein Monatsessen am zweiten Freitag an. Details
   ergänzen die Organisatoren später.»
3. Feld **Jahr** (Standard: nächstes Jahr), «Vorschau anzeigen».
4. **Vorschau** als Vergleichstabelle (Konzept 5, «Werte vergleichen»): Monat, Datum,
   Organisator (Auswahl, direkt änderbar), Status «neu» bzw. «besteht schon
   (Monatsessen, 9.1.2027)». Bestehende Zeilen sind gesperrt.
5. Am Ende «N Monatsessen anlegen» und «Abbrechen».

## 4. Infoliste

| # | Information heute | Empfehlung | Begründung / Ziel |
|---|---|---|---|
| 1 | Titel «Jahresplanung erstellen» | Sofort, «Jahresplanung» | Kurz; die Aktion heisst am Ende. |
| 2 | Kartentitel «Automatische Event-Erstellung» mit Stift-Icon | Weglassen | Doppelt zum Titel. |
| 3 | Liste: 12 Monatsessen am 2. Freitag · Organisatoren rotierend · Details später | Sofort, als ein Satz (Aufbau 2) | – |
| 4 | Feld Jahr (2024–2030), Hilfe «Normalerweise … Ende des Vorjahres …» | Sofort; Grenze dynamisch (laufendes bis übernächstes Jahr); Hilfe weglassen | Feste Grenze 2030 läuft aus. |
| 5 | Knöpfe «Jahresplanung erstellen» / «Abbrechen» | Sofort, «Vorschau anzeigen» | Erst sehen, dann anlegen (A-034). |
| 6 | **Fehlt:** welche Termine und wer organisiert | Sofort als Vorschau (Aufbau 4) | Heute erfährt man das erst danach in der Liste. |
| 7 | **Fehlt:** Erkennung schon vorhandener Monatsessen (heute unzuverlässig) | Sofort, Status je Zeile | A-034: Vergleich nach Tag, nicht nach Zeitpunkt. |
| 8 | Erfolgsmeldung «Jahresplanung 2027 erfolgreich erstellt: 12 Monatsessen geplant» bzw. Info «Keine neuen Events erstellt …» | Sofort, ohne «erfolgreich» | Konzept 4. |
| 9 | Organisator-Reihenfolge: alle aktiven Mitglieder in Datenbankreihenfolge, jedes Jahr wieder ab dem ersten | Verschieben in die Vorschau, dort änderbar | Heute nicht sichtbar und jedes Jahr gleich verteilt. Die Rotationsregel selbst bleibt (F12). |

## 5. Rollen

Nur Admin. Mitglieder sehen den Knopf nicht; Direktaufruf führt heute mit Meldung
zu Events, Ziel: Seite 403 mit Rückweg (Konzept 4).

## 6. Offene Fragen

F12 (Vorschau mit änderbaren Organisatoren). Text in der [Übersicht](UX2_UEBERSICHT.md).

## 7. Befunde

A-034 (vorhandene Monatsessen nicht erkannt, Wiederholung legt doppelt an),
A-038 (gleiche Ursache: Termin als Zeitpunkt statt Tag).
