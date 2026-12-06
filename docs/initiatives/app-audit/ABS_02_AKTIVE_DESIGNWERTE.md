# ABS-02: Aktive Designwerte A-099

## Vertrag vor Code (11.11.2026)

Historische sieben Stellen in fünf aktiven CSS-Quellen gezielt abgeglichen,
kein neuer allgemeiner Token-/Layoutaudit. Vier Stellen besitzen aktuelle Consumer:

| Consumer | Ungültiger Wert | Bestehender gültiger Vertrag |
|---|---|---|
| app-shell-banner__settings-hint (pwa.js) | --leading-normal | Ungültige Deklaration entfernen; bestehenden Body-Zeilenabstand erben, tatsächliches Verhalten erhalten |
| metrics-insight-panel__heading (Events-Statistik) | --color-text-muted | --color-text-tertiary für nachgeordnete Überschrift |
| events-cleanup-hint (Event-Bereinigung) | --font-size-sm | --text-sm aus vorhandener Typografieskala |
| cleanup-step-nav__counter (Bereinigung/Buchung/Belegupload) | --font-size-sm | --text-sm aus vorhandener Typografieskala |

Keine neuen Alias-/Kompatibilitätstokens und keine neue Komponentengestaltung.
Drei restliche Stellen besitzen keinen Templateconsumer: chip__count mit
--color-bg-tertiary, search-field__input mit --space-11, accordion-item__content
mit --color-bg-primary. Search-/Accordion-JS sind vorhanden, deren Klassennamen
stehen dort nur in Dokumentation/Selektoren; kein aktiver Templateeinsatz belegt.
Diese inaktiven Strukturreste bleiben in SP-01, nicht still als behoben markieren.
Bei konkreter späterer Aktivierung Verbraucher gezielt prüfen. A-099 wird als
aktiver Teil korrigiert / drei ungenutzte Quellreste separat abgegrenzt erfasst.

Reversible vier CSS-Deklarationen: keine spiegelnden Umsetzungstests hinzufügen.
Bestehende echte Consumer-/Formular-/Assetregression und gemeinsame JS-Gruppe prüfen.
Visuelle Theme-/Typografieabnahme bleibt offen; Chromium ist lokal nicht startfähig.

## Umsetzung und tatsächlicher Nachweis

Vier vereinbarte Stellen korrigiert; gezielte Quellkontrolle bestätigt die drei
übrigen ungültigen Werte ausschliesslich an den oben separat genannten Stellen.
A-099 wird nicht als vollständige Auflösung aller historischen Quellreste geführt.
Keine neue Klasse oder neue Designtokens. Bestehende 154 JavaScript-Prüfungen bestanden.

Isolierte Python-Gruppe: **126 bestanden, 768 Warnungen, 18.18 s, Exit 0**:
shell_layout, chart_dialog_markup, cleanup_event_context, booking_values sowie
tests/scripts. Keine neue pixelgenaue Darstellungs-/Browser-/Screenreaderabnahme;
CSS-Quell-/Assetnachweis und Route-/Formularverhalten sauber getrennt.

Assetbuild/Checker: **3.16.73 / pwa.43532938.js**, main-v2.d91fc6e8.css,
components.d68aa040.css und offline.750e71fe.html. Altdateien erhalten, keine Migration.
Nächster Quellrest A-017 laut Plan; Merch-Consumer erst bestätigen, keine automatische
Wiederöffnung eines alten deaktivierten Shopwegs.
