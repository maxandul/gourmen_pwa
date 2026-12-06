# ABS-03: Formularerhalt bei PWA-Updates A-103

## Vertrag vor Code (12.11.2026)

Aktiver controllerchange und zwei manuelle Updatefunktionen rufen bisher direkt
reload auf. Workeraktivierung/skipWaiting/claim und private Cachegrenzen bleiben.
Gemeinsamer clientseitiger Reloadweg: erste Übernahme weiterhin ohne Reload;
echtes Update auf einer Seite ohne Formular/Editor und ohne Bearbeitung einmal
reloaden. Bei vorhandenem Formular/Eingabefeld/Editor konservativ nicht automatisch
reloaden, auch bei leeren, autofill-/servervorbefüllten oder abgewiesenen Formularen.
Keine unsichere Unterscheidung zwischen sauberem und ungespeichertem Feldwert.
Input/change/submit merkt ausschliesslich Aktivität als Boolean im Tab, damit
auch nach Entfernen/Zurücksetzen/Deaktivieren dynamischer Felder kein späterer
Updateevent ungefragt lädt. Keine Feldwerte, Dateinamen oder Entwürfe speichern.

Ausstehender Reload zeigt einen dauerhaften status-Hinweis mit bestehendem alert/
btn-Design und explizitem Neuladen. Kein Fokuswechsel, keine automatische Frist.
Bei explizitem Reload auf Formular-/bearbeiteter Seite zusätzlich native Bestätigung
mit Hinweis auf ungespeicherte Eingaben. Abbruch erhält Seite/Hinweis, auch nach
weiterem controllerchange oder Fokus-/Updatecheck. Prüfung zur tatsächlichen
Reloadzeit (auch bei manuellen Timern), keine vorab erteilte dauerhafte Zustimmung.
Erfolg-/Fehler-POSTs unverändert, keine Submitblockade oder künstliche Wiederholung.
Nach erfolgreicher Navigation lädt das nächste Dokument den aktuellen Stand.

Alle Reloads in pwa.js durch denselben Guard führen, doppelte Reloads verhindern.
Mehrere Tabs entscheiden unabhängig; keine tabübergreifende Reloadfreigabe. Bereits
aktive Version bei manuellem Updatecheck nicht als noch zu installierende Version
bezeichnen. DOM-/VM-Lifecycleproben plus Asset-/Seitenregression; reale Workerupdates,
Dateiauswahl, Autofill, Geräte und Mehrtabbrowser bleiben ABS-06.

## Umsetzung und tatsächlicher Nachweis

Gemeinsamer requestUpdateReload für automatischen controllerchange und beide
manuellen Timer; allein dort bleibt ein reload-Aufruf. Konservativer DOM-Check
auf Formular/Eingabe/Editor plus capture-Listener für input/change/submit. Keine
Feldwerte gelesen/geschrieben, keine reset-/submit-Erfolgsannahme, keine privaten
Speicherzugriffe. Permanentes role=status-Banner im bestehenden Benachrichtigungs-
host, sonst main/body, ohne neue CSS-Klasse/Fokuswechsel/automatische Frist.
Abbruch der nativen Bestätigung erhält auch manuelle Anfragen als Hinweis.

14 neue VM-Lifecyclefälle in tests/js/pwa_update_forms.test.cjs prüfen Original-
Methoden: erste/echte Übernahme, vorhandenes Formular ohne Edit, entfernte dynamische
Felder nach input/change/submit, wiederholter Abbruch/spätere Zustimmung, Submit
ohne Erfolgsfreigabe, unabhängige Instanzen/Hostfallback, spätere Edits während
manuellem Check, beide Timerwege, aktivierte aufgeschobene Version, Fokus-/
Updatecheck ohne Zustimmung, Fehler und wieder aktivierbarer Prüfbutton. Erste
Harnessfassung liess drei Promise-/Timerketten zu kurz laufen; Microtaskdrain
korrigiert. Danach 14/14, gesamte JS-Gruppe nach Build **175 bestanden**.

Synthetische DOM-/Dateimarker sind keine echte Browser-Dateiauswahl/Autofillprüfung.
Insbesondere keine Geräte-/Screenreader-/Mehrtabbrowserabnahme behaupten.
Aktuelle isolierte Python-Gruppe **158 bestanden, 1064 Warnungen, 48.80 s, Exit 0**:
tests/scripts, profile_event_field_errors, field_errors, booking_values,
auth_revocation. Assetcheck Exit 0. PWA **3.16.80 / pwa.324169fc.js**,
CSS/Offlineasset unverändert; keine Migration. Kein Push/Merge/Deploy.
