# ABS-02: Profil-/Eventfeldfehler A-018b

## Vertrag vor Code (11.11.2026)

A-018a stellt field_input/field_errors bereit. Die drei aktiven Vorlagen
member/profile.html, admin/create_event.html und events/edit.html kopieren noch
anonyme Fehlerspans. Diese Kopien auf den bestehenden Vertrag umstellen, keine neue
Formulararchitektur. Profil und sensible Daten behalten eigene WTForms-Prefixe,
active_tab-Hiddenfelder und unveränderte POST-/Step-Up-/Zugriffspfade. Sensible Daten
bei ungültigem Submit weder speichern noch in Tests aus echten Quellen laden.

Event-Selects behalten Custom-IDs event-typ-select/event-audience-select: dieselbe
Custom-ID explizit an field_errors geben. Publikumshinweis und Restauranthilfe
bekommen stabile Referenzen. Bestehende separate hidden-Places-Fehlerliste bleibt
als alert erhalten; bei Places-Fehlern sichtbares Restaurantfeld als Korrektureinstieg
mit dieser Liste verknüpfen. Hidden-Place-Payload/Autocomplete und Validierung nicht
ändern. Ereignisdatum, gebundene Werte, servergewählte Fehleransicht und Label-/
Formidentität erhalten. Keine automatische Fokusübernahme.

Echte ungültige Profil-/Sensitive-/Eventantworten mit passenden Prefix-/Custom-ID-
Referenzen, Daten-/Step-Up-Erhalt und bisheriger Validierungs-/Korrekturregression
prüfen. A-018 im bisherigen Makro-/Profil-/Eventumfang lokal zusammenführen;
kein pauschaler Konformitätsnachweis aller Appformulare oder echter Geräte.

## Umsetzung und tatsächlicher Nachweis

27 kopierte Profil-/Sensitive-Feldblöcke und je acht Eventblöcke auf die bestehenden
Makros umgestellt. Custom-Select-IDs explizit an field_errors übergeben, Publikum- und
Restauranthinweise verknüpft. Separate Places-Fehlerliste mit role=alert erhalten und
am sichtbaren Restaurantfeld referenziert; keine Änderung an Ablösung alter Places-
Payload beim manuellen Restaurantwechsel. active_tab-Hiddenfelder/Serverpfade erhalten.

Elf neue Fälle: echte Event-Create-/Editfehler für Typ/Zielgruppe/Datum mit Custom-IDs
und unveränderten Daten; zwei hidden-Places-Fehlerpfade; Profilfehler bei abweichender
Request-Tab-URL; Sensitive-Formular mit/ohne Step-Up. Sensible Felder sind bislang
optionale Freitextfelder, auch wenn Datumsinputs gerendert werden. Deshalb deren
Fehlerzweig durch kontrollierte synthetische Validator-Ablehnung ausgeübt; keine neue
Datumsvalidierungsregel erfunden, kein Schlüssel beschafft und keine Verschlüsselung
oder sensible Speicherung ausgeführt. Ohne Step-Up wird noch vor der Validierung
weitergeleitet. Kein echter Browser-/Screenreader-/Klicknachweis.

**257 Python-Prüfungen bestanden, 2633 Warnungen, 63.15 s, Exit 0** über isolierten
Runner: profile_event_field_errors, field_errors, field_labels,
event_location_validation, event_location_edit, member_numeric_validation,
profile_email_conflict, tabs_contract und tests/scripts. **157 JavaScript-Prüfungen
bestanden**. Assetbuild/Checker **3.16.76 / pwa.babb448d.js**, CSS unverändert,
Altdateien erhalten, keine Migration.

A-018a/b im beschriebenen Makro-/Profil-/Eventumfang lokal zusammengeführt. Keine
pauschale Konformitätsaussage aller Appformulare oder reale Gerätefreigabe.
Nächster konkreter Quellrest A-122 laut Plan.
