# ABS-02: Chart-Dialog-Fokus A-016

## Vertrag vor Code (11.11.2026)

Aktiver Events-Chartdialog öffnet als DIV ohne Fokussteuerung und schliesst ohne
Fokusrückgabe. GGL und aktive Buchhaltungsstatistik besitzen denselben konkreten
Fehler und dieselbe Chart-/Placeholder-Struktur. Alle drei aktiven Familien in
diesem begrenzten Paket angleichen; keine allgemeine Modal-/CSS-Umschreibung.

Quellen: [W3C APG Dialog](https://www.w3.org/WAI/ARIA/apg/patterns/dialog-modal/),
[W3C H102](https://www.w3.org/WAI/WCAG22/Techniques/html/H102), gelesen 11.11.2026.
Native HTML-dialog mit showModal für modale Fokusbegrenzung/inerten Hintergrund;
wie bestehender Drive-Upload, keine eigene Tab-Falle. Sichtbarer nativer
Schliessenbutton initial fokussiert, Escape/cancel sowie Close/Backdrop führen
über dieselbe vollständige Wiederherstellung. Rückkehr zum verbundenen Auslöser,
sonst nächster verfügbarer Chart-Auslöser. Keine gefährlichen Aktionen vorhanden.

Chartnode samt Daten/Horizontal-Scroll und Platzhalter erhalten, Body-Overflow
wiederherstellen, konkrete Chartinstanz für verzögertes Resize festhalten.
Programmatic close, wiederholtes Öffnen, Wechsel, verspätetes close-Event und
showModal-Fehler dürfen keine neue Ansicht zerstören oder Chart verlieren.
Ohne native API bleibt Inlinechart nutzbar; nicht unterstützte Vollbildbuttons
ausblenden statt ein unvollständig modales DIV vorzutäuschen.

Dialogreset nur für dialog.modal mit vorhandenen Modal-/Overlay-/Tokenstilen;
keine neue Komponente oder Farben. Alte inaktive accounting/stats.html ist ein
separater Legacy-Renderweg; registrierte Route leitet auf aktuellen Index weiter.
Keine aktive Route dorthin neu eröffnen oder Altvorlage nebenbei entfernen.

Synthetische Ausführung originaler Controller/echte Routen-/Templateproben und
Assetbuild/PWA. Natives Browser-Tab-/Screenreaderverhalten bleibt externe Geräte-
abnahme; VM-Beleg bestätigt Nutzung der nativen Schnittstelle und eigenen Lifecycle.

## Umsetzung und lokaler Nachweis

Drei aktive Templates mit beschriftetem nativem dialog und Schliessenbutton;
zugehörige Originalcontroller nutzen showModal/cancel/close. Stale Close-Events
können einen inzwischen geöffneten Chart nicht zurücksetzen. Resize hält die
konkrete Instanz statt die nach Close geleerte globale Variable. Eigener
Lifecycle stellt Chartposition, horizontale/Viewport-Scrollposition, Overflow und
Fokus wieder her. Ein gezielter dialog.modal-Reset verwendet vorhandene Styles.

15 neue VM-Lifecycle-Fälle (fünf je Familie), vier echte Routen-/Markupfälle.
Gesamte JS-Gruppe: **139 bestanden**. Bestehender Serviceworker-Test las einen
historischen CSS-Hash; er prüft nun den tatsächlich precachten aktuellen Stylesheet
weiterhin gegen den originalen Worker. Kein Fehlerpfad übersprungen.
Isolierte Python-Regression: **238 bestanden, 2257 Warnungen, 50.01 s**, Exit 0.
Auswahl: chart_dialog_markup, icon_contract, primary_navigation, tabs_contract,
disclosures_contract, event_visibility, dashboard_ggl_rank,
services/test_ggl_fractional_display, booking_values sowie tests/scripts. Native Tab-/Inert-Wirkung ist hier kein
realer Browserbeleg.

Assetbuild 3.16.68 und Checker erfolgreich; PWA pwa.7c97408f.js,
main-v2.885c10b8.css, components.75396684.css, offline.e54f9ddc.html.
Nichtfingerprintete Seitencontroller zusätzlich Events 1.2.6 / GGL 2.0.15,
damit auch deren HTTP-Cache erneuert wird. Alte Fingerprints erhalten, keine Migration.

Anschluss A-015: gemeinsame Topbar-Pause erkennt jetzt auch native dialog[open]
ohne Rollenattribute; Originalcontroller-Scrollprobe und aktuelle gemeinsame
Regression im [Tabkontext-Nachweis](ABS_02_TABKONTEXT.md). Keine neue Gesamtfreigabe.
