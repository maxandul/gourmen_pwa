# UX-2 Events: Übersicht der Seitensteckbriefe

Stand: 13.12.2026. **Durchsicht erledigt:** Der Nutzer hat am 13.12.2026 alle
Empfehlungen zu F1–F15 bestätigt (Konzept Abschnitt 8, Ablauf je Paket,
Schritt 2). Die Fragen unten gelten damit als entschieden wie empfohlen.

## Seiten des Bereichs

| Seite | Adresse | Ebene / Seitentyp | Steckbrief |
|---|---|---|---|
| Events mit Kommend / Archiv | `/events/` | 1 / Liste mit Hero | [EVENTS](EVENTS.md) |
| Event-Statistik | `/events/?tab=stats` | 1 / Auswertung (Tab) | [EVENT_STATISTIK](EVENT_STATISTIK.md) |
| Eventdetail inkl. BillBro und Bewertungen | `/events/<id>` | 3 / Detail | [EVENTDETAIL](EVENTDETAIL.md) |
| Event erfassen / bearbeiten | `/admin/events/new`, `/events/<id>/edit` | 4 / Formular | [EVENT_FORMULAR](EVENT_FORMULAR.md) |
| Bereinigung | `/events/cleanup` | 4 / Warteschlange | [BEREINIGUNG](BEREINIGUNG.md) |
| Jahresplanung | `/events/year-planning` | 4 / Formular mit Vorschau (Konzept sagte Ebene 2) | [JAHRESPLANUNG](JAHRESPLANUNG.md) |
| Abrechnung korrigieren, Vereinskorrektur, Finanzkorrektur prüfen, Zahlungsstand, Betrag prüfen | `/billbro/<id>/…` | 3–4 / Assistent bzw. Detail | [BILLBRO_SEITEN](BILLBRO_SEITEN.md) |
| Vereinsreise Hamburg 2026 | `/events/hamburg2026` (seit 1.6. 404) | 2 / Sonderseite | [HAMBURG2026](HAMBURG2026.md) |

Keine eigenen Seiten: Tab «Heute» (wird Hero), Bewertungen (Tab im Event; `/ratings/…`
leitet nur um), `/events/archive` und `/events/stats` (Weiterleitungen).

## Kernaussagen je Seite

**Events.** Tab «Heute» entfällt; am Eventtag steht oben ein Hero mit genau einer
Aktion (Zusagen, BillBro oder Zum Event). Drei Tabs: Kommend, Archiv, Statistik.
«Event erfassen» bleibt im Seitenkopf, «Jahresplanung» daneben als Nebenaktion.
Die Listen zeigen den eigenen Status als Text statt Auswahlfeldern; die neue
Filterleiste kommt nur ins Archiv, mit gemeinsamem Seitenwechsel (A-122).

**Event-Statistik.** Jahr und Organisator als sichtbare Auswahl statt in der
Klappe. Vier Kacheln, «Dein Überblick» in drei Zeilen, jedes Diagramm auch als
Tabelle, eigener Balken «Du». Küchen sowie Top & Flop wandern aufklappbar ans Ende.

**Eventdetail.** Probe-Steckbrief bleibt, ergänzt um 16 Punkte. Oben steht eine
Karte «Jetzt zu tun» mit einer Hauptaktion je Zustand, «Bearbeiten» als Knopf im
Seitenkopf. Seltenes kommt nach unten unter «Weitere Aktionen» (Korrektur, löschen).
Neu: Adresse als Text, Ess-Typen lesbar, keine verlorenen Eingaben durch das
automatische Neuladen.

**Formular.** Ein gemeinsames Formular für Erfassen und Bearbeiten (A-020) mit vier
Gruppen und Speichern/Abbrechen am Ende. Neu: Beginn (F5), Schalter «Bewertungen
zulassen», sichtbare Adresse. Leeren der Felder funktioniert (A-027), Places-Werte
werden geprüft (A-039), Datum ohne versteckten Zeitanteil (A-038).

**Bereinigung.** Wird eine echte Warteschlange: Statuszeile «Eintrag 2 von 5 · 1
erledigt · 1 übersprungen», Vorheriger/Überspringen und «Letzte Änderung
zurücknehmen». Nach «War dabei» bleibt man beim selben Event (A-028). Die Bewertung
hat keine Vorauswahl 5/5 mehr. Die Seite gehört zu Events (F11).

**Jahresplanung.** Zuerst eine Vorschau der zwölf Termine mit Organisator und
Hinweis «besteht schon», erst danach anlegen. So gibt es keine doppelten
Monatsessen mehr (A-034).

**BillBro-Seiten.** Die Fachlogik bleibt. Der Seitenkopf bekommt den richtigen
Rückweg, Vorher/Nachher steht als Tabelle, und die kaputten Umlaute («ZurÃ¼ck» in
den Vereinskorrektur-Entwürfen, seit 18.10.) werden repariert. «Betrag prüfen» als
eigene Seite entfällt zugunsten von Fehlern am Feld.

**Hamburg 2026.** Toter Code: Seite, Template und der abgeschaltete Dashboard-Hero
werden entfernt.

## Wo die neuen Bausteine hinkommen

| Baustein | Einsatz in UX-2 |
|---|---|
| Seitenkopf `page_header` (seit UX-1b-3 überall) | Events: «Event erfassen» + «Jahresplanung»; Event: «Bearbeiten» + Statuszeile; Formular: Statuszeile beim Bearbeiten; Bereinigung: Fortschritt als Statuszeile; BillBro-Seiten: Rückweg über das Makro statt Absatz im Inhalt |
| Filterleiste `.filter-bar` (erstmals auf echten Seiten) | nur **Events › Archiv**: Suche sichtbar, Klappe mit Jahr, Organisator, Event-Typ. Kommend ohne, Statistik mit sichtbarer Auswahl statt Filterleiste |
| Hero `.hero` | Events, nur am Eventtag (Dashboard-Hero folgt in UX-3) |
| Fehlerzusammenfassung | Formular, Bewertung, BillBro-Eingaben (automatisch) |
| Seitenwechsel `.pager` | Events › Archiv (A-122) |
| Listenzeile `.item-list` | Events › Kommend und Archiv unter 650 px |
| Kennzahl-Kacheln `.metric-tiles` | Events › Statistik (vier Kacheln) |
| Bestätigungsdialog `.confirm-dialog` | «Event löschen», «Bewertung löschen», «Teilnahme entfernen» unter «Weitere Aktionen» |

**Bausteinrunde 1, entschieden 13.12.2026** (Musterseite Abschnitte 5–9, je
nach Empfehlung): Hero als Karte mit Knöpfen darunter, Listenzeile als eine
Fläche mit Trennlinien, Kennzahlen als Kacheln, Bestätigungsdialog auf dem Handy
unten angedockt, Seitenwechsel «Zurück · Seite x von y · Weiter».

**Bausteinrunde 2, noch offen (Bausteininventur, Konzept 8 Schritt 3).** Diese
Elemente kommen in UX-2 vor, sind aber noch nicht auf der Musterseite
entschieden. Sie kommen dort zuerst als Beispiel hin, bevor die Seiten-Mockups
sie zeigen:

| Element | Wo in UX-2 | Heute | Später auch |
|---|---|---|---|
| **Schrittleiste / Assistent** (erledigt, aktuell, offen; Zurück/Weiter; Vorschau vor Abschluss) | BillBro-Tab, BillBro-Korrektur | `.billbro-workflow` (Muster 10/2026 nur für BillBro), daneben eigene `.merch-round-workflow` | Merch-Runde, 2FA einrichten, Bestellung |
| **Diagramm mit Werttabelle** (Titel, Einheit, «Du»-Balken, «Werte als Tabelle», Vergrössern, Zustand ohne Daten/Offline) | Events › Statistik | `.events-stats-chart`, Regeln in Konzept 5, aber kein Beispiel | GGL, Buchhaltung |
| **Rangliste mit «Du»-Zeile** | Statistik (Restaurants), BillBro-Schätzrangliste, Bewertungen anderer | mehrere eigene Tabellen | GGL |
| **Karte «Jetzt zu tun»** (eine Hauptaktion je Zustand) | Eventdetail | `.dashboard-intent` als Kandidat | Detailseiten anderer Bereiche |
| **Bewertungseingabe** (Essen, Getränke, Service 1–5, ohne Vorauswahl; Getränke/Service optional nach F7) | Eventdetail, Bereinigung | Auswahlfelder mit 5/5/5 vorausgewählt | – |
| **Warteschlangen-Kopf** (Fortschritt, Überspringen, Letzte Änderung zurücknehmen) | Bereinigung | Muster 10/2026 bestätigt, kein Beispiel | Bankimport prüfen |
| **«Weitere Aktionen»** am Seitenende (gefährliche Aktionen mit Folgensatz) | Eventdetail | Regel im Konzept, kein Baustein | alle Detailseiten |

Die Frage, wie Information dargestellt wird (Hero, Liste, Tabelle, Diagramm),
entscheiden die Steckbriefe nach Konzept Abschnitt 5; wie sich ein Baustein
verhält (Kopf, Scrollen, Grösse, Tippflächen), entscheidet die Musterseite
einmal; die Geräteprüfung folgt nach der Umsetzung (Ablauf Schritt 6).

## Ohne Frage umgesetzt (Muss: Regel, Fehler oder Barriere)

A-020, A-027, A-028, A-039, A-045, A-122; Kodierfehler BillBro-Entwürfe;
Eszett («schliessen»); Rohwerte «ALLIN»; Texte mit «ae/ue»; Bewertungs-Vorauswahl
5/5; Neuladen während einer Eingabe; Rückwege und Seitenkopf der BillBro-Seiten;
Fehlerzustände ohne technischen Text.

## Offene Fragen mit Empfehlung

| # | Frage | Empfehlung |
|---|---|---|
| F1 | Teilnahme im Event und im Hero mit zwei Knöpfen «Zusagen» / «Absagen» statt Auswahlfeld? | Ja |
| F2 | BillBro-Tab für Nicht-Teilnehmende? | Vorher ausblenden, nach Abschluss Ergebnis (Rangliste, Gesamtbetrag) für alle |
| F3 | «Vorher / Weiter» ans Seitenende? | Ja |
| F4 | BillBro bei Ausflug und GV (dort «nicht zwingend»)? | Für Mitglieder erst, wenn BillBro begonnen wurde; Organisation sieht den Tab immer mit «optional». Kein neues Feld |
| F5 | **Uhrzeit:** neues optionales Feld «Beginn»? Braucht eine **Migration** (eigener Commit). Dazu gilt der Termin als Tag: «vergangen» erst ab dem Folgetag (löst A-038/A-034). Kalender-Abo nutzt Beginn, sonst wie heute 18–23 Uhr | Ja, mit Migration |
| F6 | **Bewerten ab wann** (A-041)? | Ab dem Eventtag (auch am Abend selbst), nur Anwesende und Organisation; vorher «Bewerten ab dem Eventtag». Alternative: erst ab Folgetag |
| F7 | **Getränke und Service optional** (am 11.10.2026 bestätigt, nie umgesetzt): in UX-2 umsetzen? Braucht eine **Migration** und die neue Durchschnittsregel überall (Event, Statistik, öffentliche Hitlist); alte Bewertungen bleiben | Ja, als eigener Commit |
| F8 | **Was bedeutet «Bewertungen aus»** (A-047)? | Event zählt dann nirgends (Tab, Statistik, Hitlist, Erinnerungen, Bereinigung); bestehende Bewertungen bleiben gespeichert. Schalter im Formular; beim Erfassen vorbelegt «aus» für GV und Vorstandssitzung |
| F9 | Liste Kommend ohne Auswahlfelder; antworten im Event, im Hero und auf dem Dashboard? | Ja; «Antwort offen» hervorgehoben |
| F10 | Filter je Tab: Kommend keiner; Archiv Suche + Klappe (Jahr, Organisator, neu Event-Typ); Statistik Jahr und Organisator sichtbar, Standard laufendes Jahr? | Ja |
| F11 | Bereinigung gehört zu Events: «Zurück zu Events» und Hinweiszeile im Archiv; Einstieg auf dem Dashboard bleibt? | Ja |
| F12 | Jahresplanung mit Vorschau, Organisator je Termin änderbar? | Ja |
| F13 | Hamburg 2026 samt abgeschaltetem Dashboard-Hero entfernen? | Ja, vorher Inhalte auf Wunsch als PDF in den Drive |
| F14 | Push-Knopf «Erinnerung an Offene senden» für die Organisation: heute nur toter Code | Code entfernen, keine neue Funktion in UX-2 (erst A-044 klären) |
| F15 | Adresse «Event erfassen» von `/admin/events/new` nach `/events/new`; die alte leitet weiter? | Ja |

## Nicht in UX-2

Dashboard-Hero und GGL (UX-3), Diagrammbibliothek lokal statt CDN (technisch,
später), tote BillBro-Routen ohne Template (A-001, U6), RSVP-Erinnerungsempfänger
(A-044, fachlich U3).

## Nächste Schritte

1. ~~Bausteinrunde 1 auf der Musterseite~~ entschieden 13.12.2026.
2. Bausteinrunde 2 (Tabelle oben) auf der Musterseite, Nutzer entscheidet je Baustein.
3. Mockups der Schlüsselseiten im App-Look: Events mit Hero und Archiv-Filter,
   Eventdetail in drei Zuständen (vor dem Anlass, am Abend, nach Abschluss),
   Formular, Bereinigung.
4. Vor der Umsetzung frage ich kurz nach.
