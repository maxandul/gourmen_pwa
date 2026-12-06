# ABS-03: Places-Timeout und Fehlerzustand A-108

## Vertrag vor Code (12.11.2026)

Zwei aktive requests.get-Aufrufe in PlacesService ohne Limits. Backend bekommt
expliziten Connect-/Read-Timeout (3.05 s / 8 s), keinen automatischen Retry.
Das ist ein Transport-/Inaktivitätslimit, kein hartes Gesamtjobbudget.
Bestehende Listen-/None-Aufrufer kompatibel erhalten; aktive JSON-Routen fordern
Fehler explizit an. Timeout → 504 mit festem code, sonst Transport/HTTP/Provider/
Formatfehler → 503. ZERO_RESULTS bleibt []/200, nicht gefundene Details None/404.
Fehlende ID weiter 400; Login weiter erforderlich. Provider-/Exceptiontexte,
Schlüssel, Sessiontoken oder Suchtexte nicht in Fehlerantworten/Logs übernehmen.
Vorhandenen fehlenden-Key-Mockmodus erhalten, keine neue Konfigurationspolitik.

Aktive Consumer sind die Inlinecontroller in admin/create_event.html und
events/edit.html. Beide prüfen HTTP-Status/JSON-Form und erhalten ein zwölfsekündiges
AbortController-Limit je Fetch. Fehler-/Timeoutmeldung unterscheidet sich von
keinen Treffern und nennt manuelle Eingabe/erneuten Versuch. Keine Formularwerte
oder alte Placesdaten bei fehlgeschlagenem Detailabruf überschreiben. Späte Such-
antworten veralteter Eingaben/Suchfolgen und Detailantworten veralteter Auswahl
ignorieren. Vorhandene Freitext-/Servervalidierung erhalten. Kein gemeinsamer
Controllerumbau oder neuer CSS-Baustein, keine Änderung unreferenzierter Altclients.

Synthetische Service-/Routenproben und originale Inline-JS-Methoden prüfen Limits,
HTTP-/Provider-/JSON-/Leer-/Fehlerzustände, Geheimnisfreiheit, Retry und stale
Antworten, Erfolg und manuelles Eventformular. Keine echten Google-Aufrufe/Keys,
keine Aussage über reale Providerlatenz oder Browser-/Geräteabnahme.

## Umsetzung und tatsächlicher Nachweis

Vertrag umgesetzt, kein neuer Konfigurationswert. PlacesUnavailable trägt nur
places_timeout/places_unavailable. Ohne raise_on_error bleibt Listen-/None-Vertrag
erhalten; ohne Key bleibt der bisherige Mockpfad erhalten. Aktive Routen geben
Timeout 504, andere Dienstfehler 503, echte leere Treffer 200/[] und nicht
gefundene Details 404. Direkte Endpointlogs von Suchwert/Sessiontoken entfernt.

Beide aktive Inlinecontroller prüfen Status/JSON, aborten einschliesslich Body
nach zwölf Sekunden und zeigen vorhandene Fehlermeldung mit manueller Eingabe/
Retry. Suche berücksichtigt Anfragefolge und aktuellen Text; Detailübernahme
vergleicht aktuelle Auswahl und Text. Fehler überschreiben keine Formularfelder.
Keine Änderung an unreferenzierter static/js/places-autocomplete.js, kein
Controller-/CSS-Komplettumbau. Manuelles Speichern bleibt ohne Provideraufruf.

22 neue Pythonfälle: beide echten loginpflichtigen Routen für Erfolg/Leer/
Connect-/Readtimeout/HTTP-/Verbindungs-/JSON-/Provider-/Formfehler, fehlende Eingabe/
anonymer Aufruf und kompatible Legacy-Rückgabe/Exception. Kontrollierte Requests
prüfen Timeoutargument und Geheimnisfreiheit von Antwort/Logs; kein externes Netz.
16 neue JS-VM-Fälle (je acht pro aktiver Quelle): HTTP-/JSON-/Formfehler versus
Leerresultat, Fetch-/Bodytimeout und Retry, erfolgloser Detailabruf/erfolgreiche
Übernahme mit Nullwerten, verspätete Antwort-/Fehlerzustände und manuelle Eingabe.
Originale fillFormFields und Suchmethoden, synthetischer DOM/Transport.

Aktueller gemeinsamer Lauf **187 Python-Prüfungen bestanden, 1889 Warnungen,
30.93 s, Exit 0**: places_contract, secret_safe_logging, event_location_validation,
event_location_edit, event_visibility, profile_event_field_errors, tests/scripts.
Darin bestehende echte manuelle Anlage-/Edit-POSTs. Gesamte JS-Gruppe nach Build
**197 bestanden**; Assetcheck Exit 0. PWA **3.16.82 / pwa.7034c056.js**, CSS/
Offlineasset unverändert, keine Migration. Reale Providerlatenz/Browser-/
Geräteabnahme und PostgreSQL bleiben offen. Kein Push/Merge/Deploy/Versand.
