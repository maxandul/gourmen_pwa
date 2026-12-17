# Seitensteckbrief: Event erfassen / Event bearbeiten

Stand: 13.12.2026. **UX-2, bestätigt 13.12.2026** (Empfehlungen angenommen). Form wie [Eventdetail](EVENTDETAIL.md).
Seiten: `/admin/events/new` (Route `admin.create_event`, Template
`templates/admin/create_event.html`) und `/events/<id>/edit` (Route `events.edit`,
Template `templates/events/edit.html`). Ebene 4, Seitentyp **Formular**. Beide
Templates sind zu 466 Zeilen identisch (A-020) und werden **ein** Formular.

## 1. Zweck

Einen Anlass anlegen oder seine Angaben ändern.

**Hauptfrage Admin / Organisator:** Wann, was, wo und für wen findet es statt?

## 2. Hauptaktion je Zustand

| Zustand | Hauptaktion | Nebenaktion | Nach dem Speichern |
|---|---|---|---|
| Erfassen | **Event erstellen** | Abbrechen → Events | zur neuen Detailseite, Meldung «Event erstellt. Du bist als Organisator angemeldet.» |
| Bearbeiten | **Änderungen speichern** | Abbrechen → Event | zur Detailseite, Meldung «Event gespeichert» (bei Organisatorwechsel mit dem bestehenden Zusatzsatz) |
| Feldfehler | wie oben | – | Fehler am Feld und Zusammenfassung oben (UX-1b-3), Eingaben bleiben |
| Ungespeichert verlassen | Dialog «Weiter bearbeiten» / «Änderungen verwerfen» | – | Konzept 3 |

## 3. Aufbau (Ziel)

1. **Seitenkopf**: Zurück-Link «Zurück zu Events» (Erfassen) bzw. «Zum Event»
   (Bearbeiten); Titel «Event erfassen» bzw. «Event bearbeiten»; Statuszeile nur beim
   Bearbeiten: «Monatsessen, 17.12.2026». Keine Aktion im Kopf.
2. Gruppe **Termin**: Datum*, Beginn (optional, F5), Event-Typ*.
3. Gruppe **Teilnehmende**: Sichtbarkeit* (bei Vorstandssitzung fest «Nur Vorstand»
   als Text statt Auswahl), Organisator*, «Bewertungen zulassen» (Schalter, F8).
4. Gruppe **Restaurant**: Restaurant mit Vorschlägen (Places), daraus übernommen und
   sichtbar: Adresse; Küche (mit Vorschlägen früherer Events), Website. Link
   «Restaurantangaben entfernen» leert alle zugehörigen Felder (A-027).
5. Gruppe **Notizen**: Textfeld für Reservation und Hinweise.
6. **Am Ende** Speichern und Abbrechen (Handy: Speichern zuerst, volle Breite;
   Desktop: eine Zeile, Speichern rechts). Formularbreite etwa 786 px, nur
   Datum/Beginn nebeneinander.

Technisch: ein Partial für die Felder, ein Skript für Places statt zwei Kopien von
340 Zeilen, Places-Werte serverseitig geprüft (A-039). Die Adresse
`/admin/events/new` wird `/events/new`; die alte leitet weiter (F15).

## 4. Infoliste

| # | Information heute | Empfehlung | Begründung / Ziel |
|---|---|---|---|
| 1 | Titel «Neues Event erstellen» (Erfassen) / «Event bearbeiten · Monatsessen · 17.12.2026» (Bearbeiten) | Sofort, «Event erfassen» / «Event bearbeiten»; Typ und Datum in die Statuszeile | `h1` ohne Untertitel; Hauptaktion heisst wie im Seitenkopf der Liste. |
| 2 | Zurück «Zurück zu Events» / «Zurück zum Event» | Sofort, «Zum Event» beim Bearbeiten | Einheitliche Formulierung (Konzept 1). |
| 3 | Karte «Event-Grunddaten» bzw. «Grundlegende Informationen» (unterschiedliche Titel) | Sofort, Gruppen nach Aufbau 2–5 | Gleiches Formular, gleiche Namen. |
| 4 | Datum* (Erfassen speichert 23:59:59, Bearbeiten 00:00) | Sofort | A-038: Einordnung «vergangen» hängt heute von der Uhrzeit ab. Termin gilt als Tag; vergangen erst ab dem Folgetag (F5). |
| 5 | **Fehlt:** Uhrzeit | Sofort, optionales Feld «Beginn» (F5) | Wichtigste Info vor dem Anlass. |
| 6 | Event-Typ* (Reisekommissar: nur Ausflug) | Sofort | – |
| 7 | Sichtbarkeit* mit Hinweis «Vorstandssitzungen sind immer nur für den Vorstand sichtbar.» | Sofort; bei Vorstandssitzung als fester Text | Kein Feld, das ignoriert wird. |
| 8 | Organisator* (aktive Mitglieder) | Sofort | – |
| 9 | Restaurant/Location mit Vorschlägen, Hilfe «Tippe mindestens 2 Zeichen …» | Sofort, Hilfe kürzer | – |
| 10 | 14 versteckte Places-Felder (ID, Name, Adresse, Koordinaten, Typen, Website, Karte, Preislevel, Adressteile) | Weglassen als sichtbare Angabe; Adresse aus Places sichtbar unter dem Restaurant | Heute sieht man nicht, welche Adresse übernommen wurde. |
| 11 | Küche/Beschreibung mit Vorschlagsliste | Sofort | – |
| 12 | Website | Sofort | Leeren muss möglich sein (A-027). |
| 13 | Notizen/Reservationsdetails (Erfassen: einzeiliges Feld, Bearbeiten: mehrzeilig) | Sofort, mehrzeilig in beiden | Gleiches Formular. |
| 14 | **Fehlt:** «Bewertungen zulassen» (heute Knopf im Event) | Sofort als Schalter (F8, Eventdetail #5) | Einstellung, keine Aktion. |
| 15 | Knöpfe: Erfassen nur «Speichern», ohne Abbrechen; Bearbeiten «Speichern» + «Abbrechen» | Sofort nach Abschnitt 2 | Knopf benennt das Ergebnis. |
| 16 | Erfolgsmeldung «Event erfolgreich erstellt! Organisator automatisch als Teilnehmer hinzugefügt.» | Sofort, ohne «erfolgreich» und Ausrufezeichen | Konzept 4. |
| 17 | Fehlermeldung «Fehler beim Speichern des Events: <technischer Text>» | Sofort, ohne technischen Text, mit «Erneut versuchen» | Konzept 4 (Speicherfehler). |

## 5. Rollen

| Rolle | Erfassen | Bearbeiten |
|---|---|---|
| Admin | alle Typen | alle Events |
| Organisator des Events | – | das eigene Event, alle Typen |
| Reisekommissar / Freigabe «Reisen verwalten» | nur Ausflug | Ausflüge (Typ bleibt Ausflug) |
| Mitglied | – (Knopf fehlt, Direktaufruf 403) | – (Knopf fehlt, Direktaufruf → Event mit Meldung; Ziel: 403 mit Rückweg) |

## 6. Offene Fragen

F5 (Beginn als neues optionales Feld, braucht Migration), F8 (Schalter
«Bewertungen zulassen» und Vorbelegung je Typ), F15 (Adresse `/events/new`).
Texte in der [Übersicht](UX2_UEBERSICHT.md).

## 7. Befunde

A-020 (doppeltes Template), A-027 (optionale Felder nicht leerbar), A-038
(Uhrzeitanteil), A-039 (Places-Felder ungeprüft), A-017/A-018 (Feldfehler, erledigt
UX-1b-1/-3).
