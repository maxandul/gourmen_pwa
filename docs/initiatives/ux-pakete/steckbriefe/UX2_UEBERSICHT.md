# UX-2 Events: Übersicht der Seitensteckbriefe

Stand: 15.12.2026 (Nachbesserung, siehe «Nächste Schritte» 6). **Durchsicht erledigt:** Der Nutzer hat am 13.12.2026 alle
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

**Bausteinrunde 2, entschieden 13.12.2026** (Musterseite Abschnitte 10–18;
Bausteininventur, Konzept 8 Schritt 3). Leitfrage vom Nutzer: Man weiss
jederzeit, wo man ist, was zu tun ist, wie es weitergeht und wie zurück;
BillBro für die Organisation ohne langes Scrollen.

| Element | Entscheid | Wo in UX-2 | Später auch |
|---|---|---|---|
| **Assistent mit Schrittleiste** | Eigene Seite, ein Schritt auf einmal; Weiter benennt das Ergebnis, Zurück die Folge; Knöpfe auf dem Handy unten fixiert. Ersetzt `.billbro-workflow` | BillBro-Organisation, BillBro-Korrektur | Merch-Runde (`.merch-round-workflow`), 2FA einrichten |
| **Diagramme** | Vergleich und Anteile als HTML-Balken (keine Kuchen/Ringe), Verlauf als Linie mit gestricheltem Durchschnitt, viele Personen: nur du und der Erste farbig; kein Vollbild; «Werte als Tabelle» | Events › Statistik (5 Diagramme) | GGL (2 Verläufe), Buchhaltung (Saldo, Jahre, Ring) |
| **Rangliste** | Pokal statt «Rang», eigene Zeile nur farbig (kein «Du»-Zeichen) | BillBro-Schätzrangliste | GGL |
| **Tabellen mit vielen Spalten** | Seitlich wischen, Rang und Name stehen, schmale Spalten, jede Wertspalte sortierbar | Statistik (Restaurants), Bewertungen anderer | GGL-Rangliste |
| **Karte «Jetzt zu tun»** | Ein Satz, eine Hauptaktion je Zustand; ruhige Form, wenn man wartet | Eventdetail | Detailseiten anderer Bereiche |
| **Bewertungseingabe** | Zahlen 1–5 als Knöpfe, ohne Vorauswahl; Getränke/Service optional mit «Keine Angabe» (F7) | Eventdetail, Bereinigung | – |
| **Warteschlange** | Fortschritt in Worten und Balken, «Speichern und weiter», «Überspringen», «Vorheriges», «Rückgängig» | Bereinigung | Bankimport prüfen |
| **«Weitere Aktionen»** | Zugeklappt am Seitenende, jede Aktion mit Folgensatz, Löschen als Textknopf | Eventdetail | alle Detailseiten |
| **Geschichte aus den Zahlen** | Unter den Kennzahlen: zuerst du, dann Rekorde; ein Fakt je Satz, höchstens drei je Abschnitt; fehlende Daten lassen den Satz weg. Ersetzt `.metrics-insight-panel` | Events › Statistik | GGL |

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
2. ~~Bausteinrunde 2 auf der Musterseite~~ entschieden 13.12.2026.
3. ~~Mockups der Schlüsselseiten im App-Look~~ bestätigt 13.12.2026: zehn
   Entwürfe auf `/demo/events-entwurf` (Events am Eventtag, Archiv, Statistik,
   Eventdetail vorher, am Abend für Mitglied und Organisation, BillBro
   abrechnen als Assistent, nachher, Bewerten, Formular, Bereinigung). Dabei
   nachgeschärft: Wertelisten brechen die Bezeichnung nicht um, Ranglisten
   haben schmale Spalten und stehen ohne eigenen Kasten, Listenzeilen tragen
   das Datum als Titel und den Typ in der zweiten Zeile.
4. ~~Umsetzung ohne Migration~~ auf Branch `claude/ux-2-events-84fae8`
   (13.12.2026): Events-Übersicht, Archiv, Statistik, Eventdetail mit Tabs,
   BillBro-Assistent `/billbro/<id>/abrechnen`, ein Formular `/events/new`
   (alte Adresse leitet weiter, F15), Bereinigung als Warteschlange,
   Jahresplanung mit Vorschau (A-034), BillBro-Seiten A–D mit Tabellen,
   Seite E entfällt (Fehler am Feld), Hamburg 2026 und toter Erinnerungscode
   entfernt (F14), Bewertungs-Push auf den Tab und nur bei eingeschalteten
   Bewertungen (A-045), Umlaute in den Korrekturseiten repariert.
   «Bewertungen zulassen» braucht **keine** Migration (Feld `allow_ratings`
   besteht; jetzt im Formular, F8).
5. ~~F5 und F7~~ einzeln freigegeben 13.12.2026, je mit eigener Migration:
   **F5 «Beginn»** (`events.beginn`, Uhrzeit optional; Anzeige «ab 19:00» in
   Liste, Hero, Eventdetail; Kalender-Feed startet dann zu dieser Zeit) und
   **F7 «Getränke/Service optional»** (Wortwahl des Nutzers: «optional», nicht
   «freiwillig»; `drinks_rating`/`service_rating` nullable; Mittelwerte zählen
   nur angegebene Kategorien).
6. ~~Nachbesserung nach Staging-Test und Prüfung~~ 15.12.2026, ohne Migration
   ([Stand](UX2_NACHBESSERUNG.md)): Befunde B1, B5–B8 behoben; **BillBro
   abrechnen in 5 Schritten** (Deine Angaben → Anwesenheit → Rechnung → Prüfen
   → Abschluss; A1–A4, B2–B4), **«Angaben ändern» mit bisherigen Werten** (A2),
   **Abrechnung korrigieren in 3 Schritten** mit eingetragenen Werten (A5); die
   Pflichtbestätigung zu privaten Zahlungen entfällt, ein Hinweissatz ersetzt
   sie. PWA 3.17.6. **16.12.2026:** BillBro abrechnen steht im Tab BillBro
   des Events statt auf einer eigenen Seite (Nutzerentscheid nach dem
   Staging-Test; `/billbro/<id>/abrechnen` leitet weiter). PWA 3.17.7.
7. **Offen, eigene Pakete nach dem Release:** Gestaltungsgrundsätze A6–A8 auf
   die Seiten ausrollen (Tab ohne Fläche, Tabellen randlos, Seitenrand 16 px,
   Aufklapper; entschieden, Muster auf `/demo/design-system` Abschnitte 19–21)
   und «Verein übernimmt aus Budget» (zuerst Konzept).
