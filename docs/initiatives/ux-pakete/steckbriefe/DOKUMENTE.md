# UX-7 Dokumente: Seitensteckbrief

Stand: 24.12.2026. **Bestätigt 24.12.2026: D1–D11 wie empfohlen («Alle wie empfohlen»).**
**Musterseite 36 entschieden 24.12.2026: Nebenknopf nur als Symbol («B: nur Symbol»).
Umgesetzt 24.12.2026** (PWA 3.23.0, ohne Migration), Staging-Test offen.
Branch `claude/ux7-dokumente` (von master `2987893`, PWA 3.22.0). Form wie
[UX-4](UX4_UEBERSICHT.md): Kernaussagen, Rechte vorher/nachher, Seiten, Fragen
D1–D11 mit Empfehlung. Du antwortest nur dort, wo du anders entscheiden willst.

## Ausgangslage

- Der Verein arbeitet meist direkt im Google Drive. In Production ist das
  Dokumente-Modul eingeschaltet, aber die App kennt **keine einzige Datei**
  (0 Zeilen in `documents`, `document_policies`, `document_policy_changes`,
  `document_deletion_requests`, `drive_access_tasks`, Stand 24.12.2026).
  Jede Änderung in diesem Paket trifft also keine bestehenden Daten.
- Vereinsentscheid 12.12.2026: Alle aktiven Mitglieder sehen alle
  Vereinsdokumente. Der Code setzt das schon um: Ohne «Zuordnung» sieht jedes
  aktive Mitglied alles. Eine Zuordnung kann ein Element nur noch auf Vorstand
  oder Finanzen **einschränken**.
- Die App bildet heute einen kleinen Drive nach: Ordner ansehen, suchen,
  hochladen, umbenennen, verschieben, archivieren, wiederherstellen, endgültig
  löschen, Zuordnung setzen, Löschaufträge ansehen. Fast alle offenen Befunde
  (A-126, A-128–A-130, A-134–A-136) hängen an den Aktionen, die das Drive selbst
  besser kann.

## Kernaussagen

**Die App zeigt, sucht und öffnet; gepflegt wird im Drive.** Mitglieder finden
in der App die Ordner und Dateien des Vereins, suchen darin und öffnen eine
Datei mit einem Tippen im Drive. Hochladen bleibt (z.B. ein Foto vom Handy),
direkt in den Ordner, in dem man gerade ist. Umbenennen, Verschieben,
Archivieren, Wiederherstellen und Löschen macht man im Drive (D2).

**Kein Einschränkungswerkzeug mehr in der Oberfläche.** Die Seiten «Zuordnung»
und «Löschaufträge» verschwinden (D1). Datenbanktabellen und die Rechteprüfung
bleiben unverändert stehen, damit es keine Migration braucht.

**Gleiche Bausteine wie im Rest der App.** Seitenkopf mit einer Hauptaktion,
sichtbares Suchfeld, eine ruhige Liste (Ordner zuerst, dann Dateien), klare
Meldungen statt «Keine Treffer» bei einem Fehler, Rückweg eine Ebene hoch.

## Rechte vorher und nachher

Rollen: **Mitglied** = aktives Mitglied; **Pflege** = Freigabe «Vereinsdokumente
pflegen» (vergibt der Admin unter Zusätzliche Zugriffe); **Admin**.
Gäste werden überall zur Anmeldung geschickt (unverändert).

| Seite / Aktion | Vorher | Nachher (bei Empfehlung) |
|---|---|---|
| Dokumente, Ordner, Suche, Datei-Detail, Herunterladen | Mitglied, Pflege, Admin | **gleich** |
| Hochladen | Pflege, Admin (in jeden Ordner und in die Wurzel, über Ordnerwähler) | **gleich**, aber nur in den offenen Ordner (D3) |
| Umbenennen, Verschieben, Archivieren, Wiederherstellen | Pflege, Admin | **niemand in der App**, nur im Drive (D2) |
| Endgültig löschen (nur im Archiv) | Admin | **niemand in der App**, nur im Drive (D2) |
| Zuordnung setzen (`/docs/classify/…`), Löschaufträge (`/docs/admin/deletions`) | Admin | **entfällt**, Adresse leitet auf Dokumente (D1) |
| Ordnerwähler-Schnittstelle (`/docs/api/…`) | Mitglied, Pflege, Admin | **entfällt** (wird nur vom Ordnerwähler gebraucht) |
| Drive abgleichen | Admin | **gleich** |
| Einschränkung auf Vorstand/Finanzen | Admin konnte sie setzen (in Production nie gesetzt) | kann nicht mehr gesetzt werden; die Prüfung bleibt im Code |

Lesen wird für niemanden enger oder weiter. Wegfallen nur Schreibaktionen in
der App, die es im Drive weiter gibt. Rechte im Google Drive selbst ändern sich
nicht. Nachweis wie in UX-4/UX-5: Test `tests/routes/test_ux7_access_matrix.py`
mit Vorher- und Nachher-Tabelle über alle Adressen und Rollen.

## Seite 1: Dokumente (`/docs/`, Ebene 2, Liste)

Zweck: Einstieg in die Vereinsablage. Hauptfrage: «Wo finde ich …?»

| Heute | Empfehlung |
|---|---|
| Seitenkopf «Dokumente», Zurück zu Verein, Hauptaktion «Hochladen» (Pflege/Admin) | **bleibt**; Hauptaktion wird «Im Drive öffnen» (für alle), Hochladen nur noch in Ordnern (D3, D9) |
| Admin-Knöpfe «Root-Zuordnung» und «Loeschauftraege» über der Suche | **weg** (D1) |
| Suche in einer Klappe «Suchen» in einer Card | **sichtbares Suchfeld** als Filterleiste (nur Suche, keine Filter), ohne Card (D7) |
| Ordner als Kacheln, «n Einträge» nur für Admins | **eine Liste** wie überall (Ordner, Archiv zuletzt), Anzahl entfällt (D6) |
| «Keine Ordner unter der Drive-Wurzel» auch bei Ladefehler und bei zu kurzem Suchbegriff (A-132) | **getrennt:** Fehlermeldung mit «Erneut versuchen», leere Ablage, zu kurzer Begriff je eigener Satz |
| Suchtreffer mit Pfad und «Ordner öffnen» | **bleibt** als Listenzeile: Name öffnet im Drive, Pfad darunter, rechts Knopf zum Ordner (D5) |
| «Weitere Aktionen: Drive abgleichen» (Admin) | **bleibt** (D11) |

## Seite 2: Ordner (`/docs/folder/<id>`, Ebene 2, Liste)

| Heute | Empfehlung |
|---|---|
| Titel = Ordnername, Statuszeile = Pfad «Dokumente › …» | **bleibt** |
| Zurück immer «Zurück zu Dokumente» | **eine Ebene hoch:** «Zurück zu <Elternordner>», oberste Ordner «Zurück zu Dokumente» (D8) |
| Seitenkopf: «Hochladen», «In Drive öffnen», Admin «Zuordnung» | «Hochladen» (Pflege/Admin) als Hauptaktion, «Im Drive öffnen» daneben; ohne Hochladerecht ist «Im Drive öffnen» die Hauptaktion; «Zuordnung» weg (D1, D9) |
| Suche «in diesem Ordnerbaum» in einer Klappe | sichtbares Suchfeld «In diesem Ordner suchen» (sucht auch in Unterordnern) (D7) |
| Unterordner als Kacheln, darunter «Dateien» als eigene Liste | **eine Liste**: Unterordner zuerst, dann Dateien (D6) |
| Dateizeile: Name öffnet im Drive, «Hochgeladen von · vor 3 Tagen», Menü ⋮ mit Öffnen, Herunterladen, Umbenennen, Verschieben, Archivieren/Wiederherstellen, Details; Admin-Knopf «Zuordnung» je Zeile | Name öffnet im Drive; Zeile 2 «Spirit-Animal Rufname · vor 3 Tagen» (bzw. «im Drive abgelegt»); rechts nur noch ein Knopf «Details» für Dateien, die die App kennt; Menü und «Zuordnung» weg (D2, D5) |
| «Keine Dateien in diesem Ordner.» | ein Satz «Dieser Ordner ist leer.», wenn weder Ordner noch Dateien da sind |
| Ladefehler: Weiterleitung auf Dokumente mit roter Meldung | **bleibt** (die Seite hat ohne Inhalt nichts zu zeigen) |

## Seite 3: Datei (`/docs/file/<id>`, Ebene 3, Detail)

Gibt es nur für Dateien, die die App kennt (in der App hochgeladen oder durch
«Drive abgleichen» übernommen).

| Heute | Empfehlung |
|---|---|
| Titel = Dateiname, Pfad als Statuszeile, «Zurück zum Ordner» | Titel und Pfad bleiben; Rückweg «Zurück zu <Ordnername>» (D8) |
| Knopfreihe: In Drive öffnen, Herunterladen, Zuordnung, Umbenennen, Verschieben, Archivieren/Wiederherstellen, Endgültig löschen | Hauptaktion **«Im Drive öffnen»**, daneben «Herunterladen»; alles andere weg (D1, D2, D10) |
| Card mit «Dateiname (Drive)», «Hochgeladen von», «Hochgeladen am», «Event: Event-Detail öffnen» | Werteliste: Ordner, Hochgeladen von, Hochgeladen am, Event (mit Eventname statt «Event-Detail öffnen», nur wenn vorhanden). «Dateiname» entfällt (steht im Titel) |
| Card «Aktivität» (letzte 10 Einträge) | zugeklappt unten als «Verlauf (n)» (Konzept 2.6) |
| Warnung «Drive-Status konnte gerade nicht abgeglichen werden. Anzeige basiert auf der App-Datenbank.» | Alltagssprache: «Der Stand im Drive liess sich gerade nicht prüfen. Du siehst den zuletzt bekannten Stand.» |
| Dialog «Endgültig löschen» mit Dateiname abtippen und Aufbewahrungsbegründung | **weg** (D2) |

## Seite 4: Hochladen (neu `/docs/upload?folder=<id>`, Ebene 4, Formular)

Heute ein Fenster über der Seite mit Ziehfläche, Dateiname, Ordnerwähler und
Event-Auswahl. Fehlt die Datei, springt die Seite zurück und alle Eingaben sind
weg (A-127).

| Heute | Empfehlung |
|---|---|
| Fenster (Dialog) | **eigene Seite** wie alle Formulare (Konzept 2.7), «Zurück zu <Ordner>», Knöpfe «Hochladen» und «Abbrechen» (D3) |
| Ziel per Ordnerwähler | Ziel = der Ordner, aus dem man kommt, als fester Text «Ordner: Dokumente › Protokolle» (D3) |
| Datei (Pflicht), Dateiname (Pflicht, wird aus der Datei vorgeschlagen) | Datei (Pflicht), Dateiname **optional** («leer lassen = Name der Datei») |
| Hinweis Grösse/Typen | bleibt als Hilfetext unter dem Dateifeld |
| Event (optional) | **weg** (D4) |
| Fehler: Weiterleitung, Eingaben weg | Fehler am Feld, Fehlerzusammenfassung oben, Dateiname bleibt stehen; nur die Datei muss man neu wählen (das verlangt der Browser) |

## Seite 5 und 6: Zuordnung, Löschaufträge (Altlast)

`/docs/classify/<drive_id>` (Lesergruppe, Pflegebereich, Begründung, Verlauf)
und `/docs/admin/deletions` (Liste der Löschaufträge) – beide nur Admin, in
Production nie benutzt. **Empfehlung: entfallen** (D1); die Adressen leiten auf
Dokumente weiter.

## Fragen mit Empfehlung

| # | Frage | Empfehlung |
|---|---|---|
| D1 | **Einschränkungswerkzeug** (Seiten «Zuordnung» und «Löschaufträge»): **A** bleibt wie heute, **B** vereinfacht (nur noch «Ordner nur für Vorstand» ein/aus), **C** verschwindet aus der Oberfläche. | **C.** Der Verein will, dass alle alles sehen; in Production gibt es keine einzige Zuordnung. Tabellen und Rechteprüfung bleiben stehen (keine Migration); sie aufzuräumen wäre später ein eigener kleiner Schritt mit Migration. Wer etwas nur für den Vorstand ablegen will, nimmt dafür ein eigenes Drive ausserhalb des Vereins-Drive, denn die App zeigt allen alles im Vereins-Drive. |
| D2 | **Dateiaktionen in der App** (Umbenennen, Verschieben, Archivieren, Wiederherstellen, Endgültig löschen): **A** bleiben und werden repariert (sieben Befunde: Ordnerwähler, Dialoge ohne Dateiname, Wiederherstellen ins Archiv, veralteter Ordner), **B** nur noch im Drive. | **B.** Das Drive kann das alles besser (mit Papierkorb und Versionen). Betroffen sind nur Admins und wer «Vereinsdokumente pflegen» hat; im Drive selbst ändert sich nichts. Fünf Befunde erledigen sich mit dem Wegfall. |
| D3 | **Hochladen** bleibt für Pflege und Admin, als eigene Seite, immer in den Ordner, in dem man ist (kein Ordnerwähler mehr). Auf «Dokumente» selbst lädt man nichts hoch, Dateien gehören in einen Ordner. | Ja |
| D4 | **Event-Auswahl beim Hochladen** weglassen? Die Zuordnung wird nirgends angezeigt ausser in der Dateiangabe. Bestehende Zuordnungen (keine) würden weiter gelten. | Ja, weglassen (erledigt A-092) |
| D5 | **Antippen einer Datei:** **A** öffnet die Datei im Drive (wie heute); rechts in der Zeile ein kleiner Knopf «Details» (Herunterladen, Angaben, Verlauf), nur bei Dateien, die die App kennt. **B** öffnet die Detailseite der App, dort «Im Drive öffnen». | **A.** Mitglieder wollen die Datei sehen, und die meisten Dateien liegen ohne App-Seite direkt im Drive. Der Knopf rechts ist eine kleine neue Variante der Listenzeile und kommt zuerst auf die Musterseite (Abschnitt 36), bevor die Seiten ihn nutzen. |
| D6 | **Ordner als Liste** statt Kacheln, Ordner und Dateien in einer Liste (Ordner zuerst, Archiv zuletzt); die Anzahl Einträge (heute nur Admins) entfällt. | Ja |
| D7 | **Suche** als sichtbares Suchfeld statt Klappe; klare Meldungen für «mindestens 2 Zeichen», «Suche hat nicht geklappt, erneut versuchen», «keine Treffer» (A-132). Ab 50 Treffern der Satz «Es gibt mehr Treffer. Fasse die Suche genauer.» statt stillschweigend abzuschneiden (A-131). | Ja |
| D8 | **Rückweg eine Ebene hoch:** Ordner → Elternordner, Datei → ihr Ordner, Hochladen → der Ordner. | Ja |
| D9 | **Seitenkopf:** Dokumente mit Hauptaktion «Im Drive öffnen»; Ordner mit «Hochladen» (Pflege/Admin) und «Im Drive öffnen». «Im Drive öffnen» klappt nur für Mitglieder, die im Vereins-Drive aufgenommen sind; das ist heute schon so. | Ja |
| D10 | **Datei-Detail** mit «Im Drive öffnen» und «Herunterladen», Werteliste, «Verlauf» zugeklappt unten. | Ja |
| D11 | **«Drive abgleichen»** bleibt für Admins unter «Weitere Aktionen» auf Dokumente. Es übernimmt direkt im Drive abgelegte Dateien in die App, damit sie «Details» und «Herunterladen» bekommen. | Ja |

## Befunde

| Befund | Kurz | Erledigung (bei Empfehlung) |
|---|---|---|
| A-091 | Drive-Fehler (z.B. fehlende Rechte) kommen als Absturz statt als Meldung an | **umsetzen** für alle verbleibenden Wege (Liste, Suche, Detail, Herunterladen, Hochladen, Abgleich): kontrollierte Meldung, kein Erfolg nach Teilfehler |
| A-092 | Ungültige Eventzuordnung erst nach dem Hochladen erkannt | **entfällt** mit D4 (Prüfung vor dem Hochladen ist ohnehin schon da) |
| A-126 | Ordnerwähler ohne zugänglichen Zustand | **entfällt** mit D3 (kein Ordnerwähler) |
| A-127 | Hochladen ohne Datei verliert Eingaben | **umsetzen** mit der Formularseite (D3) |
| A-128 | Ladefehler im Ordnerwähler unsichtbar | **entfällt** mit D3 |
| A-129 | Unterordner falsch einsortiert im Ordnerwähler | **entfällt** mit D3 |
| A-130 | Doppelte Anfragen im Ordnerwähler | **entfällt** mit D3 |
| A-131 | Ordnersuche schneidet vor dem Filtern ab | **umsetzen** (D7), dabei gleiche Ordnerpfade nur einmal abfragen (deckt A-133 mit ab) |
| A-132 | Suche vermischt Fehler, zu kurzen Begriff und leere Treffer | **umsetzen** (D7) |
| A-134 | Dialoge nennen die betroffene Datei nicht | **entfällt** mit D2 |
| A-135 | Wiederherstellen ins Archiv möglich | **entfällt** mit D2 |
| A-136 | Verschieben ins schon erreichte Ziel lässt alten Ordner stehen | **entfällt** mit D2 |
| A-093 | Wiederhergestellte Datei verliert Uploader | nicht Teil von UX-7 (U2, Abgleich); bleibt offen |

Ohne Frage umgesetzt (Regel, Fehler oder Barriere): sichtbare Schreibweisen
(«Loeschauftraege», «Root-Zuordnung», «Begruendung», «Extension»), technische
Wörter («Root», «Shared Drive», «App-Datenbank») in Alltagssprache.

## Bausteine

| Baustein | Stand | Einsatz |
|---|---|---|
| Seitenkopf mit Statuszeile und Hauptaktion | entschieden 13.12. | alle Seiten |
| Filterleiste `.filter-bar` (hier nur das Suchfeld) | entschieden 13.12. | Dokumente, Ordner |
| Listenzeile `.item-list` | entschieden 13.12. | Ordner, Dateien, Suchtreffer |
| **Listenzeile mit Nebenknopf** (Hauptlink + kleiner Knopf rechts) | **entschieden 24.12., Musterseite 36, nur Symbol** | Dateien (Info-Symbol «Details zu …»), Suchtreffer (Ordner-Symbol «Ordner von …») |
| Leerzustand `.empty-state`, Meldung `.alert` | im Einsatz | Leer und Fehler getrennt |
| Werteliste `.summary-list`, Aufklapper `.disclosure-group`, «Weitere Aktionen» | entschieden | Detail, Dokumente |
| Formularseite mit Fehlerzusammenfassung | entschieden 13.12. | Hochladen |

Entfernt (CSS und `docs/UI.md`): alle `.docs-*`-Klassen, also Kacheln
`.docs-folder-tile`, Menü `.docs-file-row*`, `.docs-folder-picker*`,
`.docs-upload-modal*`, `.docs-action-modal*`, `.docs-browser*`, `.docs-detail*`,
samt den drei Skripten `docs-folder-picker.js`, `docs-quick-actions.js`,
`docs-upload-modal.js` und den Vorlagen `classify.html`, `deletions.html`,
`_upload_modal.html`, `_folder_picker_modal.html`, `_drive_quick_modals.html`.

## Was bleibt unangetastet

- Datenbank: keine Migration. Die Tabellen `document_policies`,
  `document_policy_changes`, `document_deletion_requests` bleiben leer stehen.
- Die Drive-Dienstfunktionen für Umbenennen, Verschieben usw. bleiben im Code
  (ohne Knopf), bis sie mit den Tabellen in einem späteren Schritt aufgeräumt
  werden. Die Rechteprüfung `DocumentPermissionService` bleibt unverändert.
- Belege der Buchhaltung, Merch-Belege und Reisedokumente nutzen eigene Wege und
  sind nicht betroffen.

## Nächste Schritte

1. ~~Durchsicht durch den Nutzer (D1–D11).~~ Erledigt 24.12.2026, alle wie empfohlen.
2. ~~Musterseite Abschnitt 36 «Listenzeile mit Nebenknopf», Entscheid.~~ Erledigt 24.12.2026, B: nur Symbol.
3. ~~Umsetzung, Rechte-Test vorher/nachher, Handy und Computer, hell und dunkel.~~ Erledigt 24.12.2026.
4. Übergabe an die Leitstelle (Staging, Release).

## Umsetzung (24.12.2026)

- Suche (A-131, A-133): `DriveStorageService.search_files` filtert pro API-Seite
  auf den Ordner, zählt nur passende Treffer (höchstens 50, höchstens 10 Seiten)
  und fragt jeden Ordnerpfad je Suche nur einmal ab. Reicht das nicht, zeigt die
  Seite «Es gibt mehr Treffer. Fasse die Suche genauer.»
- Zustände (A-132): `DocumentBrowserService.search` liefert `idle`, `too_short`,
  `error`, `empty` oder `hits`; Fehler werden geloggt und als Meldung mit
  «Erneut versuchen» gezeigt, nie als leere Liste.
- Fehlervertrag (A-091): `drive_errors()` übersetzt Fehler der Google-API und
  des Netzes in `DriveError`; jede Dokumentseite zeigt dann eine Meldung statt
  eines Absturzes (Liste, Ordner, Datei, Herunterladen, Hochladen, Abgleich).
- Hochladen (A-127): bei Fehlern bleibt der Dateiname stehen und der Fehler
  steht am Feld oder oben; die Datei muss neu gewählt werden (Browser).
- Ohne App-Eintrag steht in der Liste «im Drive abgelegt» statt «extern via Drive».
- Rechte: `tests/routes/test_ux7_access_matrix.py`, Vorher und Nachher.
