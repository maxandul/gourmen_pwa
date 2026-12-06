# U4-03 / A-004: Tab-Semantik und Tastatur

## Vertrag vor Code (11.11.2026)

Quellen: FINDINGS A-004, U4-02 und die sieben Standardseiten/Hamburg sowie
[W3C APG Tabs Pattern](https://www.w3.org/WAI/ARIA/apg/patterns/tabs/)
(am 11.11.2026 primär gelesen). Bestehende Klassen und visuellen Muster erhalten.

Echte Seitenleisten Events/GGL und die bedarfsweise servergeladene Legacy-Merch-Verwaltung (alle Links forceNavigation) sind beschriftete
Seitennavigation mit aria-current, keine vorgetäuschten lokalen tablist/tab-Rollen.
Legacy-supplier ohne zugehörigen Tablink bleibt ebenfalls Seitennavigation. Für lokale
Widgets data-tab-Zuordnung vervollständigen: eindeutige IDs, aria-controls und
aria-labelledby, beschriftete tablist, aktiver Zustand und verborgenes inaktives Panel.
Servermarkup enthält stabile Verknüpfungen; ohne JS bleiben alle Standardlinks
native erreichbar. Roving tabindex erst bei gültig initialisiertem Widget.

Manuelle Aktivierung: Links/Rechts und Home/End bewegen den Fokus über verfügbare
Tabs, ohne Auswahl/URL/Formwerte zu ändern. Vertikale Widgets verwenden Auf/Ab;
bei horizontalen bleibt Auf/Ab natives Scrollen. Enter/Leertaste aktiviert einmal
über denselben Klickweg; forceNavigation/Step-Up bleiben Servernavigation. Beim
Verlassen der Leiste wieder aktiven Tab als nächsten Tab-Einstieg vorbereiten.
History stellt Zustände/tabindex ohne Fokusraub wieder her. Unbekannte Tasten,
Modifier, deaktivierte Ziele und verschachtelte fremde Widgets nicht übernehmen.
Panel als Tastaturziel erreichbar, nicht sichtbare Panels hidden. Keine neue Klasse.

Hamburg-Tagesbuttons verwenden dieselbe Tastatur-/Zustandslogik in ihrer lokalen
Programmleiste, ohne neue URL-Historie. Bisherige doppelte Klicksteuerung entfernen;
Programminhalte unverändert aus vorhandenen Daten rendern. Keine Fach-/Rechteänderung,
kein normaler Appstart oder externer Dienst. DOM-/Fokus-/Historytests sind Simulation,
echte Screenreader-/Browser-/Touch-/Geräteabnahme bleibt offen.

## Umsetzung und gezielter Nachweis

Sieben Standardseiten mit stabilen IDs/Verknüpfungen und explizit verborgenem inaktivem
Inhalt; Widgets als Widgets, servergeladene Events/GGL/Legacy-Merch-Verwaltung als
beschriftete Seitennavigation. Die Legacy-Verwaltung bereitet nur den aktuell gewählten
Datenbereich vor, daher wären rein lokale Wechsel dort falsch: forceNavigation für
beide Links erhält das bisher native Ladeverhalten. Sensible Profilaktivierung bleibt
über forceNavigation reauthentifiziert, auch bei manueller Tastaturauswahl/History.

Ein gemeinsamer Keyboard-Helfer mit roving tabindex, manuellem Fokuswechsel und
Aktivierung, deaktivierten Zielen/Modifiern/Wiederholungsschutz. Hamburg hat keinen
base.html-Wrapper: gemeinsames Script explizit eingebunden und Versionshelfer auf
beide Templates erweitert, alter Klickblock entfernt. Programmdaten und zeitliches
Sichtbarkeitsgate bleiben unverändert. Kein neuer Stil/keine Migration/Abhängigkeit.

Isolierter Bootstrap wie START_NEXT_AGENT, Auswahl tests/routes/test_tabs_contract.py,
test_primary_navigation.py, test_rating_input_preservation.py und test_step_up_session.py;
Optionen -q --disable-warnings --tb=short -p no:cacheprovider:
**120 bestanden, 1651 Warnungen, 30.66 s, Exit 0**. Serverseitige Default-/Fehler-/
Rechteverträge, reziproke eindeutige IDs, native Links ohne falsche Widgetrollen,
ohne JS erreichbare Linkziele, hidden, Standalone-Script einmalig, reales Hamburger
Route-Rendering nur mit synthetischem Sichtbarkeitsfixture und danach weiter 404;
Versionshelfer führt beide Templates im isolierten temporären Dateibaum nach.

```text
node --test tests/js/tabs_history.test.cjs tests/js/rating_statistics.test.cjs tests/js/sw_cache_isolation.test.cjs tests/js/merch_order_edit.test.cjs
node --check static/js/v2/tabs.js
```

**72 bestanden, Exit 0**, davon 46 Tab-/History-/Keyboard-Simulationen, plus bestehende
26 JS-Regressionen. Echter Controller unter vm, synthetischer DOM/Fokus/History,
kein Netz. Pfeile/Home/End/Wrapping und manuelle Aktivierung einmalig, Tab-Einstieg nach
Blur, horizontale/vertikale Orientierung, native Tasten/Modifier, disabled, IDs/Label/
hidden, geschützte Native-Navigation ohne Cached-Panelanzeige, Popstate ohne Fokusraub,
Formwerterhalt sowie Hamburg ohne URL-/Historymutation. Keine echte Browserabnahme.

## Breite Regression und abschliessende Formularprobe

Isolierter Bootstrap mit pytest, Optionen wie oben: **1289 bestanden, 48211
Warnungen, 510.52 s, Exit 0**. Auswahl: tests/services mit test_merch*.py,
test_billbro*.py, test_bank*.py, test_*allocation*.py, test_claim_refund*.py,
test_creditor*.py, test_private_reminder*.py, test_refund*.py, test_accounting*.py;
tests/routes/test_merch*.py plus test_billbro_finalization_boundary.py,
test_billbro_amount_validation.py, test_event_visibility.py, test_primary_navigation.py,
test_rating_input_preservation.py, test_optional_rating_forms.py, test_document_access.py,
test_docs_smoke.py, test_required_password_change.py, test_auth_revocation.py,
test_tabs_contract.py, test_step_up_session.py sowie
tests/models/test_payment_allocation_migration.py. Keine gesamte Testsuitebehauptung.
Ein früherer Zwischenlauf vor der Legacy-Navigationskorrektur zählt nicht als Nachweis.

Nach diesem breiten Lauf zusätzlich Profil-Formularrouting korrigiert: gebundene
Profil-/Sensitive-Formulare tragen ihren eigenen Zielwert; POST berücksichtigt die
vorhandenen WTForms-Präfixe vor dem URL-Fallback. Ein alter URL-Parameter darf nicht
das andere Formular wählen; sensible POSTs bleiben step-up-pflichtig. Der breite
Lauf enthält diese letzte Python-Ergänzung noch nicht; erneuter gezielter Abschluss
mit beiden neuen Regressionen siehe unten.
PWA **3.16.62 / pwa.9d3cdf91.js**, Quelle/Hashkopie/Manifest/Template und eigener Hamburg-
Scriptverweis konsistent. CSS-Hashes erhalten, U1 und Gesamtinitiative bleiben offen.

Abschliessender frischer Lauf nach der Profilkorrektur mit derselben gezielten
Vier-Datei-Auswahl: **122 bestanden, 1675 Warnungen, 31.07 s, Exit 0**. Darunter
Profilformular aus geschützter Ansicht mit eigenem Ziel, ungültiger Profil-POST
trotz altem Sensitive-URL-Parameter und Sensitive-POST trotz Profile-URL mit
weiter erzwungenem Step-Up. Die anfängliche neue Testannahme eines unpräfigierten
Feldnamens wurde auf den tatsächlich gerenderten WTForms-Namen korrigiert.
