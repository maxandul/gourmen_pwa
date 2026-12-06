# ABS-03: Mehrgeräte-Registrierung A-118

## Vertrag vor Code (11.11.2026)

Registriertes /notifications/subscribe verwendet noch einen Delete-all-vor-Insert-
Pfad. Aktuelles /api/push/subscribe besitzt bereits Endpoint-Upsert. Legacy-Anlage
dorthin delegieren, statt paralleles Modell oder neue Eigentumsregel einzuführen.
Andere Geräte/IDs/Schlüssel und Konto bleiben bei neuer Registrierung erhalten.
Gleicher Endpoint aktualisiert die bestehende Zeile und reaktiviert bewusst dieses
Gerät; Wiederholung erzeugt keine weitere Zeile. Beide registrierten Routen bleiben.

Login-/CSRF-/Eingabeprüfungen und aktuelle Kontowechselregel unverändert. Fehlende
keys und Commitfehler müssen den ganzen Versuch zurückrollen und bestehende Geräte
erhalten; Retry möglich. Legacy-Abmeldung ohne Endpoint bleibt bisherige gesonderte
Operation, keine stillschweigende neue Widerrufspolitik im Registrierungsfix.
Endpunktkonkurrenz/DB-Eindeutigkeit bleiben echte PostgreSQL-Abnahme; keine neue
Schema-Migration, keine Aussage über durchgeführte reale Geräteanmeldung.

## Umsetzung und Nachweis

NotifierService.subscribe_user_to_push delegiert auf bestehenden
PushNotificationService.subscribe_member_to_push. Kein Löschen vor Anlage, kein
zweites Upsertmodell. Beide bestehenden Routen, Login/CSRF-/Formfehler und heutige
Endpoint-/Kontowechselregel erhalten; Abmeldung unverändert und nicht als neue
gerätebezogene Widerrufspolitik ausgegeben. Kein neues Schema oder Client-Cutover.

Vor Fix **5 Fehler / 7 bestanden**, echte HTTP-Aufrufe in allen Kombinationen
Legacy/aktuell, mit Reaktivierung und Rollback/Retry. Danach gemeinsame Auswahl
**167 bestanden, 4590 Warnungen, 30.76 s, Exit 0**:
routes/test_push_multidevice_registration (12 Fälle), services/test_legacy_push_lifecycle,
services/test_reminder_batch_outcomes, services/test_rsvp_reminder_selection,
services/test_rating_reminders, routes/test_reminder_permissions,
routes/test_cron_test_access, services/test_accounting_revisions.

Zwei Endpoints parallel, Wiederholung mit stabiler ID/aktualisierten Schlüsseln,
Reaktivierung nur des ausgewählten Geräts, fehlende keys und Commitfehler ohne
Verlust anderer Geräte, erfolgreicher Retry, Login-/CSRF-Grenzen lokal belegt.
run_existing_tests.py als audit_bootstrap; pytest -q --disable-warnings --tb=short
-p no:cacheprovider, synthetisches SQLite. Kein Netz/echte Keys/Geräteregistrierung,
keine Migration/Produktion. Echte PostgreSQL-Endpointkonkurrenz und Geräteabnahme
bleiben offen. PWA unverändert 3.16.66 / pwa.5295a0c7.js.
