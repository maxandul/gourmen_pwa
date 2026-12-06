# ABS-01: Upload-Formularerhalt A-127

## Vertrag und Umsetzung (12.11.2026)

Aktiver Upload aus Root-/Ordneransicht: bisher frühzeitiger Redirect bei fehlender
Datei, fehlendem Ziel und bekannten Drivefehlern, ohne Übernahme der Formularwerte.
POST zeigt jetzt eine schlanke Korrekturseite docs/upload.html mit demselben
_upload_modal.html, data-reopen und bestehendem Ordnerpicker. Keine zusätzliche
Drive-Ordner-/Pfadabfrage für die Fehlerdarstellung und keine Datei-/Formulardaten
in Session, Querystring, Browserstorage oder neuer DB-Tabelle.

Titel exakt wieder anzeigen (Service erhält weiterhin getrimmten Titel bzw.
Dateinamenfallback), Event vorauswählen und Ziel-ID erhalten. Das übertragene
Ordnerlabel dient ausschliesslich als escaped Anzeigehinweis, auf 200 Zeichen
begrenzt, nie als Rechtequelle. Sichtbares ausgewähltes Event ausserhalb der
normalen 50 Optionen zusätzlich aufnehmen. Neuer echter Request prüft alle Werte
wieder; Login/Feature/CSRF sowie Ziel-Schreibrecht und Event-Sichtbarkeit vor
Fehleranzeige und Upload. Fehlendes Ziel erlaubt die Korrekturseite erst nach
bestehender Root-Leseprüfung. Keine fremden/ungültigen Eventtitel rendern.

Validierungsantwort 422, Kontingent-/Dienstfehler 503 mit erhaltenem Dialog;
allgemeiner Dienstfehler verrät keine Transportdetails. Erfolg bleibt Redirect zum
Zielordner. Keine autonome Wiederholung/Exactly-once-Garantie. Nicht abgefangene
unbekannte Ausnahmen oder Ergebnisse nach externem Upload sind keine neue
Recoveryimplementierung dieses Pakets.

Dateiinput bleibt browserbedingt leer, sichtbarer Neuauswahlhinweis und
aria-describedby zur Fehlermeldung. Fehlende Datei/Ziel mit aria-invalid;
Autoöffnung fokussiert Fehlermeldung. Dialog kann geschlossen und mit «Upload
fortsetzen» wieder geöffnet werden; nativer Zurück-Link zu den Dokumenten.
Defaultordnerlabel und bearbeiteter Titel bleiben auch bei Dateiersatz erhalten.
Bestehende CSS-/Dialogkomponenten verwendet, keine neue Klasse/Migration.

## Nachweise und Grenzen

20 neue echte Routenfälle mit synthetischen Dokumenten, echten CSRF-Tokens und
gefakten Uploadaufrufen: fehlende Multipart-Datei/leerer Dateiname, fehlendes Ziel,
HTML-/Attributsonderzeichen, alle drei bekannten Fehlertypen und expliziter
anschliessender erfolgreicher Upload, unzulässige Ordner/Events auch ohne Datei,
fünf ungültige Eventwerte (inklusive überlanger Zahlen), Login/CSRF/Featuregate,
älteres gewähltes Event jenseits 50 Optionen, ursprünglicher Dateinamenfallback.
Dateibytes und Formulartexte bleiben ausserhalb der Session; Fehlerantwort hat
private,no-store und keine Redirect-/URL-Persistenz. Kein echter Driveaufruf.

Neun neue Prüfungen am echten Uploadcontroller: Autoöffnung/Fokus, native und
Fallbackdialoge, erneutes Öffnen, normales GET ohne Autoöffnung, korrektes
Unterordnerlabel, leerer Zielzustand, Labelübernahme beim Submit, Dateiersatz ohne
Titelverlust, Dateinamenfallback, Grössen-/Typablehnung und Dropzone.

- Relevante isolierte Python-Gruppe: docs_upload_recovery, document_access,
  docs_smoke, docs_folder_picker, merch_docs_return_target, field_errors,
  tabs_contract, primary_navigation, document_permissions, drive_storage:
  **237 bestanden, 2812 Warnungen, 41.81 s**.
- Nach Assetbuild: tests/scripts plus docs_upload_recovery und docs_folder_picker:
  **90 bestanden, 802 Warnungen, 4.67 s**. Gruppen überlappen, nicht addieren.
- Ganze JS-Gruppe `node --test tests/js/*.test.cjs`: **226 bestanden**.
- Isolierter run_existing_tests.py-Bootstrap via runpy vor pytest, synthetisches
  SQLite, kein dotenv/ausgehendes App-Netz; `-q --disable-warnings --tb=short
  -p no:cacheprovider`. Kein aktueller vollständiger Gesamtsuitelauf.
- Echter Assetbuild und Checker erfolgreich. PWA **3.16.86 / pwa.6948e7a0.js**,
  CSS und Offlinehash unverändert; keine Migration, keine neuen Dependencies.

Echte Browser-/Dateiauswahl-/Screenreader-/Geräte- und Driveabnahme bleiben offen.
DOM-Proben messen keine tatsächliche Fokus-/Sprachausgabe im Browser. Kein
Produktionszugriff, Versand, Push/Merge/Deploy oder PostgreSQL-Nachweis.
