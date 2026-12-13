# Seitensteckbrief: Events (Übersicht)

Stand: 13.12.2026. **UX-2, bestätigt 13.12.2026** (Empfehlungen angenommen). Form wie [Eventdetail](EVENTDETAIL.md).
Seite: `/events/` (Template `templates/events/index.html`, Route `events.index`;
`/events/archive` leitet auf den Tab Archiv um). Ebene 1, Seitentyp **Liste mit
Hero**. Die Statistik ist ein eigener Steckbrief: [Event-Statistik](EVENT_STATISTIK.md).
Fragen tragen die Nummern der gemeinsamen Liste in der [Übersicht UX-2](UX2_UEBERSICHT.md).

So liest man ihn: Abschnitt 1–3 sagen, wofür die Seite da ist. Abschnitt 4 listet
jede Information, die die Seite heute zeigt, mit Empfehlung. Du korrigierst nur
dort, wo du anderer Meinung bist.

## 1. Zweck

Alle Anlässe finden und öffnen. Am Eventtag direkt zum heutigen Anlass.

**Hauptfrage Mitglied:** Was steht als Nächstes an, und habe ich schon geantwortet?
**Hauptfrage Admin / Reisekommissar:** Wo erfasse ich einen neuen Anlass?

## 2. Hauptaktion je Zustand

| Zustand | Mitglied | Admin | Reisekommissar |
|---|---|---|---|
| Normaltag | keine Aktion im Seitenkopf | **Event erfassen**; daneben «Jahresplanung» (Nebenaktion) | **Event erfassen** (nur Ausflug) |
| Eventtag, Antwort offen | Hero: **Zusagen** / Absagen | wie Mitglied; Seitenkopf unverändert | wie Mitglied |
| Eventtag, zugesagt, BillBro offen | Hero: **BillBro** | wie Mitglied | wie Mitglied |
| Eventtag, sonst | Hero: **Zum Event** | wie Mitglied | wie Mitglied |

Im Seitenkopf steht höchstens eine Hauptaktion. Der Hero hat seine eigene, weil er
nur am Eventtag erscheint (Konzept 2.3).

## 3. Aufbau (Ziel)

1. **Seitenkopf** (`page_header`): Titel «Events», kein Zurück-Link, keine Statuszeile;
   rechts bzw. darunter «Event erfassen» (`btn--primary`) und für Admins
   «Jahresplanung» (`btn--outline`).
2. **Hero «Heute»**, nur am Eventtag, serverseitig: Titel «Monatsessen, heute»,
   Uhrzeit (falls erfasst, [F5](UX2_UEBERSICHT.md)) · Restaurant · eigene Teilnahme
   als Text, eine Hauptaktion nach Abschnitt 2. Zwei Events am selben Tag: gestapelt.
3. **Tabs** Kommend / Archiv / Statistik (drei statt vier, Tab «Heute» entfällt).
   Standard: Kommend, auch am Eventtag.
4. **Kommend:** Liste ohne Filterleiste (wenige Einträge, F10).
5. **Archiv:** **Filterleiste** (`.filter-bar`) direkt über der Liste: Suche sichtbar,
   Klappe «Filter (N aktiv)» mit Jahr, Organisator, Event-Typ; Chips und «Filter
   zurücksetzen». Darunter Liste, darunter gemeinsamer Seitenwechsel (A-122).
6. **Statistik:** siehe eigener Steckbrief.

Listenmuster «Finden und öffnen» (Konzept 5): Handy ruhige Liste (Zeile 1: Typ und
Datum, rechts eigener Status; Zeile 2: Restaurant · Organisator), Desktop Tabelle mit
erster Spalte als Link. Zurück aus dem Event behält Tab, Filter, Seite und Position.

## 4. Infoliste

Kategorien: **Sofort** · **Nachfrage** · **Verschieben** · **Weglassen** (wie Eventdetail).

### Kopf und Filter (heute über den Tabs)

| # | Information heute | Empfehlung | Begründung / Ziel |
|---|---|---|---|
| 1 | Titel «Events» mit Icon | Sofort | Bleibt. |
| 2 | «Event erfassen» (Admin; Reisekommissar mit Bereichsfreigabe «Reisen verwalten») | Sofort, Hauptaktion | Seit UX-1b-3 im Seitenkopf. |
| 3 | «Jahresplanung» (nur Admin) | Sofort, Nebenaktion | Einmal im Jahr, aber nur Admins sehen es. |
| 4 | Filter-Klappe für alle Tabs: Jahr, Organisator, Chips, «Filtern», «Zurücksetzen» | Verschieben in die Filterleiste des Archivs (F10) | Heute wirkt ein Filter unsichtbar auf alle Tabs; Kommend braucht keinen. |

### Tab «Heutiges Event» (heute Standard-Tab am Eventtag)

| # | Information heute | Empfehlung | Begründung / Ziel |
|---|---|---|---|
| 5 | Eigener Tab, am Eventtag automatisch gewählt | Weglassen, ersetzt durch Hero über den Tabs | Grundregel 2. |
| 6 | Titel Typ-Icon + Datum | Sofort im Hero, Typ als Text («Monatsessen, heute») | Wie Eventdetail #1. |
| 7 | Teilnahme als Auswahlfeld | Sofort im Hero, zwei Knöpfe nur solange offen; danach Text «Du bist dabei» (F1) | Wie Eventdetail #7. |
| 8 | «Nicht verfuegbar» (vor Beitritt) | Sofort, mit Grund, «ü» | Wie Eventdetail #8. |
| 9 | Restaurant oder «TBD» | Sofort im Hero, «Restaurant folgt» statt TBD | Wie Eventdetail #9. |
| 10 | Notizen (nur wenn vorhanden) | Nachfrage, im Event | Im Hero zählt nur der nächste Schritt. |
| 11 | Knöpfe «BillBro» und «Bewerten» | Ersetzt durch eine Hauptaktion je Zustand (Abschnitt 2); Bewerten im Event | Höchstens eine Hauptaktion. Bewerten ab Eventtag gemäss F6. |
| 12 | Uhrzeit: fehlt | Sofort im Hero, falls erfasst (F5) | Wichtigste Info am Eventtag. |

### Tab Kommend

| # | Information heute | Empfehlung | Begründung / Ziel |
|---|---|---|---|
| 13 | Spalte Event: Typ-Icon + Datum als Link | Sofort, Typ als Text ergänzen | Icon allein ist nicht eindeutig. |
| 14 | Spalte Restaurant, Link auf Restaurant-Website (externer Link) | Sofort als Text; Website-Link weglassen (steht im Event) | Externer Link in der Liste lenkt vom Öffnen ab; leerer Wert «Restaurant folgt» statt «—». Name auch aus Places übernehmen (heute nur Freitext). |
| 15 | Spalte Teilnahme als Auswahlfeld pro Zeile (speichert sofort) | Sofort als **Text** («Zugesagt», «Abgesagt», «Antwort offen» hervorgehoben); Antworten im Event (F9) | Liste dient zum Finden; Zusage mit zwei Knöpfen im Event und auf dem Dashboard. |
| 16 | Spalte Organisator mit Spirit Animal | Sofort (Desktop), Handy zweite Zeile | – |
| 17 | Leerzustand mit/ohne Filter | Sofort, «Noch keine kommenden Events.» (+ «Event erfassen» für Berechtigte) | Konzept 4: ruhiger Satz mit nächstem Schritt. |
| 18 | **Fehlt:** Hinweis «Nur Vorstand» bei Vorstands-Events | Sofort als kleiner Chip | Sichtbarkeit als Text, nie nur implizit. |

### Tab Archiv

| # | Information heute | Empfehlung | Begründung / Ziel |
|---|---|---|---|
| 19 | Suchfeld «Suche...» (sucht live nach 300 ms in Restaurant, Organisator, Datum, Typ) | Sofort in der Filterleiste, Platzhalter «Restaurant, Person, Datum» | Bleibt sichtbar (Baustein 5.11). |
| 20 | Event, Restaurant, Organisator wie Kommend | Sofort wie #13, #14, #16 | – |
| 21 | Spalte Bewertung: Chip «Bewerten» (wenn eigene fehlt) bzw. Durchschnitt mit Farbe | Sofort; eigene offene Bewertung als «Bewerten», sonst Durchschnitt als Zahl mit Stern | Durchschnitt nicht nur über Farbe lesbar (Zahl bleibt). Verhalten bei deaktivierten Bewertungen nach F8. |
| 22 | Seitenwechsel «Zurück · Seite x von y · Weiter», ohne geladene Stile | Sofort, gemeinsamer Baustein Seitenwechsel im V2-Bundle | A-122. |
| 23 | Leer: «Keine Treffer für diese Suche.» bzw. Infobox «Keine vergangenen Events im Archiv.» | Sofort nach Konzept 4: «Keine Treffer für diese Filter» + «Filter zurücksetzen»; ohne Daten ruhiger Satz statt Infobox | Einheitliche Zustände. |
| 24 | **Fehlt:** Einstieg in die Bereinigung | Sofort als Hinweiszeile über der Liste, nur wenn eigene Angaben fehlen: «3 Events ohne deine Angabe · Nachtragen» (F11) | Bereinigung gehört zu Events. |

## 5. Rollen

| Rolle | Unterschied |
|---|---|
| Mitglied | sieht alle Events mit Sichtbarkeit «Alle»; antwortet, bewertet |
| Vorstand | sieht zusätzlich Vorstands-Events (Chip «Nur Vorstand») |
| Reisekommissar / Freigabe «Reisen verwalten» | «Event erfassen», im Formular nur Typ Ausflug |
| Admin | «Event erfassen» (alle Typen) und «Jahresplanung» |

## 6. Offene Fragen

F1 (Teilnahme-Knöpfe im Hero), F5 (Uhrzeit), F6 (Bewerten ab wann), F9 (keine
Auswahlfelder in der Liste), F10 (Filter je Tab), F11 (Einstieg Bereinigung).
Texte und Empfehlungen in der [Übersicht](UX2_UEBERSICHT.md).

## 7. Befunde

A-005, A-019 (Filterleiste), A-122 (Seitenwechsel), A-038 (Event erscheint nach
Bearbeiten zugleich heute und vergangen; Hero und Kommend hängen daran).
