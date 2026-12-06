# U4-08 / A-008: Gemeinsamer Offline-Build

## Vertrag vor Code (11.11.2026)

Abhängigkeit: CSS-Quellen -> CSS-Bundle, einfache Assets/Version -> Hashnamen ->
Referenzen im Offline-HTML -> Offline-Hash -> übrige HTML-/SW-/Webmanifest-Verweise.
Kein Hashen einer Datei vor Aktualisierung ihrer eingebetteten Referenzen.
Inventar zeigt ausser offline.html auch app.js (Sprite) und pwa.js (Push-Icons) als
referenztragende Inputs. Konkrete Abhängigkeiten zwischen allgemeinen Inputs deshalb
als DAG auflösen, Zyklen vor Ausgaben ablehnen. Referenztragende CSS-Bundlequellen
sind aktuell nicht vorhanden und werden bis zu expliziter Erweiterung abgelehnt.
Keine geratenen Wiederholungsschleifen und kein pauschales dynamisches Umschreiben.

Ein Befehl: python scripts/build_assets.py [--version X.Y.Z] [--root PATH].
Ohne Version bestehenden Stand erhalten. Bestehende CSS-/Fingerprint-/Versions-
Werkzeuge verwenden, Manifest als Referenzquelle. Keine Logo-/Sprite-Neugenerierung,
kein Pruning oder Deployment. Nur statische Dateien/Templates in temporären Baum
kopieren (keine App/DB/dotenv), dort vollständig bauen/synchronisieren/prüfen.
Bei Validierungsfehler keine Ausgabe in Originalbaum. Bei Kopier-/Publizierfehler
kann eine Teilübernahme bestehen; kein transaktionaler Filesystemrollback behauptet.
Vor Übernahme geänderte Zielinputs erneut mit Snapshot vergleichen; keine
zwischenzeitlichen Benutzeränderungen überschreiben. Alte Hashdateien erhalten.

Prüfgrenzen: konkrete gequotete static-url_for-/Literalverweise, keine dynamische
Jinja-/JS-Auswertung. Version explizit, kein automatisches Hochzählen. LF/CRLF-
Quellvertrag aus U4-07 bleibt erhalten. Aktueller unveränderter Stand soll ohne
Auslieferungsänderung wiederholbar bauen. Tests in synthetischen temporären Bäumen,
kein normaler Appstart/Produktionszugriff. Danach endlicher Abschlussabgleich.

## Umsetzung und Nachweis

build_assets.py erstellt nur aus static/Templates eine temporäre Kopie. Bestehende
Werkzeuge erhalten optionale root-/Dateigruppenparameter bei unveränderten Einzel-
CLI-Aufrufen. Aus konkreten gequoteten Referenzen wird ein deterministisch sortierter
DAG abgeleitet; CSS-Bundle zuerst, allgemeine Inputs jeweils nach ihren Dependencies
synchronisieren und fingerprinten, zuletzt Templates/SW/Webmanifest synchronisieren
und check_assets ausführen. Referenzlose dynamische Inhalte nicht umschreiben,
bisher unversionierte URLs und Query/Fragmente erhalten. Keine Festpunktiteration.

Erst validierte geänderte Outputs übernehmen, Originalinputs vorher erneut vergleichen.
Validierungs-/Zyklus-/Inputfehler ändern den Originalbaum nicht. Kopierfehler bei der
Übernahme können Teilstand hinterlassen; Retry getestet, keine atomare Veröffentlichung
oder Sperre gegen Änderungen zwischen abschliessendem Vergleich und Kopieren behauptet.
Keine Logo-/Sprite-Generatoren, kein Pruning, kein Appstart/DB/ENV/Netz. Alte Fingerprints
und externe Manifestzuständigkeiten bleiben erhalten. Version nur explizit.

Isolierter Bootstrap run_existing_tests.py als audit_bootstrap, pytest -q
--disable-warnings --tb=short -p no:cacheprovider. Auswahl tests/scripts sowie
Tests unter routes: test_tabs_contract.py, test_icon_contract.py,
test_disclosures_contract.py, test_primary_navigation.py, test_docs_smoke.py.
**177 bestanden, 1182 Warnungen, 29.16 s, Exit 0**, davon 16 neue Buildfälle.
Quell-/Versionsänderung bis Offline-Hash/JS-Dependencies/Head/SW, stabile Wiederholung,
Altdateien/Fremdeinträge, ungültige Version, fehlende Eingabe, defektes Manifest,
fehlende Hashzuordnung, Zyklus, Symlink, erkannte konkurrierende Eingabeänderung,
Kopierfehler/Retry sowie CLI-Erfolg/Fehler. Synthetische temporäre Dateibäume.

```text
node --test tests/js/disclosures.test.cjs tests/js/tabs_history.test.cjs tests/js/rating_statistics.test.cjs tests/js/sw_cache_isolation.test.cjs tests/js/merch_order_edit.test.cjs
python scripts/build_assets.py
python scripts/check_assets.py
```

**111 JS-Prüfungen bestanden, Exit 0**. Zwei reale unveränderte Buildläufe jeweils
**0 Dateien geändert**, anschliessende Assetprüfung grün. PWA bleibt **3.16.65 /
pwa.e611ac79.js**, kein neuer UI-/CSS-Inhalt oder Versionsbump. Keine gesamte Testsuite-
oder Browser-/Produktionsabnahme. Paket abgeschlossen; statt weiterer Hilfspakete
folgt jetzt die [endliche Abschlussliste](ABSCHLUSS_RESTLISTE.md). A-008 ist lokal
abgedeckt, weitere dynamische Referenzen bleiben bei konkretem Änderungsbedarf
prüfpflichtig, keine pauschale zukünftige Buildgarantie.
