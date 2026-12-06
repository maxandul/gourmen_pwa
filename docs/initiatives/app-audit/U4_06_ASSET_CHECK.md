# U4-06 / A-008: Offline-Assetprüfung

## Vertrag vor Code (11.11.2026)

Quellen: A-008, build_css.py, fingerprint_assets.py, update_pwa_version.py,
Manifest, Template-/SW-Referenzen und UI-Cacheworkflow. Bestehende Buildzuständigkeiten
beibehalten. Neuer read-only Prüfbefehl ohne App/DB/dotenv/Netz und ohne neue
Abhängigkeit. Fehler liefern Exit 1, Erfolg Exit 0. Klarer Dateibezug je Fehler.

Manifest muss ein String-zu-String-Mapping unter static/ sein. Quellen/Ziele müssen
existieren, Ziele korrekt benannt und anhand tatsächlicher Bytes gehasht sein;
Quelle/Hashkopie identisch. Keine stillschweigende Zeilenenden-Ausnahme. CSS-Bundle
muss dem vorhandenen Builder und seiner Kaskade entsprechen. PWA-Konstanten,
versionierte base-/Hamburg-URLs, zentrale CSS-/PWA-Headreferenz sowie Pflicht-
Precache-Assets müssen konsistent sein. Konkrete statische url_for-/Literalreferenzen
in HTML, SW, Offline-Seite und Webmanifest auf Existenz und aktuelle Manifest-
Zuordnung prüfen. Keine Behauptung vollständiger dynamischer Jinja-/JS-Auswertung.

Prüfer schreibt/repariert/pruned nichts. Temporäre Fixtures decken fehlende Quellen/
Ziele, falsche Bytes/Hashnamen, veraltete Referenzen/Versionen/Bundle und ungültige
Manifestpfade ab. Keine pauschale Neugenerierung von CSS/Sprite. Kein Produktions-
oder visueller Browsernachweis.

Vorab read-only erkannt: zwei Hashnamen (public.604da1b3.css und
components.0af66197.css) entsprechen CRLF-Bytes, Inhalt liegt jetzt mit LF vor.
Quelle/Kopie sind jeweils bytegleich; CRLF-Rekonstruktion reproduziert exakt die
alten Hashnamen. main-v2.css entspricht dem Builder bereits. Nach beweisbarer
Prüfermeldung nur diese zwei identischen CSS-Inhalte neu benennen/referenzieren,
alte Hashkopien behalten. Kein CSS-Inhalts-/Kaskaden-/Layoutwechsel. PWA-Version
wegen geänderter Auslieferungsreferenzen nachziehen. Deterministische Build-
Normalisierung/Ein-Befehl-Auslieferung bleibt gesondertes Folgepaket.

## Umsetzung und Nachweis

`python scripts/check_assets.py` oder `python -m scripts.check_assets`, optional
`--root <Repository>`: read-only Prüfung, keine App/DB/dotenv/Netz. Manifestpfade
werden auch gegen Symlinks/Verlassen von static begrenzt. Tatsächliche Kopiebytes
werden gehasht und mit Quelle verglichen. Build-CSS akzeptiert jetzt optional
css_root, bestehender Aufruf unverändert; Checker vergleicht kanonische Builderbytes
ohne globale Builderpfade umzuschreiben. Kern-Precache/Head- und Literalreferenzen
prüfen zusätzlich die Manifestzuordnung, damit vorhandene veraltete Dateien keinen
Erfolg vortäuschen. Dynamische Jinja-/JS-Referenzen bleiben ausserhalb der Abdeckung.

Erster echter Repository-Lauf meldete genau **2 Hashfehler, Exit 1**. Nach belegter
Bytegleichheit nur public.604da1b3.css -> public.240ba0eb.css und
components.0af66197.css -> components.0c981c11.css erzeugt; Manifest, drei öffentliche
Stylesheetverweise und SW synchronisiert. Alte Dateien erhalten. Kein CSS-Source-
oder Bundle-/Kaskadenwechsel; keine behauptete Produktionsstörung. Neuer echter
Repository-Lauf: **Assetprüfung erfolgreich, Exit 0**. Prüfer hat keine Reparatur
ausgeführt; Korrektur bewusst separat über bestehenden Fingerprintworkflow.

Isolierter Bootstrap run_existing_tests.py als audit_bootstrap, pytest -q
--disable-warnings --tb=short -p no:cacheprovider. Auswahl:
- tests/scripts/test_check_assets.py
- tests/routes/test_icon_contract.py
- tests/routes/test_disclosures_contract.py
- tests/routes/test_tabs_contract.py
- tests/routes/test_primary_navigation.py
- tests/routes/test_docs_smoke.py

**139 bestanden, 1182 Warnungen, 28.16 s, Exit 0**. Davon 29 neue temporäre
Asset-Fixtures: gültiger Baum, read-only Erfolg/Fehler/CLI, fehlende Quellen/Ziele,
veränderte Quell-/Kopiebytes, CRLF-Hashname ohne Ausnahme, falsches JSON/Typen/
Traversal/absoluter Pfad/Symlink, fehlende/veraltete CSS-Quelle, CRLF-Bundlebytes,
PWA-/Shell-/Hamburg-/Headversionen, fehlende konkrete Ziele, bestehende aber
veraltete Hashreferenzen und fehlende Kern-Precache-Einträge. Kein Test baut
oder migriert die normale App/DB, keine externen Requests.

```text
node --test tests/js/disclosures.test.cjs tests/js/tabs_history.test.cjs tests/js/rating_statistics.test.cjs tests/js/sw_cache_isolation.test.cjs tests/js/merch_order_edit.test.cjs
```

**111 bestanden, Exit 0**. PWA **3.16.65 / pwa.e611ac79.js**; bestehende
Versions-/Fingerprintwerkzeuge verwendet. Keine neue Abhängigkeit/Migration/Klasse
oder CSS-Inhaltsänderung. Vorherige 375/314/1289-Python-Gruppen sind historisch,
kein neuer Gesamtsuite-/Browser-/Produktionsbeleg. Weitere A-008-Arbeit: zuerst
deterministische Text-Fingerprints unter LF-/CRLF-Checkouts (U4-07), danach
einheitlicher Build/Referenzabgleich. A-006-Restkomponenten und U1 weiter offen.
