# Seitensteckbrief: Bereinigung

Stand: 13.12.2026. **UX-2, bestätigt 13.12.2026** (Empfehlungen angenommen). Form wie [Eventdetail](EVENTDETAIL.md).
Seite: `/events/cleanup` (Route `events.cleanup`, Template `templates/events/cleanup.html`,
Logik `backend/services/retro_cleanup.py`, Rücknahme `cleanup_participation.py`).
Ebene 4, Seitentyp **Warteschlange** (Konzept 2.9, `INLINE_WARTESCHLANGE_ENTWURF.md`).
Einstieg heute nur über Dashboard «Zu erledigen» («3 fehlende Angaben»).

## 1. Zweck

Fehlende eigene Angaben zu vergangenen Events nachtragen: war ich dabei, und wie
war es? Ein Eintrag ist erledigt, wenn die Teilnahme beantwortet ist und, falls ich
anwesend war und Bewertungen zugelassen sind, meine Bewertung vorliegt.

**Hauptfrage Mitglied:** Was fehlt noch von mir, und wie werde ich es schnell los?

## 2. Hauptaktion je Zustand

| Zustand des Eintrags | Hauptaktion | Weitere |
|---|---|---|
| Teilnahme offen | **War dabei** / **War nicht dabei** (zwei gleichwertige Knöpfe) | Überspringen, Vorheriger |
| Dabei, Bewertung fehlt | **Bewertung speichern und weiter** | Teilnahme ändern, Überspringen |
| Eben geändert | wie oben, zusätzlich «Letzte Änderung zurücknehmen» | – |
| Ende des Durchgangs, noch offene übersprungen | «Durchgang beendet · 2 Einträge noch offen» mit **Offene nochmals durchgehen** | Zurück |
| Alles erledigt | «Alles erledigt» mit **Zu Events** | – |

Nach «War dabei» bleibt man **auf demselben Event** und sieht seine Bewertung (A-028).
Der nächste Eintrag kommt erst nach erfolgreichem Speichern (Konzept 3).

## 3. Aufbau (Ziel)

1. **Seitenkopf**: Zurück-Link (F11: «Zurück zu Events»), Titel «Bereinigung»,
   Statuszeile «Eintrag 2 von 5 · 1 erledigt · 1 übersprungen».
2. **Eintrag im Fokus** (eine Karte): Titel «Monatsessen, 14.11.2026», darunter
   Restaurant · Organisator; eigene Teilnahme als Text; Knöpfe nach Abschnitt 2.
3. **Bewertung** im selben Eintrag (gleiches Formular wie im Event, ein Partial).
4. **Fusszeile der Warteschlange**: «Vorheriger» · «Überspringen»; «Letzte Änderung
   zurücknehmen» nur direkt nach einer Änderung.
5. Navigation über die Event-ID (`?event=<id>`), nicht über die Listenposition.

## 4. Infoliste

| # | Information heute | Empfehlung | Begründung / Ziel |
|---|---|---|---|
| 1 | Titel «Bereinigung» mit Icon | Sofort | – |
| 2 | Zurück «Zurück zum Dashboard» | Verschieben: «Zurück zu Events» (F11) | Seite gehört zum Bereich Events, die Navigation markiert Events. |
| 3 | Satz «Du hast N fehlende Angaben» unter dem Titel | Verschieben in die Statuszeile | Seitenkopf-Baustein. |
| 4 | Zähler «2 von 5» mit Knöpfen «Zurück» / «Weiter» (deaktiviert am Rand) | Sofort, als «Vorheriger» / «Überspringen»; Zähler in der Statuszeile | Konzept 2.9; «Zurück» kollidiert mit dem Zurück-Link. |
| 5 | Hinweissatz «Gib an, ob du am Event dabei warst:» bzw. «Du bist beim Event dabei gewesen. Gib eine Bewertung ab oder ändere …» | Sofort, ein kurzer Satz je Zustand | – |
| 6 | «Letzte Zu-/Absage rückgängig» (oberhalb der Karte, auch im Leerzustand) | Sofort, als «Letzte Änderung zurücknehmen» in der Fusszeile, nur direkt nach einer Änderung | Rückgängig statt Nachfragen (Konzept 3). Logik aus U2-09 bleibt. |
| 7 | Kartentitel Typ-Icon + Datum, Status-Chip (Zugesagt / Abgesagt / Offen) | Sofort, Typ als Text; Status als Text | – |
| 8 | Zeilen Event-Typ, Organisator, Restaurant | Sofort, als eine Zeile «Restaurant · Organisator» | Typ steht im Titel. |
| 9 | Knöpfe «War dabei» (grün) / «Nicht dabei» (rot, Gefahrenstil) | Sofort, beide gleichwertig; «War nicht dabei» ohne Gefahrenstil | Absage ist keine Gefahrenaktion. |
| 10 | Bewertungsformular: Essen, Getränke, Service je **vorausgewählt 5/5**, Highlights, «Bewertung speichern» | Sofort; keine Vorauswahl; Getränke und Service optional nach F7 | Vorauswahl verfälscht Bewertungen. Gleiches Formular wie im Event. |
| 11 | Nach Zusage Sprung zur Bewertung per Scroll (`focus=rating`), aber Rückkehr auf Eintrag 1 | Sofort, auf demselben Event bleiben | A-028. |
| 12 | Leer: «Alles erledigt — keine offenen Einträge mehr in diesem Ablauf. Muchas gracias ♥️» | Sofort, «Alles erledigt» mit Knopf «Zu Events»; Dank darf bleiben | Abschnitt 2. |
| 13 | **Fehlt:** Unterscheidung «übersprungen» und «erledigt» | Sofort in der Statuszeile | Konzept 2.9: kein falsches «Alles erledigt». |

## 5. Rollen

Jedes Mitglied, nur eigene Angaben zu vergangenen, für es sichtbaren Events ab dem
eigenen Beitritt. Keine Rolle sieht fremde Einträge.

## 6. Offene Fragen

F7 (optionale Kategorien), F11 (Zuordnung und Einstieg). Texte in der
[Übersicht](UX2_UEBERSICHT.md).

## 7. Befunde

A-028 (springt zum falschen Event), A-029 (Undo, erledigt in U2-09; Verhalten
erhalten), A-041 (Bewertung nur für vergangene Events; hier unkritisch).
