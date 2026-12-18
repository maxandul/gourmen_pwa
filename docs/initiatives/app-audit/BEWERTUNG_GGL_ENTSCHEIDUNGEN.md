# Bewertungen und GGL – F8

Stand: 11. Oktober 2026. Fachliche Abstimmung, keine App-Änderung.

**Eventdetail-Vorschau nachgeführt:** Getränke und Service sind optional,
Essen bleibt Pflichtfeld. Nur ausgefüllte Kategorien zählen gleichgewichtet
zum eigenen Gesamtwert; Speichern nur mit Essen sowie Essen/Service geprüft.
Bewertungen bleiben nach dem Anlass ohne Frist bearbeitbar. Sichtbare fremde
Durchschnittswerte sind weiterhin feste Beispieldaten, kein vollständiger
Aggregator. Öffentliche Restaurantansicht zeigt nun Gesamtwert, Kategorien und
jeweilige Anzahl; fehlende Kategorien und keine Bewertungen separat dargestellt.

## Bestätigte Bewertungsregeln

- Bewertungen bleiben nach dem Anlass ohne zeitliche Frist abgebbar und
  änderbar. Der vorher vorgeschlagene 14-Tage-Schluss ist verworfen; auch kein
  Wechsel zu ausschliesslicher Admin-Korrektur nach dieser Frist.
- Getränke und Service sind optional. Leere Angaben bedeuten «nicht bewertet»,
  nicht null Sterne; sie dürfen den jeweiligen Durchschnitt nicht absenken.
- Das bestehende Pflichtfeld Essen wird durch diese Änderung nicht aufgehoben.
  Gezielter Formularbeleg: `backend/forms/rating.py` hat bisher Essen, Getränke
  und Bedienung als Pflichtbewertungen von 1 bis 5; nur die beiden letztgenannten
  sollen optional werden. Kein Formular oder Datenmodell wurde geändert.

Mit «passt» bestätigt: Bewerten dürfen tatsächlich Anwesende. Nachträglich
korrigierte Anwesenheit berücksichtigen. «Immer offen» betrifft hier die Frist
nach dem Anlass, nicht Bewertung
vor dem Anlass oder durch nicht berechtigte Personen.

## Folgen für die Darstellung

**Gewichtung ausdrücklich bestätigt:** Alle ausgefüllten Kategorien zählen
gleich viel. Der Gesamtwert einer einzelnen Bewertung ist das arithmetische
Mittel der vorhandenen Angaben. Beispiel: Essen 4, Service 2, Getränke leer
ergibt 3; nur Essen 4 ergibt 4. Keine Ersatzwerte für ausgelassene Kategorien.
**Restaurantgesamtwert ebenfalls bestätigt:** Jede abgegebene Bewertung zählt
gleich viel, unabhängig von der Anzahl ausgefüllter Kategorien und auch über
mehrere Besuche hinweg. Zuerst je Bewertung das Mittel vorhandener Kategorien
berechnen, dann diese Einzelgesamtwerte gleichgewichtet mitteln. Nicht alle
einzelnen Kategorienwerte gemeinsam mitteln und nicht erst Besuchsmittelwerte
gleich gewichten: Das würde andere Gewichte ergeben. Eine Änderung aktualisiert
die bestehende Bewertung und zählt nicht als zusätzliche Bewertung.

Abnahmekriterium: Nur Essen 5 bei einer Bewertung und Essen/Getränke/Service
jeweils 3 bei einer zweiten ergeben Gesamtwert 4, nicht 3.5. Ein Besuch mit
drei Bewertungen zählt mit drei Bewertungen, ein Besuch mit einer mit einer.

Getränke und Service sichtbar als optional markieren, unbewerteten Zustand und
Zurücksetzen einer optionalen Angabe ermöglichen. Essen bleibt Pflichtfeld.
Kategorie-Durchschnitte beziehen sich jeweils auf tatsächlich abgegebene Werte;
Anzahl je Kategorie kenntlich machen, da diese unterschiedlich sein kann.
Dies sind abgeleitete Gestaltungs-/Abnahmekriterien, kein bereits umgesetzter
oder geprüfter Aggregationsweg. Ohne Werte «Noch nicht bewertet» statt 0 zeigen.

## Noch offen

Öffentliche Bewertungsdetails jetzt mit «passt alles» bestätigt: Gesamtbewertung,
Kategorie-Durchschnitte und Anzahl Bewertungen öffentlich; Einzelbewertungen,
Mitgliedernamen und persönliche Kommentare intern. Die GGL-Regeln wurden
separat bestätigt, siehe unten. Keine automatische historische Neuberechnung.
Vorhandene Bewertungsansichten und Statistiken vor Gesamtvorlage nachführen.

## GGL-Grundregeln – mit «ja» bestätigt

Ausgangspunkt ist `docs/DOMAIN.md`, keine neue Regel aus einem Mockup:
Kalenderjahr als Saison, kleinste absolute Abweichung vom Rechnungsbetrag gewinnt,
N gültige Tipps ergeben N Punkte für Platz 1 bis 1 Punkt für den letzten Platz.
Bei gleicher Abweichung werden die Punkte der belegten Plätze geteilt
(fractional ranking). Beispiel: fünf gültige Tipps, zwei auf den ersten beiden
Plätzen gleich gut, beide 4.5 Punkte. Ein exakter Tipp hat Abweichung 0 und
muss als gültig ausgewertet werden. Fehlende Tipps, historische Korrekturen
und später deaktivierte Mitglieder separat abgleichen.

## Ergänzende GGL-Regeln – mit «ja, passt» bestätigt

- Fehlender/ungültiger Tipp: keine Punkte und nicht in N der gültigen Tipps
  aufnehmen. In der Anzeige «Kein Tipp» statt eines erfundenen Schätzbetrags
  oder einer Nullabweichung. Dies erlaubt keinen neuen Weg an den bereits
  vereinbarten BillBro-Pflichtangaben vorbei; historische/unvollständige Fälle
  sind davon zu unterscheiden.
- Exakter Tipp: reguläre Punkte gemäss Rang, kein zusätzlicher Bonus.
- Später deaktiviertes/ausgetretenes Mitglied: historische Tipps und Ergebnisse
  erhalten; Deaktivierung allein berechnet keine Rangliste neu.
- Historische Ergebnisse nicht automatisch wegen neuer Regeln umrechnen.
  Nachgewiesene Erfassungsfehler darf der Systemadmin gezielt korrigieren;
  Änderung und Auswirkungen auf Event-/Saisonwerte nachvollziehbar zeigen.
  Keine automatische Änderung bezahlter BillBro-Anteile aus einer Tippkorrektur.

## Praezisierung interne Lesergruppe, 18.10.2026

Nutzerentscheidung fuer U1-R02: Alle Mitglieder mit Zugriff auf das Event duerfen
Namen und Kommentare einzelner Bewertungen lesen. Einheitlich fuer HTML/API;
Teilnahme bleibt ein davon getrenntes Schreibkriterium.

## Restfragen A-021/A-022/A-032/A-040 – Nutzerentscheid 18.12.2026 (UX-3)

- **A-021 exakter Tipp:** Seit 12.12.2026 (U2-17b2, `GGLService.project_points`)
  korrekt. Monatsessen vor dem 12.12. werden **nicht** neu gerechnet («alte Werte
  lassen»), auch keine nachträgliche Prüfung.
- **A-022 und A-040 (Typwechsel):** Es zählen Events mit erfasster Rechnung und
  Tipps mit Punkten, in allen Ansichten gleich. «BillBro zurücksetzen» löscht auch
  die Punkte. Kein Sperren des Typwechsels. Keine Migration, keine Datenänderung.
- **«2024 bleibt» (Nutzerentscheid 18.12.2026, nach Prüfung der Leitstelle gegen
  Production):** Der erste Stand filterte beim Lesen nach Typ «Monatsessen». Damit
  wäre der abgerechnete Ausflug vom 12.10.2024 (8 gewertete Tipps) aus der Saison
  2024 gefallen; Rang 1 und 2 hätten getauscht. Entscheid: abgeschlossene Saisons
  bleiben, wie sie waren. Umsetzung: kein Typfilter beim Lesen; stattdessen löscht
  das Umstellen eines Monatsessens auf einen anderen Typ dessen Abweichungen, Ränge
  und Punkte (Tipps bleiben), zurück zum Monatsessen wird neu gerechnet
  (`GGLService.apply_type_change` aus `apply_event_form`). Gewählt, weil es nur
  künftige Bearbeitungen betrifft und gespeicherte Ergebnisse unangetastet lässt;
  eine Saisongrenze für den Typfilter hätte einen willkürlichen Stichtag gebraucht.
  Ergebnis: alle Saisons wie auf master, 2026 unverändert.
- **A-032 Gleichstand:** Regel der Tabelle gilt überall (Punkte, dann Schnitt pro
  Event; gleicher Rang nur bei beidem gleich). Dashboard übernimmt den Tabellenrang.
- **A-040 Ausgetretene:** Tabelle zeigt alle mit Punkten in der Saison (auch
  Ausgetretene) plus aktive Mitglieder ohne Punkte; Rennen zeigt dieselben Personen
  mit Punkten.

Fachregel nachgeführt in `docs/DOMAIN.md` (GGL, «Was zählt»).

## Teilnahmepunkte – Nutzerentscheid 18.12.2026 (UX-3)

- Ziel: Kleine Runden (wenige Tippende) sollen nicht viel weniger Punkte geben als
  volle. Kein fixer Wert für Platz 1 (in kleinen Runden zu leicht).
- Regel: Punkte = Platzpunkte (N − Rang + 1) + x Teilnahmepunkte je gewertetem Tipp.
  Gilt ab Saison 2027; 2026 wird nicht neu gerechnet.
- **x = 3** (Nutzerentscheid 18.12.2026). Grundlage: Production lesend, 10 gewertete
  Monatsessen 2026, 68 Tipps, im Schnitt 6.8 Tippende (Median 7.5, Spanne 2–11),
  im Schnitt 4.4 Platzpunkte je Tipp. Mit x = 3 zählt das Schätzen klar mehr als das
  Dabeisein; der Sieger einer 2er-Runde erhält 5 statt 2, der Sieger einer 11er-Runde 14.
- Bewusst nicht gewählt: Streichresultate (das Problem «wer fehlt, fällt zurück» ist
  nicht Ziel der Regel; Teilnahmepunkte verstärken es etwas).
- Technik: `GGLService.PARTICIPATION_POINTS_FROM_SEASON = {2027: 3}`, alle
  Berechnungswege (Abrechnung, Anwesenheit, Korrektur, Entwürfe) übergeben die Saison.
