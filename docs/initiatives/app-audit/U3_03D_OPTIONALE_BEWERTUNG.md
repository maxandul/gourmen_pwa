# U3-03d: Optionale Bewertungskategorien

## Vertrag vor Code: d1 Daten/Auswertung

Bestaetigte Quelle: BEWERTUNG_GGL_ENTSCHEIDUNGEN.md/F8. Essen bleibt Pflicht,
Getraenke/Service werden nullable. NULL bedeutet nicht bewertet, nie null Sterne.
Migration separat: bestehende IDs, Werte und Zeitstempel unveraendert; Downgrade
vor jeder Schemaaenderung ablehnen, sobald eine optionale Kategorie NULL enthaelt.
Kein Auffuellen oder Umschreiben historischer Bewertungen.

Einzelmittel nur aus vorhandenen Kategorien. Fuer Aggregation ungerundetes
Einzelmittel verwenden, erst den angezeigten Endwert runden. Jeder Datensatz
hat dasselbe Gewicht, auch ueber mehrere Besuche desselben Restaurants hinweg.
Kategorie-Mittel mit eigener Anzahl und None bei fehlenden Werten; Gesamtzahl
separat. Gemeinsamer reiner RatingSummaryService fuer Event/API, oeffentliche
Restaurantliste und interne Restaurantdaten. Organisator-Eventmittelgewichtung,
Zeit-/Sichtbarkeitsfilter und deaktivierte Altbewertungen bleiben separate Regeln.

Alle Leser von category/average_rating erfassen; kein float(None), kein
None/5. D1 enthaelt defensive fehlend-Anzeige der vorhandenen Leser, aber noch
keine optionalen Eingaben (d2). D2 ergaenzt Formulare mit Kein-Wert-Auswahl und
korrekten Kategorieanzahlen. Keine echte Produktionsmigration oder Nachricht.

Regression: F8-Beispiel 5 (nur Essen) und 3/3/3 => 4, mehrere Besuche mit
unterschiedlicher Bewertungsanzahl, ungerundete Einzelmittel, keine Kategorie-
werte, Altwerte unveraendert, API/oeffentliche und interne Seite. Synthetische
Migration Upgrade/Downgrade/Upgrade plus verweigerter verlustbehafteter Downgrade.

## D1 umgesetzt und lokal geprueft

Separate Migration **5ef7fed**, Revision u303d120261110 nach u30120261021:
**4 bestanden, 0.17 s**. SQLite Upgrade/Downgrade/Upgrade mit vollstaendigem
Datenerhalt/FK-Check und Sperre fuer NULL je Kategorie/beide. Keine Live-Migration.

RatingSummaryService und ungerundetes Einzelmittel implementiert. Kategorieanzahlen
im API-/Restaurantkontext, NULL statt erfundenem Nullwert. Originale Leser
fuer fehlende Werte abgesichert; erster neuer Seitentest reproduzierte None/5
(1 fehlgeschlagen/3 bestanden), danach behoben. Statistik-JS behandelt NULL
als fehlend und sortiert es zuletzt. Model/Service/HTML lesen ohne Datenmutation.

Isolierter audit_bootstrap, Python 3.12.14: optional_rating_summary,
optional_rating_migration, rating_input_preservation, rating_return_target,
rating_eligibility und event_visibility, -q --disable-warnings --tb=short
-p no:cacheprovider: **98 bestanden, 1879 Warnungen, 17.57 s**, Exit 0.
Node rating_statistics (echtes Modul/DOM-Harness), sw_cache_isolation und
merch_order_edit: **26 bestanden**, Exit 0. F8-5/3-Beispiel, Mehrbesuchsgewichtung,
keine Zwischenrundung, Counts/NULL, API/oeffentliche/interne Seite, XSS und
bidirektionale NULL-Sortierung abgedeckt. Bestehende Einzelwerte erhalten.

PWA **3.16.49 / pwa.16f3641b.js**, Manifest/Templateverweis nachgefuehrt.
Keine optionalen POSTs vor d2 freigeschaltet. Kein neuer Gesamtsuite-/PostgreSQL-
oder Browsernachweis. Synthetische Daten, kein dotenv/ausgehendes App-Netz,
kein Push/Merge/Deploy. Historische Filter/Organisatorgewichtung nicht neu definiert.

## Vertrag vor Code: d2 Formulare/Anzahlen

Getraenke/Service mit Optional und NumberRange(1..5); leer/fehlend als NULL,
nichtleere ungueltige Werte weiter abweisen. Gemeinsames Feldmakro zeigt optional
und Nicht bewertet als Standard/Reset-Auswahl, required nur fuer Essen. Edit-
GET laedt vorhandene Werte, Edit-POST kann optionale Werte gezielt leeren.
Datenbankdefaults duerfen fehlende POSTwerte nicht wieder auffuellen.

Event zeigt Kategorieanzahlen neben den bestehenden Kennzahlen, Statistik-JS
je Kategorie mit Anzahl. Oeffentliche Hitlist/Landing haben eine vorhandene
Disclosure mit ausschliesslich Aggregaten und Kategorieanzahlen. Keine Namen,
Einzelbewertung oder Kommentare oeffentlich; keine neue Klasse oder CSS.
Die d1-Migration muss vor einem spaeteren Rollout angewandt sein; nicht live.

## D2 umgesetzt und lokal geprueft

Optionale Formfelder/Reset freigeschaltet, Essen weiterhin required. Fehlende,
leere und Whitespace-POSTs speichern NULL; nichtleere Werte weiter 1..5.
Die Reset-Option ist auch bei bereits gespeichertem Zahlenwert vorhanden;
HTML-Parserregression prueft Optionen statt nur kuenstlicher Blank-POSTs.
Vorhandene Fehler-/Fokus-/Rueckkehrvertraege erhalten. Kategorieanzahlen bei
Event/Statistik und in oeffentlicher Disclosure, nur Aggregate. Fehlende Werte
als Nicht/Noch nicht bewertet statt erfundener Nullzahl. Kein neues CSS.

Gezielt zuerst **83 bestanden, 1482 Warnungen, 15.99 s**; erweitert um neue
Formfaelle/Reminder **154 bestanden, 2813 Warnungen, 35.18 s**. Nach Sprachpflege
und breiterem Anschluss **200 bestanden, 3832 Warnungen, 43.14 s**. Anschliessend
Reset-Optionsregression erweitert und final denselben Lauf wiederholt:

```text
tests/routes/test_optional_rating_forms.py
tests/services/test_optional_rating_summary.py
tests/services/test_optional_rating_migration.py
tests/routes/test_rating_input_preservation.py
tests/routes/test_rating_return_target.py
tests/routes/test_rating_eligibility.py
tests/routes/test_event_visibility.py
tests/services/test_rating_reminders.py
tests/services/test_billbro_attendance.py
tests/services/test_cleanup_undo.py
tests/routes/test_static_caching.py
-q --disable-warnings --tb=short -p no:cacheprovider
```

Isolierter audit_bootstrap, Python 3.12.14, synthetisches SQLite: **200 bestanden,
3832 Warnungen, 43.23 s, Exit 0**. Node rating_statistics,
sw_cache_isolation, merch_order_edit: **26 bestanden**, Exit 0.
32 neue Formfaelle: nur Essen, leere/fehlende/Whitespace-Kategorien, Reset nach
bestehender Bewertung, default ohne erfundene 5, Pflicht-Essen, sechs ungueltige
Nichtleerwerte je optionalem Feld fuer Neu/Edit, Eingabeerhalt und Cleanup-
Rueckkehr. Oeffentliche Landing/Hitlist auf Counts/Aggregate ohne Kommentar
geprueft. Kategorieanzeigen und reale Statistik-JS-Renderer im DOM-Harness.

PWA **3.16.50 / pwa.6088ddbc.js**, Manifest/Fingerprint/Templateverweis geprueft.
Keine weitere Migration nach 5ef7fed; diese bleibt vor spaeterem Rollout noetig.
Keine historische Datenmutation, keine Produktionsmigration, kein Versand,
kein Push/Merge/Deploy. `git diff --check` fuer handgeschriebene Aenderungen
sauber; Fingerprintkopien bewahren historischen Quell-Whitespace.

Zusaetzlicher Chromium-Versuch ueber synthetisches Flask-Testclient-Routing
scheiterte bereits beim Start: process_singleton_posix socket() Operation not
permitted. Keine Screenshots/visuelle Abnahme erzeugt, nicht als bestanden
gezaehlt. Unbestaetigten Versuchscode nicht uebernommen. Echte Browser/Geraete,
PostgreSQL und Python 3.11 bleiben ohne neuen Nachweis. Kein Gesamtsuite-Beleg.
Nächstes begrenztes Paket: U2-17c2a, G1-Ausgleichsvorbereitung fuer bezahlten
Zahlweg-/Glaeubigerwechsel; bestehende Zahlungen erhalten.
