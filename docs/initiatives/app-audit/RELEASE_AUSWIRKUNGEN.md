# Was der Release fuer die Mitglieder bedeutet

Stand 12.12.2026. Kurzfassung fuer den Entscheid ueber den Release der Kette
`codex/app-audit-implementation-plan` (110 Commits seit dem 06.09.2026). Belege
stehen in den verlinkten Paketnachweisen; technische Pruefung in
[RELEASE_VORBEREITUNG.md](RELEASE_VORBEREITUNG.md).

## Was alle Mitglieder einmalig merken

| Auswirkung | Warum | Quelle |
|---|---|---|
| ~~Alle muessen sich nach dem Release neu anmelden.~~ **Geaendert 12.12.2026:** Bestehende Anmeldungen bleiben gueltig und werden still uebernommen. Neu anmelden muss nur, wer danach Passwort/2FA aendert oder zurueckgesetzt bekommt. | Sitzungen tragen neu eine Zugangsversion; alte Sitzungen werden akzeptiert, solange das Konto noch nie rotiert wurde. | [U1v](U1V_SITZUNGS_GERAETEWIDERRUF.md) |
| **Wer 2FA nutzt, muss den Code einmal neu eingeben.** "Dieses Geraet merken" gilt neu 30 Tage statt unbegrenzt. | Alte, unbegrenzte Geraetefreigaben werden verworfen. | U1v |
| **Vor dem Release verschickte Links funktionieren nicht mehr**: Passwort-vergessen, 2FA-Reset und noch nicht angenommene Einladungen. Anzeige "Link ungueltig"; neuen Link anfordern bzw. Einladung neu senden. | Links sind neu an die E-Mail-Adresse gebunden; alte Links haben diese Bindung nicht. | [U1-R05](U1_R05_LINKRESTVERTRAG.md), [U1y](U1Y_ONBOARDING_ZUSTELLUNG.md) |
| App aktualisiert sich automatisch (neuer Service Worker), evtl. einmal neu laden. | Private Seiten werden nicht mehr im Geraete-Cache gespeichert. | [U1z](U1Z_CACHE_NUTZERTRENNUNG.md) |

Unveraendert: Passwoerter, 2FA-Apps, Kalender-Abos (iCal-Link), Push-Abos,
Mitgliederdaten. Backup-Codes funktionieren neu ueberhaupt erst korrekt.

## Was im Alltag spuerbar anders ist

- **Dokumente:** Bestehende Drive-Dateien und -Ordner sind fuer Mitglieder in der
  App **zuerst unsichtbar**, bis der Admin jede Datei bzw. jeden Ordner einzeln
  einer Lesergruppe (Verein / Vorstand / Finanzen) zuordnet, mit Begruendung. Es
  gibt keine Vererbung vom Ordner auf Dateien und keine Sammelzuordnung. Direkter
  Zugriff ueber Google Drive bleibt unveraendert. Regel am 18.10.2026 bestaetigt.
  [U1-R04c](U1_R04C_DOKUMENTRECHTE.md)
- **Private Zahlungen:** Der bisherige Knopf "privat bezahlt bestaetigen" ist weg.
  Stattdessen persoenliche Betragserinnerungen (aus-/einblendbar) auf Dashboard
  und Event. Die App behauptet nicht mehr, private Zahlungen zu kennen.
  [U3-01](U3_01_PRIVATE_ERINNERUNG.md)
- **Sicherheitsaktionen** (eigenes Passwort aendern, 2FA ein-/ausschalten) fragen
  im selben Formular nochmals das aktuelle Passwort ab. [U1w](U1W_AKTIONSBESTAETIGUNG.md)

## Was nur bestimmte Rollen betrifft

- **Organisatoren:** Nach dem BillBro-Abschluss sind direkte Aenderungen an
  Teilnahme, Ess-Typ, Betraegen oder Zahlweg gesperrt. Stattdessen ein
  **Korrekturweg** mit Begruendung, Vorher/Nachher-Vorschau und Bestaetigung.
  Ist schon bezahlt, bereitet die Organisation nur vor und die Finanzrolle
  bestaetigt. Anwesenheit wird getrennt von der urspruenglichen Zusage erfasst.
  [U2-17](U2_17B_BILLBRO_KORREKTUR.md)
- **Finanzen / Revision:** Bankimport ohne Doppelbuchungen, Sammelzahlungen auf
  mehrere Forderungen aufteilbar und ruecknehmbar, Ueberzahlung (3620) und
  tatsaechliche Rueckzahlung (6710) getrennt, versionierte Revision, eingefrorene
  Jahreszahlen. Lesen und Bearbeiten der Finanzen sind getrennte Rechte.
- **Admin:** Rollen-, Funktions- und Aktivitaetsaenderungen, Passwort-/2FA-Reset
  fuer andere und Mitgliederanlage verlangen das eigene Passwort. Gezielte
  Bereichsfreigaben (z.B. Reisekommissar sieht Passdaten nach Bestaetigung,
  Merch fuer Marketing). Der letzte aktive Admin kann nicht entfernt werden.

## Was unsichtbar bleibt

Rappengenaue Betraege (Anteile ergeben exakt die Rechnung), atomare Speicherung
(keine Teilbuchungen bei Fehlern), Merch-Preise und -Varianten bleiben stabil,
GGL mit halben Punkten und gleichen Raengen, keine Geheimnisse mehr in Logs.

## Entscheide vor dem Release

1. **Dokumente:** erledigt 12.12.2026, nicht zugeordnet = fuer alle aktiven
   Mitglieder sichtbar. Keine Zuordnung vor dem Release noetig (Drive-Funktion ist
   live ohnehin ausgeschaltet).
2. **Mitglieder informieren:** kurze Nachricht "Wer 2FA mit 'Geraet merken'
   nutzt, muss den Code einmal neu eingeben; alte Passwort-Links neu anfordern".
3. **Zeitpunkt:** nicht an einem Event-Abend (BillBro), und wenn keine Einladung
   oder Passwort-Ruecksetzung offen ist (sonst neu senden).
4. **Kein schneller Rueckweg:** Ein Zuruecksetzen auf die alte Version zwingt alle
   erneut zur Anmeldung und ist nicht sauber getestet. Darum Backup vorher und
   im Zweifel vorwaerts korrigieren statt zurueckrollen.

## Nutzerrueckmeldung 12.12.2026

- **Dokumente:** Die App wird fuer Dokumente noch nicht genutzt; alle Mitglieder
  haben in Google Drive Zugriff auf alles, und das soll so bleiben. Die Regel
  "Altbestand nur Systemadmin, Einzelzuordnung durch Admin" (18.10.2026) entspricht
  **nicht** dem Nutzerwunsch und ist zu ersetzen: aktive Mitglieder sehen alle
  Vereinsdokumente ohne Einzelfreigabe. **Umgesetzt 12.12.2026** (lokal,
  `DocumentPermissionService`; Belegrechte und Eventsichtbarkeit unveraendert).
- **Alte Links:** unkritisch, wurden bisher nicht gebraucht.
- **Erzwungene Neuanmeldung:** unerwuenscht. Vorschlag: Altsitzungen ohne
  Versionsanteil einmalig akzeptieren, solange `auth_generation` noch `0` ist
  (entspricht dem heutigen Live-Verhalten), sonst Hinweis-Popup. **Umgesetzt
  12.12.2026** ohne Popup (`AuthenticationService.load_user`, Tests
  `tests/routes/test_legacy_session_adoption.py`). 2FA-"Geraet merken" wird
  weiterhin einmalig verworfen (neu 30 Tage statt unbegrenzt).
- **Login:** "Angemeldet bleiben" liegt unter den Feldern; mit Autofill wird
  angemeldet, bevor man es ankreuzen kann. Auf der Kette **nicht** geaendert
  (`templates/auth/login.html` identisch mit master).
- **Vor jedem Release zuerst selbst testen**, ob die Aenderungen dem Wunsch
  entsprechen.
