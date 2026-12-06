# ABS-03: Kalendercache und Änderungsvertrag A-124/A-125

## Vertrag vor Code (12.11.2026)

Flüchtiges DTSTAMP bei jedem Abruf macht identische gespeicherte Daten nach fünf
Minuten zu einem neuen Feed. DTSTAMP und LAST-MODIFIED werden künftig aus demselben
gespeicherten Event-Änderungszeitpunkt gebildet (created_at als Fallback, bei beiden
fehlenden Altwerten feste UTC-Epoche). UID, ganzer Feed als ETag-Basis, privates
max-age=300 und Sichtbarkeit/Token bleiben erhalten. Gleiche Tage/Sichtbarkeit/
Daten/Konfiguration liefern unabhängig von Abrufuhrzeit gleiche Bytes. Tageswechsel
mit herausfallenden vergangenen Events und echte Konfigurationsänderungen dürfen
den Body ändern. Keine Einsparung von DB-Abfragen durch 304 behaupten.

Snapshot und Feldliste um Notizen (getrimmt wie DESCRIPTION) und audience ergänzen.
Bestehender Event-Edit erhöht bei mehreren relevanten Änderungen einmal, bei
unverändertem Inhalt nicht. Organisator-ID bleibt relevant. Ein gemeinsamer Helper
aktualisiert bei geändertem effektivem display_spirit_rufname die zugehörigen Events
im selben Profil-/Admin-Speichervorgang ohne eigenen Commit. Vor Mutation den
Anzeigenamen speichern; kein Bump für Änderungen ausserhalb des effektiven Namens.
Alle bestehenden zugeordneten Events einbeziehen, auch derzeit ausgeblendete;
spätere Freigabe soll keine veraltete Version übernehmen. Kein Bestands-Backfill.

Explizite aktive Mutationswege: events.edit, member.profile, admin.edit_member.
Neuanlage/YearPlanning erzeugt neue UID mit initialer Version; Delete entfernt UID,
kein neuer Cancelzustand. Andere aktive Eventwege ändern keine ausgegebenen Felder.
Keine ORM-Hooks oder neue DB-Spalten. Gemeinsame Profil-/Versionsänderung rollt bei
Speicherfehler zurück. PostgreSQL-Parallelität bleibt separate Abnahme, keine neue
Behauptung über Exactly-once bei konkurrierenden Speicherungen.

Bedingte HTTP-Requests: starke/schwache einzelne bzw. Listen-ETags und Wildcard
verwenden Werkzeugs Parser; vorher Token/Aktivität prüfen. Reale Kalenderclients,
Entfernungssynchronisation und PostgreSQL-Rennen bleiben offen.

## Umsetzung und tatsächlicher Nachweis

Vertrag umgesetzt; stabile Reihenfolge Datum/ID ergänzt. Snapshot/Feldliste decken
auch audience und getrimmte Notizen ab. Abhängige Profil-/Adminänderungen erhöhen
zugeordnete Versionen ohne eigenen Commit; keine Änderung erzeugt keine zusätzliche
Eventabfrage. Zeitstempel stammen weiterhin aus allgemeinen Event.updated_at-Daten,
daher dürfen auch gespeicherte kalenderfremde Eventänderungen den ETag ändern.
SEQUENCE bleibt auf die genannten relevanten Änderungen begrenzt.

43 neue Fälle in tests/routes/test_calendar_contract.py: fünf Minuten versetzte
HTTP-Abrufe mit starkem/schwachem/Listen-/Wildcard-/fremdem ETag; echte Notizänderung
liefert 200/neuen Body, stabile UTC-Metadaten/Altwertfallback, direkter Event-Edit
mit Notiz/Audience/Datum/Typ/Ort/Mehrfach-/irrelevanten Änderungen, Profil-/Admin-
Name/Spirit/Fallback/irrelevante Änderungen/identische Wiederholung, unabhängiger
Organisator und unveröffentlichtes Event, echter fehlgeschlagener Eventflush samt
Rollback/Retry, Snapshotmatrix, Tokenwiderruf/Rotation/Inaktivität vor Wildcard-
Validierung, Tageswechsel und Audience-Ausschluss.

Erster Lauf enthielt einen ungeeignet verschachtelten Feedfixture-Kontext; eigene
abgeschlossene Seedtransaktion und typkompatible kontrollierte Uhr korrigiert.
Breitere Regression zeigte drei ältere Tests, die Notizänderung ausdrücklich ohne
Bump erwarteten. Diese historische A-125-Lücke ersetzt der neue dokumentierte
Vertrag; Uhrzeit/Mikrosekunden/Datumsgrenzen bleiben unverändert geprüft.

Aktueller gemeinsamer Lauf **161 bestanden, 2072 Warnungen, 43.10 s, Exit 0**:
calendar_contract, calendar_feed (Service/HTTP), event_location_edit,
event_visibility, profile_email_conflict, admin_email_conflict,
member_numeric_validation, profile_event_field_errors. Dazu **157 JavaScript-Tests**
und Assetcheck Exit 0. Kein neuer Gesamtsuite-/PostgreSQL-/Kalenderclientnachweis.
Keine Assetänderung/Migration, PWA bleibt 3.16.78.
