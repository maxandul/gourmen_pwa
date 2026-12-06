# ABS-01: Vollständige Bestellvalidierung A-048

## Vertrag vor Code (18.11.2026)

Aktiver Legacy-Neubestellweg validiert komplette Auswahl vor Bestellkopf/-positionen.
Keine leere Bestellung, kein zip-Abschneiden oder stilles Auslassen positiver
ungültiger/unbekannter/inaktiver/mehrdeutiger Positionen. Nichtnegative ganze Mengen
und aggregierte Mengen/Beträge im bestehenden MoneyService-Integerbereich; aktuelle
Katalogpreise und bestehende Keine-Marge-Regel, auch kostenlose Positionen möglich.
Alle Positionen oder keine; Fehler/Commitfehler rollen zurück. Bestehende Orders,
Claims, Preis-/Bezeichnungssnapshots und Rundenmodell erhalten. Keine Migration.

Blanko-Katalogzeilen mit deaktivierten Controls sind keine Bestellung: komplett
leere Farbzeilen ohne Grösse/Menge dürfen unbestückt bleiben. Andere Arraylängen
müssen zusammenpassen. Controller übermittelt beim Neubestell-Submit auch leere
Controls, damit Lücken zwischen Zeilen nicht deren Zuordnung verschieben.

Bearbeitungsformular/-controller für Neuanlage verwenden (Creation-Modus), bestehende
Editregeln/gebundene Preise nicht ändern. Fehlereingaben escaped erhalten, unbekannte
oder inzwischen inaktive Artikel nur als übermittelte, nicht verfügbare Auswahl
anzeigen, keine versteckte Katalogmetadatenoffenlegung. Nutzer wählt sie bewusst
neu aus aktuellem Sortiment. Keine neue CSS-Komponente oder allgemeiner UI-Umbau.

Neuaufträge sind weiterhin separate bewusste Bestellungen, kein neuer Token-/Retry-
oder Exactly-once-Vertrag. Erstvalidierung vor Mutation, echte DB-/Rollback-,
Routen-/CSRF-/Eingabeerhalt- und gemeinsamer Controller-/Editregression prüfen.
Keine Produktionsdaten/externen Dienste; PostgreSQL-/Browserabnahme separat offen.

## Umsetzung und lokaler Nachweis (18.11.2026)

MerchOrderCreateService nutzt bestehende Artikel/Varianten/Order/Item-Modelle.
Artikel und aktive Varianten stabil sperren und neu laden, Auswahl eindeutig
normalisieren, Mengen aggregieren und Preise/Summen vor erstem INSERT prüfen.
Ein Commit speichert Kopf, Positionen und vorhandene Beschreibungssnapshots.
Fachliche und technische Fehler rollen vollständig zurück; keine Roh-SQL-Details
im Fehlertext, HTTP 400 mit gebundenem Korrekturformular. Erfolg wie bisher Redirect.
Die Variante muss aktiv, der Artikel verfügbar und die Auswahl eindeutig sein.

order.html verwendet das vorhandene order_edit.html im Neuanlagemodus; die
519-zeilige duplizierte Vorlage mit Inlinecontroller entfällt. Bestehender
merch-order-edit.js steuert beide Modi, nur Neuanlage aktiviert Submit-Controls.
Drei neue JS-Fälle für Submitzuordnung, Fehlererhalt und Edit-Modustrennung;
überholte Inlinecontroller-Labelprobe durch gemeinsame Controllerabdeckung ersetzt.
Vorhandener Mehrdeutigkeitstest erwartet jetzt auch für Neuanlage HTTP 400.
Keine neuen CSS-Klassen, keine Schema-/Forderungs-/Rundenänderung.

Neue synthetische Routenfälle: leere/Nullauswahl, negative/gebrochene/exponentielle
und überlange Mengen, Integergrenzen, unvollständige Arrays, ungültige/überlange
Artikel-IDs, unbekannte/inaktive/teilweise ungültige Auswahl; jeweils kein DML
und kompletter Bestandsvergleich. Erfolgsfall ignoriert gefälschte Preise/Owner,
sichert Totale und Snapshots ohne Claim; doppelte Zeilen aggregieren. Kostenlose
Position an Mengengrenze möglich, Preis-/Mengen-/Summenfehler vor Mutation.
Echter Item-Insert- und Commitfehler ohne Teilbestand, gültiger Retry, Escaping/JSON
und eingeschaltete echte CSRF-Prüfung geprüft.

Gezielter Lauf vor Assetbuild: **65 bestanden, 1194 Warnungen, 45.15 s**,
Testdateien test_merch_order_creation.py, test_merch_order_edit.py und
test_merch_variant_integrity.py. Breiter Lauf nach Build: **403 bestanden, 5232 Warnungen, 225.11 s (Exit 0)**.
Bootstrap run_existing_tests.py als audit_bootstrap, pytest -q --disable-warnings
--tb=short -p no:cacheprovider; genaue Auswahl siehe unten. Kein dotenv/App-Netz.

Breite Auswahl: routes/test_merch_order_creation.py, test_merch_read_only.py,
test_merch_area_permissions.py, test_merch_prices.py, test_merch_grouping.py,
test_merch_list_scaling.py, test_merch_docs_return_target.py; services/
test_merch_order_edit.py, test_merch_variant_integrity.py, test_merch_order_status.py;
routes/test_tabs_contract.py, test_field_errors.py, test_primary_navigation.py und
tests/scripts. Gruppen überlappen; keine Addition als Gesamttestzahl.

node --test tests/js/*.test.cjs: **241 bestanden**. Assetbuild --version 3.16.89
und separater read-only check_assets.py erfolgreich. PWA neu pwa.8cd4f56f.js; CSS
main-v2.ea631c5a.css und offline.991650ba.html erhalten. Fingerprintkopie entspricht
CRLF-normalisierter Quelle, keine Quellenbereinigung für alte Leerzeichen.

Keine neue Gesamtsuite-, PostgreSQL-/Parallelitäts-, echte Browser-/Touch-/
Screenreaderabnahme. Wiederholschutz erfolgreicher POSTs (A-052), Preisfestlegung
und Rundencutover bleiben getrennt. U1 und Gesamtinitiative weiterhin offen.

Abschlussprüfung: 141 eindeutige Register-IDs erhalten, genau eine bereite
Paketzeile und lokale Steuerungslinks geprüft. diff --check ohne Fehler für
den Änderungssatz ausser der bytegetreu erzeugten PWA-Fingerprintkopie; deren
normalisierte Quellgleichheit separat bestätigt. Bestehende Branchkette erhalten.
