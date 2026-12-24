# UX-Gesamtkonzept Gourmen-App

Stand: 12.12.2026. **Status: vom Nutzer am 12.12.2026 abgenommen** (Grobkonzept;
Details je Seite folgen pro UX-Paket).

Dieses Dokument beschreibt, wie die App als Ganzes funktionieren soll: wo man
etwas findet, wo man etwas bearbeitet und speichert, welche Rückmeldung man
bekommt und wie Tabellen und Diagramme aussehen. Die Bereiche dürfen sich im
Inhalt unterscheiden. Das Grundmuster bleibt aber überall gleich, damit man sich
überall sofort zurechtfindet.

**Für wen:** Maintainer und jeden Agenten, der Seiten umbaut. Vor jeder sichtbaren
Änderung zuerst hier nachsehen, danach in `docs/UI.md` (Bausteine, CSS-Klassen,
Cache-Buster).

**Woher es kommt:** Fast nichts ist neu erfunden. Die Einzelmuster wurden im
Oktober 2026 im App-Audit bereits bestätigt, liegen aber verstreut in
`docs/initiatives/app-audit/` (vor allem `FORMULARE_ENTWURF.md`,
`LISTEN_CHARTS_ENTWURF.md`, `INLINE_WARTESCHLANGE_ENTWURF.md`,
`OBERFLAECHENENTWUERFE.md`, `BILLBRO_INTERAKTION.md`,
`SEITENGELTUNG_GESAMTVORLAGE.md`). Dieses Dokument fasst sie zu einem Ganzen
zusammen. Bei Widerspruch gilt dieses Dokument; die Entwürfe bleiben Hintergrund
für Details. Fachregeln (F3–F6 Geldflüsse, offene F7 Merch und F8 Bewertungen/GGL)
werden hier nicht geändert.

---

## 1. Ebenenmodell

Jede Seite der App gehört zu genau **einer Ebene**. Daraus folgen Rückweg,
markierter Bereich und Aufbau.

| Ebene | Was sie ist | Beispiele | Rückweg |
|---|---|---|---|
| **Rahmen** | Immer sichtbar: Kopfzeile (Logo, Hell/Dunkel, Kontomenü) und Hauptnavigation mit vier Bereichen (unten auf Handy/Tablet, links ab 1024 px). | Dashboard · Events · GGL · Verein; Kontomenü: Profil, Sicherheit, Einstellungen, Abmelden | – |
| **Ebene 1 – Bereich** | Startseite eines Bereichs, direkt über die Hauptnavigation oder das Kontomenü erreichbar. | Dashboard, Events, GGL, Verein; Profil, Sicherheit, Einstellungen | Kein Zurück-Link |
| **Ebene 2 – Arbeitsbereich** | Ein Themenbereich unterhalb eines Hubs, mit eigener Liste oder eigenen Tabs. Gibt es nur dort, wo ein Bereich mehrere Themen bündelt (vor allem Verein). | Mitglieder, Buchhaltung, Merch-Shop, Meine Belege, Dokumente, Jahresplanung | «Zurück zu Verein» bzw. zum Bereich |
| **Ebene 3 – Detail** | Genau ein Objekt mit Status, Infos und den Aktionen für dieses Objekt. | Event, Mitglied, Buchung, Bestellung, Artikel | «Zurück zu …» der Liste, aus der man kam (mit Filter und Position) |
| **Ebene 4 – Aufgabe** | Eine abgeschlossene Tätigkeit: Formular, Assistent oder Warteschlange. Endet immer mit Speichern/Abschliessen oder Abbrechen. | Event bearbeiten, BillBro, Korrektur, Bereinigung, Bankimport prüfen | «Zum Event», «Zur Buchhaltung» usw. (das Objekt bzw. der Arbeitsbereich) |

**Grundsätze**

- **Zurück führt immer genau eine Ebene nach oben**, als `.page-back`-Link oben
  links, mit dem Namen des Ziels («Zurück zu Events», «Zum Event»). Keine
  Breadcrumbs. Formulierung einheitlich: «Zurück zu <Bereich>» bzw. «Zum/Zur <Objekt>».
- **In der Hauptnavigation ist immer der Bereich markiert, zu dem die Seite
  gehört**, auch auf Ebene 2–4 (z.B. Buchhaltung und Dokumente → Verein).
- **Kontoseiten** (Profil, Sicherheit, Einstellungen) gehören zum Kontomenü, nicht
  zu einem Bereich: In der Hauptnavigation ist nichts markiert, es gibt keinen
  Zurück-Link. Ihre Unterseiten (Passwort ändern, 2FA einrichten) führen zur
  jeweiligen Kontoseite zurück.
- **Nur eine Hub-Ebene.** Ein Hub führt nie auf einen weiteren Hub.
- Öffentliche Seiten (Startseite, Über uns, Hitlist) und Anmeldeseiten haben ihr
  eigenes, bereits bestätigtes Muster und liegen ausserhalb dieses Modells.

### 1.1 Seitenkarte (Ist-Stand und Zielzuordnung)

«Abweichung» nennt, was heute nicht zum Modell passt (Details in Abschnitt 7).

**Dashboard**

| Seite | Adresse | Ebene | Seitentyp | Abweichung |
|---|---|---|---|---|
| Dashboard | `/dashboard/` | 1 | Startseite | Hero heute nur für die Vereinsreise |

**Events**

| Seite | Adresse | Ebene | Seitentyp | Abweichung |
|---|---|---|---|---|
| Events (Heute / Kommend / Archiv / Statistik) | `/events/` | 1 | Liste mit Hero | «Filter & Erfassen» mischt Neu-Knopf und Filter; 4 Tabs, auf dem Handy abgeschnitten; Tab «Heute» statt Hero |
| Event-Statistik | `/events/stats`, Tab | 1 | Auswertung (Tab) | Chart-Vollbild ohne Tastaturführung |
| Jahresplanung | `/events/year-planning` | 2 | Liste (Vergleichstabelle, direkt bearbeiten) | – |
| Event | `/events/<id>` (Infos / BillBro / Bewertungen) | 3 | Detail | «Bearbeiten» als Klappe statt Knopf; Tabs auf dem Handy abgeschnitten |
| Event erfassen | `/admin/events/new` | 4 | Formular | Liegt unter `/admin`, fast doppeltes Template zu Bearbeiten |
| Event bearbeiten | `/events/<id>/edit` | 4 | Formular | – |
| BillBro | Tab im Event, `/billbro/<id>/…` | 4 | Assistent | – (Muster bestätigt) |
| BillBro-Korrektur, Entwürfe, Saldi | `/billbro/<id>/correction…` | 4 | Assistent | – |
| Bereinigung | `/events/cleanup` | 4 | Warteschlange | springt nach Zusage teils zum falschen Event |
| Vereinsreise Hamburg | `/events/hamburg2026` | 2 | Sonderseite | zeitlich begrenzt, nach Reise archivieren |

**GGL**

| Seite | Adresse | Ebene | Seitentyp | Abweichung |
|---|---|---|---|---|
| GGL (Performance / Tabelle / Rennen) | `/ggl/`, `/ggl/season/<id>` | 1 | Auswertung | Saisonwahl in Klappe; dritter Tab auf dem Handy abgeschnitten |

**Verein**

| Seite | Adresse | Ebene | Seitentyp | Abweichung |
|---|---|---|---|---|
| Verein | `/member/` | 1 | Hub | umgesetzt UX-4: «Für mich» und «Verwaltung», Status rechts in der Zeile |
| Admin-Bereich | `/admin/` | (2) | zweiter Hub | **entfallen** (UX-4): leitet auf Verein; Drive-Aufgaben beim Mitglied, Kennzahlen weg bzw. in den Bereichen |
| Mitglieder | `/admin/members` | 2 | Liste | umgesetzt UX-4: ohne Knöpfe pro Zeile, Ausgetretene im Aufklapper |
| Mitglied | `/admin/members/<id>` | 3 | Detail | neu UX-4: bündelt Angaben, Zugang und Sicherheit, Vereins-Drive, Weitere Aktionen; ersetzt die Sicherheitsübersicht |
| Mitglied anlegen / bearbeiten | `/admin/members/new`, `…/edit` | 4 | Formular | – |
| Sensible Daten, Reisedokumente, Zugriffe, Einladung, Wiederherstellungslinks, Reset Passwort/2FA | `/admin/members/<id>/…` | 4 | Formular | seit UX-4 vom Mitglied aus, Rückweg «Zum Mitglied» |
| Buchhaltung | `/accounting/` | 2 | Arbeitsbereich | ~~9 Tabs~~ **erledigt UX-5**: 4 Tabs Buchen, Journal, Planen, Abschluss |
| Buchung | `/accounting/booking/<id>` | 3 | Detail | – |
| Buchung erfassen, Beleg einreichen, Konto bearbeiten | `/accounting/booking/new`, `/receipt/upload`, `/accounts/<id>` | 4 | Formular | Beleg-Upload endet für Mitglieder auf gesperrter Seite |
| Bankimport prüfen, Zahlungszuordnung | `/accounting/import/review`, `…/tx/<id>` | 4 | Warteschlange | ~~fixierte Dateispalte verdeckt Inhalt auf dem Handy~~ **erledigt UX-5** (eine Bewegung im Fokus, Meine Belege als Zeilen) |
| Revision | `/accounting/revision/<id>` | 3 | Detail | – |
| Kontenplan | `/accounting/accounts` (+ `/new`, `/<id>/edit`) | 3 | Liste | **UX-5**: eigene Seite; `/accounting/stats` leitet auf Planen, Altvorlagen entfernt |
| Meine Belege | `/member/receipts` | 2 | Liste | – |
| Merch-Shop (Shop / Meine Bestellungen) | `/member/merch` | 2 | Liste mit Tabs | Zielversion v2 liegt auf Branch `phase/10-merch-wip` |
| Bestellung | `/member/merch/order…` | 4 | Formular | leere Bestellung möglich; Doppel-Absenden |
| Merch-Verwaltung | `/admin/merch` | 2 | Arbeitsbereich | Gruppierung verändert Statusfilter |
| Artikel, Bestellung (Verwaltung) | `/admin/merch/articles/<id>`, `/orders/<id>` | 3 | Detail | – |
| Artikel erfassen/bearbeiten | `/admin/merch/articles/…` | 4 | Formular | – |
| Dokumente, Ordner | `/docs/`, `/docs/folder/<id>` | 2 | Liste (Baum) | UX-7: zeigen, suchen, öffnen; gepflegt wird im Drive |
| Dokument | `/docs/file/<id>` | 3 | Detail | nur für Dateien, die die App kennt |
| Hochladen | `/docs/upload?folder=<id>` | 4 | Formular | UX-7: in den offenen Ordner, Pflege und Admin |
| ~~Klassifizieren, Löschungen~~ | `/docs/classify/…`, `/docs/admin/deletions` | – | entfernt UX-7 | leiten auf Dokumente (Dokumente für alle offen) |

**Konto (Kontomenü)**

| Seite | Adresse | Ebene | Seitentyp | Abweichung |
|---|---|---|---|---|
| Profil (Profildaten / Sensible Daten) | `/member/profile` | 1 | Formular mit Tabs | – (Rückweg/Markierung in UX-1a korrigiert) |
| Sicherheit | `/member/security` | 1 | Hub (Statusgruppen) | – (UX-1a) |
| Einstellungen (Kalender, Push, App) | `/member/technical` | 1 | Hub (Statusgruppen) | Technik-Status teils unsichtbar |
| Passwort ändern, 2FA einrichten/ausschalten, Backup-Codes | `/auth/…` | 4 | Formular/Assistent | – (UX-1a: Zurück, Abbrechen und Weiterleitung führen zu Sicherheit) |

**Ausserhalb des Modells:** Anmeldung, Passwort vergessen, 2FA, Aktivierung
(`/auth/…`), Fehlerseiten 403/404/500, Offline-Seite, öffentliche Seiten.
Tote Route ohne Template: `/stats/` (U6).

---

## 2. Seitentypen

Acht Seitentypen decken die ganze App ab. Jeder hat einen festen Aufbau von
oben nach unten. Die Handy-Skizzen dazu liegen in der Unterhaltung vom 12.12.2026;
hier die verbindliche Beschreibung.

**Gemeinsamer Seitenkopf (alle Typen):** Zurück-Link (ausser Ebene 1) → Titel
(`h1`, ohne Untertitel) → bei Bedarf eine Statuszeile (z.B. «Zugesagt · BillBro
offen», «Geschäftsjahr 2026 · offen») → Hauptaktion als sichtbarer Knopf.
Hauptaktion auf dem Handy volle Breite unter dem Titel, auf dem Desktop rechts
neben dem Titel (bestätigt 13.12.2026). Technisch immer über das Makro
`partials/_page_header.html` (UX-1b-3, alle Seiten).

### 2.1 Startseite (nur Dashboard)

Persönlich: Was steht für mich an? Reihenfolge bestätigt (10/2026):
1. **Hero**, falls heute oder jetzt etwas ansteht (siehe 2.3).
2. **Zu erledigen:** nur eigene, wirklich fällige Aufgaben mit direktem Ziel
   (Zu-/Absage, offener Beitrag, Bereinigung, Bewertung). Ohne Aufgaben
   «Alles erledigt».
3. **Zur Info:** kleine Kacheln (nächstes Event, letzter Anteil, GGL-Rang, Merch).
4. **Erkunden**-Links (Merch, Statistik). Private Betragserinnerungen gibt es
   seit 18.12.2026 nicht mehr; der letzte eigene Anteil steht unter «Zur Info».

### 2.2 Hub (Verein, Konto-Seiten Sicherheit/Einstellungen)

Gruppierte Liste von Einstiegen, keine Kennzahlen-Dashboards. Jede Zeile: Icon,
Titel, eine Zeile Beschreibung oder Status, rechts optional eine kleine Zahl
(z.B. «3 offen») und ein Pfeil. Gruppen im Verein-Hub: **Für mich** (Merch-Shop,
Meine Belege, Dokumente) und **Verwaltung** (Mitglieder, Buchhaltung,
Merch-Verwaltung; nur sichtbar mit passender Rolle). Grundlage: `.settings-nav`.

### 2.3 Hero (Baustein, kein eigener Seitentyp)

Ein hervorgehobener Block oben auf einer Ebene-1-Seite für etwas, das **heute
oder jetzt** zählt. Höchstens ein Hero pro Seite (bei zwei Events am selben Tag
gestapelt). Erscheint nur, solange der Anlass besteht, und wird serverseitig
abgeschaltet, nicht per CSS versteckt.

| Anlass | Wo | Hauptaktion |
|---|---|---|
| Heutiges Event | Dashboard und Events | «Zum Event», am Abend «BillBro» |
| Laufende Merch-Runde | Dashboard | «Zum Shop» |
| Vereinsreise | Dashboard | «Zur Reise» |

Kein Hero für Dauerinformation (Rang, Saldo) und kein Hero auf Ebene 2–4.

### 2.4 Liste

Für Dinge, die man findet und öffnet: Events, Mitglieder, Buchungen, Belege,
Bestellungen, Dokumente. Aufbau: Seitenkopf mit Hauptaktion («Event erfassen»)
→ optional Tabs (höchstens 4) → **Filterleiste** (Suche, Status, Sortierung)
direkt über der Liste → Liste/Tabelle → Seitenwechsel. Zeile antippen öffnet die
Detailseite. Kein Löschen pro Zeile. Tabellenmuster in Abschnitt 5.

### 2.5 Auswertung (GGL, Event-Statistik, Buchhaltungsstatistik)

Zeitraum-/Saisonwahl als sichtbares Auswahlfeld oben (nicht in einer Klappe) →
wenige Kennzahlen (2–4 Kacheln) → Geschichte aus den Zahlen (kurze Sätze, zuerst
du, dann Rekorde) → Diagramm → Tabelle mit allen Werten. Die eigene Zeile ist mit
einer dezenten Fläche markiert (kein Zeichen «Du», entschieden 13.12.2026).
Auswerten ändert nie Daten.

### 2.6 Detail

Ein Objekt. Seitenkopf mit Statuszeile, **eine** Hauptaktion je Zustand (z.B.
«Teilnahme angeben», «BillBro starten», «Bewerten») und daneben «Bearbeiten»
(für Berechtigte). Darunter Inhalt in Abschnitten oder höchstens 4 Tabs. Ganz
unten **«Weitere Aktionen»**: Absagen, Archivieren, Löschen, Zurücksetzen, jeweils
mit Folgenbeschreibung. Verlauf/Änderungen, falls vorhanden, ebenfalls unten.
Optional «Vorher / Weiter» zum Blättern (Event).

### 2.7 Formular (Neu und Bearbeiten)

Eigene Seite, bestätigt (10/2026). Zurück-Link zum Objekt → Titel «Event
bearbeiten» / «Event erfassen» → Felder in fachlichen Gruppen mit Labels über den
Feldern, Pflichtfelder mit Stern → **am Ende** Speichern und Abbrechen. Handy:
Speichern zuerst, beide volle Breite; Desktop: eine Zeile, Speichern rechts.
Formularbreite auf dem Desktop etwa 786 px, nur kurze zusammengehörige Felder
nebeneinander (Datum/Zeit, PLZ/Ort). Neu und Bearbeiten verwenden dasselbe
Formular.

### 2.8 Assistent (BillBro, Korrektur, 2FA-Einrichtung, Bestellung)

Für Abläufe mit fester Reihenfolge. Zurück-Link zum Objekt → Titel →
**Schrittleiste** (erledigt / aktuell / offen, mit Text) → pro Schritt eine
Aufgabe → unten «Zurück» und «Weiter». Vor dem Abschluss eine **Vorschau** mit
den Folgen (z.B. Anteile, Vorher/Nachher bei Korrektur), dann eine ausdrückliche
Bestätigung. Unterbrechen ist erlaubt; beim Wiederkommen steht man im zuletzt
offenen Schritt. Grundlage: `.billbro-workflow`, `BILLBRO_INTERAKTION.md`.

### 2.9 Warteschlange (Bereinigung, Bankimport prüfen)

Viele gleichartige Einträge nacheinander abarbeiten. Fortschritt oben («Eintrag 2
von 5 · 1 erledigt · 1 übersprungen»), genau ein Eintrag im Fokus, Aktionen
«Speichern und weiter», «Überspringen», «Vorheriger», «Letzte Änderung
zurücknehmen». Am Ende «Durchgang beendet» mit den noch offenen Einträgen, kein
falsches «Alles erledigt». Bestätigt (10/2026), `INLINE_WARTESCHLANGE_ENTWURF.md`.

---

## 3. Aktionsregeln

**Die sechs Grundregeln (bestätigt 12.12.2026)**

1. **Nur eine Hub-Ebene.** «Admin-Bereich» entfällt, Verein zeigt «Für mich» und
   «Verwaltung» direkt.
2. **Hero nur für heute/jetzt**, höchstens einer, oben auf Dashboard oder
   Bereichsstart. Der Events-Tab «Heute» entfällt zugunsten des Heros.
3. **Hauptaktion immer als sichtbarer Knopf im Seitenkopf** (Handy unter, Desktop
   rechts neben dem Titel), nie in einer Filter-Klappe. Filter stehen getrennt direkt über der Liste.
4. **Höchstens 4 Tabs, auf dem Handy alle sichtbar.** Mehr Themen werden zu
   Unterseiten bzw. Arbeitsbereichen (Buchhaltung: Buchen / Planen und
   auswerten / Abschliessen und prüfen).
5. **Zurück eine Ebene hoch, markierter Bereich = eigener Bereich.**
   Kontoseiten ohne markierten Bereich und ohne Zurück-Link.
6. **Bearbeiten öffnet eine eigene Seite.** Löschen/Absagen nie neben Speichern,
   sondern unter «Weitere Aktionen». Direkt in der Tabelle bearbeiten nur bei
   kurzen Werten (Budget, Kontenplan, Jahresplanung).

**Rangordnung der Knöpfe**

| Art | Aussehen | Regel |
|---|---|---|
| Hauptaktion | `btn--primary` | Höchstens eine pro Seite bzw. pro Schritt; benennt das Ergebnis («Event erstellen», nicht «Absenden»). |
| Nebenaktion | `btn--outline` | Bearbeiten, Abbrechen, Exportieren, Zurück im Assistenten. |
| Gefahrenaktion | `btn--danger`, nur unter «Weitere Aktionen» | Löschen, Absagen, Zurücksetzen. Immer mit Bestätigung. |

**Bestätigungen**

- Ein kurzer Bestätigungsdialog nennt die Folge in einem Satz und hat zwei
  benannte Knöpfe («Event absagen» / «Nicht absagen»). Escape = nicht ausführen.
- Wo Geld, Rechte oder Zugänge betroffen sind, gibt es statt eines Dialogs eine
  **Vorschauseite** (Vorher/Nachher) und eine ausdrückliche Bestätigung; bei
  Sicherheitsaktionen zusätzlich das Passwort (U1w).
- Rückgängig ist besser als nachfragen, wo es fachlich erlaubt ist (Bereinigung,
  Inline-Budget). Für Finanzvorgänge gilt kein pauschales Rückgängig.

**Nach dem Speichern**

- Formular: zurück zur Detailseite, Erfolgsmeldung oben, Titel im Fokus.
- Neu angelegt: zur neuen Detailseite (nicht zur Liste).
- Direkt bearbeiten in der Tabelle: nur Zeile und Summe aktualisieren, Fokus
  zurück auf «Bearbeiten» der Zeile.
- Warteschlange: nächster Eintrag erst nach erfolgreichem Speichern.
- Listen behalten Filter, Sortierung, Seite und Scrollposition beim Hin- und
  Zurückgehen.
- Ungespeicherte Änderungen: beim Verlassen fragen «Weiter bearbeiten» /
  «Änderungen verwerfen». Kein automatisches Speichern.

---

## 4. Rückmeldungen und Zustände

| Zustand | Darstellung |
|---|---|
| **Erfolg** | Kurze Meldung oben auf der Zielseite («Event gespeichert»), schliessbar, verschwindet beim nächsten Seitenwechsel. Kein «erfolgreich», kein Ausrufezeichen. |
| **Fehler am Feld** | Meldung direkt unter dem Feld, Feld rot umrandet; zusätzlich Zusammenfassung oben mit Links zu den Feldern; die Zusammenfassung bekommt den Fokus (Entscheid 13.12.2026, Tastatur bleibt zu, Screenreader liest alle Fehler). Eingaben bleiben immer erhalten. |
| **Speicherfehler** | Meldung oben über dem Formular, Eingaben erhalten, «Erneut versuchen». Bei unklarem Ergebnis (Geld!) nicht zum blinden Wiederholen auffordern, sondern aktuellen Stand anzeigen. |
| **Leer (noch nichts da)** | Ruhiger Satz mit nächstem Schritt («Noch keine Belege. Beleg einreichen»), keine Nullstatistik. |
| **Keine Treffer** | «Keine Treffer für diese Filter», Filter bleiben sichtbar, «Filter zurücksetzen». |
| **Laden / Ladefehler** | Kurzer Ladehinweis; bei Fehler «Konnte nicht geladen werden» mit «Erneut versuchen». Nie als 0.00 oder leere Liste tarnen. |
| **Gesperrt** (z.B. BillBro abgeschlossen, Jahr in Revision) | Werte lesbar, Eingaben aus, ein Satz mit Grund und wer es ändern kann. |
| **Keine Berechtigung** | Aktion gar nicht anzeigen, wenn man sie nie haben kann. Ist sie nur jetzt nicht möglich, sichtbar mit Grund. Direktaufruf → Seite 403 mit Rückweg. Fehlende Rechte nie als «keine Daten» zeigen. |
| **Offline** | Hinweis oben, bereits Eingegebenes bleibt, Speichern erst bei Verbindung. |

Status immer auch als Text, nie nur als Farbe. Hell- und Dunkelmodus zeigen
dieselbe Information.

---

## 5. Tabellen, Filter und Diagramme

Bestätigt (10/2026), `LISTEN_CHARTS_ENTWURF.md`. Kurzfassung:

| Muster | Wofür | Handy | Desktop |
|---|---|---|---|
| **Finden und öffnen** | Mitglieder, Buchungen, Events, Belege, Bestellungen | Ruhige Liste: Titel, wichtigster Status/Betrag, zweite Zeile; antippen öffnet Detail | Tabelle, erste Spalte als Link mit Pfeil (`.data-table__link`) |
| **Werte vergleichen** | Budget/Ist, Jahresplanung, Kontenplan | Tabelle bleibt; nur sie scrollt seitlich, erste Spalte fixiert, Hinweis auf weitere Spalten | Volle Tabelle, Beträge rechtsbündig, Totalzeile |
| **Rangliste** | GGL, Bewertungen | Pokal statt «Rang», Name gekürzt; beide bleiben stehen, weitere Spalten seitlich wischbar, jede Wertspalte sortierbar (offizieller Rang bleibt); eigene Zeile farbig | alle Spalten sichtbar, sortierbar |

**Filter (kompakt, entschieden 13.12.2026):** Suche immer sichtbar und volle
Breite; Status, Sortierung und seltene Filter in einer Klappe «Filter (N aktiv)»;
aktive Filter bleiben als Chips sichtbar, dazu «Filter zurücksetzen».
Filterwechsel → Seite 1. Die Klappe enthält nur Filter, nie Hauptaktionen oder
Saisonwahl. Baustein `.filter-bar` (docs/UI.md 5.11); die Seiten stellen die
Bereichspakete ab UX-2 um.

**Diagramme:**
- Balken für Vergleiche (Budget), gemeinsamer Nullpunkt, Überschreitung benannt.
  Vergleiche je Person/Organisator/Restaurant und Anteile als waagrechte Balken in
  HTML, sortiert; keine Kuchen- oder Ringdiagramme (entschieden 13.12.2026).
- Linien für Verläufe (GGL), Einheit und Zeitraum beschriftet; Rangdiagramm mit
  Rang 1 oben.
- Jedes Diagramm hat die Werte auch als Tabelle (aufklappbar).
- Kein Vergrössern nötig: Balken sind HTML und lesbar, Linien haben eine feste Höhe.
- Keine erfundenen Nullwerte; ohne Daten ein Satz statt einer leeren Kurve.
- Viele Personen als Linien (GGL): nur die eigene Linie (Orange) und der Erste
  hervorgehoben, alle anderen dünn und grau (entschieden 13.12.2026). Eine
  wählbare Vergleichsperson kann bei der GGL-Umsetzung dazukommen.

**Mobil vs. Desktop:** Unter etwa 650 px Inhaltsbreite Listen statt Tabellen
(nur Muster «Finden und öffnen»). Die Seite selbst scrollt nie seitlich, nur
einzelne Vergleichstabellen. Ab 1024 px Sidebar; der Inhalt darf rechts nie
abgeschnitten werden.

---

## 6. Erlaubte Abweichungen je Bereich

**Darf je nach Inhalt abweichen**

- Inhalt und Reihenfolge der Abschnitte einer Detailseite (Event hat BillBro und
  Bewertungen, Buchung hat Beleg und Verlauf).
- Anzahl und Namen der Tabs (höchstens 4).
- Welches Tabellenmuster und welcher Diagrammtyp (nach Zweck, Abschnitt 5).
- Bereichstypische Bausteine wie BillBro-Schrittleiste, Budget-Balken,
  Merch-Variantenwahl, Dokumentbaum.
- Kennzahlen-Kacheln auf Auswertungen und in Arbeitsbereichen (nicht im Hub).
- Hero-Inhalt je Anlass.
- Rollenabhängige Aktionen (Organisator, Schatzmeister, Revisor, Admin).

**Darf nie abweichen**

- Rahmen: Kopfzeile, vier Bereiche, Kontomenü, Hell/Dunkel.
- Seitenkopf: Zurück-Link oben links, `h1` ohne Untertitel, Hauptaktion im Seitenkopf (Makro `page_header`).
- Zurück eine Ebene hoch; markierter Bereich korrekt.
- Speichern/Abbrechen am Formularende; Gefahrenaktionen nur unter «Weitere Aktionen».
- Höchstens eine Hauptaktion je Seite bzw. Schritt.
- Fehler am Feld, Eingaben bleiben erhalten.
- Filter getrennt von Aktionen.
- Leer-, Lade-, Fehler- und Gesperrt-Zustände nach Abschnitt 4.
- Designsystem gemäss `docs/UI.md` (Tokens, BEM, Lucide-Icons, ss statt Eszett).

Wer davon abweichen will, braucht einen Nutzerentscheid und einen Eintrag im
Entscheidungslog (Abschnitt 9).

---

## 7. Ist-Abgleich und UX-Pakete

### 7.1 Querschnitt (alle Seiten)

| Abweichung heute | Befunde |
|---|---|
| ~~Buchhaltung und Dokumente markieren keinen Bereich; Kontoseiten markieren Verein und führen «Zurück zum Dashboard»; «Zurück zu Verein» / «zum Verein» uneinheitlich~~ **erledigt UX-1a** (zentrale Zuordnung `nav_area`) | A-002 |
| ~~Desktop ab 1024 px schneidet rechts ab; Menü blockiert nach Wechsel auf Desktop~~ **erledigt UX-1a** | A-014, A-100 |
| ~~Tabs: Browser-Zurück ignoriert Tab, Tastatur/Semantik unvollständig, abhängige Links nicht aktualisiert~~ **erledigt UX-1b-1**; ~~auf dem Handy abgeschnitten~~ **erledigt UX-1b-3** (bis 4 Tabs teilen sich die Breite, Icon über Text; seit UX-5 auch die Buchhaltung) | A-003, A-004, A-015 |
| Filter-Klappe für unterschiedliche Zwecke, Neu-Knöpfe darin versteckt, mehrfach implementiert. **UX-1b-3:** Baustein kompakte Filterleiste entschieden; versteckte Neu-Knöpfe auf Events («Event erfassen») und Dokumente («Hochladen») in den Seitenkopf verschoben. Offen: Seiten auf `.filter-bar` umstellen (UX-2 ff., je Bereichspaket) | A-005, A-019 |
| ~~Labels nicht mit Feldern verbunden, Fehlermakro ohne Feldbezug~~ **erledigt UX-1b-1**; ~~Fehlerzusammenfassung oben~~ **erledigt UX-1b-3** (automatisch in allen Formularen, Fokus auf die Zusammenfassung) | A-017, A-018 |
| ~~Flash-Meldung lässt sich nicht schliessen~~ **erledigt UX-1a** (Fehler/Warnung bleiben bis zum Schliessen) | A-120 |
| ~~Theme-Schalter und Zustand laufen auseinander~~ **erledigt UX-1a** (Standard Hell, kein Systemmodus) | A-098 |
| ~~Chart-Vollbild ohne Tastaturführung~~ **erledigt UX-1b-1** | A-016 |
| ~~Login: «Angemeldet bleiben» unter den Feldern, Autofill meldet vorher an~~ **erledigt UX-1a** | Nutzerwunsch 12.12.2026 |
| Technisch, unsichtbar: lokal kopierte Bausteine, überladene CSS-Datei, undefinierte Designwerte (A-099 auf aktiven Seiten **erledigt UX-1b-1**; ~~Rest in ungenutzten Bausteinen~~ **erledigt UX-1b-2**: ungenutzte Bausteine und Kopien aus `components.css`/`layout.css` entfernt, zehn nicht geladene Alt-CSS-Dateien gelöscht, Bildvergleich über 27 Seiten × 375/1280 px × Hell/Dunkel: berechnete Stile aller Elemente identisch, Pixelunterschiede nur Kantenglättung und externes Instagram-Video, gleich wie im Kontrolllauf mit unverändertem CSS). Offen: Aufteilung der Zentraldatei nach Verantwortung und Seitenvarianten (`.card--filter .disclosure__content .btn` u.ä.) – verändern das Aussehen, daher mit den Bausteinentscheiden in UX-1b-3 | A-006, A-007, A-099 |

### 7.2 Je Bereich

| Bereich | Abweichungen vom Konzept | Befunde (U3 fachlich, U4 Oberfläche) |
|---|---|---|
| **Events** | Neu-Knopf in Klappe; Tab «Heute» statt Hero; Event-Detail «Bearbeiten» als Klappe; Erfassen und Bearbeiten fast doppelt; Archiv-Seitenwechsel ohne Stil | U4: A-020, A-122. U3: A-027 optionale Felder nicht leerbar, A-038 Bearbeiten ändert Uhrzeit, A-039 Places-Felder, A-028 Bereinigung springt falsch, A-034 Jahresplanung, A-041 Bewertung vor Event, A-045/A-047 deaktivierte Bewertungen, A-044 RSVP-Reminder (teils U1e) |
| **Dashboard und GGL** | Hero nur für Reise; Saisonwahl in Klappe; GGL-Rang im Dashboard anders als in der Tabelle; Linien für elf Mitglieder offen | U3: A-021 exakter Tipp falsch eingereiht, A-022 Ergebnisse nicht aktualisiert, A-032 Rang bei Gleichstand (= U3-02), A-040 unterschiedliche Teilnehmendenbestände. U4: A-016 |
| **Verein, Mitglieder, Konto** | erledigt mit UX-4 (18.12.2026): ein Hub, Mitglied-Detailseite, Kontoseiten als Statusgruppen, Technik-Status sichtbar | U4: A-002, A-119. U3: A-084/A-085 (in U1l–U1n behandelt, beim Umbau nachprüfen), A-139 (U1x/U1y) |
| **Buchhaltung** | ~~9 Tabs statt 3 Arbeitsbereiche; Beleg-Upload endet gesperrt; Importtabelle verdeckt auf dem Handy; alte Parallelseiten~~ **erledigt UX-5** (A-072 war schon behoben) | U3: A-072. U4: A-123. Altlast: `accounts.html`, `stats.html` (U6) |
| **Merch** | Zielversion v2 auf separatem Branch; Gruppierung verändert Filter; leere/doppelte Bestellung | U4: A-056. U3: A-048, A-052 (A-051/A-054 in U2-13/14). Abhängig von F7 und v2-Entscheid |
| **Dokumente** | ~~kein Bereich markiert; Suche vermischt Fehler und Leerzustand; Ordnerwahl~~ **erledigt UX-7** (24.12.2026): Suche mit klaren Zuständen, Hochladen in den offenen Ordner, Pflegewerkzeuge nur noch im Drive | U3: A-091, A-127, A-131, A-132 umgesetzt; A-092, A-128–A-130, A-134–A-136 mit den entfernten Werkzeugen erledigt (A-093 in U1-R04c). U4: A-126 entfällt |
| **Öffentliche Seiten** | eigenes Muster; Datenfehler als leere Ergebnisse | U3: A-094, A-095, A-096 |

Die Zuordnung beruht auf den Titeln in `PAKETREGISTER.csv`; vor jedem Paket die
Befunde in `FINDINGS.md` nachlesen und prüfen, ob sie durch U1/U2 schon erledigt sind.

### 7.3 Priorisierte UX-Pakete

Grundsatz aus der Release-Lehre: **erst die gemeinsamen Bausteine, dann Bereich
für Bereich**, jedes Paket klein genug für einen eigenen Release, vor dem Release
auf Staging vom Nutzer getestet. So sieht nach jedem Paket ein ganzer Bereich
stimmig aus, nicht nur ein Detail.

| # | Paket | Inhalt | Warum hier |
|---|---|---|---|
| **UX-1** | Rahmen und Bausteine | Login-Checkbox vor den Feldern; Rückweg- und Markierungsregel auf allen Seiten (A-002); Desktop nicht abschneiden (A-014, A-100); Flash schliessen (A-120); Theme (A-098); gemeinsamer Seitenkopf mit Hauptaktion; Tab-Baustein (max. 4, URL, Zurück, Tastatur: A-003, A-004, A-015); Filterleiste getrennt von Aktionen (A-005, A-019); Formularfelder mit Feldfehlern (A-017, A-018); Chart-Dialog (A-016) | Wirkt sofort auf jeder Seite und ist Voraussetzung für alle Bereichspakete. Login betrifft alle Mitglieder. |
| **UX-2** | Events | Hero statt Tab «Heute»; Neu-Knopf; Detail mit Knopf «Bearbeiten» und «Weitere Aktionen»; ein Formular für Neu/Bearbeiten (A-020, A-027, A-038, A-039); Archiv (A-122); Bereinigung (A-028); Jahresplanung (A-034); Bewertungen (A-041, A-045, A-047) | Meistgenutzter Bereich, jeden Monat (BillBro). |
| **UX-3** | Dashboard und GGL | Hero-Regel auf dem Dashboard; Saisonwahl sichtbar; GGL-Fachfehler (A-021, A-022, A-032 = U3-02, A-040); Verlauf für elf Mitglieder entscheiden | Sichtbar für alle; GGL-Fehler betreffen die Wertung. F8 vorher klären. |
| **UX-4** | Verein und Konto | Hub ohne «Admin-Bereich»; Mitglied-Detailseite; Kontoseiten (Profil, Sicherheit, Einstellungen) nach Regel 5; A-119 | Wenige Nutzer täglich, aber die Orientierung im ganzen Verein-Bereich hängt daran. |
| **UX-5** | Buchhaltung | 3 Arbeitsbereiche statt 9 Tabs; Beleg-Upload (A-072); Import auf dem Handy (A-123); Altseiten entfernen | Betrifft vor allem Schatzmeister/Revision; Entwürfe schon bestätigt. |
| **UX-6** | Merch | Nach Entscheid v1 vs. v2 und F7; A-048, A-052, A-056 | Hängt an offenen Fachentscheiden. |
| **UX-7** | Dokumente | Restliche Dokumentbefunde, Altlast Klassifizierung | Verein nutzt Google Drive direkt; tiefe Priorität. |
| – | Öffentliche Seiten | A-094–A-096 | Separat, wenn Bedarf. |

UX-1 darf in zwei Releases geteilt werden: **UX-1a** (Login, Rückwege,
Desktop-Abschneiden, Flash, Theme: rein sichtbare Korrekturen) und **UX-1b**
(Seitenkopf, Tabs, Filterleiste, Formularfelder: neue gemeinsame Bausteine).

**Stand UX-1a (12.12.2026):** umgesetzt auf eigenem Branch, lokal geprüft
(375/1024/1280/1440 px, hell/dunkel), Staging-Test durch den Nutzer offen.
Nicht enthalten und weiterhin offen: Rückwege anderer Bereiche ausser Konto
(z.B. Bereinigung «Zurück zum Dashboard», UX-2), eigene Zugriffe aus
Sicherheit markieren Verein (`admin.member_area_permissions`, mit UX-4 erledigt).

**UX-1b in drei Pakete geteilt (Nutzerentscheid 13.12.2026, Reihenfolge):**
**UX-1b-1** unsichtbare Fehler in Bausteinen (Tabs A-003/A-004/A-015,
Chart-Dialog A-016, Formularfelder A-017/A-018, Designwerte A-099) – umgesetzt
13.12.2026 auf eigenem Branch; **UX-1b-2** CSS-Sanierung ohne sichtbare
Änderung (A-006, A-007) mit automatischem Bildvergleich – umgesetzt 13.12.2026 auf eigenem Branch; **UX-1b-3** sichtbare
Bausteine (Seitenkopf mit Hauptaktion, Tabs auf dem Handy, Filterleiste
A-005/A-019, Fehlerzusammenfassung) über die Musterseite entscheiden –
entschieden 13.12.2026 und auf eigenem Branch umgesetzt: Seitenkopf-Makro auf
allen Seiten, Tabs und Fehlerzusammenfassung überall; Filterleiste nur
entschieden und dokumentiert, die Seiten folgen in UX-2 ff.
Abweichung von Abschnitt 8 (CSS zuerst) bewusst: Fehler sind klein und sofort
spürbar.

---

## 8. Arbeitsweise für die Detailebene

Bestätigt am 12.12.2026. Die Detailarbeit läuft in drei getrennten Schichten,
damit nicht auf jeder Seite alles gleichzeitig diskutiert wird.

**Schicht 1 – Bausteine (einmal entscheiden, überall gleich).** Seitenkopf,
Knöpfe, Tabs, Filterleiste, Formularfeld, Meldung, Tabellenzeile, Kachel, Hero,
Dialog. Der Nutzer entscheidet pro Baustein einmal anhand einer Musterseite in der
App (`/demo/design-system`, wird dafür gepflegt), in allen Zuständen, Handy und
Desktop, hell und dunkel. Bereits bestätigte Detailentscheide (Farbkonzept,
Abstände, Tippflächen, Kopfzeilenverhalten) werden in `docs/UI.md` als
«bestätigte Details» geführt und nur mit ausdrücklichem OK geändert.

**Schicht 2 – CSS auf Best-Practice-Niveau, ohne sichtbare Änderung.**
Eigenes technisches Paket am Anfang von UX-1: Altdateien zusammenführen, nur
Tokens, gemeinsame statt kopierte Bausteine (A-006, A-007, A-099). Abnahme über
Vorher-/Nachher-Screenshots der Hauptseiten, nicht über CSS-Lesen.

**Schicht 3 – Seitensteckbrief je Seite.** Zweck und Hauptfrage, Hauptaktion je
Zustand, Zielaufbau, **jede heutige Information** mit Empfehlung (sofort /
auf Nachfrage / verschieben / weglassen), Rollen, offene Fragen, betroffene
Befunde. Der Nutzer korrigiert nur Markierungen. Erst danach Mockups für die
wichtigsten Seiten. Muster: [Eventdetail](initiatives/ux-pakete/steckbriefe/EVENTDETAIL.md)
(Form vom Nutzer bestätigt). Ablage: `docs/initiatives/ux-pakete/steckbriefe/`.

**Faustregel für die richtige Flughöhe**

| Frage | Behandlung |
|---|---|
| Kommt es auf vielen Seiten vor? | Baustein: einmal entscheiden. |
| Verletzt es eine Regel dieses Konzepts, ist es ein Fehler oder eine Barriere? | Muss: wird umgesetzt, kurze Info an den Nutzer. |
| Reiner Geschmack auf einer einzelnen Seite? | Kann: nur wenn die Seite ohnehin umgebaut wird. |

**Ablauf je Paket**

1. Dieses Dokument, `docs/UI.md` und die betroffenen Befunde in `FINDINGS.md` lesen.
2. Steckbriefe für alle Seiten des Bereichs, eine gemeinsame Durchsicht mit dem Nutzer.
3. **Bausteininventur:** Jedes Element des Bereichs, das noch nicht auf der
   Musterseite entschieden ist (z.B. Diagramme, Schrittleiste, Rangliste), kommt
   zuerst als Beispiel in allen Zuständen auf die Musterseite (Handy und Desktop,
   hell und dunkel, bei echter Wahl mit Varianten); der Nutzer entscheidet einmal.
   Kein Seiten-Mockup mit einem Element, das dort noch fehlt (Entscheid 13.12.2026).
4. Mockup der Schlüsselseiten im App-Look.
5. Umsetzung auf eigenem Branch, nur dieser Bereich, dafür vollständig.
6. Handy, Tablet, Desktop, Hell und Dunkel prüfen.
7. Staging, Test durch den Nutzer, dann Release. Abweichungstabelle (Abschnitt 7)
   nachführen.

---

## 9. Entscheidungslog

| Datum | Entscheidung | Quelle |
|---|---|---|
| 10/2026 | App-Rahmen, Dashboard-Reihenfolge, Eventdetail, Buchhaltung in 3 Bereichen, Formular-, Listen-/Chart- und Warteschlangenmuster bestätigt | App-Audit-Entwürfe |
| 12.12.2026 | Ebenenmodell (Rahmen, Ebene 1–4) und acht Seitentypen bestätigt | Nutzer |
| 12.12.2026 | Sechs Grundregeln (Abschnitt 3) bestätigt, inkl. Wegfall «Admin-Bereich» und Events-Tab «Heute», Kontoseiten ohne markierten Bereich | Nutzer |
| 12.12.2026 | Gesamtdokument und Paketreihenfolge UX-1 bis UX-7 abgenommen | Nutzer |
| 12.12.2026 | Arbeitsweise in drei Schichten und Form des Seitensteckbriefs (Probe Eventdetail) bestätigt | Nutzer |
| 13.12.2026 | UX-1b in drei Pakete geteilt, Fehler vor CSS-Sanierung | Nutzer |
| 13.12.2026 | UX-1b-3 Bausteine auf der Musterseite: Seitenkopf-Aktion am Desktop rechts neben dem Titel (A), Handy-Tabs mit Icon über Text (A), Filterleiste kompakt hinter «Filter» (B), Fokus auf Fehlerzusammenfassung (A), versteckte Hauptaktionen Events/Dokumente in den Seitenkopf (A). Filterleiste: Seiten in UX-2 ff. | Nutzer |
| 13.12.2026 | UX-2 Steckbriefe bestätigt (alle Empfehlungen F1–F15). Bausteine Hero, Listenzeile, Kennzahl-Kacheln, Bestätigungsdialog (Handy unten angedockt) und Seitenwechsel auf der Musterseite entschieden | Nutzer |
| 13.12.2026 | Arbeitsregel Bausteininventur (Abschnitt 8, Schritt 3): noch nicht optimierte Elemente zuerst als Beispiel auf die Musterseite, bevor sie auf Seiten kommen | Nutzer |
| 13.12.2026 | UX-2 Bausteinrunde 2 auf der Musterseite entschieden: Assistent als eigene Seite, Diagrammformen je Frage (keine Kuchen/Ringe, kein Vergrössern), Rangliste ohne «Du»-Zeichen, breite Tabellen seitlich wischbar und sortierbar, «Jetzt zu tun», Bewertung 1–5, Warteschlange, «Weitere Aktionen» zugeklappt, Geschichte aus den Zahlen (Abschnitte 2.5 und 5 angepasst) | Nutzer |
| 18.12.2026 | UX-3 Steckbriefe Dashboard und GGL bestätigt (G1–G13 wie empfohlen). Musterseite 22–24: «Zu erledigen» als Liste, Saisonwahl sichtbar über den Tabs, GGL-Verlauf mit «Punkte im Verlauf» (Linie) und «Ø daneben je Schätzung» (Balken). GGL-Wertung: nur abgerechnete Events mit Punkten (abgeschlossene Saisons bleiben, «2024 bleibt»), Teilnahmepunkte 3 ab Saison 2027 | Nutzer |
| 18.12.2026 | UX-4 Steckbriefe Verein, Mitglieder, Mitglied und Konto bestätigt (V1–V15 wie empfohlen, V12 A: Google-Adresse als Tab im Profil; V16 passt so). Musterseite 25–26 entschieden («wie gezeigt»). Admin-Bereich entfällt, Mitglied-Detailseite neu, Rechte je Adresse unverändert (Test `test_ux4_access_matrix.py`) | Nutzer |
| 18.12.2026 | «Private Betragserinnerungen» entfernt: Abschnitt und Erkunden-Zeile auf dem Dashboard, eigene Seite (`/member/private-reminders` leitet aufs Dashboard weiter), Karte mit Ausblenden-Knopf und Hinweis «Dein Anteil … geht an …» für private Anteile am Event. «Letzter Anteil» zeigt immer den Betrag; Betrag und Empfänger stehen im Tab BillBro unter «Dein Anteil» | Nutzer |
| 12.12.2026 | UX-1a: Theme-Standard bleibt Hell ohne Systemmodus (Entscheid 05/2026 im Code, jetzt festgehalten); bei Wunsch nach Systemmodus neu entscheiden | Agent, Rückfrage beim Nutzer offen |
| 18.12.2026 | UX-5 Buchhaltung: vier Tabs Buchen, Journal, Planen, Abschluss (statt der drei Arbeitsbereiche aus 10/2026, weil das Journal als eigene Liste gebraucht wird), Kontenplan als eigene Seite, Kontoauszug als Warteschlange, Formulare ohne Schritte (Steckbriefe B1–B18, Musterseite 27–29) | Nutzer |
| 20.12.2026 | UX-6 Merch: Weg C, der Rundenablauf von v2 wird auf dem heutigen Stand neu aufgebaut (Etappen 6a Kernablauf, 6b Lieferausnahmen); v1-Bestellungen bleiben unverändert lesbar; Fragen M1–M15 wie empfohlen ([Übersicht](initiatives/ux-pakete/steckbriefe/UX6_UEBERSICHT.md)) | Nutzer |
| 20.12.2026 | UX-6a Steckbriefe Merch bestätigt (N1–N12 wie empfohlen): Bestellung als Formular mit Prüfseite, eine Bestellung je Runde und Mitglied, acht Verwaltungsschritte, Abschluss berechnet, Forderung bei Preisfestlegung als Offener Posten, kein Mitgliederpreis/Gewinn im Sortiment, Push beim Öffnen einer Runde | Nutzer |
| 20.12.2026 | UX-6a Musterseite 30–33 «so umsetzen»; Menge fürs Handy mit «−» und «+» um die eintippbare Zahl (Variante 1b, auf Rückfrage zur Handy-Tauglichkeit ergänzt und gewählt) | Nutzer (1b: Agent, zur Bestätigung im Staging-Test) |
| 24.12.2026 | UX-7 Dokumente: Steckbrief D1–D11 wie empfohlen («Alle wie empfohlen»). Zuordnung und Löschaufträge ohne Oberfläche, Umbenennen/Verschieben/Archivieren/Wiederherstellen/Löschen nur noch im Drive, Hochladen als eigene Seite in den offenen Ordner ohne Event, sichtbare Suche mit klaren Zuständen, Rückweg eine Ebene hoch. Musterseite 36: Nebenknopf nur als Symbol («B: nur Symbol»). Lesen und Hochladen je Rolle unverändert (Test `test_ux7_access_matrix.py`); Tabellen bleiben, keine Migration | Nutzer |
