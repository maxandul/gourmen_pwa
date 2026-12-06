# ABS-01: Jahresplanung A-034

## Vertrag vor Code (11.11.2026)

Aktuelle Quelle vergleicht Event.datum (DateTime) mit einem Date auf exakte
Gleichheit. Das erkennt weder manuell erfasste Abendtermine noch in SQLite
vorhandene Planungszeilen zuverlässig. Keine bereits vorhandenen Termine
löschen, verschieben, zusammenführen oder Teilnahmen erzeugen.

Für jeden zweiten Freitag vorhandene Monatsessen im halboffenen Tagesbereich
[00:00, Folgetag 00:00) erkennen, unabhängig vom Zeitanteil/Veröffentlichungsstatus.
Andere Eventtypen am selben Tag ersetzen kein Monatsessen. Neue Planungstermine
wie manuelle Erstellung um 23:59:59 anlegen; historische Uhrzeiten erhalten.
Aktive Organisatoren in stabiler ID-Reihenfolge rotierend zuordnen.

Planungsaufrufe sperren die aktiven Mitglieder in ID-Reihenfolge bis zum
gemeinsamen Commit; zwei parallele PostgreSQL-Planungen mit gemeinsamem aktivem
Organisationsbestand müssen dadurch vor dem erneuten Terminabgleich warten.
Keine Wirkung von SQLite-FOR-UPDATE behaupten: echte PostgreSQL-Sperr-/Rennbelege
bleiben ABS-05, ebenso Rennen mit anderer manueller Eventerstellung. Keine neue
globale Eindeutigkeitsregel für alle Events oder Schema-Migration.

Erstellen aller neuen Termine in einer Transaktion. Bei Speicherfehler Rollback
und wiederholbares Formular mit gebundenem Jahr; keine teilweise erfolgreiche
Planung melden. Zweiter identischer serieller Aufruf erstellt nichts.
Admin-/Login-/Jahresvalidierung unverändert. Vorschau/weitergehende Planung-UX
ist durch diesen begrenzten Fehlerfix nicht als erledigt belegt.

## Umsetzung und lokaler Zwischenbeleg

Reine Datumsermittlung und das Aufbauen fehlender ORM-Events liegen in
YearPlanningService; bestehende Routen-Helfernamen delegieren kompatibel.
Geordnete aktive Mitglieder werden für die Planung gesperrt, Termine danach mit
indexierbaren Bereichsprädikaten geprüft. Alle Inserts beziehungsweise der leere
Wiederholungsaufruf werden gemeinsam committet, damit die Sperren freigegeben sind.
Die Route fängt Speicherfehler ab, rollt zurück und rendert das gebundene Jahr.
Kein neuer Versand, keine Teilnahmen und keine Bereinigung vorhandener Duplikate.

Vor Fix: drei reale Routenfälle für 00:00/18:30/23:59:59 fehlgeschlagen.
Erster gemeinsamer Nachlauf: **43 bestanden, 978 Warnungen, 12.28 s, Exit 0**
(test_year_planning_idempotence, test_event_location_edit, test_event_visibility,
test_organizer_change_history, services/test_calendar_feed). Danach zwei weitere
Fälle für aktive/stabile Rotation und erhaltener historischer Doppelbestand ergänzt;
abschliessender gemeinsamer Lauf folgt im Nachweis unten.

Synthetisches SQLite mit isoliertem run_existing_tests.py-Bootstrap, dotenv/Netz
gesperrt. pytest -q --disable-warnings --tb=short -p no:cacheprovider. Kein normaler
Appstart, keine DB-Migration, keine Produktion. Keine PostgreSQL-Parallelität durch
SQLite ersetzt; kein neuer Geräte-/Browser-/Gesamtfreigabebeleg. Keine Template-/
Assetänderung in diesem Teil, PWA bleibt 3.16.66 / pwa.5295a0c7.js.

## Abschliessender aktueller Nachweis

**99 bestanden, 2026 Warnungen, 30.48 s, Exit 0** nach beiden zusätzlichen Fällen:
- routes/test_year_planning_idempotence.py (8 Fälle)
- routes/test_event_location_validation.py
- routes/test_event_location_edit.py
- routes/test_event_visibility.py
- routes/test_organizer_change_history.py
- routes/test_calendar_feed_http.py
- services/test_calendar_feed.py

Geprüft: Vorbestand zu drei Uhrzeiten, serielle Wiederholung, Nachbartage/anderer
Eventtyp, begründeter kompletter Rollback mit Retry, Jahres-/Adminprüfung,
aktive/stabile Rotation und Erhalt vorhandener historischer Duplikate.
Der breitere Eventpflege-Routenlauf (1220 bestanden) wurde vor dieser Planungs-
änderung gestartet und belegt diese daher nicht. Alle 117 JS und Assetcheck
bleiben auf dem unveränderten Frontendstand 3.16.66 erfolgreich.

A-034 ist lokal im seriellen Tagesabgleich-/Transaktionsumfang geprüft.
PostgreSQL-Parallelität (auch mit manueller Anlage), isolierter DB-Nachweis und
eine weitergehende Planungsvorschau sind damit nicht pauschal abgenommen.
Nächster konkreter lokaler Rest A-044: RSVP-Versandauswahl behandelt weiterhin
jede Teilnahmezeile als Antwort, selbst bei responded_at=None. Transport im
nächsten Paket vollständig ersetzen; keine echten Erinnerungen versenden.
