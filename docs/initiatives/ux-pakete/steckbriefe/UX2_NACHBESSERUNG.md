# UX-2 Nachbesserung – Stand und Uebergabe (15.12.2026)

Uebergabe der Session «UX-2 Nachbesserung» an die Session «UX-2 fertigstellen».
Branch `claude/ux-2-events-84fae8` (Staging folgt diesem Branch). Lokal committet,
**nicht gepusht**. Grundlage: [UX2_UEBERSICHT.md](UX2_UEBERSICHT.md) (F1–F15).

Bezeichnungen:
- **A1–A8** sind das Staging-Feedback des Nutzers.
- **B1–B8** sind die Befunde der Leitstelle aus der Pruefung vor dem Release.

## 1. Fertig (Code und Tests, committet)

Tests: `tests/routes/test_ux2_nachbesserung.py`.

| Befund | Loesung |
|---|---|
| B1 Blocker: Event mit Google-Restaurant liess sich nicht bearbeiten | `place_types` wird als JSON gerendert (`JsonListHiddenField`). Parser `parse_place_types` in `backend/forms/event.py` |
| B5 Organisation steckte bei gesperrter Korrektur fest | `BillBroCorrectionService.needs_finance_path`. Der Link «Vereinskorrektur als Entwurf vorbereiten» erscheint, sobald die einfache Korrektur gesperrt ist |
| B6 Nur geaenderter Beginn aktualisierte den Kalender nicht | `beginn` steht in `CalendarFeedService.RELEVANT_FIELDS` |
| B7 Zahlweg im Wizard ohne Audit | `_log_payment_audit` in `backend/routes/billbro.py`, auch in `enter_bill` |
| B8 «zahlen» bei privaten oder erlassenen Anteilen | `_claim_needs_payment` in `backend/routes/events.py` |

## 2. Entschieden, noch nicht gebaut

### BillBro abrechnen: neuer Ablauf mit 5 Schritten

Behebt A1–A5 und B2–B4.

Entwurf: `/demo/events-entwurf#billbro-neu` (Abschnitt 11), Macros in
`templates/demo/_billbro_flow2.html`. Der Nutzer hat am 15.12. die Reihenfolge
mit dem eigenen Schritt und den Hinweistext selbst vorgegeben. Die Leitstelle
wertet den Ablauf als abgesegnet. Vor dem Bau kurz am Entwurf bestaetigen lassen.

1. **Deine Angaben:** Ess-Typ und Schaetzung der Organisation. Ohne GGL nur der Ess-Typ.
2. **Anwesenheit:** Liste «Fertig» / «Angaben fehlen». Jede Person laesst sich bis
   zum Abschluss als «Abwesend» oder «Ist da» markieren (B2). Die Organisation sieht
   die Schaetzungen der anderen nicht. Abwesende stehen im Aufklapper «Nicht anwesend».
   Am Ende steht der Hinweis (Text vom Nutzer): «So geht es weiter: Schliess die Runde
   und verlange die Rechnung. Gib den Rechnungsbetrag ein. Die App rechnet 7 %
   Trinkgeld dazu und rundet auf 10 Franken auf. Bezahl den vorgeschlagenen Betrag,
   oder nenne einen eigenen und korrigiere den Gesamtbetrag.»
   Ohne GGL setzt die Organisation hier die Ess-Typen fuer andere (B4).
   Button: «Runde schliessen und weiter».
3. **Rechnung:**
   - Der Betrag wird live berechnet (`static/js/v2/billbro-settle.js`; rechnet wie
     `MoneyService`, die Rechenlogik bleibt unveraendert).
   - Auswahl «Vorschlag uebernehmen» oder «Eigenen Betrag eingeben».
   - Auswahl «Bezahlt von».
   - «Zurueck zur Anwesenheit» oeffnet die Runde wieder, die Rechnung bleibt
     gespeichert (B3).
4. **Pruefen:** kurze Uebersicht ohne Personenliste (A4), mit «aendern»-Links.
   Danach «Verbindlich abschliessen».
5. **Abschluss:** «Abrechnung korrigieren» unter «Weitere Aktionen».

Jeder Schritt hat ein benanntes «Zurueck» um genau einen Schritt (A3).

Umsetzungsideen:
- `billbro_phase` anpassen:
  - final → Abschluss;
  - Runde offen → Schritte 1 und 2;
  - Runde geschlossen mit Rechnung → Pruefen;
  - Runde geschlossen → Rechnung.
- Einen gewaehlten eigenen Gesamtbetrag bis zum Pruefen merken (Session) und dort
  finalisieren: `set_total` bzw. `accept_suggested_total`.
- Eigene Angaben ueber `compute` mit `return_to`.
- An- und Abwesenheit ueber `mark_absent` / `mark_present`.
- Ess-Typ fuer andere ohne GGL braucht eine neue Organisator-Route, analog
  `record_guess`, nur Ess-Typ.
- A2: «Angaben aendern» zeigt heute ein leeres Formular, weil `update_guess`
  Ess-Typ und Schaetzung loescht. Neu sollen die Werte vorausgefuellt bleiben.

### Abrechnung korrigieren

Entwurf: Abschnitt 12, `correction_page()`. Drei Schritte: Aendern → Pruefen →
Gespeichert. Alle bisherigen Angaben sind vorausgefuellt (A5).

Die Pflichtbestaetigung zu privaten Zahlungen (`private_unpaid_confirmed` /
`_note`) faellt weg. An ihre Stelle tritt ein Hinweissatz (Entscheid des Nutzers).
Das betrifft `BillBroCorrectionService.validate`, das Formular und
`tests/services/test_billbro_private_clarification.py`.

### Gestaltungsgrundsaetze

Behebt A6–A8. Muster: `/demo/design-system#grundsatz-cards`, Abschnitte 19–21,
Macros in `templates/demo/_grundsaetze.html`.

Der Nutzer hat entschieden:
- die Abschnitte 19–21 gelten,
- Tabellen auf dem Handy **randlos (Variante A)**,
- Seitenrand auf dem Handy **16 px auf allen Seiten** (heute 32 px:
  `.main-content` 16 plus `.container` 16).

Die neuen CSS-Klassen stehen am Ende von `static/css/v2/components.css` (Abschnitt
«UX-2 NACHBESSERUNG»):
- `.person-list`
- `.settle-total`
- `.flow`
- `.tabs--flat`
- `.data-table-wrap--bleed`
- `.disclosure-group`
- nur fuer die Demo: `.design-demo__frame--edge`

Das CSS-Bundle ist **noch nicht** neu gebaut. Auf Staging waeren die Entwuerfe
deshalb ungestylt.

Anwenden zuerst nur auf die Events-Seiten. Andere Bereiche folgen in eigenen Paketen.

## 3. Noch offen bis zum Release

- Den Ablauf, die Korrektur und die Grundsaetze bauen (siehe oben), mit Tests.
- Docs nachfuehren:
  - `docs/UI.md`: Registry fuer die neuen Klassen und Eintrag im Entscheidlog.
  - `docs/CONVENTIONS.md`.
  - `UX2_UEBERSICHT.md`.
  - README `docs/initiatives/ux-pakete/`.
  - Entwurfs- und Mustertexte von «Vorschlag» auf «entschieden» setzen.
- Cache-Buster nach `docs/UI.md`:
  - PWA 3.17.5 → naechste Patch-Version.
  - `build_css.py` und `fingerprint_assets.py` laufen lassen.
  - Hashes nachziehen in `_head_stylesheets.html`, `_head_deferred_scripts.html`,
    `sw.js` und `offline.html`.
  - Alte Hash-Dateien behalten. `prune_orphan_fingerprints.py` nie ausfuehren.
- Volle Testsuite laufen lassen. Push und Release macht die Leitstelle.

## 4. Eigenes Paket danach: BillBro mit Kostentraeger Verein (Budget)

Wunsch des Nutzers vom 15.12.: Manche Essen bezahlt der Verein aus einem Budgetposten,
zum Beispiel auf dem Ausflug, an der Vorstandssitzung oder an der GV. Dann spielt der
Ess-Typ keine Rolle, und alles geht auf ein Konto. Trotzdem kann ein Mitglied
auslegen, weil die Vereinskarte nicht da ist.

Drei Fragen sind zu trennen:
- Wer traegt die Kosten?
- Wer bezahlt im Restaurant?
- Gibt es GGL?

Das braucht zuerst ein Konzept mit allen Faellen, ohne Code. Es betrifft die
Buchhaltung und wohl die Datenbank. Ein Sessionvorschlag dafuer stand als Karte
bereit. Der 5-Schritte-Ablauf ist so gebaut, dass diese Option spaeter dazukommen kann.

## 5. Lokale Vorschau

Ein Skript mit In-Memory-SQLite, Testdaten und Auto-Login, Port 5055. Es liegt
**nicht** im Repo, weil es Auto-Login enthaelt: `preview_server.py` im Notizordner
der Session «UX-2 Events»
(`%APPDATA%\Claude\side-session-notes\local_c70d76bf-76a2-40b6-ad3f-41d11e4703a0\`).
Start: `python preview_server.py <worktree> 5055`.
