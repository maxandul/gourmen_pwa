# U2-18: Merch-v2-Runden und Finanzanbindung

## Vertrag vor Code: erstes zusammenhängendes Bündel U2-18a

Zielbasis MERCH_ZIELVERSION.md: c90082ea9ef3d686299ddd68b2012ee9e430a11e,
am 10.11.2026 lesend nachgeladen, kein Branchwechsel/Merge. V2-Tabellen und
Runden-/Bestellidentitäten aus backend/models/merch_v2.py übernehmen; nicht das
alte Bestellmodell um eine dritte Rundengeneration erweitern. Alte Tabellen wie
im ursprünglichen v2-Migrationsplan auf *_legacy umbenennen; IDs, Forderungs-FKs,
gebundene Preise, Beschreibungen und bestehende Aufrufer erhalten. Keine automatische
Artikel-/Bestellübernahme oder erfundene Zuordnung alter Bestellungen zu Runden.
Altes System bis zum gesonderten Cutover erreichbar; neuer Rundenweg separat.

Dieses Bündel: neuer Lieferant/Artikel/Ausführung im v2-Katalog, Runde mit ausdrücklich
gewähltem Zuschuss, Sortiment, Öffnen, eigene verbindliche Bestellung, Änderungen
während OPEN, Sperren, Finanzvorschau effektiver Ausführungspreise und Festschreiben
mit Mitgliederforderungen. Neuere bestätigte Regeln überschreiben alten Branch:
keine freie Marge, effektiver Ausführungspreis ist Grundlage, fester Zuschuss einmal
pro Mitglied/Runde, höchstens Warenwert. Vorläufiger Preis erzeugt keine Forderung.
Definitiver Preis braucht keine zweite reguläre Mitgliederbestätigung.

Vor Festschreiben Gesamt, Zuschuss und Eigenanteil je Mitglied zeigen. Werte in
Rappen, kein Float, endliche exakte Eingaben und Summengrenzen; doppelte Varianten/
fremde Rundenpositionen ablehnen. Ein Member hat eine Bestellung pro Runde.
Versionierte Aktionen/Finanzvorschau mit Akteur/Zugang/Status/Snapshot, atomare
Historie und wiederholbare Bestätigung, keine Teilforderungen nach Fehlern.
Marketing/merch_manage verwaltet, aktives Mitglied nur eigene OPEN-Bestellung,
Finanz-Leserecht sieht Zahlen; alle aktiven Mitglieder sehen veröffentlichte Runden.
Bankeingänge begleichen neue v2-Claims über vorhandenen 3400-Bankabgleich; keine
manuelle PAID-Flag-Zahlungsbehauptung. Altforderung und v2-Forderung getrennt.

Folge U2-18b: Lieferantenrechnung/-zahlung auf 6650/6660 mit summenerhaltenden
Teilzahlungen im jeweiligen Zahlungsjahr; historische Teilbuchungen unverändert,
Rundungsrest spätestens bei Restzahlung. G2/G3/K1: Gutschrift ohne Eingang ist
keine Einnahme; echte Lieferantenrückflüsse 3620 und Mitgliedererstattung 6710
unabhängig verfolgen. Keine doppelte Gesamtausgabe plus Zuschussbuchung, offener
Mitgliederbetrag erhöht keinen Zuschuss. Keine automatischen Überweisungen.
Lieferung/Teilübergabe/Ersatz/Storno/automatischer Abschluss folgen mit diesen
Gegenposten; keine falsche Behauptung abgeschlossener Runde durch PAID allein.

Separate Migration; Downgrade bei v2-Nutzung verweigern. Nur synthetische Tests,
kein dotenv/Produktionszugriff; PostgreSQL-Locks und echte Geräte externe Abnahme.

## Lokal umgesetzt: U2-18a (10.11.2026)

Separate Migration `8a3bbe8` / Revision `u218a20261110` nach G1 c2d. Alle vier
Legacytabellen werden lediglich umbenannt; vorhandene Claims zeigen weiterhin auf
deren Bestellungen. Neue v2-Tabellen folgen der dokumentierten Modellbasis c90082e;
Python-Klassen für Artikel/Varianten/Bestellungen/Positionen tragen V2-Suffix, damit
bestehende Imports und Legacy-Wege erhalten bleiben. Keine Übernahme von v2-Branch-
Services mit überholter Preis-/PAID-/Belegpflichtlogik, kein Merge dieses Branches.
Keine dritte Rundengeneration, keine automatische Datenzuordnung und kein Cutover.

Implementiert: v2-Lieferant/Artikel/Ausführung anlegen, Rundenentwurf mit bewusst
gewähltem Zuschuss, Sortiment wählen, veröffentlichen, eigene verbindliche Bestellung
ändern/stornieren/erneut einreichen, Bestellfenster schliessen und effektive Preise
nach tatsächlicher Lieferantenbestellung mit Vorschau festschreiben. Ein Zuschuss
pro Mitglied/Runde, höchstens Warenwert, keine freie Marge, keine Auszahlung des
ungenutzten Zuschusses. Bei Eigenanteil 0 kein künstlicher Nullclaim. Keine automatische
Nachricht oder Bankzahlung. Datum und Teilzahlungen bleiben in der Buchhaltung.

MemberClaim.merch_v2_order_id ist eindeutig, getrennt vom bisherigen Legacy-FK.
Die definitive Forderung wird mit Preisstand/Rundenstatus/Aktionshistorie in einer
Transaktion gespeichert und über vorhandene 3400-Bankzuordnung bezahlt; partielle
Eingänge im Folgejahr und deren Rücknahme ändern weder Warenpreis noch Zuschuss.
Bezahlt allein behauptet keine Übergabe oder abgeschlossene Runde. Rundentitel und
Link stehen im Dashboard, in offenen Posten und den Bankauswahllisten.

MerchRoundAction hält Akteur, Eingaben, Requesthash und Vorher/Nachher. Aktions-
versionen verhindern verlorene Änderungen zwischen Mitgliedern. Gleiche Anfrage
idempotent; anderer Inhalt mit bereits verwendetem Nachweis abweisen. Echte ORM-/
Commitfehler rollen alles zurück und zeigen gültigen Originaltoken und Rohwerte
wieder an. Finanzvorschau bindet exakte Preise und vollständigen Snapshot, Zugang,
Runde und Jahresstand; geänderte Daten brauchen eine neue Vorschau.

UI nutzt vorhandene Form-/Karten-/Disclosureklassen, keine neuen Styles. Getrennter
Einstieg aus alter Mitglieder-/Verwaltungs-Merchseite. DRAFT bleibt Verwaltung und
Finanzlesern vorbehalten, Mitglieder sehen nur eigene Bestelldaten. Finanzleserecht
allein erzeugt keine Verwaltungserlaubnis. Bestehende gezielte merch_manage-Freigaben
gelten mit derselben Bereichspolicy. Fehler-/Rohwerte und Retryvorschau direkt im
Formular. PWA **3.16.54 / pwa.9a3d96f8.js**, vorherige CSS-Fingerprints bewahrt.

### Reproduzierbare Prüfung

Python 3.12.14, vorhandene Testumgebung, synthetisches SQLite; kein dotenv und keine
ausgehenden App-Verbindungen. Aus Repository-Wurzel mit Testinterpreter:

```python
import runpy, sys, pathlib
runpy.run_path('docs/initiatives/app-audit/run_existing_tests.py', run_name='audit_bootstrap')
import pytest
patterns = ('test_merch*.py', 'test_billbro*.py', 'test_bank*.py',
            'test_*allocation*.py', 'test_claim_refund*.py', 'test_creditor*.py',
            'test_private_reminder*.py', 'test_refund*.py', 'test_accounting*.py')
selected = sorted({str(p) for pattern in patterns
                   for p in pathlib.Path('tests/services').glob(pattern)})
selected += sorted(str(p) for p in pathlib.Path('tests/routes').glob('test_merch*.py'))
selected += ['tests/routes/test_billbro_finalization_boundary.py',
             'tests/routes/test_billbro_amount_validation.py',
             'tests/routes/test_event_visibility.py',
             'tests/models/test_payment_allocation_migration.py']
sys.exit(pytest.main(selected + ['-q', '--disable-warnings', '--tb=short', '-p', 'no:cacheprovider']))
```

**837 bestanden, 25486 Warnungen, 273.94 s, Exit 0.** Dazu Node Worker/
Bestell-Edit/Bewertungsstatistik **26 bestanden**, Exit 0. Gezielte neue Runden-/
Migrationsgruppe nach Ergänzung der Rundentitellinks: **38 bestanden, 2237 Warnungen,
14.59 s, Exit 0**. Frühere Gruppe nach Testkorrektur: 29 bestanden, 1860 Warnungen,
10.63 s. Nicht addieren; kein neuer vollständiger Gesamtsuite-Nachweis.

Abgedeckt: Katalog/Runde bis Preisfreigabe; exakte Variantenpreise, einmaliger und
auf Warenwert gedeckelter Zuschuss, 0/Teil-/Normalanteil, keine Marge, keine vorzeitige
Forderung; echte Teilzahlung 3400 und Rücknahme im Folgejahr; eigener Rückzug und
erneute Einreichung ohne zweiten Zuschuss; Rollen und Delegation, eigenes Lesen/
Schreiben trotz gefälschtem member_id, DRAFT-Schutz, CSRF, fremde Positionen, Mengen/
Preise/Endlichkeit/Rappengrenze, Snapshot/Zugang/Frist/Manipulation/zweite Vorschau,
Commit-/History-/Claimfehler mit Rollback/Retry, gleicher Request und andere Eingaben,
Rundentitel in echten Bank-/Dashboardtemplates. Migration mit eingeschalteten SQLite-
FKs: Altorder/Claim-ID/Bruttoeingang erhalten, FK auf *_legacy, Upgrade/Downgrade/
Upgrade und Downgrade-Sperre bei v2-Nutzung. Keine Datenbereinigung oder Altzuordnung.

Zwischenläufe fanden zwei Fehler im Testaufbau: versteckte Sortiment-Aktion war im
OPEN-Formular erwartungsgemäss nicht vorhanden (Negativtest danach als direkte
Serveranfrage ausgeführt); Hilfsfunktion erwartete eine einzige Runde beim expliziten
Mehr-Runden-Idempotenztest (gezielt auf neueste Runde korrigiert). Kein Weg wurde
für einen grünen Test fachlich geöffnet. Die späteren Gruppen liefen erfolgreich.

`node --check static/js/pwa.js`, PWA-Quelle/Hashkopie/Manifest/Template, lokale
Dokumentationslinks und genau ein nächstes Paket geprüft. Handgeschriebener Diff
sauber; neue PWA-Hashkopie enthält unveränderten historischen Quell-Whitespace.
PostgreSQL-Index-/Constraint-/Enum-/FK-Migration und echte Sperren weiterhin extern
nachweisen; SQLite beweist diese nicht. Kein Python-3.11-, Browser-/Geräte- oder
Produktionsnachweis, keine reale Zahlung/Zustellung. Nicht gepusht/deployed.

### Nächster zusammenhängender Block U2-18b

V2-Rundenbasis ist jetzt vorhanden. Lieferantenrechnungen und summenerhaltende echte
Ausgänge 6650/6660, Gutschriften und unabhängige 3620-/6710-Rückflüsse sowie Liefer-
Ausnahmen noch nicht als implementiert behandeln. Die v2-Belegtabelle ist zunächst
Modellbasis, kein angeblich durchgeführter Bankabgleich. Kein automatischer Abschluss
oder ungefragter Ersatz; spätere Zustimmungs-/Teillieferlogik muss die bestätigten
Regeln vor Schreibfreigabe umsetzen. Altsystem erst mit vollständiger Migrations-/
Cutoverfreigabe stilllegen, Historie niemals löschen. U1/U2 insgesamt bleiben offen.

## Vertrag vor Code: U2-18b Finanzablauf

Bestehende v2-Lieferantenbelege werden additiv um finanzielle Rechnungsklassifikation
und Positionszuordnung ergänzt. Alte unklassifizierte Belege bleiben ohne erfundene
Beträge. Rechnung referenziert Lieferant, Referenz, Datum und konkrete bestellte
Positionen/Mengen desselben Lieferanten. Bereits zugeordnete Mengen nicht doppelt
in Rechnung nehmen. Mehrere Rechnungen/Teilmengen möglich; Belegdatei optional.
Keine Liefernebenkosten-/Fremdpreisregel erfinden: dieses Bündel bindet Rechnungen
an die bereits definitiven Warenpreise; Abweichungen brauchen eigene Klärung.

Zuschuss je Mitglied proportional nach verbleibendem Warenwert auf seine Positionen
verteilen (grösster Rest, Gleichstand Positions-ID). Auf mehrere Rechnungen verteilte
Mengen erhalten kumulativ rappengenaue Zuschussteile, Rest an letzte Menge. Noch
nicht berechnete Mengen behalten ihren Anteil, statt Zuschuss doppelt zu vergeben.
Rechnungskosten = geschuldete Mitgliederanteile + Zuschuss, nicht deren Zahlungseingang.

Bankausgang nur bis offenem Rechnungsrest, als summenerhaltende Aufteilung 6650/6660.
Innerhalb unveränderter Finanzrevision kumulativ in Rappen verteilen: 6650 = floor(
Summe Teilzahlungen * Mitgliederanteil / Rechnungskosten), Rest 6660; neue Teilbuchung
ist Differenz zu schon gebuchten Teilen. Nach Änderung nur neue Zahlungen mit neuer
Verteilung, alte Buchungen unverändert. Bei zurückgenommenen historischen Teilgruppen
Differenzen auf 0..neuen Zahlbetrag begrenzen, keine negativen Ersatzbuchungen.
Endgültige Nettosicht und historische Kontobruttosummen ausdrücklich unterscheiden.

Nach dokumentierter Lieferantenzustimmung kann die Finanzrolle eine konkrete
Positionsmenge auf einer Rechnung gutschreiben/stornieren. Keine automatische
Lieferanten-Stornierung, kein Ersatzartikel, keine Preiserhöhung ohne Zustimmung.
Originalmenge/-preis und Rechnungssoll bleiben Historie; stornierte Menge separat.
Restwarenwert, einmalig gedeckelten Zuschuss und Mitgliederforderung neu berechnen,
IDs und bisherige Bruttozahlungen erhalten. Die neue kommerzielle Gutschrift ist
keine rückwirkende Fehlerbuchung; sie schreibt keine alten Jahresberichte um und
öffnet kein Jahr. Teilübergabe/Wareneingang und Ersatz-Zustimmungsworkflow folgen.

Rechnung netto bezahlt = echte Ausgänge minus echte Lieferantenrückflüsse.
Netto > korrigierte Kosten erzeugt offenen Lieferantenrückfluss auf 3620; ansonsten
nur geringere Restverpflichtung. Mitglieder-Nettoeingang über korrigiertem Eigenanteil
erzeugt unabhängig offene Rückzahlung auf 6710, auch vor Lieferantenrückfluss zahlbar.
Neue Bankbewegungen bleiben in ihrem offenen Zahlungsjahr. Keine automatische
Verrechnung, Überweisung, doppelte Zuschussausgabe oder vorgetäuschter Rundenschluss.

Gutschrift mit signierter Vorschau von betroffenen Mengen, Kosten, Forderungen,
Zuschuss und Rückflüssen; Finanzrecht vor jedem Retry. Bankaktionen signieren Quelle,
Runde, Akteur/Zugang, Bankversion und kompletten Finanzstand; gleicher unveränderter
Request idempotent. Ein Commit für Zuordnungen/Claims/Status/History, Fehler mit
Rollback und erhaltenem Originalnachweis. Normale Bankrücknahme validiert verknüpfte
Merch-Evidenz unter Jahres-/Runden-/Rechnungssperre und öffnet zugehörige Reste wieder.
Keinen Ausgabennachweis unter schon erhaltenen Lieferantenrückflüssen entfernen,
wenn dadurch ein negativer Nettoausgang entstünde. Neue v2-Claims nur per Bank,
kein manuelles «Beglichen» oder PAID-Flag als Geldbeweis.

Positionsgebundene Teilzahlungen wählen ausdrücklich ihre Rechnungsposition und
verwenden deren eigene Mitglieder-/Zuschussanteile, nicht das Rechnungsverhältnis.
Rechnungsbezogene und positionsgebundene aktive Zahlungszuordnungen nicht still
mischen: bei bisher undifferenzierten Ausgängen zuerst die Zuordnung klären. Es
wird keine Zuordnung früherer Zahlungen auf bestimmte Personen/Mengen erfunden.
Auch nach einer Teilrücknahme je Position deren eigenen offenen Rest beachten.

## Lokal umgesetzt: U2-18b (10.11.2026)

Migration `ea1ba00` / `u218b20261110` separat nach U2-18a. Vorhandene v2-
Lieferantenbelege additiv klassifizieren, alte Datei-/Belegreferenzen ohne erfundene
Beträge erhalten. Neue MerchInvoiceLine, MerchInvoiceCredit und MerchFinanceAllocation
mit RESTRICT-Verweisen, eindeutigen Banklinks und Mengen-/Quellenchecks. Neue Nutzung
und finanzielle Nullmarker sperren Downgrade. Keine produktive Migration vorgenommen.

MerchFinanceService liefert Rechnungs-/Positionszuordnung, deterministische einmalige
Zuschussverteilung, kommerzielle Gutschriftvorschau/-freigabe, reale 6650/6660-Ausgänge
sowie unabhängige 3620-/6710-Rückflüsse. Mehrere Lieferanten und mehrere Rechnungen
bzw. Teilmengen einer Position werden mit eigenen Identitäten geführt. Original-
menge, gebundener Stückpreis und Rechnungsoriginal bleiben; cancelled_quantity und
aktueller Warenwert/Zuschuss/Claim-Soll sind getrennt. Keine automatische Zustimmung
zu Lieferantenstorno und kein ungefragter Ersatz. Nebenkosten/Preisabweichungen werden
nicht in eine erfundene Verteilung aufgenommen.

Cumulativ rappengenaue Teilzahlungen pro Finanzrevision, auch explizit je Position.
Historische Teilausgaben bleiben nach Gutschrift unverändert; neue Zahlungen nutzen
die neue Verteilung. Bei Mischungsbedarf Rechnung/Position bestehende Zuordnung
zuerst klären, statt früheres Cash auf Personen/Mengen zu erfinden. Rückzahlungen
senken nur ihren eigenen offenen Posten. Beispiel des Praxisabgleichs ausgeführt:
50 Warenkosten, 20 Zuschuss, 30 Eingang; nach bestätigtem Storno bleiben 15 Warenwert,
15 Zuschuss, 0 Mitgliederforderung, 35 Lieferantenrückfluss und 30 Mitgliederrückzahlung.
Beide Rückflüsse über echte Folgejahresbewegungen: Netto-Vereinskosten 15, ursprüngliche
6660-Ausgabe 20 bleibt historisch sichtbar. Altes Zahlungsjahr bleibt geschlossen.

BankPaymentAllocation/Booking bleiben das einzige Cashjournal. Neue Links prüfen
Buchungskern, Konten, Richtung, Person/Quelle und unveränderte Aktionshistorie.
Normale Zuordnungsrücknahme prüft Merch-Abhängigkeiten unter Jahr-/Runden-/Rechnungs-
sperren und öffnet Reste wieder; kein negativer Lieferanten-Nettoausgang unter schon
erfassten Rückflüssen. MemberClaim.refunded_rappen summiert aktive v2-Rückzahlungen
zusätzlich zu vorhandenen BillBro-Links. Brutto bleibt unverändert. Die bisher mögliche
manuelle Beglichen-Aktion ist für v2-Claims nun auch direkt im Service gesperrt;
Banknachweis statt PAID-Flag. Legacy-Regeln nicht pauschal ändern.

UI in der bestehenden Runde und im Bankzuordnungsformular: Original/current Soll,
Mitglieder-/Zuschussanteil, Brutto-/Nettozahlungen und offene unabhängige Rückflüsse.
Stornierte Mengen sichtbar neben Originalmengen. Gutschrift/Bankmutation nur Finanz-
Schreibrecht, Rechnungserfassung zusätzlich für Merch-Verwaltung, Finanzleser nur
lesend; normale Mitglieder nicht in fremde Finanzansichten. Banklinks nur Finanz-
Leserecht. Fehler behalten gültige Originalnachweise und Eingaben; kein Session-/
URL-Zwischenspeicher. PWA **3.16.55 / pwa.e5997b9b.js**, keine neue CSS-Klasse,
vorhandene CSS-Fingerprints bewahrt. Keine Überweisung oder Nachricht ausgelöst.

### Nachweis U2-18b

Derselbe isolierte Bootstrap und breite Auswahlbefehl wie oben bei U2-18a; die Muster
schliessen die neuen test_merch_finance.py und test_merch_finance_migration.py ein.
Python 3.12.14/SQLite, kein dotenv und kein ausgehendes App-Netz. Zusätzlich:

```text
node --test tests/js/rating_statistics.test.cjs tests/js/sw_cache_isolation.test.cjs tests/js/merch_order_edit.test.cjs
node --check static/js/pwa.js
```

Fokussiert: **48 bestanden, 3760 Warnungen, 24.68 s, Exit 0**. Frühere Runden-/
Rücknahme-/Finanzgruppe **53 bestanden, 2799 Warnungen, 20.90 s**; ursprüngliche neue
Finanzgruppe **36 bestanden, 2693 Warnungen, 18.03 s**. Je Exit 0. Nicht addieren.
Node **26 bestanden**, Exit 0. Breiter aktueller Abschlusslauf unten.

Abgedeckt: Rechnung/Mehrfachrechnung/Teilmengen ohne Doppelzuordnung, falscher
Lieferant und rollengetrennte Erfassung; einmaliger Zuschuss, genaue Centreste und
positionsgebundener Anteil bei anderer Subventionsquote; keine ungeprüfte Mischung;
Teilzahlung/Gutschrift/angepasste Restzahlung ohne historische Umschreibung; voll
bezahlte sowie unbezahlt/komplett subventionierte Gutschrift; Member-Refund vor
Supplier-Refund, echter Folgejahresabgleich bei geschlossenem Ursprungsjahr und
korrekte Netto-/Bruttosicht; Quellen-/History-Korruption, negativer Nettoausgang bei
Rücknahme, Rücknahme beider Rückflussarten; Rechte/CSRF/Zugangsversion/Frist/Tamper,
Stale Bank/Runde/Claim und zweite Vorschau; fehlende Konten, Obergrenzen, unbekannte
Positionen/fehlende Zustimmung/Grund/Datum; echte Line-/History-/Credit-/Commitfehler
mit Rollback und erhaltener Retryvorschau, Split ohne Teilcommit und gleicher Request
wiederholbar. SQLite Upgrade/Downgrade/Upgrade mit erhaltenem altem Beleg, 6 Nutzungs-
grenzen gegen Downgrade. Kein neuer PostgreSQL-/Gesamtsuite-/Browsernachweis.

### Folgeumfang

Wareneingang, Teilübergabe, Ersatz-Zustimmungs-/Preiserhöhungsworkflow und endgültiger
Rundenschluss folgen U2-18c. Finanzstorno einer bestätigten Lieferantenmenge ist kein
Erfassen einer Übergabe. Keine freie nachträgliche Preis-/Zuschussmanipulation und
keine stille Löschung bestätigter Gutschriften; echte Fehlerkorrektur benötigt einen
eigenen nachvollziehbaren Gegenvertrag. Belegupload/-rechte bleiben im vorhandenen
Dokumentbereich, Rechnung kann ohne Datei erfasst werden. Historische unklassifizierte
Belege bleiben erhalten. Cutover und Produktion weiterhin nicht beauftragt.


**Breiter U2-18b-Abschluss: 885 bestanden, 29257 Warnungen, 311.47 s, Exit 0.**
Zusätzlich **26 JS-Tests bestanden**, Exit 0. Exakt oben dokumentierter Auswahl-
lauf, kein neuer vollständiger Gesamtsuite-Nachweis. PWA-Kopie/Quelle/Manifest/
Template und node --check konsistent, Dokumentationslinks vorhanden, genau ein
nächstes Paket bereit, handgeschriebener Diff sauber. Generierte PWA-Hashkopie
bewahrt historischen Whitespace der Quelldatei. Nur synthetisches SQLite;
PostgreSQL-Migrationen/Sperren, Python 3.11 und echte Browser/Geräte bleiben extern.
Keine Produktivmigration, automatische Zahlung/Nachricht, Push oder Deployment.
Migration ea1ba00 separat, Anwendungsabschluss lokal auf bestehender Branchkette.

## U2-18c1: Mengenjournal, Vertrag vor Implementierung

Das Lieferpaket wird in zwei zusammenhängende Blöcke geteilt: c1 liefert echten
Wareneingang, Teilübergabe, Retouren, Fehlerkorrektur und aktuelle Bestellübersicht;
c2 danach Ersatz-Zustimmung mit Preisfolgen sowie endgültigen Rundenschluss.
Ein vollständiger Lieferstatus in c1 ist kein Rundenschluss und keine Ersatzfreigabe.

Unveränderliches MerchFulfillmentMovement je definitiver Bestellposition:
receipt, handover, member_return, supplier_return; eine void-Zeile korrigiert genau
eine Originalzeile, ohne sie zu löschen. Menge bei normalen Zeilen positiv, bei
void null, Rückverweis eindeutig und auf dieselbe Position. Alle Einträge mit
tatsächlichem Datum, Grund, Akteur und atomarer MerchRoundAction. Keine erfundene
Historie aus bisherigen Statusflags. Mengenrechnung mit aktiven Originalzeilen:
0 <= übergeben <= erhalten <= Originalmenge minus bestätigte Stornomenge.
Mitgliederretoure reduziert übergeben, Lieferantenretoure reduziert erhalten;
finanzielle Gutschrift erst nach nötiger physischer Retoure. Stornierte Mengen
verlangen keine Übergabe. Kosten, Zahlungen, Forderungs-IDs und Rechnungshistorie
werden durch das Mengenjournal nicht verändert. Keine automatische Ersatzware.

Nur aktiver merch_manage-Zugang schreibt; Mitglieder lesen ausschliesslich eigene
Positionen und deren Mengen, Finanzleser lesen die vorhandene Rundenübersicht.
Mengenverwaltung zeigt nur Merch-Verwaltung; kein accounting_write-Ersatzrecht.
Signatur bindet Akteur/Zugang, Runde, Aktionsart, konkrete Position/Originalzeile
und vollständigen Finanz-/Mengenstand, Frist 30 Minuten. Runde zuerst sperren,
danach Rechnungen und Claims geordnet sperren und Finanzkonsistenz prüfen; keine Zahlung/Jahressperre nötig. Wiederholung
desselben Requests ist idempotent, andere Eingaben mit altem Request abweisen.
Rechte vor Replay. Fremde/verbrauchte Korrekturziele, Übermengen, zu frühe/späte
oder rückläufige Datumsfolgen ablehnen. Rücknahme darf keine negative physische
Zwischenlage hinterlassen. Historienabweichungen sperren weitere Mutation.

Ein Commit für Journal, Rundenversion und Audit; jeder Fehler vollständig rollback.
Gültigen Originaltoken und Rohwerte bei Eingabefehler/Commitfehler erhalten;
veralteten Stand neu laden. Jede physische Mutation invalidiert alte Finanz-
und Gutschriftvorschauen, auch nach Rückkorrektur (keine ABA-Wiederverwendung).
ORDERED_AT_SUPPLIER/DELIVERED folgen verbleibender tatsächlicher Liefermenge;
Historisches delivered_at bleibt erhalten. CLOSED/CANCELLED werden in c1 nicht
mutiert. Vollständig übergeben und bezahlt sind getrennte aktuelle Ableitungen,
keine Verwendung des mehrdeutigen PAID/PICKED_UP-Flags als Vollständigkeitsbeweis.
Nach einer Bankrücknahme zeigt die Ableitung wieder Zahlung offen. Kein vorschneller
Abschluss vor c2-Ersatz-/Restpostenprüfung. Migration separat und Downgrade bei
benutztem Journal gesperrt; synthetische SQLite-Prüfung, keine Live-Migration.

### Umsetzung und Nachweis U2-18c1

MerchFulfillmentMovement ist ein eigenes physisches Journal mit RESTRICT-FKs,
eindeutiger Aktions-/Gegenkorrekturzuordnung und DB-Mengen-/Artprüfung. Migration
**ae40c48 / u218c120261110** separat, keine Datenmigration. Vorhandene b-Historie
bleibt gültig, neue Snapshots enthalten movements. Nach Schemawechsel alte
Formularnachweise neu vorbereiten; keine stillschweigende Erweiterung alter Signaturen.
Mengenverwaltung unter /merch/rounds/<id>/goods mit tatsächlichem Datum/Vermerk/
Bestätigung und nachvollziehbarem Warenverlauf. Rundendetail zeigt eigene bzw.
berechtigt alle Mengen, Übergabe und belegten Zahlungs-/Rückzahlungsstand getrennt.
Stornierte Mengen verlangen keine fiktive Übergabe. Nullkosten erlauben keinen
fiktiven Empfang. Vollständiger Wareneingang setzt DELIVERED; nach physischer
Lieferantenretoure wieder ORDERED_AT_SUPPLIER, erster Lieferzeitpunkt bleibt.
Eine vollständig stornierte Runde erfindet keinen tatsächlichen Wareneingang.
Bestellung kann erfüllt sein, während Lieferantenposten/Rundenschluss noch offen
sind. CLOSED wird von c1 niemals gesetzt; Ersatz und Abschluss bleiben c2.

Gutschrift prüft physischen Bestand erneut in Vorschau und Übernahme. Rücknahme
von Erfassungsfehlern erhält Originale, benötigt Grund und darf keine Übermengen
oder Übergaben ohne erhaltene Ware hinterlassen. Fehlende/manipulierte Journalzeile
oder widersprüchliche Claim-Evidenz sperrt weitere Mengenmutation; keine falsche
Erfüllungsanzeige. Eingang oder Rückzahlungsrücknahme wirkt direkt auf aktuelle
Erfüllungsanzeige, ohne den historischen Bruttoeingang zu überschreiben.

Gleicher isolierter Bootstrap wie U2-18a/b: kein dotenv, synthetisches SQLite,
ausgehende App-Verbindungen gesperrt; Python 3.12.14. Fokussierter zusammenhängender
Merch-Lauf (Runden, Finanzen, Finanzmigration und neues Mengenjournal/-migration):
**122 bestanden, 9177 Warnungen, 58.80 s, Exit 0**. Anschliessend aktueller
Mengenlauf nach Ergänzung zweier Rechte-/Sichtbarkeitsproben und geordneten
Rechnungs-/Claimsperren: **40 bestanden, 3367 Warnungen, 21.16 s, Exit 0**.
Diese Läufe überlappen; nicht addieren. Tests in test_merch_fulfillment.py und
test_merch_fulfillment_migration.py (jeweils tests/services). Breiter Lauf unten.

Abgedeckt: echte Teilmengen, Lieferung/Übergabe/Rückzahlung unabhängig, kostenlose
und stornierte Ware, Teil-/Vollretouren, Originalmengen/Preise/Claims/Bankjournal
unverändert, Rücknahme von Zahlung und Mitgliederrückzahlung; beide Retouren vor
Gutschrift, Korrekturabhängigkeiten, zweiter Request und ABA-Schutz alter Finanz-
vorschau; CSRF, fehlende Bestätigung/Grund, Über-/Null-/Negativ-/Dezimalmenge,
Datum, fremde Runde/Position/Akteur, Frist/Zugangsversion, Finanzleser/-schreiber,
gewöhnliches Mitglied und entzogene Verwaltungsrechte vor Replay. Mitglieder sehen
nur eigene tatsächliche Teilmengen. Journal-, History- und Commitfehler rollen
vollständig zurück und erhalten den Originaltoken/Rohtext, erfolgreich erneut
absendbar; keine Datenbankdetails in Fehlerseite. Fehlende/veränderte Journalzeile,
ungeklärter Claim und ungültige Fehlerkorrektur sperren weitere Mutation.
SQLite Upgrade/Downgrade/Upgrade, positive Mengen/Arten, Selbstreferenz, RESTRICT-
FK und Sperre bei genutzter Historie. Kein PostgreSQL-Parallelitätsnachweis.

PWA **3.16.56 / pwa.4661f1fd.js**, Quelle/Hashkopie/Manifest/Template konsistent,
alte CSS-Fingerprints bewahrt. Keine neue Klasse oder Inlineformatierung.
**26 JS-Tests bestanden**, Exit 0 (derselbe Node-Befehl wie U2-18b), node --check
besteht. Nur funktionale Templateprüfungen, keine visuelle Browser-/Geräteabnahme.
Kein externer Zugriff, Push, Merge, Deploy oder Produktivmigration. U1 bleibt offen.

**Breite U2-18c1-Regression: 923 bestanden, 32439 Warnungen, 319.22 s, Exit 0.**
Exakte Auswahl wie U2-18b (Merch/Bank/Allocation/BillBro/Korrekturen/Accounting und
zugehörige Routen/Migrationen), erweitert um das Mengenjournal. Kein neuer
Gesamtsuite-Nachweis. Der anschliessend gestartete aktuelle 40er-Mengenlauf enthält
zusätzlich die beiden Sichtbarkeits-/Rechteproben und die geordneten Claim-/
Rechnungssperren; nicht zu 923 addieren. 26 JS grün. AST, handgeschriebener Diff,
Dokumentationslinks und genau ein nächstes bereites Paket geprüft. Generierte
PWA-Hashkopie bewahrt historischen Whitespace der Quelle. Python 3.11, PostgreSQL-
Migrationen/Sperren und echte Browser/Geräte weiterhin extern offen. Lokaler
Anwendungsabschluss folgt Migration ae40c48, kein Push/Deployment.

## U2-18c2: Vertrag vor Code

Ersatz erhält die Originalposition: konkrete Rechnungsmenge wird mit bestätigter
Lieferantenklärung gutgeschrieben, neue konkrete Ausführung als zusätzliche Position
zum ausdrücklich angebotenen Stückpreis angelegt. Keine Änderung alter Stückpreise,
keine künstliche Auszahlung zwischen Storno und Ersatz. Einmaliger Rundenzuschuss
wird über die gesamte verbleibende Bestellung verteilt. Angebot speichert Produkt,
Ausführung, beide Mengen, Preis und Vorher-/Nachherwerte inklusive Brutto-/Nettoeingang,
Rückfluss, Nachforderung/Rückzahlungsbedarf. Grundlage ist der vollständige Finanz-/
Waren-/Katalogstand. Offene Parallelangebote je Runde werden verhindert.

Lebenszyklus: angeboten -> zugestimmt / abgelehnt; zugestimmt -> Verwaltung bestätigt
Lieferantenklärung -> getrennte Finanzübernahme. Verwaltung kann offene Vorschläge
mit Grund zurückziehen, auch nach Zustimmung. Nur betroffenes aktives Mitglied darf
zustimmen, keine Stellvertretung durch Admin. Jeder Übergang mit eigener Historie,
Version und aktuellem Zugangsrecht; gleiche Anfrage wiederholbar. Änderung der
Grundlage macht Angebot sichtbar veraltet und sperrt Zustimmung/Übernahme. Neues
Angebot erst nach Rückzug. Reale Retouren müssen vor Angebot erledigt sein. Alle
Waren-/Finanzmutationen bleiben gegen alte Zustimmung geschützt; Finanzübernahme
hat einen Commit für Gutschrift, Ersatzposition, bestehende/neue Forderung und Verlauf.

Automatischer Abschluss erst bei vollständig belegten Rechnungszuordnungen, tatsächlich
übergebenen Restmengen, ausgeglichenen Mitglieder-/Lieferantenposten und ohne offene
Ersatzfälle. Fehlende Datei ist kein Hindernis; unklassifizierter Lieferantenbeleg
bleibt klärungsbedürftig. Abschluss und Rückkehr zur Nachbearbeitung atomar mit jeder
Waren-, Gutschrift-, Ersatz- und Bankaktion (einschliesslich normaler Eingänge und
Rücknahmen). Nachbearbeitung kehrt nur zu geliefert/bestellt zurück, niemals OPEN;
Originalabschlusszeit und Historie bleiben. Kein GET schreibt. Sperrfolge Zahlungsjahr,
Runde, Rechnung, Claim; vollständigen neuen Banklinknachweis vor Abschlussprüfung füllen.
Migration separat, keine Datenübernahme oder Produktion.

## U2-18d: Lieferantenausfall, Vertrag vor Code

Der bestätigte vollständige Lieferantenausfall wird nach c2 als zusammenhängender
Folgeblock umgesetzt: alle verbleibenden Rechnungspositionen dieses Lieferanten
der konkreten Runde gesammelt vorschauen und atomar gutschreiben. Mengen müssen
vollständig Rechnungen zugeordnet sein; fehlende Zuordnung zuerst erledigen. Ware
im Bestand zuerst real retournieren. Offene Ersatzangebote zuerst klären/zurückziehen.
Keine pauschale Lieferantenzustimmung, sondern ausdrücklich bestätigte reale Klärung
mit Datum/Vermerk. Vorher-/Nachherfolgen je betroffenem Mitglied und Lieferanten-
rückflüsse je Rechnung vor Bestätigung zeigen. Finanzrecht, kompletter Snapshot,
30-Minuten-Nachweis, Idempotenz, Rollback und erhaltene Retryvorschau wie Einzelstorno.
Originale/Bankjournal/Jahre erhalten, keine automatische Überweisung. Genau eine
Transaktion für sämtliche Gutschriften/Claims/Abschlussableitung; kein Teilcommit.

### Umsetzung U2-18c2 und gezielter Nachweis

Migration **9229229 / u218c220261110** separat. Die alte Unique-Beschränkung
order_id/round_item_id entfällt für echte wiederholte Ersatzpositionen; OPEN-Workflow
bleibt eindeutig. MerchReplacement bewahrt unveränderliche Angebote und die vollständige
Zustimmungskette mit aktiven Rollenprüfungen vor Replay. Finanzübernahme erhält
Originale, erzeugt nur neue Ersatzposition und tatsächliche kommerzielle Gutschrift,
aktualisiert denselben Claim oder legt bei bisherigem Nullanteil einen neuen an.
Keine Zwischenrückzahlung und kein zweiter Zuschuss. Bankwege und Warenaktionen
führen Abschluss/Nachbearbeitung atomar mit, auch nach Rücknahme beider Rückflussarten.

Gezielt mit isoliertem Bootstrap (siehe Auswahlbefehl U2-18a) und Auswahl
`tests/services/test_merch_replacements.py` sowie
`tests/services/test_merch_replacements_migration.py`:
**58 bestanden, 5738 Warnungen, 42.37 s, Exit 0**. Danach zusätzlicher später
Abschluss-/Cash-Rollbackfall im gemeinsamen finalen Lauf. SQLite-Migration erhält
Originalpositions-/Rechnungs-/Warenjournal-IDs, Upgrade/Downgrade/Upgrade, FK-Prüfung,
Status-/Mengen-/Nutzungssperre und wiederholte konkrete Ausführungen geprüft.

Neue Fälle: günstig/teuer/kostenlos, neue Forderung nach Nullanteil, einmaliger
Zuschuss, Teil-/Folgeersatz, echte Retouren vor Angebot, eigene Zustimmung statt
Admin-Stellvertretung, getrennte Verwaltungs-/Finanzrechte, voller Zustimmungsverlauf
auch bei verschwundener Zwischenaktion; Preis-/Katalog-/Zahlungs-/Waren-/Gutschrift-
änderung nach Zustimmung, alte Zugangsversion, Frist, Fremdrunde, CSRF, Replay,
Rollback an Position/Gutschrift/Claim/History/Commit und wiederverwendbarer Originaltoken.
Abschluss über Waren, Rechnung, direkten oder teilzugeordneten Mitgliedereingang,
Lieferantenausgang, beide unabhängigen Rückflüsse; Rücknahmen öffnen Nachbearbeitung.

PWA **3.16.57 / pwa.789e863b.js**, keine neue Klasse, CSS-Hashes erhalten. Nur lokale
synthetische Nachweise, keine visuelle Browser-/PostgreSQL-/Produktivabnahme. U1 offen.

### Umsetzung U2-18d und gemeinsamer gezielter Nachweis

Sammelausfall aus der Finanzansicht: konkrete Lieferantenzustimmung, Datum und Grund,
gemeinsame Vorher-/Nachherübersicht je Mitglied sowie Gutschrift/Rückfluss je Rechnung.
Erhält Originale und Cashjournal, keine automatische Rückzahlung. Betroffene Mengen
über mehrere Rechnungen gemeinsam prüfen; Rechnungseinzelprüfung wäre bei mehreren
Teilrechnungen derselben Position unzureichend. Erst echte Retouren und vollständige
Rechnungszuordnung. Offene Ersatzangebote zuerst klären. Parent supplier_failure mit
je einem bestehenden credit-Nachweis je Rechnung; ein Commit für alles und Lifecycle.
Keine neue Migration, Rechte/Snapshot/30-Minuten-Frist vor Mutation/Replay.

Erster gezielter d-Lauf: **19 bestanden, 1834 Warnungen, 13.47 s, Exit 0**.
Anschliessend gemeinsamer aktueller Lauf c2/d mit demselben isolierten Bootstrap:
Auswahl `tests/services/test_merch_replacements.py`,
`tests/services/test_merch_replacements_migration.py`,
`tests/services/test_merch_supplier_failure.py` und Pytest-Optionen wie U2-18a:
**81 bestanden, 8019 Warnungen, 62.73 s, Exit 0**. Nicht addieren.
Abgedeckt sind zusätzlich mehrere betroffene Mitglieder mit unterschiedlichen
realen Zahlungen, mehrere Rechnungen/Teilrechnungen derselben Position, fremder
Lieferant unverändert, unverbrauchter einmaliger Zuschuss, kostenloser/unbezahlter
Ausfall ohne fiktive Übergaben, unabhängige echte Rückflüsse bis Rundenschluss;
zweite Gutschrift-/Claim-/History-/Commitfehler ohne Teilstorno, Originaltoken-Retry,
veralteter Zahlungs-/Warenstand, fehlende Zustimmung/Zuordnung/Grund/Datum, Frist,
CSRF, entzogene Rechte vor Replay. Später Abschluss-Historyfehler rollt ebenfalls
vorangegangene reale Bankzuordnung vollständig zurück und lässt Retry zu.

PWA **3.16.58 / pwa.8ad8382f.js**, CSS-Hashes erhalten, keine neue Klasse. Externe
PostgreSQL-/Browser-/Geräteabnahme und Legacy-Cutover weiterhin offen, U1 nicht fertig.
Nächstes U2-18e: bestehende unklassifizierte Lieferantenbelege mit erhaltener ID/
Drive-Referenz korrekt finanziell zuordnen, keine Doppel-/Platzhalterrechnung.

### Prüfablauf und korrigierte Zwischenbefunde

Während der Umsetzung wurden JSON-Dirty-Tracking und die atomare Status-/Ersatz-
positionszuordnung an der DB-Constraint korrigiert; die Regressionen decken beides
ab. Ein Testhelfer erzeugte für mehrere Rollen dieselbe synthetische Mailadresse;
die Rollenfixtures verwenden jetzt eindeutige Adressen. Die alte c1-Negativerwartung
«CLOSED-Mengenroute immer 403» wurde auf den neuen erlaubten Nachbearbeitungsweg
angepasst; veraltete Nachweise bleiben weiter gesperrt.

Ein früher breiter Zwischenlauf endete mit 28 Renderfehlern/954 bestandenen Tests:
der gleichzeitig ergänzte d-Template-Link verwies in diesem bereits gestarteten
Prozess auf eine noch nicht importierte Route. Dieser Lauf ist kein Abschlussnachweis.
Nach Fertigstellung beider Pakete wurde der gesamte dokumentierte Auswahllauf in
einem frischen Prozess erneut gestartet, ohne weitere Code-/Templateänderungen
während dieses Abschlusslaufs. Aktuelles Ergebnis wird unten dokumentiert.


### Abschliessende gemeinsame Regression U2-18c2/d

Frischer Prozess mit dem exakten breiten isolierten Auswahlbefehl unter U2-18a
(Merch-, Bank-, Allocation-, BillBro-, Claim-/Refund-, Accountingdienste sowie dort
benannte Routen/Migrationen; die Muster erfassen alle neuen Dateien):
**1006 bestanden, 40641 Warnungen, 397.59 s, Exit 0**. Python 3.12.14/SQLite,
kein dotenv oder ausgehendes App-Netz. Keine Code-/Templateänderung während dieses
Schlusslaufs. Dies ist die dokumentierte breite Auswahl, keine vollständige neue
Gesamtsuite und kein PostgreSQL-Nachweis.

Zusätzlich aktueller Node-Befehl unter U2-18b: **26 bestanden, Exit 0**;
`node --check static/js/pwa.js` bestanden. AST der geänderten Pythonquellen,
PWA-Quelle/Hashkopie/Manifest/Template und Version 3.16.58 konsistent,
Dokumentationslinks vorhanden und genau U2-18e als nächstes Paket bereit.
Handgeschriebener Diff ohne Whitespacefehler; neue generierte PWA-Hashkopien
bewahren historischen Quell-Whitespace. CSS-Fingerprints unverändert erhalten.

C2-Anwendungscommit 19d8181 nach separater Migration 9229229; d als separater
lokaler Anwendungsabschluss. Kein Push, Merge, Deploy, Cutover oder Produktivzugriff.
Reale PostgreSQL-Migrationen/Sperren, Python 3.11 und Browser/PWA/Geräte bleiben offen.
U1 und die Gesamtinitiative sind nicht abgeschlossen.

## U2-18e: Vertrag vor Code (11.11.2026)

Vorhandenen unklassifizierten v2-Beleg in seiner ID finanziell zuordnen, niemals
als neue Rechnung duplizieren. Vorhandene Drive-ID, Dateiname und Erfassungsdatum
bleiben unverändert. Bekannte Lieferanten-/Referenz-/Datumsangaben übernehmen,
abweichende Angaben nicht still überschreiben. Finanzfelder sämtlich NULL und
keine Positions-/Gutschrift-/Bankhistorie sind Voraussetzung; finanzielle Nullmarker
sind bereits Nutzung, keine Freigabe zum Überschreiben.

Merch-Verwaltung oder accounting_write bereitet konkrete Mengen desselben Lieferanten
vor. Rein lesende Vorschau zeigt Mitglieder/Ausführung/Stückpreis/Positionssumme,
Rechnungssumme und exakt einmalig verteilten Zuschuss/Mitgliederanteil. Gemeinsame
Rechnungsprojektion für Neuanlage und Klassifikation verhindert unterschiedliche
Mengen-/Preise-/Zuschussregeln. Signierter 30-Minuten-Nachweis bindet Zugang, Runde,
Beleg-ID, vollständigen Finanz-/Warenstand und konkrete Eingaben. Separat bestätigen;
Formularüberschreibungen ändern keine signierten Werte. Rechte vor Replay.

Unter Runde -> Rechnungen -> Claims neu prüfen. Ein Commit für vorhandenen Beleg,
Positionen, Version/Historie und Abschlussableitung. Fehler vollständig zurückrollen,
gültige Originalvorschau/Formwerte erhalten, geänderte Grundlage neu vorbereiten.
Nach tatsächlicher Zuordnung entfällt nur diese Abschlussblockade; offene Zahlungen,
Ware oder andere Belege bleiben offen. Klassifikation schreibt keine Bankbewegung,
Forderung, Auszahlung oder Jahressperre. Datei optional, Dokumentpolitik und externe
Drive-Rechte bleiben unverändert. Keine Dateinamen/Drive-IDs aus nicht freigegebenen
Dateien an Merch-/Finanznutzer ausgeben. Keine Migration oder Altbetragsübernahme.

### Umsetzung und gezielter Nachweis U2-18e

Vorhandenen Beleg aus der Finanzansicht direkt zuordnen: reine genaue Vorschau und
separate Bestätigung. Original-ID/Drive-Referenz/Dateiname/Zeit bleiben erhalten;
kein zusätzlicher Rechnungsdatensatz, keine Datei- oder Bankoperation. Gemeinsame
Rechnungsprojektion prüft auch Neuanlagen auf bekannte doppelte Referenzen. Bereits
finanziell verwendete Belege und frühere Klassifikationshistorie sperren Wiederverwendung,
auch bei nachträglich wieder NULL gesetzten Finanzfeldern. Exakte Zuschussteile folgen
der tatsächlichen Reihenfolge der Rechnungszeilen, nicht dem Alter der Beleg-ID.

Erster isolierter gezielter Lauf test_merch_invoice_classification.py:
**44 bestanden, 3657 Warnungen, 21.78 s, Exit 0**. Vorher Basis test_merch_finance.py
**42 bestanden, 3760 Warnungen, 24.09 s, Exit 0**. Danach ergänzt: bekannte Referenz
über Neuanlage nicht duplizieren, weitere unklassifizierte Belege blockieren weiter,
später Rundenschlussfehler rollt Klassifikation zurück und Dateipolitik bleibt erhalten.
Abschlussgruppe und breite Auswahl unten; Ergebnisse überlappen, nicht addieren.

Fälle: Originalerhalt ohne Claim-/Cashänderung, genaue kumulative Zuschüsse und
kostenlose Ware/NULLclaim, optional fehlende Datei, bestehende Header nicht überschreiben,
reiner GET/Vorschau, Zero-Nutzungsmarker und vorhandene Historie; ungültige/zu grosse/
fremde/zugeordnete Mengen, Referenz/Datum/Lieferant; zustands-/zugangs-/beleggebundene
Frist/Tamper/CSRF/Rechte vor Replay, Verwaltungs- und Finanzschreibrecht getrennt vom
Finanzleser/Mitglied, Signatur ohne Dateimetadaten, bestätigtes Payload statt unsignierter
POST-Überschreibung; Quellen-/Positions-/History-/Commitfehler mit erhaltenem Original-
token/Rohtext und vollständigem Rollback. Kein Schema/keine Migration nötig.

Aktueller gemeinsamer Merch-Lauf: Auswahl test_merch_invoice_classification.py,
test_merch_finance.py, test_merch_rounds.py, test_merch_supplier_failure.py,
test_merch_replacements.py und test_merch_fulfillment.py (alle tests/services),
mit isoliertem Bootstrap und Optionen wie U2-18a:
**245 bestanden, 21407 Warnungen, 146.27 s, Exit 0**. Zusätzlich **26 JS bestanden**
und node --check bestanden. Synthetisches SQLite, kein dotenv/ausgehendes App-Netz.
PWA 3.16.59 / pwa.3ebfd373.js. Breiter aktueller Abschlusslauf folgt nach U4-01.
Keine neue Gesamtsuite-/PostgreSQL-/Browser-/Produktivabnahme, U1 bleibt offen.


Breiter gemeinsamer Abschluss U2-18e/U4-01 am 11.11.2026:
**1236 bestanden, 47590 Warnungen, 476.11 s, Exit 0**, zusätzlich **26 JS bestanden**.
Auswahl/Bootstrap und Erweiterung in [U4-01](U4_01_BEREICHSNAVIGATION.md#breite-gemeinsame-abschlussregression-u2-18e--u4-01).
Python 3.12.14/SQLite, kein dotenv/ausgehendes App-Netz. Keine Code-/Templateänderung
während dieses Abschlusslaufs. PWA aktuell 3.16.60 / pwa.47bc60b7.js, CSS-Hashes erhalten.
Keine neue Gesamtsuite-/PostgreSQL-/Browser-/Produktivabnahme. U2-18e-Anwendung
9cf8bce, keine Migration. Nächstes U4-02 gemäss Plan, U1 weiterhin offen.
