# ABS-02: Technikstatus und Flash-Schliessen A-119/A-120

## Vertrag vor Code (11.11.2026)

showUpdateStatus setzt nur display:block, obwohl der reale Statusbereich hidden
ist und globale hidden-Regel Vorrang besitzt. Ein alter Erfolgstimer kann zudem
spätere Fehlermeldung ausblenden. Flash-Initialisierung kennt nur Auto-Hide, keinen
Handler für den vorhandenen nativen Schliessenbutton.

Status einheitlich über hidden steuern; alte Inline-display-Werte entfernen.
Info/Erfolg/Warnung/Fehler mit vorhandener alert-Familie und Status-Liveregion,
pro Bereich nur aktuellen Erfolgstimer halten, Fehler/Warnungen lesbar erhalten.
Erfolg nach bisherigen fünf Sekunden ausblenden; erneute Meldung wieder sichtbar.

Native Flash-Schliessenbuttons entfernen nur ihre Meldung sofort und stoppen
deren Timer. Initialisierung wiederholbar ohne doppelte Handler/Timer. Erfolg/Info
behalten bisherige 5-s-/300-ms-Abblendfolge, Fehler/Warnungen bleiben bis bewusstem
Schliessen. Native Buttonaktivierung per Maus/Enter/Leertaste nicht durch eigene
Keyhandler ersetzen. Schweizer Beschriftung «Schliessen». Keine neue CSS-Komponente.

Originale JS-Module unter simuliertem DOM/Timer ausführen und echte Templates
synthetisch rendern. Keine reale Diagnose/Push-/Updateaktion oder Browser-/
Screenreader-/Geräteabnahme aus VM-Simulation behaupten. PWA-Build/-Version pflegen.

## Umsetzung und Nachweis

showUpdateStatus entfernt alten Inline-display-Wert, setzt hidden=False und nutzt
vorhandene alert/alert--info|success|warning|error-Klassen. Liveregion schon im
Techniktemplate mit role=status, aria-live=polite und aria-atomic=true. Nur ein
Erfolgstimer je Statusbereich; neue Meldung löscht ihn, nach fünf Sekunden hidden=True.
Info/Warnung/Fehler bleiben lesbar. Kein Stylesheet oder neues CSS-Pattern erforderlich.

Flash-Initialisierung bindet jeden nativen Button einmal. Klick entfernt nur die
eigene Meldung sofort und löscht deren ausstehende Timer. Keine eigenen Keyhandler;
native Tastatur-Buttonaktivierung bleibt. Info/Erfolg weiter fünf Sekunden plus
300-ms-Übergang, Warnung/Fehler bis bewusstem Schliessen. Schweizer aria-Beschriftung.

Vor Umsetzung **7 JS-Fehler**, danach **7 bestanden**. Gesamter JS-Lauf
**124 bestanden, Exit 0**, darunter alte Cache-/Tab-/Disclosure-/Places-Proben.
Gemeinsame Python-Auswahl **178 bestanden, 1182 Warnungen, 30.34 s, Exit 0**:
routes/test_status_flash_markup (2 Fälle), test_icon_contract, test_primary_navigation,
test_tabs_contract, test_disclosures_contract und tests/scripts.
Die echten Templates wurden gerendert/kompiliert; originale app.js/pwa.js unter
VM-DOM und kontrollierten Timern ausgeführt. Keine reale Maus-/Tastatur-/Browser-
Darstellungs-/Screenreader-/Geräteabnahme daraus ableiten; keine Diagnose/Push-/
SW-Reset-Aktion ausgelöst. Python isolierter run_existing_tests.py-Bootstrap,
pytest -q --disable-warnings --tb=short -p no:cacheprovider, synthetisches SQLite.

python scripts/build_assets.py --version 3.16.67 und check_assets.py erfolgreich.
PWA **3.16.67 / pwa.8029fde3.js**, App **app.06219c2c.js**, alte Hashdateien erhalten,
CSS unverändert. Keine Migration, keine Veröffentlichung oder externe Verbindung.

Nächster konkret noch vorhandener Rest A-016: aktiver Chart-DIV-Dialog in
static/js/v2/events-monatsessen-stats.js öffnet ohne Initialfokus/Fokusbegrenzung und
schliesst ohne Fokusrückgabe. Bestehenden Dialogvertrag gezielt umsetzen, keine
allgemeine Modal-/CSS-Umschreibung als neues Ziel.
