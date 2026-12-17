# UX-2 Nachbesserung – Stand (15.12.2026)

Branch `claude/ux-2-events-84fae8` (Staging folgt diesem Branch). Lokal committet,
**nicht gepusht**. Push, Staging-Test und Release macht die Leitstelle mit dem OK
des Nutzers. Grundlage: [UX2_UEBERSICHT.md](UX2_UEBERSICHT.md) (F1–F15).

Bezeichnungen:
- **A1–A8** sind das Staging-Feedback des Nutzers.
- **B1–B8** sind die Befunde der Leitstelle aus der Pruefung vor dem Release.

## 1. Fertig (Code und Tests, committet)

Tests: `tests/routes/test_ux2_nachbesserung.py` (B1, B5–B8) und
`tests/routes/test_ux2_billbro_flow.py` (Ablauf, Korrektur, Rechte).
Keine Migration. PWA 3.17.7 (3.17.6 war der Stand vom 15.12. auf Staging).

### Befunde der ersten Runde

| Befund | Loesung |
|---|---|
| B1 Blocker: Event mit Google-Restaurant liess sich nicht bearbeiten | `place_types` wird als JSON gerendert (`JsonListHiddenField`). Parser `parse_place_types` in `backend/forms/event.py` |
| B5 Organisation steckte bei gesperrter Korrektur fest | `BillBroCorrectionService.needs_finance_path`. Der Link «Vereinskorrektur als Entwurf vorbereiten» erscheint, sobald die einfache Korrektur gesperrt ist |
| B6 Nur geaenderter Beginn aktualisierte den Kalender nicht | `beginn` steht in `CalendarFeedService.RELEVANT_FIELDS` |
| B7 Zahlweg im Wizard ohne Audit | `_log_payment_audit` in `backend/routes/billbro.py`, auch in `enter_bill` |
| B8 «zahlen» bei privaten oder erlassenen Anteilen | `_claim_needs_payment` in `backend/routes/events.py` |

### BillBro abrechnen: Ablauf mit 5 Schritten

**Ort (Entscheid des Nutzers vom 16.12. nach dem Staging-Test):** Alles findet im
Tab BillBro des Events statt (`/events/<id>?tab=billbro`), Template
`templates/events/_billbro_wizard.html`. Am 15.12. stand der Ablauf auf einer
eigenen Seite `/billbro/<id>/abrechnen`; im Tab standen daneben weiterhin «Deine
Angaben» und die Schrittleiste, also doppelt. Die eigene Seite ist entfernt, ihre
Adresse leitet in den Tab weiter. Mitglieder sehen im Tab wie bisher nur «Deine
Angaben»; nach dem Abschluss sehen alle das Ergebnis.
Entwurf dazu: `/demo/events-entwurf#billbro-neu` (Abschnitt 11, dort noch als
eigene Seite gezeichnet), vom Nutzer am 15.12. bestaetigt.

1. **Deine Angaben:** Ess-Typ und Schaetzung der Organisation. Ohne GGL nur der
   Ess-Typ. «Ich war nicht dabei» gibt es nicht mehr: Die Schritte sieht nur,
   wer organisiert (Entscheid 17.12.), und wer organisiert, ist dabei
   (Entscheid 16.12.).
2. **Anwesenheit:** Liste «Fertig» / «Angaben fehlen». Jede Person laesst sich bis
   zum Abschluss als «Abwesend» oder «Ist da» markieren (B2), ausser die
   Organisation selbst (Zeile «organisiert», ohne «Abwesend»). Die Organisation sieht
   die Schaetzungen der anderen nicht. Abwesende stehen im Aufklapper «Nicht
   anwesend». Ohne GGL setzt die Organisation hier die Ess-Typen fuer andere (B4).
   «Runde schliessen und weiter» geht erst, wenn niemand Anwesendes mehr Angaben
   schuldet.
3. **Rechnung:** Betrag wird beim Eintippen berechnet (`billbro-settle.js`),
   Auswahl «Vorschlag uebernehmen» oder «Eigenen Betrag eingeben», Auswahl «Bezahlt
   von». «Zurueck zur Anwesenheit» oeffnet die Runde wieder, die Rechnung bleibt
   gespeichert (B3).
4. **Pruefen:** kurze Uebersicht ohne Personenliste (A4), mit «aendern» je Zeile.
   Danach «Verbindlich abschliessen».
5. **Abschluss:** Anteile, bester Tipp, «Abrechnung korrigieren» unter «Weitere
   Aktionen».

| Befund | Loesung |
|---|---|
| A1 Reihenfolge und Hinweistext | Eigener Schritt zuerst, Hinweis «So geht es weiter: …» nach der Anwesenheit (Text des Nutzers) |
| A2 «Angaben aendern» zeigte ein leeres Formular | Link `?angaben=aendern` zeigt das Formular mit den gespeicherten Werten; nichts wird vorab geloescht. Im Assistenten zeigt Schritt 1 ebenfalls die bisherigen Werte |
| A3 Zurueck fehlte oder sprang | Jeder Schritt hat ein benanntes «Zurueck» um genau einen Schritt |
| A4 «Pruefen» war zu lang | Kurze Werteliste ohne Personen |
| B2 Personen mit Angaben liessen sich nicht mehr abmelden | «Abwesend» und «Ist da» fuer alle, bis zum Abschluss; Angaben bleiben gespeichert |
| B3 Kein Weg zurueck von der Rechnung | Runde wieder oeffnen, Rechnung bleibt; beim Schliessen GGL-Raenge neu |
| B4 Events ohne GGL blieben haengen, wenn die Organisation nicht anwesend war | Assistent startet bei Schritt 2; neue Route `POST /billbro/<id>/esstypen` (nur ohne GGL, nur Organisation, nur Ess-Typ) |
| Folge von B3 (16.12.): Mit wieder geoeffneter Runde liess sich die Schaetzung aendern, obwohl der Rechnungsbetrag bekannt war | **Schaetzung gesperrt, sobald eine Rechnung gespeichert ist** (Nutzerentscheid 16.12.). Nur GGL. Bestehende Schaetzungen bleiben stehen, auch fuer die Organisation; der Ess-Typ bleibt aenderbar; «Deine Angaben» zeigt die Schaetzung nur lesbar mit Hinweis. Wer noch keine Schaetzung hat, darf sie einmal abgeben. `reset_bill` hebt die Sperre auf. Server: `guess_locked` in `compute`, `record_guess`, `update_guess`. Tests: `tests/routes/test_billbro_guess_lock.py` |

Technik (Details in `docs/CONVENTIONS.md`, «Event-Seiten (UX-2)»):
- `billbro_phase` (2 Runde offen, 3 Rechnung, 4 Pruefen, 5 final), Schritt 1 nur
  solange die Organisation anwesend ist.
- Ein eigener Gesamtbetrag wird bis zum Abschluss in der Sitzung gemerkt und in
  «Pruefen» ueber `set_total` verbindlich (keine Migration).
- Rechenlogik unveraendert (`MoneyService`: 7 % Trinkgeld, auf 10 Franken auf).

### Organisation: «Jetzt zu tun» und «Weitere Aktionen» (Rueckmeldung des Nutzers, 16.12.)

- **Karte «Jetzt zu tun»:** Wer das Event organisiert, wird nicht mehr nach Zu-
  oder Absage gefragt («Als Organisator ist es nicht moeglich, abwesend zu sein»).
  Bis zum Event: «Details erfassen» (solange das Restaurant fehlt) und
  «Organisation tauschen» (Bearbeiten-Formular, Feld Organisation mit Hinweis).
  Ab dem Eventtag: «BillBro starten», sobald das Restaurant erfasst ist; sonst
  zuerst «Details erfassen». Nach dem Abschluss wie bisher zahlen bzw. bewerten.
  Fehlt der Organisation die Zusage (Jahresplanung legt keine an; Wechsel der
  Organisation), zeigt die Karte einmal «Ich bin dabei». Admins, die das Event
  nicht selbst organisieren, sehen weiter «Zusagen / Absagen».
- **«Weitere Aktionen»:** Der Satz «Du siehst vor dem Speichern, was sich aendert»
  ist weg. «Vereinskorrektur ansehen» heisst «Korrektur-Entwuerfe ansehen», mit dem
  Satz «Vorbereitete Korrekturen, die die Finanzen noch bestaetigen muessen.», und
  erscheint nur noch, wenn es Entwuerfe gibt oder die einfache Korrektur gesperrt ist.
- Tests: `tests/routes/test_event_organizer_todo.py`. Nur Python und Templates,
  kein neuer Cache-Buster, keine Migration.

### Wer organisiert, ist dabei (Entscheide des Nutzers, 16.12., zweite Runde)

Der Nutzer hat die offene Regelfrage entschieden («Der Organisator soll direkt als
angemeldet erfasst werden, alles andere macht keinen Sinn»):

- **Zusage automatisch:** Event erfassen (wie bisher), neu auch Jahresplanung und
  Wechsel der Organisation (`EventOrganizerService.ensure_attending`). Beim
  Wechsel bleibt die Antwort der bisherigen Organisation; eine fruehere Absage
  der neuen Organisation wird zur Zusage. Nach «Runde schliessen» oder mit
  Abrechnung aendert der Wechsel keine Teilnahme mehr.
- **Keine Absage, kein «Abwesend»:** `events.rsvp` und
  `BillBroAttendanceService.mark` lehnen es fuer die Organisation ab und
  verweisen auf «Organisation tauschen». «Ich war nicht dabei» (Schritt 1) und
  «Abwesend» in der eigenen Zeile (Schritt 2, auch in der Ess-Typ-Auswahl ohne
  GGL) werden der Organisation nicht mehr angeboten. Die «Heute»-Karte der
  Eventliste fragt die Organisation nicht mehr.
- **Text am Eventtag:** «Nach dem Essen kannst du hier BillBro starten.»
- **Bewerten vor Zahlen:** Nach dem Abschluss kommt fuer alle zuerst «Bewerten»;
  ein offener Anteil steht auf derselben Karte («Zahlungsstand ansehen» als
  zweiter Knopf) und wird nach der Bewertung zur eigenen Aufgabe.
- **Bestehende Events:** Aeltere, noch kommende Events (v. a. aus der
  Jahresplanung) haben keine Zusage der Organisation. Die Datenmigration
  `u40320261216_organizer_attends` traegt sie einmalig nach (vom Nutzer am
  16.12. freigegeben): nur Events ab heute, nur solange BillBro offen ist (nicht
  geschlossen, keine Rechnung, kein Gesamtbetrag), nur wenn die Organisation noch
  nicht geantwortet hat. Eine ausdrueckliche Absage und vergangene Events
  bleiben; dort zeigt die Karte «Ich bin dabei». Kein Schema, Downgrade laesst
  die Daten stehen. Test: `tests/models/test_organizer_attends_migration.py`.
  Aeltere Daten mit abwesender Organisation (B4) bleiben abrechenbar.
- Nicht angefasst: Bereinigung vergangener Events («War nicht dabei»),
  «Abrechnung korrigieren» (Anwesenheit nach dem Abschluss) und das Dashboard
  (eine Absage von dort lehnt der Server ab).

### Korrekturen aus dem Staging-Test (Rueckmeldung des Nutzers, 17.12.)

- **«BillBro läuft» stimmte nicht:** Die «Heute»-Karte der Eventliste zeigte es,
  solange die Runde nicht geschlossen war, also immer. Der Satz ist ganz weg,
  ohne Ersatz (Nutzer: «von mir aus koennen wir auch ganz auf diesen Hinweis
  verzichten»): Es gibt keinen offiziellen Start. `billbro_started` bleibt als
  eine Definition fuer die Eventseite (Karte, Tab, Phase in der Statuszeile erst
  nach Beginn) und fuer den Knopf «BillBro» der Liste. Der Knopf bleibt fuer
  Mitglieder bei Monatsessen ab dem Eventtag.
- **Nur die Organisation rechnet ab** («das alles liegt nur in der Verantwortung
  des Organisators»): `AreaPermissionService.can_settle_billbro`. Admins und
  `travel_manage` sehen vor dem Abschluss weder Karte noch Schritte und werden in
  jeder Route des Ablaufs abgelehnt. Ausweg: im Event die Organisation
  uebernehmen. Nach dem Abschluss unveraendert («Abrechnung korrigieren»,
  Entwuerfe, Finanzbestaetigung, Salden). Liste der Routen: `docs/CONVENTIONS.md`.
- **Keine BillBro-Karte ueber dem Tab BillBro:** «BillBro starten» und «Erfasse
  zuerst das Restaurant» stehen nur noch auf den anderen Tabs. Dasselbe gilt fuer
  die Mitglieder-Karten «Gib deinen Ess-Typ und deine Schätzung an» / «Wähle
  deinen Ess-Typ für BillBro» und «Warten auf die Abrechnung» (Nutzer: «ja, gib
  deinen Esstyp im Tab auch weg»). Bewerten, Zahlen und Zu-/Absage bleiben
  ueberall. Im Tab BillBro
  zeigt ein Monatsessen ohne Restaurant, solange BillBro nicht begonnen hat, den
  Hinweis mit «Details erfassen» statt der Schritte.
- Tests: `tests/routes/test_billbro_settle_permission.py`. Nur Python und
  Templates, kein neuer Cache-Buster, keine Migration.

### Abrechnung korrigieren: 3 Schritte

Seite `/billbro/<id>/correction`. Entwurf: Abschnitt 12. Aendern → Pruefen →
Gespeichert, alle bisherigen Angaben eingetragen (A5), «Zurueck zum Aendern»
behaelt die Eingaben.

Die Pflichtbestaetigung zu privaten Zahlungen (`private_unpaid_confirmed` /
`_note`) ist weg. An ihrer Stelle steht ein Hinweissatz (Entscheid des Nutzers).
Erfasste Zahlungen sperren die einfache Korrektur weiterhin.

Dabei behoben: Die Korrekturvorschau stuerzte bei Events mit gesetztem Beginn ab
(Fehler 500), weil die Uhrzeit nicht in den gespeicherten Stand passte. Der
Fehler kam mit F5 «Beginn» und betraf nur den Branch, nicht Production.

## 2. Gestaltungsgrundsaetze (A6–A8): ausgerollt am 17.12.2026

Muster: `/demo/design-system#grundsatz-cards`, Abschnitte 19–21, Macros in
`templates/demo/_grundsaetze.html`. Entschieden am 15.12.2026: die Abschnitte
19–21 gelten, Tabellen auf dem Handy **randlos (Variante A)**, Seitenrand auf dem
Handy **16 px auf allen Seiten**.

Eigenes Paket auf Branch `claude/reverent-lovelace-5cc535` (von master f5d9ba8),
PWA 3.17.8, keine Migration, keine Fachlogik. Bestandsaufnahme pro Baustein,
Nutzerentscheid am 17.12.: «wie empfohlen».

| Baustein | Umgesetzt | Seiten |
|---|---|---|
| Seitenrand Handy 16 px | `layout.css`: bis 640 px rueckt nur `.main-content` ein, `.main-content .container` nicht mehr | alle |
| Tab ohne Flaeche | `tabs tabs--panel tabs--flat`; der aktive Tab ordnet Bloecke wie `.flow` (24 px) | Events, Eventdetail, GGL, Buchhaltung, Konto Profil, Merch |
| Tabellen randlos | `.data-table-wrap--bleed` bzw. `.data-table-scroll-outer--bleed` bei allen Tabellen direkt auf Seite oder Tab | Eventdetail (Schaetzrangliste, Bewertungen), Event-Statistik, Jahresplanung, BillBro Zahlungsstand und Korrektur, GGL, Buchhaltung (Journal, Belege, Import, Posten, Budget, Kontenplan, Statistik), Admin Mitglieder, Meine Belege |
| Cards | «Teilnehmende» ohne Card; «So setzt sich der Anteil zusammen» unter statt in der Card «Dein Anteil»; Vereinskorrektur-Formular: Tabelle «Anwesenheit und Ess-Typen» mit Abschnittstitel statt Card | Eventdetail, Korrektur-Entwuerfe |
| Aufklapper | «Teilnehmende» als `.disclosure-group` mit Personenzeilen (`.person-list`, «du» rechts); Anzahl rechts (`.disclosure__count`) bei «Weitere Aktionen», «Mehr Fakten» | Eventdetail, Event-Statistik |

**Bewusst offen (in den Bereichspaketen, weil die Seiten dort ohnehin umgebaut
werden):** Diagramme in Cards (GGL Spielverlauf, UX-3), Filter als Aufklapper in
`.card--filter` (GGL, Buchhaltung, Profil; Filterleiste UX-3/UX-5), Erklaerungen
in Cards unter Konto → Technik (UX-4), Card in Card bei Merch «Meine Bestellungen»
(UX-6), Tabellen der Vereinskorrektur-Entwuerfe (`_billbro_draft_summary.html`,
stehen in Cards und Aufklappern). Vorher/Nachher-Bilder: Notizordner der Session
(lokale Vorschau mit Testdaten, Handy 390 px und Computer 1280 px).

## 3. Eigenes Paket danach: BillBro mit Kostentraeger Verein (Budget)

Wunsch des Nutzers vom 15.12.: Manche Essen bezahlt der Verein aus einem Budgetposten,
zum Beispiel auf dem Ausflug, an der Vorstandssitzung oder an der GV. Dann spielt der
Ess-Typ keine Rolle, und alles geht auf ein Konto. Trotzdem kann ein Mitglied
auslegen, weil die Vereinskarte nicht da ist.

Drei Fragen sind zu trennen:
- Wer traegt die Kosten?
- Wer bezahlt im Restaurant?
- Gibt es GGL?

Das braucht zuerst ein Konzept mit allen Faellen, ohne Code. Es betrifft die
Buchhaltung und wohl die Datenbank. Im 5-Schritte-Ablauf waere der Platz dafuer
Schritt 3 «Rechnung» (neben «Bezahlt von»); Schritt 2 braeuchte dann keine Ess-Typen.

## 4. Fuer spaeter (nicht gebaut, bewusst)

- **Monatsessen: jemand war da, gibt aber keine Schaetzung ab.** Heute muss die
  Organisation diese Person als «Abwesend» markieren, damit die Runde schliesst.
  Die Person bekommt dann keinen Anteil. Ob die Organisation bei Monatsessen den
  Ess-Typ fuer andere setzen darf (ohne Schaetzung, ohne GGL-Punkte), ist eine
  Regelfrage fuer den Verein.
- **Organisation hatte ausdruecklich abgesagt (aeltere Daten).** Die
  Datenmigration laesst solche Absagen stehen. Die Karte zeigt dort «Ich bin
  dabei» und «Organisation tauschen»; das Dashboard zeigt weiter «Zusagen /
  Absagen», eine erneute Absage lehnt der Server ab.
- **«Organisation tauschen» ist ein Abgeben**, kein Tausch zweier Events: Das
  Formular setzt eine andere Person als Organisation dieses Events. Ein echter
  Tausch (A uebernimmt Maerz von B, B den Juni von A) waere eine neue Funktion.
- **Erste Schaetzung nach gespeicherter Rechnung.** Wer noch keine Schaetzung hat
  (z. B. nachtraeglich als anwesend markiert), darf sie auch dann einmal abgeben,
  wenn der Rechnungsbetrag schon erfasst ist – sonst schliesst die Runde nicht.
  Bekannte Luecke, bleibt bis zum Paket «Schaetzung freiwillig».
- Route `record_guess` (Organisation erfasst Schaetzung fuer andere) wird von
  keiner Seite verwendet und leitet nach dem Speichern auf `/billbro/<id>/calculator`,
  dessen Vorlage `billbro/calculator.html` nicht mehr existiert. Mit den toten
  BillBro-Routen entfernen (A-001).
- **Eigener Gesamtbetrag** lebt bis zum Abschluss nur in der Sitzung. Wer das
  Geraet wechselt, bevor «Verbindlich abschliessen» gedrueckt ist, sieht wieder
  den Vorschlag der App.
- Route `update_guess` (loescht Angaben) wird von keiner Seite mehr verwendet;
  entfernen mit den toten BillBro-Routen (A-001).

## 5. Lokale Vorschau

Ein Skript mit In-Memory-SQLite, Testdaten und Auto-Login, Port 5055. Es liegt
**nicht** im Repo, weil es Auto-Login enthaelt: `preview_server.py` im Notizordner
der Session «UX-2 Events» (Ordner `side-session-notes\local_c70d76bf-76a2-40b6-ad3f-41d11e4703a0\`
im Datenordner der Claude-App; seit 16.12. unter
`%LOCALAPPDATA%\Claude-Data\…`, vorher `%APPDATA%\Claude\`).
Start: `python preview_server.py <worktree> 5055`.
