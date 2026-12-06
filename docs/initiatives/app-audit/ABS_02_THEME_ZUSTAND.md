# ABS-02: Theme-Zustand A-098

## Vertrag vor Code (11.11.2026)

Aktueller Quellrest bestätigt: getCurrentTheme und toggle lesen über getTheme den
gespeicherten Wert oder light. applyTheme setzt bei Systemwechsel/resetToSystem
bereits den DOM-Zustand vor dem themechange-Event. Ohne gespeicherte Auswahl kann
DOM dunkel sein, während Schalter hell meldet und nächster Toggle erneut dunkel setzt.

getTheme bleibt Auswahl für Initialisierung (gespeicherte gültige Wahl oder vorhandener
Hell-Standard wie im frühen Headscript). getCurrentTheme liest den gültigen angewendeten
DOM-Zustand, mit bestehender Initialauswahl als Fallback. toggle verwendet denselben
wirksamen Zustand. Bestehende manuelle Wahl, Systemchange-Gate, Speicherkey, Events,
Meta-Farbe und Resetverhalten behalten. Keine neue System-/Standardpolitik oder
neue Storage-/Cross-Tab-Funktion. Originalmanager und tatsächlichen Schalter gemeinsam
in VM prüfen, einschliesslich mehrerer Schalter und erneuten Seitenstarts.

## Umsetzung und lokaler Nachweis

getCurrentTheme liest gültiges data-theme, toggle verwendet diese Funktion.
Initialauswahl getTheme unverändert. Kein neues UI, Storagekey oder OS-Verhalten.
Fünf neue VM-Verträge führen frühen Headscript, ThemeManager und beide tatsächlichen
ThemeToggle-Instanzen gemeinsam aus: Systemwechsel mit anschliessendem Klick,
Reset zum dunklen System, initialer Hell-Standard/gespeicherte Auswahl samt Reload,
mehrfache automatische Wechsel und angewendeter Zustand getrennt von Startpräferenz.
Vor Code vier Fehler; nach Code fünf bestanden. Symbol, Label, aria-checked,
Meta-Farbe und DOM auf Übereinstimmung geprüft. Storage-/Timer-/DOM-Stellvertreter,
keine echte OS-/Browser-/Screenreaderabnahme.

173 Python-Prüfungen bestanden (1255 Warnungen, 29.60 s): shell_layout,
tabs_contract, chart_dialog_markup, primary_navigation sowie tests/scripts über
isolierten Runner. 154 JavaScript-Prüfungen der ganzen JS-Gruppe bestanden.
Assetbuild/Checker: 3.16.72 / pwa.726fb7e1.js, CSS unverändert. Keine Migration.
