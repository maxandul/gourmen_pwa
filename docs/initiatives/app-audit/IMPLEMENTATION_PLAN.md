# Verbindlicher Umsetzungsplan für Agenten

## Aktuell nach ABS-14

[Schemaausgleich e1420261211 und isolierte Abnahme](ABS_14_SCHEMA_AUSGLEICH.md).
Beide Spalten sind in der laufenden Datenbank bestätigt. Vor einem Release
die produktive Alembic-Revision, Enum-Wertelisten und die erwartete
Nullbarkeit prüfen. Rohdifferenzen des strikten Abgleichs separat bewerten.
Produktionsmigration und Release bleiben offen.

## Aktuell nach ABS-13

PostgreSQL 17.12 im isolierten CI-Betrieb geprueft; alle bisherigen 13 Faelle
bestanden. Vollstaendiger Schemaabgleich ausgefuehrt, **nicht kongruent**:
zwei fehlende Spalten und drei Enumvertraege, 316 rohe Detaileintraege einschliesslich
Namens-/Layoutunterschieden. [Befunde und Abgrenzung](ABS_13_SCHEMABEFUNDE.md).
Keine Anwendungsmodelle oder Produktionsschemas fuer einen gruenen Test veraendert.
Naechstes begrenztes Paket: datenvertraegliche Ausgleichsmigration fuer
members.beitritt, events.billbro_closed und die Funktion-/Event-/Auditenums;
mit Altbestandstests, Abbruch bei unklaren Bestandswerten, separatem Commit und
erneutem isoliertem PG17-Nachweis. Namen/Layout und Serverdefaults getrennt bewerten.
Produktiv bleibt master unveraendert; keine Produktionsmigration/Releasefreigabe.

Stand: 18.11.2026. **U1 ist in Arbeit und insgesamt nicht abgeschlossen.**
Dieser Plan konsolidiert vorhandene Entscheidungen und Nachweise; er ist kein neuer Audit.
Die aktuelle Beauftragung umfasst die fortlaufende lokale Umsetzung bereiter Pakete
mit Tests, Dokumentation und lokalen Commits. Keine Produktionsfreigabe.

## Aktuelle Fortsetzung nach Rekonstruktion, 06.12.2026

Neue Branch recovery/app-audit-20261206 bewahrt die Basis 1bda9a5. Der Benutzer
hat die Rekonstruktion nach Verlust der späteren lokalen Commits ausdrücklich
beauftragt. Massgeblich: [Rekonstruktionsnachweis](RECOVERY_2026_12_06.md),
[Release-Entwurf](ABS_08_RELEASE_ENTWURF.md), [141-Zeilen-Abgleich](ABS_08_ABNAHMEABGLEICH.csv).
A-052 und weitere dokumentierte Korrekturen neu umgesetzt; D-01 und D-02 entschieden.
D-01 technisch lokal mit Index/Validierung umgesetzt, D-02 bisherige Fenster für
diesen Release. Frühere Warteschlangen/Entscheidungszeilen unten sind Verlauf.
Nächste erforderliche Arbeit: konkrete PG-/Browser-/Betriebsabnahmen aus dem
Release-Entwurf, keine erneute pauschale Fachabstimmung oder neue Refactoringfolge.
Alle acht Ergebnisgruppen und U1 bleiben bis relevanter externer Abnahme offen.

Fortsetzung ABS-09 am 06.12.2026: Zielruntime 3.11.9 separat installiert;
konkrete Requests-/ReportLab-Abhaengigkeit und Pre-Deploy-Locklebensdauer
korrigiert, Runtimecheck authentifiziert und mit Soll/Ist/Fehlerexit versehen.
[Nachweis](ABS_09_RUNTIME_DEPLOY.md). Dies ergaenzt OP-06 teilweise, ersetzt
keine echte PostgreSQL-/Hosting-/Geraeteabnahme. Naechstes bereites Paket bleibt
die konkrete externe Abnahme aus ABS-08; keine neue allgemeine Refactoringfolge.

ABS-10 konkretisiert dafuer fuenf zusaetzliche PG-Konkurrenzfaelle und die
Pruefsteuerung; [Vorbereitung und lokale Grenzen](ABS_10_POSTGRES_KONKURRENZ.md).
Die privaten Modi enthalten nun neun Online-/vier native Pflichtfaelle; kein
Erfolgsbeleg durch Skip. Naechster Schritt ist deren echte Ausfuehrung in einer
geeigneten separaten PostgreSQL-Umgebung, keine weitere ersatzweise lokale
Refactoring-/Simulationsfolge. Keine erneute Socketprobe hier.

ABS-11 macht die separate Ausfuehrung konkret: GitHub-Actions-Workflow nur fuer
ci/gourmen-pg-acceptance, zwei frische Jobs mit privatem Cluster und Artefakten.
[Vorbereitung/Freigabeumfang](ABS_11_POSTGRES_CI.md). Lokal YAML/Bash geprueft,
noch kein Push/Lauf. Jetzt Benutzerfreigabe fuer den einmaligen Testzweigpush
und dadurch ausgeloesten Lauf einholen; keine weiteren Ersatzpruefungen hier.

ABS-12: Benutzer hat isolierten Testbetrieb freigegeben, sofern die aktuelle App
nicht beeintraechtigt wird. Web/Cron auf master und identische Produktions-
Deployment-IDs vor/nach beiden Testlaeufen bestaetigt. [Echter Nachweis](ABS_12_POSTGRES_AUSFUEHRUNG.md):
13/13 vorbereitete Faelle auf PostgreSQL 16.16 bestanden, historische Enum-
Anlage separat korrigiert (3f8dcb0). Isolierter Testzweig ueber API-Snapshots mit
identischem Git-Dateibaum; lokale Commitkette erhalten. Keine Produktionsfreigabe.
Naechstes Paket ist PG-01: volle Modell-/Migrationskongruenz einschliesslich
Enumwerten und Testversion PostgreSQL 17. Weitere PG-/BR-/OP-Abnahmen offen.

## Zuständigkeit der Dokumente

| Dokument | Verbindliche Aufgabe |
|---|---|
| [AGENT_HANDOFF.md](AGENT_HANDOFF.md) | Kurzer Einstieg, Ausgangsstand, Arbeitsgrenzen |
| Dieses Dokument | Einzige aktuelle Paketfolge, Restarbeit, Abhängigkeiten und Abschlusskriterien |
| [README.md](README.md) | Initiative und Nachweisregister abgeschlossener lokaler Pakete U1a–U1y |
| [Gesamtvorlage](RESTABDECKUNG_GESAMTVORLAGE.md) und dortiges Entwurfsverzeichnis | Bestätigte Fachregeln und Gestaltung; keine konkurrierende Ausführungswarteschlange |
| Einzelne U1-Paketdokumente | Technischer Vertrag, tatsächlich ausgeführte Tests, Grenzen des jeweiligen Pakets |
| [FINDINGS.md](FINDINGS.md), [PAKETREGISTER.csv](PAKETREGISTER.csv) | Historische 141 Befunde und primäre U1–U6-Zuordnung; keine aktuellen Erledigt-Markierungen |
| [COMPLETION_PLAN.md](COMPLETION_PLAN.md) | Historischer Auditplan K0–K6, nicht der Umsetzungsplan U1–U6 |

Aktuelle Nutzeraufträge gehen vor. Bestätigte Fachregeln bleiben massgeblich;
dieser Plan ändert keine davon. Bei Widerspruch zwischen Regel und Code den
konkreten Unterschied im betroffenen Paket festhalten. Nur eine tatsächlich
fehlende Fachentscheidung gezielt erfragen; F1/F2/R13 nicht erneut insgesamt abstimmen.
Alte Übergaben und datierte «Nächstes»-Absätze sind Verlauf, keine Arbeitsaufträge.

## Gesicherter Stand und Statusbegriffe

App-Basis: `3b85caa` auf `codex/u1y-onboarding-delivery`, separate jüngste
Migration `9405a7a`. Davor U1x `95c213a` / Migration `2c288ba`, U1w `536242d`,
U1v `74077f0` / Migration `24e68fc`. Die Dokumentationskonsolidierung baut auf
dieser Kette auf. Tatsächlichen Branch, HEAD, Vorfahren und lokale Änderungen
bei jedem Einstieg prüfen; niemals wegen eines älteren Übergabetextes zurücksetzen.

Zwei getrennte Zustände verwenden:

- **Lokale Umsetzung:** geplant → bereit → in Arbeit → lokal geprüft.
- **Externe Abnahme:** nicht erforderlich / offen / belegt. «Offen» ist kein
  Nachweis eines Fehlers, «lokal geprüft» kein Nachweis von Produktionsreife.

U1a–U1y sind lokale Pakete mit den im README und ihren Einzelunterlagen genannten
Prüfergebnissen. Diese Ergebnisse werden hier nicht zu einem neuen Gesamttest
zusammengezählt. U1 enthält weiterhin offene Befunde, Fachverträge und Abnahmen.
U2–U6 folgen im aktuellen lokalen Fortsetzungsauftrag. Ausstehende externe
Abnahmen sind keine pauschale Sperre fuer unabhaengige lokale Pakete.

## Abschlusssteuerung ab 11.11.2026

Nach U4-08 gilt die [endliche Restliste](ABSCHLUSS_RESTLISTE.md) mit dem
[Register aller 141 Befunde](ABSCHLUSSREGISTER.csv). Vor Veröffentlichung acht
Ergebnisgruppen; reine Strukturarbeiten separat. Die Tabelle unten bleibt
Gesamtrahmen, historische Paketnachweise bleiben erhalten. Kein neuer Gesamtaudit
und keine fortlaufend erweiterte Refactoringfolge. Ein fehlender Nachweis ist
kein automatisch aktueller Fehler; vorhandene Belege zuerst abgleichen.

## Gesamtfolge U1–U6

| Bereich | Noch zu lieferndes Ergebnis | Abhängigkeit / Abschlussnachweis |
|---|---|---|
| U1 Zugang und Datenschutz | Restliste unten: Cache, Sichtbarkeit, Rollen-/Feldrechte, Recovery und Abnahmen | Alle betroffenen Einstiege serverseitig abgesichert; lokale Negativtests und relevante externe Nachweise |
| U2 Datenintegrität und Geldflüsse | B01, F3–F7, G1–G3, K1 in kleinen Transaktionspaketen umsetzen: Zahlungszuordnung, Forderungen, Erstattung, Zuschuss, Teilstorno, Jahreswechsel | Benötigte U1-Rechteverträge; Summenerhalt, atomare Fehlerfälle, Wiederholung und Parallelität einschliesslich PostgreSQL |
| U3 Fachabläufe und Wiederaufnahme | Event, Beiträge, Merch, Dokumente/Drive und Revision je als zusammenhängender Ablauf; B02 nur persönliche Anzeige | Jeweils nötige U1-/U2-Grundlage; Erfolg, Zurück, Abbruch, Fehler, Wiederholung und parallele Änderung geprüft |
| U4 Gemeinsame Oberfläche | Bestätigte Entwürfe pro Ablauf in gemeinsame Komponenten und vollständige Seiten überführen | Mit U3 pro Ablauf; Mobil/Tablet/Desktop, hell/dunkel, Fokus, Scrollen und Eingabeerhalt abnehmen; ausstehende Inhaltsrechte separat |
| U5 Performance und Betrieb | Messbare Verbesserungen, PWA-Updates, Mail-/Drive-Fehlerbehandlung und Betriebsevidenz | Begleitend; Vorher/Nachher-Messung und [Betriebsnachweise](OPERATIONS_EVIDENCE_REGISTER.md), keine unautorisierten Live-Prüfungen |
| U6 Altlasten und Pflege | Überholte Wege, Assets und Dokumente nach Ersatz entfernen; Merch-Daten erhalten | Erst nach jeweiligem Ersatz in U3/U4; Aufrufer, Weiterleitungen und alte Clients prüfen, Datenmigration separat; Game nicht Bestandteil |

U1 und U2 liefern Grundlagen. Eine noch ausstehende Geräteabnahme blockiert nicht
automatisch unabhängige lokale Arbeit; die konkrete Abhängigkeit entscheidet.
U3/U4 pro Fachablauf schneiden, keinen gesamten Rollen- oder UI-Umbau auf einmal starten.
Vor Umsetzung eines späteren Bereichs dessen bestätigten Entwurf aus dem
[Entwurfsverzeichnis](RESTABDECKUNG_GESAMTVORLAGE.md) lesen und ein begrenztes Paket ableiten.

## U1-Restfolge

Genau ein Paket ist **historischer Paketstatus; aktuelle Fortsetzung siehe Rekonstruktionsnachweis**. Weitere Zeilen sind geplante
Restarbeit; ihre Feinabgrenzung erfolgt anhand der genannten Quellen vor Codeänderungen.

| Reihenfolge / ID | Lokal | Umfang und Abschlusskriterium |
|---|---|---|
| 1 / **U1z** | lokal geprüft | Cache-Nutzertrennung A-010; vollständiger Arbeitsvertrag im nächsten Abschnitt |
| 2 / U1-R02 | lokal geprüft | A-026/A-037/A-042: Sichtbarkeit von Events, internen Bewertungen und Aggregaten konsistent machen. Eingabewechsel all/board, Board-Meeting-Regel, Listen/Detail/API/Kalender/Dashboard prüfen. Öffentliche Aggregate erlauben, interne Namen/Kommentare und geschützte Eventdetails nicht offenlegen. Bestehende Forderungen nicht durch unsichtbare Events verlieren. Quellen: FINDINGS, Rollenentscheidungen, Bewertungs- und Public-Entwurf. Lesergruppe am 18.10.2026 bestaetigt: alle Mitglieder mit Eventzugriff; [Nachweis](U1_R02_SICHTBARKEIT.md). |
| 3 / U1-R03 | lokal geprüft | A-071: Beleg-/Dokumentauswahl und manipulierte Schreibanfragen nach denselben Rechten filtern. Keine fremden Beträge, Beschreibungen oder Board-Eventnamen über Optionslisten. R13-Belegrechte berücksichtigen; keine neuen Rollen einführen. |
| 4 / U1-R04 | a–d lokal geprüft; externe Abnahmen offen | F2/R13 zunächst als explizite Aktion-/Rolle-/Feldmatrix mit Ist-Zuordnung und Negativfällen konkretisieren. Danach getrennte Folgepakete für Delegationen, sensible Felder und Dokumentrechte nummerieren; je Paket serverseitige Durchsetzung und Tests. Vorstand ist nicht Admin; Bereichsrechte, Organisator, Revision und Admin-Stellvertretung gemäss bestätigten Regeln. Revisionszustände mit U2/U3 koordinieren. Kein Gesamtumbau in einem Paket. |
| 4a / U1-R04a | lokal geprüft | Sechs Pass-/ID-Felder lesend fuer Reisekommissar mit Step-Up; Feld-/Rollen-/Fehlerregression. Vertrag: [Rechtematrix](U1_R04_RECHTEMATRIX.md). |
| 4b1 / U1-R04b1 | lokal geprüft | Grundlage und erste travel_documents-Freigabe; [Nachweis](U1_R04B1_BEREICHSFREIGABEN.md), Migration ee39355 separat. |
| 4b2 / U1-R04b2 | lokal geprüft | Finanz-Lese-/Bearbeitungsfreigaben mit Negativtests; Revisionseigenbestaetigung und Zustandsumbau bleiben R04d. |
| 4b3 / U1-R04b3 | lokal geprüft | Reisebereich fuer Reisekommissar/gezielte Freigabe; keine Ausweitung auf fremde andere Events. |
| 4b4 / U1-R04b4 | lokal geprüft | Merchbereich fuer Marketing/gezielte Freigabe an bestehenden Mutationswegen; Zielsystemwechsel bleibt U3. |
| 4c / U1-R04c | c1–c3 lokal geprüft, externe Abnahme offen | Dokumentklassifikation, Auswahl/Listen/Download/Mutationen; Altbestand am 18.10. bestaetigt: bis Klassifikation nur Systemadmin; direkte Drive-Abnahme separat. |
| 4c1 / U1-R04c1 | lokal geprüft | Datei-/Ordnerpolicy und Historie, gemeinsame Servicepruefung; Migration separat. Vertrag U1_R04C_DOKUMENTRECHTE.md. |
| 4c2 / U1-R04c2 | lokal geprüft | Adminzuordnung und durchgaengige Route-/Service-/UI-Grenzen einschliesslich Altbestand und Archiv. |
| 4c3 / U1-R04c3 | lokal geprüft | Referenz-/Aufbewahrungspruefung vor endgueltigem Loeschen; Abschlussregression, direkte Drive-Abnahme bleibt extern. |
| 4d / U1-R04d | lokal in U2-04b/c; externe Abnahmen offen | Revisions-Pruefstand und begruendete Ruecknahme, Admin-Stellvertretung; keine reine Rollenlockerung. |
| 5 / U1-R05 | a–c lokal geprüft, externe Abnahmen offen | F1-Restvertrag für Linkzwecke, Adresse/Aktion, Ablauf, Ersatz, Einmalverbrauch und Kontolebenszyklus gegen U1o/q/r/v/y abgleichen. Nur nicht abgedeckte Wege umsetzen, Altlinks ausdrücklich behandeln. A-084-Mailnormalisierung lokal abgeglichen, siehe [Mitgliederdaten](ABS_01_MITGLIEDERDATEN.md). Bestehende Kollisionsgrenzen erhalten. U1w/x/y-Bestätigungen und versionierte Login-Identitäten erhalten. |
| 5a / U1-R05a | lokal geprüft | Hauptadressbindung der Reset-/Aktivierungslinks, Altlinks und Adresswechsel; Vertrag U1_R05_LINKRESTVERTRAG.md. |
| 5b / U1-R05b | lokal geprüft | Einheitliche Hauptmailnormalisierung, Lookup und DB-Eindeutigkeit ohne Kontozusammenlegung. |
| 5c / U1-R05c | lokal geprüft | Persistierte Resetlink-Ausgabe vor gebundenem Versand, kontrollierter Zustellstatus. |
| 6 / U1-R06 | lokal geprüft | A-121: irreführenden Backup-Code-QR-Export beseitigen oder durch nachweislich dekodierbare lokale Ausgabe ersetzen. Vor Code den gewählten minimalen Weg dokumentieren; kein externer QR-Dienst, keine Code-Leaks in Logs/Cache. U1u-Einmalanzeige erhalten. |
| 7 / U1-R07 | lokal geprüft, Hosting-Abnahme offen | F1-Admin-Notfallweg: lokaler Ablauf und synthetischer Wiederherstellungsnachweis für den einzigen Admin, Backup-Codes und technische Wiederherstellung über eigenes Hosting. Kein zusätzlicher Admin, kein Schlüsselwechsel. Tatsächliche Hosting-Abnahme separat autorisieren. |
| 8 / U1-R08 | lokal abgeglichen; U1 offen | U1-Abschlussabgleich: verbleibende Rechte-/Recovery-/Widerrufsfälle und externe Nachweise zusammenführen. Offene Punkte nicht durch einen grünen SQLite-Lauf schliessen. |

## Bereite Fortsetzung U2

U1-R08 ist lokal abgeglichen ([Nachweis](U1_R08_ABGLEICH.md)). U1 bleibt offen;
R04d ist lokal mit dem Revisionszustand in U2-04b/c umgesetzt. Externe Abnahmen bleiben
in der Nachweistabelle. Keine neue Produktions- oder Datenkorrekturfreigabe.

| Paket | Lokal | Begrenzter Auftrag |
|---|---|---|
| U2-01 / A-057, A-058 | lokal geprüft | Rappengetreue Buchungseingaben; Datum/Jahr zentral fuer Anlage/Bearbeitung/Import pruefen, verstaendliche Feldfehler. B01, BUCHHALTUNG_PRAXISABGLEICH.md, BUCHHALTUNG_PROZESSE_ENTWURF.md und Accounting-Capability lesen. Keine historischen Werte verschieben. |
| U2-02 / A-060, A-061, A-062 | in Teilpakete aufgeteilt | Atomare Importverbuchung, Richtung/Mitglied/Forderung, konsistente Korrektur mit erhaltenem Zahlungsstand; Summenerhalt und Wiederholung. Vor Code fein abgrenzen. |
| U2-02a / A-060 | lokal geprüft | Eine Transaktion fuer Haupt-/Aufrundungsbuchung, Forderung, Alias und Bankstatus; Fehler und Wiederholung ohne Teilbuchung. Zeilensperren lokal vorbereiten, PostgreSQL-Nachweis extern. |
| U2-02b / A-061 | b1/b2 lokal geprüft | Richtung/Mitglied/Forderung und explizite Rest-/Aufrundungswahl nach F5/B01; keine automatische Aufrundung. |
| U2-02b1 / Einzelposten | lokal geprüft | Gemeinsame Richtungs-/Konto-/Mitglied-/Eventpruefung, explizite Aufrundung, keine automatische Bankzahler-Aliasvergabe. |
| U2-02b2 / B01/F5 | lokal geprüft | Persistierte Mehrfachzuordnung mit summenerhaltendem offenen Rest bzw. Rueckzahlungsbedarf; Zahlung fuer mehrere Forderungen/Mitglieder, keine zweite Bankbewegung. Schema/Migration separat; Einzelpostenweg integrieren, Historie nicht umdeuten. |
| U2-02c / A-062 | c1/c2 lokal geprüft | Versionsgebundene Ruecknahme und Rueckzahlungsabgleich implementiert. [Vertrag/Nachweis](U2_02C_ZUORDNUNGSKORREKTUR.md). |
| U2-02c1 | lokal geprüft | Atomare Ruecknahme mit Grund, Historie, Forderungsabgleich und aktiven Auswertungen. |
| U2-02c2 | c2a/c2b lokal geprüft | Eingang und tatsaechlichen Ausgang getrennt abgleichen. |
| U2-02c2a | lokal geprüft | Bestaetigter Ueberschuss auf 3620, mit Ruecknahme und offenem Rueckzahlungsbedarf. |
| U2-02c2b | lokal geprüft | Tatsaechliche Rueckzahlung auf 6710; Teilbetraege, Ruecknahme und Jahreswechsel ohne automatische Ueberweisung. |
| U2-03 / A-063, A-064, A-065 | a/b lokal geprüft | Importidentitaet, unvollstaendige Sammelbewegungen und sichere Parserfehler; kein erfundener Betrag. |
| U2-03a / A-064, A-065 | lokal geprüft | Strikte Zahlen-/CSV-/Sammelpruefung ohne erfundene Betraege oder Teilimport. |
| U2-03b / A-063 | lokal geprüft | Vollstaendige Referenzlos-Identitaet, gleiche Zeilen mehrfach erhalten, sicherer Wiederimport und explizite Altbestands-/Mehrdeutigkeitsgrenze. |
| U2-04 / R04d, A-059, A-066, A-069, A-070, A-073, A-074 | in Teilpakete gegliedert | Beleg-/Budget-/Revisionszustand, Historie und Abschlussgrenzen in getrennten Teilpaketen; bestaetigte F6/R13-Regeln. |
| U2-04a / A-059, A-066 | lokal geprüft | Offenes Jahr fuer Budget und Quelle/Ziel der Belegzuordnung durchsetzen; gemeinsame Jahres-Sperrgrenze fuer betroffene Mutationen und Revision. Keine Historie loeschen. |
| U2-04b / R04d, A-073, A-074 | lokal geprüft | Versionsgebundener Pruefstand, begruendete Ruecknahme/Wiederoeffnung, erhaltene Bestaetigungen/Kommentare, markierte Admin-Stellvertretung. |
| U2-04c / A-069, A-070 | c1/c2 lokal geprüft | Stabile Abschlusszahlen und versionsgebundener wiederholbarer Bericht, keine falsche Zustellgarantie. |
| U2-04c1 / A-069 | lokal geprüft | Eingefrorene Auswertungen/PDF, sichtbarer Vorjahresabgleich und erneute Vorlage bei Differenz. |
| U2-04c2 / A-070 | lokal geprüft | Persistierter versionsgebundener Berichtsauftrag und sichere Wiederholung ohne Doppelupload. |
| U2-05 / A-067, A-068 | lokal geprüft | Historische inaktive Konten erhalten und Kontosummen nach Richtung konsistent auswerten; eingefrorene Fassungen bewahren. |
| U2-06 / A-137 | lokal geprüft | Audit-Schreibfehler isolieren, ORM-Sitzung nutzbar halten; gespeicherten Fachzustand und tatsaechliches Ergebnis korrekt erhalten. |
| U2-07 / A-046 | lokal geprüft | Eventloeschung samt Teilnahme und Audit atomar; referenzierte Historie erhalten und Fehler ohne Teilverlust. |
| U2-08 / A-025 | lokal geprüft | BillBro-Betragseingaben vor Mutation validieren: Format, Endlichkeit, Rappen und Wertebereich; Feldfehler statt Teilzustand. |
| U2-09 / A-029 | lokal geprüft | Bereinigungs-Undo gegen spaetere Fachwerte und Mehrtab-Konflikte absichern; keine fremde Teilnahme loeschen. |
| U2-10 / A-033 | lokal geprüft | Organisationswechsel von Teilnahme trennen; vorhandene Angaben/Finanzwerte erhalten und keine automatische Zusage behaupten. |
| U2-11 / A-053 | lokal geprüft | Merch-Preise rappengetreu und nichtnegativ validieren; Fehler ohne Teilmutation, bestehende Ausfuehrungspreise bewahren. |
| U2-12 / A-031 | lokal geprüft | Rappengenau/summengleich, Restrappen nach groesstem Rechenrest, Gleichstand nach Mitglied-ID. Keine automatische Neuberechnung alter Abschluesse. |
| U2-13 / A-051 | lokal geprüft | Merch-GETs ohne ORM-Relationsmutation; aktive Varianten als getrennten Anzeige-Kontext gebuendelt laden, historische/inaktive Bestellreferenzen bewahren. |
| U2-14 / A-050, A-054 | lokal geprüft | Varianten stabil pflegen statt loeschen, Auswahl normalisieren, mehrdeutigen Altbestand erhalten und explizit sperren; Bestellreferenzen und historische Eigenschaften bewahren. |
| U2-15 / A-055 | lokal geprüft | Bestehende Positionspreise beim Bestellbearbeiten erhalten; unveraenderte Wiederholung ohne Neuverpreisung, Aenderungen und finanzielle Grenzen explizit pruefen. |
| U2-16a / A-049 | lokal geprüft | Gemeinsame atomare Status-/Forderungstransaktion, Zahlungserhalt und gesperrte einfache Rueckschritte; 119 Tests. Runden-/Korrekturmodell bleibt separat. |
| U2-17a / A-023, A-024 | lokal geprüft | Direkte Teilnahme-/Zahlweg-/Resetmutationen bei Abschluss, Anteilen oder Forderungen gesperrt; 160 Tests. F3/F4-Korrektur bleibt eigener Folgeauftrag. |
| U2-17b / F3, F4 | in Teilpakete aufgeteilt | Unbezahlte BillBro-Korrektur: Grund, versionierte Vorher-/Nachher-Vorschau, Bestaetigung durch Organisation und erhaltene Forderungshistorie. Migration separat; bezahlte Faelle und deren Finanzbestaetigung anschliessend. BILLBRO_INTERAKTION.md und REVISION_KORREKTUR_ENTWURF.md vor Code lesen; keine automatische Benachrichtigung. |
| U2-17b1 | lokal geprüft | Unbezahlte Gesamtbetrag-/Zahlwegkorrektur mit Vorschau, Grund und vollstaendiger Forderungshistorie. Migration 3f16cb4 separat; 139 Tests, nach Ergaenzung 41. |
| U2-17b2 | lokal geprüft | Restaurantrechnung im unbezahlten Korrekturweg: GGL-Folgen vor Bestaetigung zeigen und atomar speichern. Gebrochene Raenge/Punkte korrekt im Schema abbilden, Migration separat. Teilnahme/Ess-Typ anschliessend b3; bezahlte Faelle separat. |
| U2-17b3a | lokal geprüft | Ess-Typ-Korrektur vorhandener Anwesender im unbezahlten Vorschau-/Historienweg; Auswirkungen auf alle Anteile/Forderungen, unveraenderte GGL-Werte. Danach b3b tatsaechliche Anwesenheit von urspruenglichem RSVP trennen. |
| U2-17b3b | lokal geprüft | Anwesenheit/RSVP getrennt; Vorschau, Anteile/Forderungen/GGL und Historie. Migration 3f09db1 separat; 230 Tests, Anschluss 47/40, abschliessend 23. Keine erfundene Antwort; PostgreSQL/Geraete offen. |
| U2-17c0 / B01, G1 | lokal geprüft | Private Zahlungen sind unbekannt: paid=0 allein nicht als unbezahlt behandeln. Fuer unbezahlte Korrektur eines privaten Ausgangsfalls ausdrueckliche Aussage nach Klaerung und Vermerk verlangen, an Vorschau binden und historisieren. Keine allgemeine private Zahlungsbestaetigung neu einfuehren. |
| U2-17c1 / F3, K1 | lokal geprüft im Vereinsumfang | Bezahlte Vereinskorrektur bei unveraendertem Zahlweg/Glaeubiger fein abgrenzen und umsetzen: Zahlungsnachweise erhalten, Mehrforderung/Rueckzahlungsbedarf sichtbar, Bestaetigung durch berechtigte Finanzrolle. Vor Code Zahlungs-/Erstattungsmodell gegen bestaetigte F3/K1-Quellen konkretisieren; Migration separat. Private Faelle folgen B01/B02/G1 (keine allgemeine Zahlungskontrolle; Legacy-Eingangsbestaetigung in B02 ersetzen); bezahlter Glaeubigerwechsel bleibt eigenes Folgepaket. |

| U2-17c1a | lokal geprüft | Bezahlten Vereinsentwurf mit gebundenem Zahlungsstand/Vorschau speichern und zurueckziehen; bisherige Abrechnung bleibt wirksam. Finanzrolle liest mit Eventzugriff. Migration separat, keine Freigabeaktion. Vertrag U2_17C_ZAHLUNGSERHALT.md. |
| U2-17c1b | lokal geprüft | Finanzielle Bestaetigung des aktuellen Entwurfs, erhaltene Forderungs-/Zahlungs-IDs und eigenstaendiger Rueckzahlungsbedarf mit K1-Abgleich; erst nach c1a und konkretisiertem Erstattungsmodell. |

| U2-17c1b1 | lokal geprüft | Zahlungsbilanz und Journalgrundlage fuer Forderungsrueckzahlungen; Bruttoeingang erhalten, aktive Ausgaenge getrennt, konsistente Nettobilanz und Ruecknahme. Migration separat. Noch keine Finanzfreigabe. |
| U2-17c1b2 | lokal geprüft | Aktuellen Vereinsentwurf finanziell bestaetigen und korrigierte Forderungen unter derselben ID erhalten; Rueckzahlungsbedarf separat anzeigen und echte Ausgaenge auf 6710 abgleichen. |

| U2-17c2 / G1, F4 | lokal geprüft im Zahlweg-/Rücknahmeumfang | Bezahlten Glaeubigerwechsel mit ausdruecklich dokumentiertem realem Ausgleich konkretisieren. Private Zahlungen unbekannt; keine automatische Umbuchung oder doppelte Forderung. |

### Aktuelle Fortsetzung nach B02

| Paket | Lokal | Begrenzter Auftrag |
|---|---|---|
| U3-01 / B02 | lokal geprüft | Eigene private Betragserinnerung aus-/wiederanzeigen, Betrag/Empfaenger im Event erreichbar lassen. Aenderung von eigenem Betrag/Empfaenger zeigt Erinnerung erneut; reine Textaenderung nicht. Legacy-Privatbestaetigung ersetzen, keine verifizierten Zahlungsstaende oder Vereinsbuchung erzeugen. BUCHHALTUNG_PRAXISABGLEICH B01/B02 und FINANZ_ERGAENZUNG_ENTWURF lesen; Schema/Altbestand vor Code konkretisieren, Migration separat. |

B02-Abschluss: [Vertrag und Nachweis](U3_01_PRIVATE_ERINNERUNG.md), 122 Python-
und 24 JavaScript-Tests am 10.11.2026 bestanden; Migration b9727e4 separat.

| Paket | Lokal | Begrenzter Auftrag |
|---|---|---|
| U3-02 / GGL-Dashboard | lokal geprüft | Dashboard setzt user_rank derzeit aus enumerate(season_ranking) statt aus dem berechneten rank. Bestehende Gleichstandsregel aus DOMAIN und U2_17B_BILLBRO_KORREKTUR lesen; Dashboard an GGLService-Rang angleichen. Regression fuer Gleichstand, normalen Rang und fehlende Wertung; keine historische Neuberechnung, keine Migration. UI-Cache-Buster und Dokumentation aktualisieren. Danach G1/weitere Restpakete nach Abhaengigkeiten fein abgrenzen. |

U3-02 lokal geprueft: [Nachweis](U3_02_GGL_DASHBOARD.md), 61 Python-/24 JS-Tests.

| Paket | Lokal | Begrenzter Auftrag |
|---|---|---|
| U3-03a / A-041, F8 | lokal geprüft | Bewertungs-Schreibrecht fuer Neuanlage/Bearbeitung und Formularanzeige vereinheitlichen: nur tatsaechlich Anwesende nach dem Anlass; keine Frist nach hinten, keine Organisatorausnahme. F8-Entscheidungen und Anwesenheitsvertrag lesen. Vorzeitige/manipulierte POSTs und nachtraeglich Abwesende sperren; erhaltene Bewertungen und interne Leserechte unveraendert. Optionalitaet/Aggregation, Eingabeerhalt A-036 und Reminder A-045 bleiben eigene Folgepakete. Keine Migration. |

U3-03a lokal geprueft: [Vertrag und Nachweis](U3_03_BEWERTUNG.md), gemeinsame
Schreibpruefung fuer Vergangenheit/tatsaechliche Anwesenheit. Keine Migration.

| Paket | Lokal | Begrenzter Auftrag |
|---|---|---|
| U3-03b / A-036 | lokal geprüft | Bewertungs-Eingaben und feldbezogene Fehlermeldungen bei ungueltigem Erstellen/Bearbeiten erhalten; Eventdetail und Bereinigung pruefen. F8-Schreibrechte aus U3-03a und interne Rueckkehrziele bewahren. Keine Gueltigkeit fuer fehlerhafte Werte behaupten, keine sensiblen Textwerte in URL/Logs; keine Zahlung oder automatische Benachrichtigung. Optionalitaet/Aggregation und A-045 weiterhin separat. Vor Code Render-/Formularvertrag konkretisieren. |

U3-03b: [Vertrag und Nachweis](U3_03B_EINGABEERHALT.md). Gebundene Fehlerformulare
statt Eingabeverlust, inklusive Eventbindung in der Bereinigung.

| Paket | Lokal | Begrenzter Auftrag |
|---|---|---|
| U3-03c / A-045 | lokal geprüft | Bewertungsreminder aus denselben erlaubten Aktionen wie F8 ableiten: deaktivierte/unveroeffentlichte/zukuenftige Events und unberechtigte Mitglieder nicht erreichen; internen kanonischen Link auf tatsaechliches Formular verwenden. Inaktive Mitglieder, abwesende und bereits Bewertete ausschliessen. Bestehendes UTC-Vortagsfenster/MONATSESSEN erhalten; Tests mit ersetztem Transport und eingefrorener Uhr, keine echten Nachrichten. Wiederholungsvertrag ohne erfundene Genau-einmal-Garantie dokumentieren. |

U3-03c: [Vertrag und Nachweis](U3_03C_BEWERTUNGSREMINDER.md), erlaubte
Empfaenger/Aktionen und registrierter Formularlink; keine realen Nachrichten.

| Paket | Lokal | Begrenzter Auftrag |
|---|---|---|
| U3-03d1 / F8 | lokal geprüft | Optionale Getraenke-/Servicebewertungen: zuerst technischen Schema-/Berechnungsvertrag und alle Leser konkretisieren. Beide Felder nullable, Essen Pflicht; bestehende Werte erhalten. Mittel nur aus vorhandenen Kategorien, jede Bewertung fuer Restaurantgesamtwert gleich gewichten (auch ueber Besuche); keine Null-Ersatzwerte, Kategorienanzahl korrekt. Model/Event/API/oeffentliche und interne Aggregationswege synthetisch pruefen, Migration separat mit Datenerhalt/NULL-Downgradegrenze. Formular-/Resetbedienung folgt d2, keine vorgezogene halbe Freigabe im Formular. Quellen F8-Entscheidungen, Public-Entwurf, FINDINGS/DOMAIN. Keine historischen Neuberechnungen oder Produktionsmigration. |

U3-03d1: [Vertrag und Nachweis](U3_03D_OPTIONALE_BEWERTUNG.md). Migration 5ef7fed
separat; gemeinsame NULL-sichere Auswertung und fehlend-Anzeige.

| Paket | Lokal | Begrenzter Auftrag |
|---|---|---|
| U3-03d2 / F8 | lokal geprüft | Getraenke/Service als optional beschriften, nicht bewertet auswaehlen/zuruecksetzen und NULL speichern; Essen bleibt Pflicht. Eventdetail/Bereinigung/Bearbeiten mit Eingabeerhalt, Validierung nichtleerer Werte 1–5, eigene Kategorieanzahlen bei Event und Restaurantaggregaten sichtbar. Oeffentlich nur Aggregate/Anzahlen, keine Einzelwerte/Namen/Kommentare. D1-Migration vor spaeterem Rollout erforderlich; hier nur lokal synthetisch. |

U3-03d2: [Nachweis](U3_03D_OPTIONALE_BEWERTUNG.md), optionale Formulare mit
Reset-Auswahl und Kategorieanzahlen. D1-Migration bleibt separate Rolloutvoraussetzung.

| Paket | Lokal | Begrenzter Auftrag |
|---|---|---|
| U2-17c2a / G1, F4 | lokal geprüft | Bezahlten Zahlweg-/Glaeubigerwechsel technisch abgrenzen: G1 in BUCHHALTUNG_PRAXISABGLEICH, FINANZ_ERGAENZUNG_ENTWURF und U2_17C_ZAHLUNGSERHALT gegen aktuelle Forderungs-/Bank-/Erstattungsmodelle lesen. Zuerst Ausgleichsvertrag je Beteiligtem fuer privat→Verein, Verein→privat und privat→anderes Mitglied definieren; bestehende reale Zahlungsevidenz und Eigenanteil erhalten. Unbekannte Privatwerte nicht als null behandeln. Kleinsten eigenstaendigen Vorbereitungs-/Vergleichsschritt ohne aktive neue Zahlungsaufforderungen ableiten und mit Tests/Nachweis umsetzen; spaetere Finanzfreigabe getrennt. Fehlende konkrete Fachentscheidung gezielt benennen, keine automatische Umbuchung/Ueberweisung, Migration ggf. separat. |

G1-Buendel [Vertrag/Nachweis](U2_17C2_GLAEUBIGERWECHSEL.md): bestehende
Entwurfsablage und getrennte Erstaktivierung erweitert. Neue Restforderungen
wirksam, historische Bankbewegungen unverändert; reale Ausgänge separat abgleichen.

| Paket | Lokal | Begrenzter Auftrag |
|---|---|---|
| U2-17c2a1 | lokal geprüft | Vergleich aller drei Wechselrichtungen, Eigenanteil, unbekannte Privatwerte, belegter Vereins-Brutto-/Rueckfluss-/Nettostand; Rechnung/Gesamtbetrag unveraendert. |
| U2-17c2a2–a3 | lokal geprüft | Vorschau/Speichern/Ersetzen/Rueckzug mit wiederholbarer, zugangs-/versionsgebundener Historie; bestehender Vereinsworkflow isoliert. Migration separat. |
| U2-17c2b | lokal geprüft | Finanz-Klaerungsstand bestaetigen oder mit Grund zurueckgeben; unvollstaendige/inkonsistente Evidenz sperrt Bestaetigung. Reviewnachweis bleibt bei Ersetzung erhalten; noch keine Aktivierung. |
| U2-17c2c / G1 | lokal geprüft | Erste wirksame Aktivierung aller drei Richtungen, alte Claim-/Bankhistorie erhalten, neue nominale Anteile mit getrennter Anrechnung, offene Rückzahlungen/Auslagen und tatsächlicher Bankabgleich auf 6710/6100. Finanzrechte, Stale/Rollback/Retry und separate Migration b67e82e. [Nachweis](U2_17C2_GLAEUBIGERWECHSEL.md). |
| U2-17c2d / G1 | lokal geprüft | Finanzrücknahme mit erhaltenen Claim-/Bank-/Review-IDs, expliziter erneuter Privatklärung, reaktivierten Originalanteilen und getrennten 3620-/6710-Gegenposten. Folgewechsel nach tatsächlicher Erledigung; Jahres-/Quellschutz und wiederholbarer Rollback. Separate Migration 3dca007. [Nachweis](U2_17C2_GLAEUBIGERWECHSEL.md). |
| U2-18 / Merch, G2/G3/K1 | a/b/c1/c2/d/e lokal geprüft; Cutover/externe Abnahmen offen | Merch-v2-Zielbasis und bestätigte Zuschuss-/Zahlungsregeln zusammenführen; kein Legacy-Umbau zu einer dritten Generation. Quellen und Vertrag: [U2-18](U2_18_MERCH_RUNDEN.md). |
| U2-18a | lokal geprüft | V2-Modellbasis c90082e, separate Migration 8a3bbe8 mit erhaltenen Legacy-IDs/Forderungen. Katalog, Rundenaufbau, eigene verbindliche OPEN-Bestellung mit Änderung/Storno, Sperren, genaue Preis-/Zuschussvorschau und definitive v2-Claims samt bestehendem 3400-Bankabgleich. Kein Cutover oder vorgetäuschter Lieferabschluss. |
| U2-18b / G2/G3/K1 | lokal geprüft | Rechnungs-/Mengenklassifikation, genaue Zuschussaufteilung je Mitglied, reale 6650/6660-Teilzahlungen auch je Position, bestätigte kommerzielle Gutschrift, getrennte 3620-/6710-Rückflüsse und Bankrücknahme. Originalbank-/Rechnungs-/Claimdaten erhalten, offene Zahlungsjahre, Rechte/Stale/Rollback/Retry; separate Migration ea1ba00. [Nachweis](U2_18_MERCH_RUNDEN.md). |
| U2-18c1 / Warenjournal | lokal geprüft | Wareneingang, Teilübergabe, Mitglieder-/Lieferantenretoure und Gegenkorrektur ohne Löschung. Mengen auf nicht stornierte Positionen begrenzt, physische Retoure vor Gutschrift, Zahlungs-/Übergabestand getrennt und nach Bankrücknahme aktuell. Signierte zustandsgebundene Requests, Rechte/CSRF/Idempotenz/Rollback/Retry; Migration ae40c48 separat. [Nachweis](U2_18_MERCH_RUNDEN.md). |
| U2-18c2 / Ersatz und Rundenschluss | lokal geprüft | Bestehendes c1-Mengenjournal erhalten und Rundenschluss erst bei tatsächlich erledigten Bestellungen sowie ohne offene Liefer-/Erstattungsfälle. Ersatzartikel/-ausführung mit konkreten Preis-/Zuschuss-/Nach-/Rückzahlungsfolgen ausdrücklich vom betroffenen Mitglied bestätigen lassen, bevor Verwaltung übernimmt. Keine Lieferantenzustimmung oder Übergabe erfinden. Bestehende b-Rechnungs-/Bank-/Gutschrifthistorie erhalten; vor Code Lifecycle/Versionen/Rückschritte/Einmalübernahme definieren, dann zusammenhängenden UI-/Serviceblock mit Rechten, Geld-/Mengen-/Stale-/Rollback-/Retrytests und separaten Migrationen liefern. |

| U2-18d / Vollständiger Lieferantenausfall | lokal geprüft | Bestätigte Sammelbearbeitung aus MERCH_VERWALTUNG_ENTWURF: alle betroffenen Rechnungen und Mitglieder vorab vergleichen, reale Lieferantenklärung und physische Retouren prüfen, dann atomare Finanzübernahme mit Originalhistorie, unabhängigen Rückflüssen und Abschlussableitung. Vertrag/Nachweis in U2_18_MERCH_RUNDEN.md. |

| U2-18e / Vorhandene Lieferantenbelege klassifizieren | lokal geprüft | Noch unklassifizierte v2-Lieferantenbelege mit vorhandener ID/Drive-Referenz finanziell zuordnen statt neue Platzhalter oder doppelte Rechnungen zu erzeugen. Bestehende create_invoice- und Dokumentrechte vor Code prüfen; konkrete Positionen/Lieferant/Referenz/Datum, summengleiche Vorschau und getrennte Bestätigung, Rechte/Stale/Retry/Rollback, Klassifikation nur einmal. Fehlende Datei weiter kein Hindernis; keine erfundenen Altbeträge und kein Legacy-Cutover. Abschlussblockade bei unklassifizierten Belegen erst nach tatsächlicher Zuordnung aufheben. Kein Produktionszugriff, Schema nur bei belegtem Bedarf separat. |

| U4-01 / A-002: Gemeinsame Bereichsnavigation | lokal geprüft | Bestätigten Rahmen (Dashboard/Events/GGL/Verein und separates Kontomenü) aus RESTABDECKUNG_GESAMTVORLAGE und SEITENGELTUNG lesen. Gemeinsames Navigationsmodell/Bereichszuordnung für Sidebar und Bottom-Nav statt divergenter Prefix-Bedingungen; Buchhaltung, Dokumente und Merch einschliesslich tiefer Unterseiten dem Verein zuordnen, Event-Erstellung unter admin und BillBro/Bewertungen Events, Kontoseiten ausserhalb der Hauptbereiche. Semantischer aktiver Link, kein neues CSS/Layout/Rollenrecht. Registrierte Endpunkte und reale erfolgreiche/Fehlerseiten synthetisch prüfen; kein Browser-/Gerätenachweis behaupten. |

| U4-02 / A-003: Tab-URL und Browserhistorie | lokal geprüft | static/js/v2/tabs.js und alle Standard-Tab-Verwendungen sowie Hamburg gegen FINDINGS A-003 und bestätigten Rahmen lesen. Gemeinsame Auflösung von URL/Standard-/unbekanntem/bedingt fehlendem Tab; Zurück/Vorwärts von und zu URL ohne tab stellt Auswahl/Panel wieder her. Scroll-/Filter-/Querykontext und forceNavigation für servergeprüfte Ziele erhalten, kein Auth-/Rechtebypass. Bestehende JS-Testmöglichkeiten und serverseitige Standardauswahl berücksichtigen; sinnvolle synthetische History-/DOM-/Fehlerregression, PWA/Dokumentation/Commit. A-004 Tastatur-/ARIA-Modell separat, keine vorzeitige Browser-/Screenreaderabnahme. |

| U4-03 / A-004: Tab-Semantik und Tastatur | lokal geprüft | Auf U4-02 aufbauen: W3C-APG-Tab-Vertrag primär nachlesen, echte Seitenlinks von lokalen Widgets unterscheiden; vollständige Zuordnung Tab/Panel, Zustände und Tastatur/Fokus für sieben Standardseiten und Hamburg. Manuelle Aktivierung mit Pfeilen/Home/End zum Fokus und Enter/Leertaste zur Auswahl, native Server-/Step-Up-Ziele erhalten; kein Auswahlwechsel bei reinem Fokus. Ohne JS bleiben Standardlinks erreichbar. Keine neue Klasse/Styles, kein Rechte-/Historybypass; DOM-/Key-/Fokus-/Rohformregression und ehrliche Browser-/Screenreadergrenze. |

| U4-04 / A-005: Gemeinsame Filter-/Disclosure-Steuerung | lokal geprüft | Bestehende bindDisclosure/collapseDisclosure*-Kopien in events/index.html, events/detail.html, ggl/index.html, accounting/index.html und accounting/stats.html gegen A-005 und bestätigte UI-Muster lesen. Kleinen gemeinsamen JS-Baustein mit expliziten Data-Attributen und vorhandenen Storage-Keys ableiten, Filter-/Reset-/Aktionskontext und Standards/Fehler-Eingabeerhalt bewahren. Keine neuen Klassen/Rechte/Trackingwerte; Storagefehler müssen native Details/Links/Forms funktionsfähig lassen. Unabhängige Instanzen, Wiederinitialisierung bei bestehenden AJAX-Inhalten, Modifier und Fehlerfälle synthetisch prüfen; keine neue Browserabnahme behaupten. |

| U4-05 / A-006: Gemeinsame Icon-Makros | lokal geprüft | Kleinen fachlich neutralen Teil von A-006 abgrenzen: vorhandenes partials/_lucide_icon.html und lokale lucide_icon-Makros/Imports samt Aufrufvarianten inventarisieren. Zuerst Signatur-/Markup-/Sprite-/Accessibility-Vertrag und begrenzte Migrationsgruppe definieren, dann echte gleiche Varianten konsolidieren. Bestehende Klassen, Grössen, dekorative/benannte Icons und Spritepfade erhalten; keine neue visuelle Komponente, kein allgemeiner Template-/CSS-Umbau. Abweichende Signaturen dokumentiert bewahren. Reale Renderproben und Aufrufinventar, PWA/Anker/Handoff/lokaler Commit; Browserabnahme und weitere A-006-Komponenten getrennt offen. |

| U4-06 / A-008: Asset-Konsistenzprüfung | lokal geprüft | Vorhandene build_css.py/fingerprint_assets.py/update_pwa_version.py, Manifest und konkrete Template-/SW-Referenzen inventarisieren. Einen begrenzten offline ausführbaren Prüfvertrag vor Code festlegen: vorhandene Ziele, inhaltlich korrekte Hashkopien, konsistente PWA-Versionen/Referenzen und frisches CSS-Bundle. Kleine gemeinsame Prüfung mit verständlichen Fehlern und isolierten temporären Fixtures ableiten; bestehende CSS-/Sprite-Buildzuständigkeiten erhalten. Kein ungeprüftes Neu-Fingerprinten/Pruning von Live-Assets, keine visuelle CSS-Umstellung, keine Veröffentlichung. Ein-Befehl-Build und weitergehende Automatisierung erst nach belegter Zuständigkeit; A-006-Restkomponenten getrennt offen. |

| U4-07 / A-008: Deterministische Text-Fingerprints | lokal geprüft | U4-06-Prüfer und Buildzuständigkeiten lesen. Vor Code Bytevertrag für LF/CRLF-Checkouts und begrenzte Textassetgruppe (CSS/JS/HTML/SVG) festlegen; identische logische Quellen sollen identische kanonische Hashkopien erzeugen, Binärdateien bytegetreu bleiben. fingerprint_assets.py und ggf. Prüfer konsistent anpassen, temporäre LF-/CRLF-/Binär-/Retry-Fehlerfixtures. Manifest anderer Builder erhalten, keine ungeprüften Altdateien prunen, keine CSS-/Sprite-Neugenerierung oder visuellen Änderungen. Bestehende Live-LF-Hashes soweit möglich erhalten; automatisierter Gesamtbuild/Referenzsynchronisierung danach separat. |

| U4-08 / A-008: Gemeinsamer Asset-Build und Referenzabgleich | lokal geprüft | U4-06/07 und Zuständigkeiten/Abhängigkeitsgraph von CSS, allgemeinen Fingerprints, Offline-HTML, konkreten Template-/SW-Referenzen und Versionshelfer lesen. Vor Code begrenzten Ein-Befehl-Vertrag mit nachvollziehbarer Reihenfolge festlegen; generierte referenzierte Inhalte vor ihrem Hashabgleich aktualisieren, keine geratenen Wiederholungsschleifen. Vorhandene Builder/Fingerprinter/Prüfer wiederverwenden, Referenzen aus Manifest ableiten und mit read-only Check abschliessen. Isolierte temporäre Fixtures für Quell-/Versionsänderung, unveränderte Wiederholung, fehlende/fehlerhafte Eingaben und fremde Manifestzuständigkeiten. Keine pauschale Neugenerierung von Binärlogos/Sprite, kein Pruning/Deployment oder visueller Umbau; Fehler-/Teilschrittverhalten offen dokumentieren. |

| ABS-01 / A-001: aktive BillBro-Altwege | lokal geprüft | Kompatible Redirects statt fehlender Listen-/Rechnertemplates; PDF-Platzhalter ohne entferntes results-Ziel. Rechte/Query/POST-Rückwege mit 182 gemeinsamen Python-Prüfungen belegt. [Nachweis](ABS_01_BILLBRO_ALTWEGE.md). |
| ABS-01 / A-021, A-022, A-032: GGL-Abschlussabgleich | lokal geprüft | Vorhandene Exakttipp-/Gleichstandsbelege zugeordnet; konkrete Lücken bei direkten Tippänderungen, RSVP und Rechnungsreset geschlossen. Geschlossene Runde und Finanzkorrekturgrenzen erhalten. [Nachweis](ABS_01_GGL_ABGLEICH.md). Keine Bestandsneuberechnung oder A-040-Mitgliederpolitik. |
| ABS-01 / A-028: Bereinigungskontext | lokal geprüft | Event-ID nach Zusage innerhalb der sichtbaren offenen Queue auflösen, gebundene Ratingfehler bevorzugen; 108 gemeinsame Python-Prüfungen inklusive Retry, Abschlussfallback und Undo. [Nachweis](ABS_01_BEREINIGUNGSKONTEXT.md). |
| ABS-01 / A-027, A-038, A-039: Eventpflege | lokal geprüft | Gemeinsame Ortsprüfung vor Mutation, explizites Leeren und konsistentes Ablösen/Ersetzen alter Places-Daten; bisherige Uhrzeit bei Datumsbearbeitung erhalten. 90 gemeinsame Python-Prüfungen, letzte Website-Ergänzung separat, 117 JS und Assetcheck. [Nachweis](ABS_01_EVENTPFLEGE.md). |
| ABS-01 / A-034: Jahresplanung | lokal geprüft; PostgreSQL offen | Tagesbereich statt Date-/DateTime-Gleichheit, stabile aktive Organisatorfolge, Planungszeilensperren und gemeinsame Transaktion mit Fehler-/Retry-Formular. Vorbestand/serielle Wiederholung und erhaltener Doppelbestand in 99 gemeinsamen Python-Prüfungen belegt. [Nachweis](ABS_01_JAHRESPLANUNG.md). Echte PostgreSQL-Rennen und weitergehende Vorschau separat offen. |
| ABS-01 / A-044: RSVP-Empfängerauswahl | lokal geprüft | Gemeinsamer aktiver Audience-/Antwortbestand für Versand, Statistik und Aufforderungen; BillBro erhält Antwortzeit, Gerätefehler/fehlende Geräte getrennt. 193 gemeinsame Python-Prüfungen, Transport ersetzt. [Nachweis](ABS_01_RSVP_AUSWAHL.md). |
| ABS-03 / A-112, A-115: Versandstatus und Timeout | lokal geprüft; Betrieb offen | Drei Cron-Batches mit getrenntem processing_success/status, echten HTTP-/CLI-Fehlerpfaden und normalen Skips; aktiver und Legacy-webpush mit 10-s-Timeout. 289 gemeinsame Python-Prüfungen, danach 17 frische Grenzfälle. [Nachweis](ABS_03_VERSANDSTATUS_TIMEOUT.md). Keine Retry-/Exactly-once-Zusage oder echte Betriebsmessung. |
| ABS-03 / A-116, A-117: Legacy-Push und BillBro-Anzeige | lokal geprüft | Legacy-Senden auf aktuellen Lifecycle/Ergebnisvertrag umgestellt, Timeout/503 erhalten Geräte, 410 deaktiviert statt zu löschen; exakte BillBro-Zahlen/Audit statt Logfallback-Erfolg. 258 gemeinsame Python-Prüfungen. [Nachweis](ABS_03_LEGACY_PUSH.md). |
| ABS-03 / A-118: Mehrgeräte-Registrierung | lokal geprüft; PostgreSQL offen | Legacy-Subscribe delegiert zum vorhandenen aktuellen Endpoint-Upsert, andere Geräte/IDs erhalten; Wiederholung/Reaktivierung/Fehler/Retry und Login/CSRF an beiden echten APIs. 167 gemeinsame Prüfungen. [Nachweis](ABS_03_MEHRGERAETE.md). Keine neue Eigentums-/Abmeldepolitik. |
| ABS-02 / A-119, A-120: Status- und Flash-Bedienung | lokal geprüft; Geräte offen | Technikstatus mit hidden/Liveregion und vorhandenem alert-Stil, je Statusbereich aktueller Erfolgstimer; idempotentes natives Flash-Schliessen, Warnungen/Fehler lesbar erhalten. 178 Python-/124 JS-Prüfungen, Assetcheck/PWA 3.16.67. [Nachweis](ABS_02_STATUS_FLASH.md). |
| ABS-02 / A-016: Chart-Dialog-Fokus | lokal geprüft; Geräte offen | Native dialog/showModal in Events/GGL/aktiver Buchhaltung, Initial-/Rückfokus und vollständiger Close-Lifecycle mit erhaltenem Chart-/Scroll-/Resizezustand. 238 Python-/139 JS-Prüfungen; Assetcheck/PWA 3.16.68. [Nachweis](ABS_02_CHART_DIALOG.md). |
| ABS-02 / A-015: Tab-/Filterkontext | lokal geprüft; Geräte offen | Explizite Widgetbindung für Event-Nachbarlinks und Buchhaltungs-Jahresfilter/Reset; lokale Auswahl/History/Fehlerform berücksichtigt, POST-/Panel-/Serverwege erhalten. Anschlusskorrektur Topbar-Pause bei nativen Dialogen. 267 Python-/144 JS-Prüfungen, Assetcheck/PWA 3.16.69. [Nachweis](ABS_02_TABKONTEXT.md). |
| ABS-02 / A-014: Desktop-Shell | Quell-/Seitenvertrag korrigiert; visuell offen | Gemeinsamer Sidebarbreitentoken für Sidebar/Inhaltsabzug, Navigation nur bei Auth/Nicht-Public reserviert. 195 Python-/144 JavaScript-Prüfungen bestanden, Assetcheck/PWA 3.16.70. Chromiumstart blockiert, keine Geometrie-/Zoomabnahme. [Nachweis](ABS_02_DESKTOP_SHELL.md). |
| ABS-02 / A-100: Public-Drawer | lokal geprüft; Geräte offen | MatchMedia beendet natives Modal am Desktopbreakpoint, Expandedzustand und sichtbares Fokusziel synchron; geschlossenes Resize ohne Fokusübernahme/Wiederöffnung. 197 Python-/149 JavaScript-Prüfungen bestanden, Assetcheck/PWA 3.16.71. [Nachweis](ABS_02_PUBLIC_DRAWER.md). |
| ABS-02 / A-098: Theme-Zustand | lokal geprüft; Geräte offen | Manager/Toggle lesen denselben angewendeten DOM-Zustand; gespeicherte Wahl und initialer Hell-Standard erhalten. 173 Python-/154 JavaScript-Prüfungen bestanden, Assetcheck/PWA 3.16.72. [Nachweis](ABS_02_THEME_ZUSTAND.md). |
| ABS-02 / A-099: Aktive Designwerte | aktiver Teil korrigiert; drei ungenutzte Reste/visuelle Abnahme offen | Vier aktive ungültige Deklarationen auf bestehende Texttokens/Vererbung korrigiert; drei Stellen ohne Templateconsumer ausdrücklich in SP-01 zurückgestellt. 126 Python-/154 JavaScript-Prüfungen bestanden, Assetcheck/PWA 3.16.73. [Nachweis](ABS_02_AKTIVE_DESIGNWERTE.md). |
| ABS-02 / A-017: Formularlabels | lokal geprüft; Geräte offen | Event-Labels zeigen auf tatsächliche Select-IDs; drei aktive Merch-Formulare und dynamische Zeilen mit eindeutiger Artikel-/Zeilen-ID und sichtbarem Label. Entfernte Zeilen verursachen keine ID-Dopplung. 205 Python-/157 JavaScript-Prüfungen bestanden, Assetcheck/PWA 3.16.74. [Nachweis](ABS_02_FORMULARLABELS.md). |
| ABS-02 / A-018: Feldfehler-Zuordnung | gemeinsamer Teil lokal geprüft; Anschluss b siehe unten | A-018a: Gemeinsame Makros und acht Accounting-/Adminvorlagen mit eindeutigen Fehler-/Hilfereferenzen. Konto-POST erhält Werte/aktuellen Tab, Fehlerdisclosure bleibt offen; Buchung öffnet erste fehlerhafte Stufe. A-018a/b im vereinbarten Umfang lokal geprüft, siehe Anschluss b. 254 Python-/157 JavaScript-Prüfungen bestanden; 14 gezielte Anschlussfälle separat, Assetcheck/PWA 3.16.75. [Nachweis](ABS_02_FELDFEHLER_GEMEINSAM.md). |
| ABS-02 / A-018b: Feldfehler Profil/Events | lokal geprüft; Geräte offen | Profil-/Sensitive-/Eventkopien nutzen gemeinsame Feldfehler samt Prefixen, Custom-IDs und Hinweisen; Places-Fehler verweisen auf sichtbares Restaurantfeld. Profilidentität und Step-Up-Gates erhalten; A-018a/b im vereinbarten Umfang lokal geprüft. 257 Python-/157 JavaScript-Prüfungen bestanden, Assetcheck/PWA 3.16.76. [Nachweis](ABS_02_FELDFEHLER_PROFIL_EVENTS.md). |
| ABS-02 / A-122: Archiv-Seitennavigation | lokal geprüft; Geräte offen | Vorhandene Paginierungsregeln unverändert in gemeinsames Komponentenbundle verlagert; Archiv und öffentliche Listen erhalten dieselben Regeln. Erste/mittlere/letzte Seite behält Suche/Jahr/Organisator und Fragment. 188 Python-/157 JavaScript-Prüfungen bestanden, Assetcheck/PWA 3.16.77. [Nachweis](ABS_02_ARCHIV_SEITENNAVIGATION.md). |
| ABS-02 / A-123: Schmale Importtabelle | lokal geprüft; Geräte offen | Importhistorie nutzt bestehende begrenzte accounting-budget-table ohne Sticky und umbrechenden vollständigen Dateilink; Journal bleibt sticky. 169 Python-/157 JS-Prüfungen, Assetcheck/PWA 3.16.78. Reale Geometrie-/Touchabnahme offen. [Nachweis](ABS_02_IMPORTTABELLE.md). |
| ABS-02 / A-056: Merch-Gruppierung | lokal geprüft; Geräte offen | Gruppierung im Legacy-Bestellungen-Tab erhält alle explizit gefilterten Status/Mitglieder und Summen; implizites BESTELLT und Member-Join-Abbruch entfernt, Lieferanten-Tab unverändert. 196 gemeinsame Python-Prüfungen bestanden. [Nachweis](ABS_02_MERCH_GRUPPIERUNG.md). |
| ABS-03 / A-124, A-125: Kalendercache und Änderungsvertrag | lokal geprüft; Client/PostgreSQL offen | Stabile gespeicherte DTSTAMP/LAST-MODIFIED, vollständiger Notiz-/Audience-Snapshot und gemeinsame Profil-/Admin-Eventversionen mit Rollback; bedingte HTTP-Header geparst. 161 Python-/157 JS-Prüfungen, Assetcheck erfolgreich. [Nachweis](ABS_03_KALENDERVERTRAG.md). |
| ABS-03 / A-101, A-102: Offlinevertrag | lokal geprüft; Geräte offen | API-/JSON-Accept hat auch bei zusätzlichem HTML Vorrang: JSON/503/no-store; vorhandenes waitUntil mit Fehler/Cacheerhalt/Retry frisch belegt. 149 Python-/161 JS-Prüfungen, Assetcheck/PWA 3.16.79. [Nachweis](ABS_03_OFFLINEVERTRAG.md). |
| ABS-03 / A-103: Formularerhalt bei PWA-Updates | lokal geprüft; Geräte offen | Gemeinsamer Reloadguard erhält Formular-/Editorseiten und Bearbeitungsaktivität, dauerhaftes Hinweisbanner mit expliziter Bestätigung; manuelle Timer und Erstaktivierung geprüft. 158 Python-/175 JS-Prüfungen, Assetcheck/PWA 3.16.80. [Nachweis](ABS_03_UPDATE_FORMULARE.md). |
| ABS-03 / A-107: Kontrollierte Offline-Rückkehr | lokal geprüft; Geräte offen | Offlinefallback und Templatekopie ohne automatische Navigation/Timer oder erfundene Synczeit; manueller Retry erhält URL. 108 Python-/181 JS-Prüfungen, Assetcheck/PWA 3.16.81. [Nachweis](ABS_03_OFFLINE_RUECKKEHR.md). |
| ABS-03 / A-109: Mailstatusabgleich | vorhandene Korrektur lokal frisch geprüft; Zustellung offen | Vorhandene U1-R05c-Korrektur frisch zugeordnet: fehlender SMTP-Host/Zugang liefert success=False; 11 Recovery-/Mailstatusprüfungen bestanden, kein echter Versand. [Nachweis](ABS_03_MAILSTATUS_ABGLEICH.md). |
| ABS-03 / A-108: Places-Timeout und Fehlerzustand | lokal geprüft; Dienste/Geräte offen | Beide Places-GETs mit Connect-/Readlimit, sichere 504/503 statt falscher Leerresultate; zwei aktive Inlinecontroller mit 12-s-Abbruch, Retry und Schutz veralteter Antworten. 187 Python-/197 JS-Prüfungen, Assetcheck/PWA 3.16.82. [Nachweis](ABS_03_PLACES_TIMEOUT.md). |
| ABS-03 / A-106: Bestelllisten-Skalierung | lokal geprüft; Geräte/PostgreSQL offen | Legacy-Bestellkarten auf 25/Page begrenzt, Positionen mit einer Sammelabfrage statt 5/40 Einzelabfragen; Filter/Status-Rückkehr und vollständige Artikelaggregation erhalten. 203 Python-/197 JS-Prüfungen, Assetcheck/PWA 3.16.83. [Nachweis](ABS_03_BESTELLLISTEN.md). |
| ABS-03 / A-104: GGL-Abfrageskalierung | lokal geprüft; PostgreSQL/Betrieb offen | Ranglisten-/Rennteilnahmen und Member gesammelt, nur angeforderter nativer Tab und benötigte Saison einmal aufbereitet. Bei 30 Events Tabelle/Performance/Rennen 116/116/172 → 6/13/6 SQL. 113 Python-/197 JS-Prüfungen, Assetcheck. [Nachweis](ABS_03_GGL_SKALIERUNG.md). |
| ABS-03 / A-030: Bereinigungsabfragen | lokal geprüft; PostgreSQL/Betrieb offen | Gemeinsamer frischer Kandidaten-/Teilnahme-/Bewertungsbestand statt Einzelqueries, Cleanup rendert daraus; Fortschritt nur im tatsächlichen Dashboardconsumer. 21 Events: 88 → 4 SQL; breite Gruppe 1421 Tests bestanden. [Nachweis](ABS_03_BEREINIGUNG_ABFRAGEN.md). |
| ABS-03 / A-105: Buchhaltungslisten | lokal geprüft; Geräte/PostgreSQL offen | Sechs Widgetlisten auf je 25 Zeilen begrenzt; Belegindikatoren/Importstatus und Rückflüsse gesammelt. Vollständige Summen, CSV und lokale Tab-/Filterhistorie erhalten. 80 Posten: 425 → 33 SQL. 237 gezielte Python-Prüfungen, 147 nach Assetbuild, 51 Anschlussprüfungen und 198 JS-Prüfungen bestanden; Gruppen überlappen. Assetcheck/PWA 3.16.84. [Nachweis](ABS_03_BUCHHALTUNGSLISTEN.md). |
| ABS-02/ABS-01 / A-126, A-128, A-129, A-130: Ordnerauswahl | lokal geprüft; Browser/Screenreader offen | Native Disclosure-Buttons mit aria-expanded/controls, eindeutige Auswahl per aria-pressed, verschachtelte Zweige direkt nach ihrem Elternordner. Dialog schon beim Laden offen, sichtbarer Root-/Kindfehler und Retry; Öffnungs-/Versuchsgeneration sowie AbortController verwerfen verspätete Antworten. 164 relevante Python-Tests, 139 nach Assetbuild und 217 JS-Tests bestanden; Gruppen überlappen. PWA 3.16.85, Assetcheck erfolgreich. [Nachweis](ABS_02_ORDNERAUSWAHL.md). |
| ABS-01 / A-127: Upload-Formularerhalt | lokal geprüft; Browser/Drive offen | Fehler-POST rendert denselben Uploaddialog geöffnet auf schlanker Korrekturseite; Titel/Event/Ziel samt Label bleiben requestlokal erhalten. Datei bewusst erneut auswählen. Rechte/CSRF und erfolgreicher Redirect erhalten; Validierung 422, Kontingent/Dienstfehler 503. Älteres ausgewähltes sichtbares Event bleibt ausserhalb normaler 50er-Auswahl erhalten. 237 relevante Python-, 90 nach Build und 226 JS-Tests bestanden; Gruppen überlappen. Assetcheck/PWA 3.16.86. [Nachweis](ABS_01_UPLOAD_FORMULARERHALT.md). |
| ABS-01/ABS-03 / A-131, A-132, A-133: Dokumentensuche | lokal geprüft; Drive/Browser offen | Unterbaum-/Lesefilter vor 50 sichtbaren Treffern, maximal zehn Kandidatenseiten/200 Pfadabfragen und 80 Pfadebenen. Requestlokaler gemeinsamer Pfadcache; vollständige/kurze/fehlgeschlagene/begrenzte Suche unterscheidbar. 40 Treffer: ursprünglicher Einzelpfadhelfer 80 → Suchcache 3 Metadatenabfragen. 360 Python-, danach 38 Anschluss- und 226 JS-Tests bestanden; Gruppen überlappen. Assetcheck/PWA 3.16.87. [Nachweis](ABS_01_DOKUMENTENSUCHE.md). |
| ABS-01 / A-134, A-135, A-136: Dateiaktionen | lokal geprüft; Drive/Browser offen | Vier Dateidialoge mit vollständigem Dateinamen/aria-describedby. Restore lehnt Archiv/Nachkommen sowie unsichere Zielpfade vor Änderungen ab. Bereits erreichtes Live-Ziel gleicht abweichenden App-Parent einmal mit DOCUMENT_AUTO_SYNCED ab, ohne externen Move; konsistenter No-op unverändert. 401 Python-/239 JS-Prüfungen und Assetcheck bestanden. [Nachweis](ABS_01_DATEIAKTIONEN.md); PWA 3.16.88, reale Drive-/Browserabnahme offen. |
| ABS-01 / A-137, A-138: RSVP-Zielzustand und Auditabgleich | lokal geprüft; PostgreSQL offen | A-138 speichert genau einen expliziten true/false-Zielzustand; bestätigte Wiederholung ohne neue Antwortzeit, Punkte, Commit oder Audit. Erstbestätigung fehlender Antwortzeit erhalten; fachliche Fehler rollen zurück. Bestehende A-137-Auditkorrektur frisch abgeglichen, kein neuer Auditmechanismus. 288 Python-/239 JS-Prüfungen und Assetcheck bestanden. [Nachweis](ABS_01_RSVP_ZIELZUSTAND.md); PostgreSQL-Parallelität offen. |
| ABS-01 / A-139: Einladungszustellung | vorhandene Korrektur frisch geprüft; Zustellung/PostgreSQL offen | Vorhandene U1x/U1y-Korrektur frisch abgeglichen: Mitglied/Link/Verbrauch vor Versand gespeichert; Statusfehler erhalten den Link, manuelle Ersetzung statt automatischem Retry. 76 Prüfungen einschliesslich 15 neuer Pre-Send-/echter Ergebnis-DB-Fehlerfälle bestanden, Assetcheck erfolgreich. Keine Produktivlogik geändert. [Nachweis](ABS_01_EINLADUNGSZUSTELLUNG.md); reale Zustellung/PostgreSQL offen. |
| ABS-01 / A-140, A-141: Aktivierung und Linkwiderruf | vorhandene Korrekturen frisch geprüft; PostgreSQL/Geräte offen | Vorhandene U1v/U1q/U1r/R05-Korrekturen gegen aktuelle Aktivierungs-/Widerrufswege frisch geprüft. Zwei neue vollständige Aktivierungs-/Passwort-/TOTP-Abläufe mit und ohne MFA: kein Bypass, Faktor/Backup-Codes erhalten; keine Produktivlogik geändert. 101 Python-/239 JS-Prüfungen und Assetcheck bestanden. [Nachweis](ABS_01_AKTIVIERUNG_LINKWIDERRUF.md); PostgreSQL/Geräte offen. |
| ABS-01 / A-047: Deaktivierte Bewertungen | lokal geprüft; Browser/PostgreSQL offen | Interne Statistik begrenzt nur EventRating-Auswahl auf allow_ratings=True. Restaurant-/Organisatorwerte, Rekorde und Trinkgeld-Bewertungsannotation folgen derselben Auswahl; Events, Teilnahme und Finanzen erhalten. Acht neue Prüfungen zeigen echten Rot-Grün-Nachweis und vollständige Wiederaktivierung ohne Datenverlust. 277 Python-/239 JS-Prüfungen und Assetcheck bestanden. [Nachweis](ABS_01_DEAKTIVIERTE_BEWERTUNGEN.md); keine Migration/Assetänderung. |
| ABS-01 / A-048: Vollständige Bestellvalidierung | lokal geprüft; PostgreSQL/Browser offen | A-048 lokal geprüft: Gesamte Neuauswahl vor erstem INSERT validiert; keine leere/teilweise Bestellung, strikte Array-/Mengen-/Summengrenzen und aktive eindeutige Varianten. Ein Commit mit bestehenden Snapshots, vollständiger Rollback und escaped Eingabeerhalt. Gemeinsames Create-/Editformular ersetzt duplizierten Controller; Edit-Preisbindung erhalten. 403 Python-/241 JS-Prüfungen und Assetcheck bestanden; PWA 3.16.89 / pwa.8cd4f56f.js. [Nachweis](ABS_01_BESTELLVALIDIERUNG.md); PostgreSQL/Browser und A-052 separat offen. |
| ABS-01 / A-050/A-054/A-055: Variantenhistorie und Preisbindung | vorhandene Korrekturen frisch geprüft; PostgreSQL/Browser offen | A-050/A-054/A-055 lokal frisch geprüft: Vorhandene U2-14/U2-15-Korrekturen erhalten Varianten-IDs, Preise und getrennte Snapshotherkunft. Vier neue verkettete Neuanlage-/Katalog-/Edit-, Unicode-Reaktivierungs- und Flushfehler-/Rollback-/Retryfälle; keine Produktivlogik geändert. 142 Python-/241 JS-Prüfungen und Assetcheck bestanden. [Nachweis](ABS_01_VARIANTEN_PREISBINDUNG.md); PWA 3.16.89 unverändert, PostgreSQL/Browser offen. |
| ABS-01 / A-049/A-051/A-053: Merch-Beträge, Forderungen und Lesewege | vorhandene Korrekturen frisch geprüft; PostgreSQL/Browser offen | A-049/A-051/A-053 lokal frisch geprüft: Vorhandene U2-11/U2-13/U2-16a-Korrekturen erhalten exakte Rappen, lesende GETs und atomare Status-/Forderungswechsel. Sechs neue verkettete Rappen-/Nullpreis-/Teilzahlungs-/Retry- und echte SQLite-Fehlerfälle für beide Statusendpunkte; keine Produktivlogik geändert. 210 Python-/241 JS-Prüfungen und Assetcheck bestanden. [Nachweis](ABS_01_MERCH_BETRAEGE_LESEWEGE.md); PWA 3.16.89 unverändert, PostgreSQL/Browser offen. |
| ABS-01 / A-057/A-058/A-060: Buchungswerte und Importatomarität | vorhandene Korrekturen frisch geprüft; PostgreSQL/Browser offen | A-057/A-058/A-060 lokal frisch geprüft: Vorhandene U2-01/U2-02a-Korrekturen erhalten exakte Rappen, gespeicherte Jahresgrenzen und atomare Importverbuchung. Fünf neue Datumsgrenzen-/späte SQLite-DBAPI-Fehler-/vollständige Finanzsnapshot-/Retryfälle; keine Produktivlogik geändert. 99 Python-/241 JS-Prüfungen und Assetcheck bestanden. [Nachweis](ABS_01_BUCHUNGSWERTE_IMPORT.md); PWA 3.16.89 unverändert, PostgreSQL/Browser offen. |
| ABS-01 / A-059/A-066/A-069/A-070/A-073/A-074: Revisionsgrenzen und Prüfstand | vorhandene Korrekturen frisch geprüft; externe Abnahmen offen | A-059/A-066/A-069/A-070/A-073/A-074 lokal frisch geprüft: Vorhandene U2-04a/b/c-Korrekturen erhalten Jahressperren, versionierte Bestätigung und eingefrorene Werte/Berichte. Drei neue vollständige Zwei-Fassungen-/verspäteter Berichtretry- und echte SQLite-Fehler-/Rollback-/Retryfälle; keine Produktivlogik geändert. 109 Python-/241 JS-Prüfungen und Assetcheck bestanden. [Nachweis](ABS_01_REVISION_PRUEFSTAND.md); PWA 3.16.89 unverändert, reale Drive-/PostgreSQL-/Browserabnahme offen. |
| ABS-01 / A-061/A-062/A-063/A-064/A-065: Bankimport und Zahlungskorrektur | vorhandene Korrekturen frisch geprüft; externe Abnahmen offen | A-061/A-062/A-063/A-064/A-065 lokal frisch geprüft: Vorhandene U2-02b/c- und U2-03a/b-Korrekturen erhalten CSV-/Identitätsprüfung, konsistente Zahlungszuordnung und Rücknahmehistorie. Zwei neue verkettete Import-/Teilzahlungs-/Rücknahme-/Neuzuordnungs- und echte SQLite-Fehler-/Rollback-/Retryfälle; keine Produktivlogik geändert. 161 Python-/241 JS-Prüfungen und Assetcheck bestanden. [Nachweis](ABS_01_BANKIMPORT_KORREKTUR.md); PWA 3.16.89 unverändert, PostgreSQL/Browser/echter Bankexport offen. |
| ABS-01 / A-067/A-068: Kontohistorie und Richtungssummen | vorhandene Korrekturen frisch geprüft; externe Abnahmen offen | Historische Konten und Richtungssummen stimmen mit Journal und Budgetvorschlag überein. Altfassung und gespeicherte PDF-Bytes bleiben bei Berichtswiederholung erhalten. Vier neue Ablauf-/Routenprüfungen, 120 Python-/241 JS-Prüfungen und Assetcheck bestanden. [Nachweis](ABS_01_KONTOHISTORIE.md). |
| ABS-01 / A-071/A-072: Belegauswahl und Upload-Rückkehr | vorhandene Korrekturen frisch geprüft; externe Abnahmen offen | Die Belegauswahl und manipulierte Zuordnungen folgen den Event- und Finanzrechten. Vier neue Uploadabläufe mit CSRF und vollständigem Redirect prüfen «Meine Belege» und das Buchungsdetail. 70 Python-Prüfungen bestanden. [Nachweis](ABS_01_BELEGAUSWAHL_RUECKKEHR.md). |
| ABS-01 / A-075 bis A-083: Anmeldung, Step-Up und MFA | vorhandene Korrekturen frisch geprüft; externe Abnahmen offen | Zwei neue Abläufe prüfen Backup-Code, Pflichtpasswortwechsel und Step-Up sowie bestätigten MFA-Reset, neue Codes und Gerätewiderruf. 224 Python-/241 JS-Prüfungen und Assetcheck bestanden. [Nachweis](ABS_01_AUTHENTIFIZIERUNG.md). |
| ABS-01 / A-084 bis A-087: Mitgliederdaten und Formularvalidierung | vorhandene Korrekturen frisch geprüft; externe Abnahmen offen | Fünf neue Fälle prüfen Mail- und Zahlenfehler mit Folgekorrektur sowie geschützte sensible Formulare nach Lesefehler. 145 Python-Prüfungen und weitere 17 Prüfungen zur Hauptmail bestanden. [Nachweis](ABS_01_MITGLIEDERDATEN.md). |
| ABS-01 / A-088 bis A-090: Google-Adresse, Drive-Widerruf und letzter Admin | vorhandene Korrekturen frisch geprüft; externe Abnahmen offen | Zwei neue Abläufe prüfen Adresswechsel mit altem Link, fehlgeschlagenem Widerruf, Admin-Wiederholung und Einladung sowie die Adminübergabe mit anschliessendem Entzug. 85 Python-Prüfungen bestanden. [Nachweis](ABS_01_DRIVE_ZUGANG.md). |
| ABS-01 / A-091/A-092: Drive-Fehler und Upload-Zuordnung | A-091 behoben und A-092 frisch geprüft; externe Abnahmen offen | A-091 fängt Drive-Fehler bei Dokumentaktionen, Upload, Detail und Abgleich kontrolliert ab. A-092 weist falsche Eventzuordnungen vor Datei- und DB-Anlage ab. 172 breite und danach 28 gezielte Python-Prüfungen, 241 JS-Prüfungen und Assetcheck bestanden. [Nachweis](ABS_01_DRIVE_FEHLERVERTRAG.md). |
| ABS-01 / A-093: Dokumentzuordnung bei Wiederherstellung | behoben und lokal geprüft; externe Abnahmen offen | Drive-Abgleich erhält App-ID, Uploader und Event bei vorübergehender Abwesenheit und reaktiviert dieselbe Datei. Rechte, Audit und ausdrückliche Löschregeln geprüft. 180 Python-/241 JS-Prüfungen und Assetcheck grün. Migration separat in 20c9181. [Nachweis](ABS_01_DOKUMENT_WIEDERKEHR.md). |
| ABS-01 / A-094: Zürcher Eventtag in öffentlicher Ansicht und Dashboard | behoben und lokal geprüft; externe Abnahmen offen | Landingpage, Hitlist und Dashboard teilen die Zürcher Mitternachtsgrenze. Datum-only-Events bleiben am Eventtag kommend. 31 Python-Prüfungen mit Sommer- und Winterzeit bestanden. [Nachweis](ABS_01_EVENT_TAGESGRENZE.md). |
| ABS-01 / A-095: Öffentliche Fehlerzustände und Suchkontext | behoben und lokal geprüft; externe Abnahmen offen | Landingpage und Hitlist melden einen Datenausfall als HTTP 503/no-store mit sicherem Log. Suchbegriff, Sortierung und Seite bleiben bei Retry erhalten. 10 Python-/244 JS-Prüfungen und Assetcheck grün. PWA 3.16.90. [Nachweis](ABS_01_PUBLIC_FEHLERZUSTAND.md). |
| ABS-01 / A-096: Restaurantidentität in der öffentlichen Hitlist | behoben und lokal geprüft; externe Abnahmen offen | Öffentliche Hitlist aggregiert pro gespeicherter Place-ID oder konservativem manuellem Schlüssel. Namenswechsel bei gleicher ID erhalten Bewertungen, gleichnamige Filialen bleiben getrennt. 35 Python-Prüfungen grün. [Nachweis](ABS_01_RESTAURANT_IDENTITAET.md). |
| ABS-01 / A-110/A-113: Sichere Places-Logs und Cron-Testzugang | vorhandene Korrekturen frisch geprüft; externe Abnahmen offen | Places-Logs/Fehlerantworten und Cron-Testsperre mit ProductionConfig frisch bestätigt. Freigeschalteter Test-Cron meldet fehlgeschlagene Läufe mit HTTP 500. 87 Python-Prüfungen grün. [Nachweis](ABS_01_PLACES_CRON_SICHERHEIT.md). |
| ABS-01 / A-121: Sicherung der Backup-Codes | vorhandene Korrekturen frisch geprüft; externe Abnahmen offen | Einmalanzeige, Einmalverbrauch, lokale Kopierpfade und Sicherungsbestätigung frisch geprüft. 58 Python-/247 JS-Prüfungen und Assetcheck grün. Browser, Drucker und echte Zwischenablage offen. [Nachweis](ABS_01_BACKUP_CODE_SICHERUNG.md). |
| ABS-03 / A-111/A-114: Reminder-Wiederholung und Nachholfenster | A-111 lokal behoben; A-114 Nachholregeln offen | A-111 schützt geplante Geräteversuche dauerhaft vor Duplikaten. Eindeutige Provider-Ablehnungen sind gezielt wiederholbar, unbestätigte Ausgänge bleiben sichtbar. A-114 bestätigt die bestehenden Zeitfenster; Nachholregeln je Reminder offen. 159 breite, 12 gezielte und 247 JS-Prüfungen grün. [Nachweis](ABS_03_CRON_WIEDERHOLUNG.md). |
| ABS-01 / A-052: Eindeutiger Merch-Bestellversuch | **historischer Paketstatus; aktuelle Fortsetzung siehe Rekonstruktionsnachweis** | Nächstes Paket **ABS-01 – Eindeutiger Merch-Bestellversuch A-052**: Bestellversuch für Legacy-Merch an Formular, Mitglied und gespeichertes Ergebnis binden. Derselbe Versuch darf bei Retry oder Doppelklick höchstens eine Bestellung anlegen. Ein neuer Versuch mit identischen Artikeln muss möglich bleiben. Bounds, Zugriff und bestehende Bestellvalidierung erhalten; Migration separat, synthetische Tests. |

Am 10.11.2026 wurde die laufende Umsetzung fuer eine GitHub-Uebergabe beendet.
Der neue Agent startet erst mit eigenem Nutzerauftrag; [Startauftrag](START_NEXT_AGENT.md).
Die einmalige Veroeffentlichung dieser Branchkette ist ausdruecklich beauftragt;
kein Merge, Deploy oder Produktionszugriff. Weitere Pushes brauchen einen Auftrag.

B02 ist unabhaengig vom noch geplanten bezahlten Glaeubigerwechsel; benoetigte
Rechte-/Betrags-/Korrekturgrundlagen liegen lokal vor. U2 ist dadurch nicht
insgesamt abgeschlossen. U3/U4 weiterhin je Fachablauf begrenzt umsetzen.

Weitere U2-Befunde aus dem unveraenderten CSV (BillBro, Merch, Auswertungen,
Auditfehler) bleiben beauftragt; nach konkreten Abhaengigkeiten begrenzt
aufnehmen. U3–U6 folgen je Fachablauf, keine Gesamtumstellung in einem Schritt.

### U1z: Cache-Nutzertrennung

**Problem und Quellen:** A-010 beschreibt einen nicht nutzergebundenen dynamischen
Service-Worker-Cache. Historisch wurde auch `private/no-store` gespeichert;
ein realer kontoübergreifender Browserabfluss ist damit noch nicht nachgewiesen.
Vor Umsetzung den aktuellen Service Worker, Cache-Header, Logout/Kontowechsel,
Updatepfad und Testmöglichkeiten gezielt lesen. Pflichtquellen: AGENTS,
ARCHITECTURE, CONVENTIONS, UI, UI-Regel und A-010. Kein neuer Gesamtaudit.

**Technischer Vertrag vor Code:** Explizite Cache-Zulassung für öffentliche/statische
Ressourcen definieren. Personenbezogene Antworten, private APIs, Dokumentdownloads
und tokengebundene Inhalte dürfen weder neu gespeichert noch aus bisherigen
dynamischen Caches als Offline-Ersatz geliefert werden. `private` und `no-store`
beachten. Bekannte alte App-Caches beim Update kontrolliert bereinigen; fremde
Origin-Caches nicht pauschal löschen. Kein neues Offline-Fachfeature.

**Regression und Abnahme:**

1. Synthetisch Konto A anmelden, private Antwort abrufen, abmelden und Konto B
   anmelden; mit und ohne Netz niemals Antwort von A erhalten. Ebenso Abmeldung
   ohne Folgeanmeldung prüfen.
2. Bereits gefüllten alten Cache sowie neue Antworten mit `private/no-store`
   abdecken. Private API, Download und tokengebundener Kalenderweg gesondert
   erfassen; keine Tokens in Prüfausgaben.
3. Öffentliche/statische Offline-Ressourcen bleiben nutzbar; Update von bestehendem
   Worker und fehlgeschlagene Requests haben definierte, verständliche Ergebnisse.
4. Isolierte Regression ohne dotenv oder ausgehende Verbindungen. Falls ein
   JS-Harness nötig ist, ebenfalls mit synthetischen Requests/Responses und
   gesperrtem Netz; vorhandenen Python-Runner für betroffene Backend-Tests verwenden.
5. Dokumentieren, was Simulation und was echter Browsernachweis ist. Installierte
   PWA, mehrere Tabs, Browser-Cache und reale Geräte bleiben ohne Ausführung offen.

**Lieferung:** Begrenzte Änderung, passende Regression, `U1Z_CACHE_NUTZERTRENNUNG.md`
mit Vertrag/Ergebnissen/Grenzen, nötige Anchor-/Cache-Buster-Pflege, README-Zeile
und Aktualisierung dieser Restfolge. Keine Rollenänderung, keine Migration erwartet.

## Rückverfolgung der U1-Befunde

Alle 26 primär U1 zugeordneten Befunde aus dem historischen Paketregister:
«Lokal» bezeichnet nur den dokumentierten Umfang, nicht externe Abnahme.

| Befund | Lokaler Nachweis oder verbleibender Auftrag |
|---|---|
| A-010 | Lokal: [U1z](U1Z_CACHE_NUTZERTRENNUNG.md); Browser/Geraete offen |
| A-026 | Lokal: [U1-R02](U1_R02_SICHTBARKEIT.md); Browser/Kalenderclients offen |
| A-035 | Lokal: [U1g](U1G_LOGIN_RUECKKEHR.md), [U1h](U1H_STEP_UP_RUECKKEHR.md), [U1i](U1I_BEWERTUNG_RUECKKEHR.md), [U1j](U1J_MERCH_DOKUMENT_RUECKKEHR.md) |
| A-037 | Lokal: [U1-R02](U1_R02_SICHTBARKEIT.md); Browser/Kalenderclients offen |
| A-042 | Lokal: [U1-R02](U1_R02_SICHTBARKEIT.md); Browser/Kalenderclients offen |
| A-043 | Lokal: [U1e](U1E_REMINDER_RECHTE.md) |
| A-071 | Lokal: [U1-R03](U1_R03_BELEGAUSWAHL.md); R13-Dokumentdurchsetzung in R04c1–c3 |
| A-075 | Lokal: [U1c](U1C_STEP_UP.md); aktionsgebundener Folgevertrag U1w |
| A-076 | Lokal: [U1t](U1T_PFLICHTWECHSEL.md) |
| A-077 | Lokal: [U1v](U1V_SITZUNGS_GERAETEWIDERRUF.md); PostgreSQL/Geräte offen |
| A-078 | Lokal: [U1g](U1G_LOGIN_RUECKKEHR.md) |
| A-079 | Lokal: [U1f](U1F_BACKUP_CODES.md); echter Parallelitätsnachweis offen |
| A-080 | Lokal: [U1u](U1U_MFA_BACKUP_NEUEINRICHTUNG.md) |
| A-081 | Lokal: [U1b](U1B_LOGGING.md) |
| A-082 | Lokal: [U1v](U1V_SITZUNGS_GERAETEWIDERRUF.md); Geräte offen |
| A-083 | Lokal: [U1k](U1K_MFA_RESET_BESTAETIGUNG.md); visuelle Abnahme offen |
| A-086 | Lokal: [U1a](U1A_DATENERHALT.md) |
| A-087 | Lokale Form-Bereitstellung bereits in [U1a](U1A_DATENERHALT.md) dokumentiert; R13-Feldrechte lokal in U1-R04a |
| A-088 | Lokal: [U1o](U1O_GOOGLE_VERIFIKATION.md) |
| A-089 | Lokal: [U1s](U1S_DRIVE_WIDERRUF.md); externe Rechte und Mehrfachzuordnung offen |
| A-090 | Lokal: [U1p](U1P_LETZTER_ADMIN.md); PostgreSQL-Parallelität offen |
| A-110 | Lokal: [U1b](U1B_LOGGING.md) |
| A-113 | Lokal: [U1d](U1D_CRON_TEST.md) |
| A-121 | Lokal: [U1-R06](U1_R06_BACKUP_QR.md); Schein-QR entfernt, Browserabnahme offen |
| A-140 | Lokal: [U1v](U1V_SITZUNGS_GERAETEWIDERRUF.md), `test_activation_with_existing_mfa_does_not_log_in` in [Regression](../../../tests/routes/test_auth_revocation.py); Altlinkvertrag zusätzlich U1-R05 |
| A-141 | Lokal für dokumentierte Wege: [U1q](U1Q_PASSWORTLINK_WIDERRUF.md), [U1r](U1R_MFA_LINK_WIDERRUF.md), U1v/y; vollständiger Zweck-/Altlinkabgleich U1-R05 |

Zusätzlich umgesetzt: A-084 in U1l/m und U1-R05b, A-085 in U1n, A-139 in U1y,
F1-Aktionsbestätigung in U1w/x/y. Ihre historischen Primärpakete im CSV werden
nicht rückwirkend umgeschrieben. A-137 (allgemeine Audit-/Commit-Fehler) ist durch
U1y nicht global erledigt und bleibt bei U2/U5. Für alle 141 Befunde gilt weiterhin
die Primärzuordnung im CSV; beim jeweiligen Paketstart gegen aktuelle Umsetzung
abgleichen und den Nachweis ergänzen, nicht einen neuen Gesamtaudit eröffnen.

## Ausstehende Entscheidungen und externe Nachweise

| Punkt | Was konkret fehlt | Arbeitsgrenze |
|---|---|---|
| D-01: Google-Adresse an mehreren Mitgliedern | Am 06.12.2026 entschieden: pro normalisierter Google-Adresse nur ein Konto; lokal umgesetzt, auch inaktive Konten geschützt. | Migration stoppt bei Dubletten ohne Änderung; PostgreSQL-/Drive-Abnahme offen. Siehe Rekonstruktionsnachweis. |
| PostgreSQL | Synthetische Migrationen Upgrade/Downgrade/Upgrade sowie konkurrierende Widerrufe, Einmalverbrauch, letzter Admin und Onboarding unter echten DB-Sperren | Separate isolierte Testumgebung und passender Auftrag; keine Produktionsdaten. SQLite ersetzt diesen Nachweis nicht. |
| Browser / Geräte | Session, Remember-me, MFA-Zwischenschritt, vertrauenswürdiges Gerät, mehrere Tabs und installierte PWA nach Widerruf/Update | Versionierte Login-Identitäten aus U1v verwenden; konkrete Geräte und Fälle protokollieren |
| Mail | Reale Zustellung, Linkadresse, Wiederholung, Fehlerstatus und Recovery | Fake-Mailservice beweist keine Zustellung; kein Versand an echte Mitglieder ohne Auftrag |
| Drive | Reale Mitgliedschaften, Gruppen-/Domainrechte, individuell freigegebene Dateien, alte Adressen und Wiederholung nach Fehler | U1s deckt nicht alle externen Rechte ab; keine unautorisierten Inventare oder Freigabeänderungen |
| Admin-Notfall | Wiederherstellung auf eigener Hosting-Infrastruktur mit Identitaets-/Zugriffsnachweis | [Lokaler CLI-Nachweis](U1_R07_ADMIN_NOTFALL.md) vorhanden; Live-Nachweis separat, CRYPTO_KEY unveraendert |
| Weitere Betriebs-/Inhaltsabnahmen | Offene Einträge im [Betriebsregister](OPERATIONS_EVIDENCE_REGISTER.md), Nutzungsrechte für öffentliche Inhalte | Je passendem U4/U5-Paket behandeln; keine pauschale Produktionsfreigabe |

## Arbeitsablauf und Fertigkriterien für Agenten

Bei «weiter» im bestehenden lokalen Auftrag das nächste bereite Paket verwenden,
sofern der aktuelle Nutzerauftrag keine andere Grenze setzt. Branch/HEAD/Änderungen
prüfen, relevante Anchor-Docs und Paketquellen lesen, technischen Vertrag vor
Code festhalten und das begrenzte Paket vollständig liefern. Abbruch, Fehler,
Einmalverbrauch und Parallelität dort konkretisieren, wo sie betroffen sind.

Für Python-Regression den dokumentierten [isolierten Runner](run_existing_tests.py)
verwenden: synthetische Daten, kein dotenv, keine ausgehenden Verbindungen.
Keine realen Konten, Schlüssel oder Services für lokale Tests verwenden. Tatsächlich
ausgeführte Befehle, Ergebnisse, korrigierte Fehler und verbleibende Grenzen im
Paketnachweis dokumentieren; keine vermuteten oder historischen Ergebnisse als neue ausgeben.

Zum Paketabschluss Code und passende Regression fertigstellen, relevante Anchor-Docs
pflegen, README-Nachweiszeile ergänzen und hier Status/Restfolge nachführen.
Handoff kurz halten, keine neuen Chronologien voranstellen. Erst nach Abschluss
genau einen nächsten Auftrag auf «bereit» setzen. Eine fehlende Detailentscheidung
isolieren und unabhängige Arbeit fortsetzen; keine erneute pauschale Fachabstimmung.

Lokal auf der bestehenden Branchkette sichern, fremde Änderungen erhalten und nur
eigene Dateien committen. Migrationen immer separat. Kein Push, Merge auf master,
Deploy, Produktionsdatenzugriff oder Schlüsselwechsel. Keine neuen Chats oder
Agenten automatisch starten.

**U1 insgesamt fertig** ist erst zulässig, wenn die Restfolge einschliesslich
F1/F2/R13 umgesetzt oder ausdrücklich fachlich ausgenommen ist, jeder U1-Befund
einen konkreten Nachweis besitzt und alle relevanten externen Abnahmen belegt
sind. Lokale Fertigstellung und Freigabe zur Veröffentlichung sind getrennte Entscheidungen.

## Nachweis der Dokumentationskonsolidierung

16.10.2026: Ausschliesslich Dokumentation geändert. Lokal geprüft: 141 Einträge
im unveränderten Paketregister; alle 26 U1-Befunde genau einmal in der obigen
Nachweistabelle; 25 U1a–U1y-Zeilen im README; genau ein nächstes bereites Paket;
alle lokalen Dateilinks in neuem Plan und neuem Handoff vorhanden. Der Git-Blob
des bewahrten Übergabeverlaufs stimmt mit dem ursprünglichen Handoff überein.
`git diff --check` ohne Fehler. Keine neuen App-Regressionstests ausgeführt,
keine PostgreSQL-, Geräte-, Mail- oder Drive-Abnahme vorgenommen.
