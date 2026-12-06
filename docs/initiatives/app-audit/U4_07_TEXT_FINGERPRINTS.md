# U4-07 / A-008: Plattformunabhängige Text-Fingerprints

## Vertrag vor Code (11.11.2026)

Bestehenden Fingerprinter, U4-06-Prüfer und CSS-Builderzuständigkeit geprüft.
Nur CSS/JS/HTML/SVG (Suffix ohne Beachtung der Gross-/Kleinschreibung) kanonisieren:
CRLF-Bytepaare werden LF. Einzelnes CR, UTF-8/BOM, sonstige Bytes, Whitespace und
Schlussnewline unverändert; kein Dekodieren/Trimmen. Alle anderen Dateien,
insbesondere Bild-/ICO-/WebP-Dateien, vollständig bytegetreu. Kein generelles
Universal-Newline-Verhalten und keine heuristische Text-/Binärerkennung.

Hashname aus denselben kanonischen Bytes wie die geschriebene Kopie. Quelldateien
nicht verändern. LF-Bestand muss dieselben Hashnamen behalten, unter CRLF-Checkout
identische logische Textquellen dieselben Kopiebytes/Hashnamen liefern. Kleinen
Standardbibliothek-Helfer von Fingerprinter und Prüfer teilen. Prüfer vergleicht
Quelle kanonisiert, Ziel selbst muss exakt kanonisch sein; tatsächliche Zielbytes
weiter hashen. Keine Ausnahme für falsche alte CRLF-Hashnamen oder kaputte Kopien.

Fremde Manifest-Einträge und alte Hashdateien erhalten. Kein Pruning, keine
CSS-/Sprite-Neugenerierung, keine Referenz-/PWA-Versionsänderung notwendig, sofern
der echte LF-Lauf keine geänderten Assets erzeugt. Temporäre LF/CRLF/Binär-/
Idempotenz-/Schreibfehler-/Retry-Fixtures, read-only-Prüfer und realer Assetcheck.
Kein App-/DB-/Netz-/Produktionszugriff; Gesamtbuild/Referenzabgleich separat.

## Umsetzung und Nachweis

asset_bytes.canonical_bytes ist gemeinsame reine Standardbibliothekfunktion.
Fingerprinter liest jedes Asset einmal, hasht und schreibt denselben kanonischen
Snapshot. Optionaler root-Pfad für temporäre Prüfbäume, CLI unverändert. Ungültiges
JSON/Mapping vor jedem Kopieschreiben ablehnen; Quellen/Fremdmanifest/Altdateien
erhalten. Checker normalisiert nur Vergleichsquelle, verlangt Zielkanonizität
und weiterhin tatsächlichen Bytehash. CSS-Builderzuständigkeit unverändert.

Isolierter Bootstrap run_existing_tests.py als audit_bootstrap, pytest -q
--disable-warnings --tb=short -p no:cacheprovider. Auswahl:
- tests/scripts/test_fingerprint_assets.py
- tests/scripts/test_check_assets.py
- tests/routes/test_icon_contract.py
- tests/routes/test_disclosures_contract.py
- tests/routes/test_tabs_contract.py
- tests/routes/test_primary_navigation.py
- tests/routes/test_docs_smoke.py

**161 bestanden, 1182 Warnungen, 27.42 s, Exit 0**, davon 22 neue Fälle (51
gemeinsame Scriptprüfungen). Getrennte LF-/CRLF-Dateibäume liefern gleiche Hashnamen
und Kopiebytes, idempotente Wiederholung, BOM/einzelnes CR/Schlussnewline/Whitespace
erhalten, binäre CRLF-Bytes unverändert, keine Quellmutation, fremde Manifestwerte
und Altdateien erhalten. Simulierter Fehler mitten beim Schreiben einer neuen
Hashkopie lässt das bisherige Manifest erhalten; Wiederholung repariert die
partielle neue Kopie, ohne Altdateien zu entfernen. Ungültiges Manifest stoppt vor
Ausgaben. Kein transaktionaler Rollback aller Dateien/Manifestschreibfehler zugesichert.

Checker akzeptiert CRLF-Quellen zur passenden kanonischen LF-Kopie (CSS/JS/SVG),
weist eine CRLF-Kopie selbst mit passendem tatsächlichem CRLF-Hash weiter zurück.
Vorherige U4-06-Fehlerproben bleiben grün. Tests synthetisch/temporär, ohne Appstart,
Netz/dotenv oder Produktionsdaten.

```text
node --test tests/js/disclosures.test.cjs tests/js/tabs_history.test.cjs tests/js/rating_statistics.test.cjs tests/js/sw_cache_isolation.test.cjs tests/js/merch_order_edit.test.cjs
python scripts/fingerprint_assets.py
python scripts/check_assets.py
```

**111 JS-Prüfungen bestanden, Exit 0**. Zwei echte lokale Fingerprintläufe jeweils
mit erfolgreicher Assetprüfung; SHA-256-Snapshot aller getrackten static-/Template-
Dateien vor/nach identisch. Keine neue oder veränderte Auslieferungsdatei/-referenz,
PWA bleibt **3.16.65 / pwa.e611ac79.js**; deshalb kein unnötiger Versionsbump.
Keine CSS-/Sprite-Neugenerierung, keine Migration/Abhängigkeit oder Veröffentlichung.
Vorherige Testgruppen historisch, keine erneute Gesamtsuite-/Browser-/Produktionsabnahme.
Nächstes U4-08: begrenzter gemeinsamer Build und Referenzabgleich nach geklärter
Abhängigkeitsreihenfolge. Weitere A-006-Komponenten und U1 bleiben offen.
