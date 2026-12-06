# ABS-02/ABS-01: Ordnerauswahl A-126/A-128/A-129/A-130

## Vertrag und Umsetzung (12.11.2026)

Aktiver gemeinsamer Controller in Dokumentübersicht, Ordnerseite und Dateidetail:
Ordnerauswahl für Upload, Verschieben und Wiederherstellen. Native Dialog-/Button-
bedienung und bestehende can_select-/Serverrechte erhalten. Keine neue API, Suche,
Modalinfrastruktur, Abhängigkeit, Speicherung oder Änderung eines Drive-Dokuments.

- A-126: Aufklappbuttons mit eindeutigen aria-controls-Zielen, aria-expanded und
  ordnerspezifischem Namen. Auswahlbuttons mit aria-pressed, immer genau ein
  ausgewählter Ordner. Keine role=tree-Erwartung mit unvollständiger Tastatur.
- A-128: Dialog vor Root-Fetch öffnen; dauerhafte Live-Statusregion mit Lade-/
  Fehlertext, aria-busy und Retry. HTTP-/Netz-/JSON-/Strukturfehler sichtbar;
  Kindfehler ebenfalls mit erneutem Versuch und explizitem Leerzustand.
- A-129: Jeder Kindcontainer direkt nach seiner Elternzeile statt am Ende aller
  Nachbarn; Rekursion bleibt vor nachfolgenden Geschwistern. Vorhandene Klasse
  __children erhält --space-3-Einrückung, alte dynamische Pixel-Inlinestyles entfernt.
- A-130: Generation pro Öffnen/Root-Retry, AbortController für offene Requests,
  Versuchszähler pro Kindladung und Connectedprüfung. Alte Erfolge/Fehler können
  weder neuen Inhalt noch Ziel/Status überschreiben oder einen Dialog wieder öffnen.
  Zuklappen während Laden entwertet den Versuch, Wiederaufklappen lädt frisch;
  vollständig geladene Zweige bleiben innerhalb derselben Öffnung erhalten.

Abbrechen/Escape/Schliessen ändert keine Zielwerte. Übernehmen schreibt nur das
aktuelle Input/Label. Fokus kehrt zum Auslöser zurück; Retry fokussiert einen
weiterhin sichtbaren Button. Ein altes Close-Event entwertet keine neue Öffnung.
Ordnernamen über textContent, IDs niemals in dynamischen CSS-Selektoren.

## Tests und Grenzen

19 neue DOM-/Fetchprüfungen am echten Controller: sofortiger Ladezustand, HTTP-/
Netz-/JSON-/Strukturfehler und Root-Retry, mehrere offene Nachbarzweige bis Tiefe 3,
controls/expanded/pressed und Einzelauswahl, Sonderzeichen, can_select=False,
Kindfehler/Retry/Leerzustand, drei ungültige Kindpayloads, Zuklappen während Laden,
parallele Öffnungen mit verspätetem Erfolg/Fehler, native/fallback Close-/Cancel-
Wege, alte Kindantwort/-fehler und queued Close nach neuer Öffnung. Keine echte
Netzanfrage; absichtlich auch Antwort nach ignoriertem Abort simuliert.

Drei neue echte Routenproben für alle Templateconsumer mit synthetischen erlaubten
Dokumenten: eindeutiger nativer Dialog, Live-Status, versteckter Retry und aktualisierte
Scriptreferenz. Bestehende Zugriffs-/Transporttests frisch mitlaufen lassen.

- Gesamte JS-Gruppe `node --test tests/js/*.test.cjs`: **217 bestanden**.
- Relevante Python-Gruppe document_access, docs_smoke, merch_docs_return_target,
  primary_navigation, tabs_contract: **164 bestanden, 1561 Warnungen, 34.06 s**.
- Nach Build: tests/scripts, docs_folder_picker, document_permissions,
  drive_access, drive_storage, drive_membership_transport:
  **139 bestanden, 860 Warnungen, 9.48 s**. Die Gruppen überlappen; nicht addieren.
- Python jeweils isolierter run_existing_tests.py-Bootstrap via runpy vor pytest,
  `-q --disable-warnings --tb=short -p no:cacheprovider`; kein dotenv/ausgehendes Netz.
- Echter Assetbuild und `scripts/check_assets.py` erfolgreich. PWA **3.16.85 /
  pwa.92ab0969.js**, CSS **main-v2.ea631c5a.css / components.78b0e256.css**,
  Offline **991650ba**; alte Hashdateien erhalten, keine Migration.

Keine aktuelle Gesamtsuite-/PostgreSQL-/echte Drive-/Browser-/Screenreader-/
Geräteabnahme. Die DOM-Proben prüfen keine reale Dialoggeometrie oder tatsächliche
Sprachausgabe; diese Abnahmen bleiben separat in den festen Abschlussgruppen.
