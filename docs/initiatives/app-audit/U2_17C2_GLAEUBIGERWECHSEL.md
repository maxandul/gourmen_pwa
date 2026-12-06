# G1: Zahlweg-/Glaeubigerwechsel nach Abschluss

## Gebuendelter Vertrag vor Code: c2a1–a3 und c2b

Quellen: G1/Praxisabgleich, FINANZ_ERGAENZUNG F4 und U2_17C_ZAHLUNGSERHALT.
G1 braucht eine eigene Ausgleichsvorbereitung fuer privat→Verein,
Verein→privat und privat→anderes Mitglied. Vorhandenes BillBroCorrectionDraft
weiterverwenden, mit explizitem Workflow statt paralleler Entwurfsablage.
Bestehende Vereinskorrektur muss isoliert bleiben; deren Freigaberoute darf
G1 niemals als normale Betragskorrektur anwenden.

Dieses Buendel liefert (1) Vergleich, (2) versioniert gespeicherten Entwurf mit
Wiederholung/Rueckzug/Ersetzung, (3) frische Finanzpruefung und begruendete
Rueckgabe bzw. Bestaetigung des Klaerungsstands. Kein wirksamer Glaeubigerwechsel
oder neue Forderung in diesem Buendel. Aktivierung ist c2c: erfordert separate
Ausgleichs-/Auslagen-/Forderungshistorie und darf hier nicht vorgetaeuscht werden.

Rechnung/Gesamtbetrag, Teilnahme, Ess-Typ und GGL bleiben konstant. Nur Ziel-
zahlweg/Zielperson und Ausnahme-Klaerungsdaten vorbereiten. Bestehende Anteile
und Forderungen vorab auf Konsistenz pruefen. Vereins-Bruttoeingang/Rueckfluss/
Netto separat mit Zahlungsnachweis; private Werte bleiben unbekannt, Legacy-
Privatzaehler nicht als Beleg oder null behandeln.

Je Beteiligtem: alter nominaler Anteil/Empfaenger, Vereinszahlungsevidenz,
neuer nominaler Anteil/Empfaenger, ausdruecklich nach Klaerung anzurechnender
Betrag (leer = unbekannt), Begruendung und verbleibender Betrag. Anrechnung ist
nur ein Ausnahmevorschlag, kein neu erfasster privater Zahlungseingang. Betrag
0..neuer Anteil, nur mit eigener Klaerungsaussage und Vermerk. Bei neuer privater
Auslage keine Forderung der Zielperson an sich selbst; deren Eigenanteil bleibt
sichtbar, alte Vereinsgelder und moeglicher Auslagenausgleich bleiben getrennt.
Keine automatischen Rueck-/Umbuchungen, keine allgemeine Privat-Zahlungskontrolle.

Tatsaechlich Restaurant bezahlt: separat unbekannt/Verein/Person, Betrag und
Vermerk erfassen, nicht aus Zielzahlweg ableiten. Fuer Finanz-Klaerungsbestaetigung
muss dies vollstaendig sein und dem unveraenderten Gesamtbetrag entsprechen;
ansonsten Betrag/Teilzahlungsfall separat klaeren. Ausgleich zwischen bisherigen
und neuen Empfaengern muss ausdruecklich erlaeutert sein. Bei privat→Verein mit
privater Restaurantzahlung Auslagenbetrag und Eigenanteil getrennt zeigen;
kein automatischer Erstattungsposten. Vereinsbankevidenz/Jahresgrenzen pruefen.

Organisation bereitet vor; Event-sichtbare Finanz-Leser duerfen lesen;
accounting_write darf frisch gebunden pruefen/bestaetigen/zurueckgeben.
Signierte Token mit Akteur/Zugangsversion/Event/Snapshot/Entwurfsstand,
30 Minuten. Speichern/Review unter Event-/Jahr-/Forderungssperre, Statusversion
und Rollback. Historie nicht ueberschreiben. Finanzbestaetigung des Klaerungsstands
heisst reviewed, ausdruecklich keine angewandte Abrechnung. Wiederholung desselben
Reviewtokens idempotent; veraltete Daten/Rechte neu pruefen.

Migration separat: workflow (Altbestand club_amount), review_hash und neuer
reviewed-Status nur fuer creditor_change. Downgrade bei neuer G1-Historie sperren.
Tests isoliert, alle drei Richtungen, Eigenanteil, unbekannt/0, Betragsgrenzen,
Rechte/CSRF/Eventgrenzen, stale Zahlung/Entwurf/Token, Wiederholung und echte
Speicherfehler; Altworkflow und Bank-/Abrechnungsdaten unveraendert.

## Gebuendelt umgesetzt: c2a1–a3 und c2b (10.11.2026)

Vorhandene Draft-Ablage erweitert, keine zweite Entwurfsdatenbank. Vergleich,
versionierte Vorschau/Speichern, Historie/Ersetzung/Rueckzug sowie getrennte
Finanzpruefung mit begruendeter Rueckgabe und reviewed-Bestaetigung geliefert.
Alle drei Wechselrichtungen mit Eigenanteil und privater Unsicherheit pruefbar.
G1 ist insgesamt noch nicht fertig: Aktivierung neuer Forderungen in c2c offen.

Separate Migration **c55ceab**, Revision u217c2a20261110 nach u303d120261110:
workflow mit Altwert club_amount, review_hash und eigene Review-Akteur-/Zeit-/
Vermerkfelder; Status-/Workflow-Grenzen und eindeutiger Reviewhash. Alte
Vereinsentwuerfe bleiben an alten Einstiegen. Neue G1-Plaene koennen weder in
der DB applied werden noch ueber die bisherige Finanzfreigabe angewandt werden.
Downgrade vor Schemaaenderung bei G1-/Reviewhistorie gesperrt.

Unverkuerzte Reviewevidenz bleibt auch nach Ersetzung erhalten. status_reason
allein genuegt dafuer nicht, weil es den letzten Lifecycle-Wechsel beschreibt;
daher getrennte Reviewfelder. Die Eingabe der Anrechnung ist keine Buchung,
kein Privatzahlungsnachweis und kein neues Zahlungsregister. Snapshot der
Abrechnung/Bank-/Forderungsdaten vor und nach Vorschau/Speichern/Review identisch.
Unbelegte Vereinszaehler/Erlassstatus und unvollstaendige Restaurant-/Eigenanteils-
oder Ausgleichsvermerke duerfen gespeichert, aber nicht als geklaert bestaetigt
werden. Ein Teilbetrag der Restaurantzahlung ist noch nicht vollstaendig geklaert.

Neue Wege: `/billbro/<event>/creditor-change` und
`/billbro/<event>/creditor-change/<draft>/review`, bestehende UI-Klassen,
Namen als Orientierung, keine Banklinks fuer Organisationsrollen. Kein neuer
CSS-/JS-Fachcode. PWA **3.16.51 / pwa.36804ed2.js**. Schreibfehler behalten
bei unveraendertem Stand die signierte pruefbare Vorschau/Retryaktion; Stalefall
verlangt neue Vorschau, kein stilles Ueberschreiben.

## Tatsaechliche Tests und Korrekturen

Erste neue/alte Draft-/Finanz-/Migrationsregression: **81 bestanden,
4892 Warnungen, 37.39 s**. Erweiterter Lauf zuerst **150 bestanden/4 fehlgeschlagen**,
8110 Warnungen, 70.21 s: neue Rollenfixtures hatten Funktion als Liste statt
Enum gesetzt. Fixtures korrigiert, keine Rechte gelockert. Neue G1-/Migrations-
faelle danach **43 bestanden, 2559 Warnungen, 19.25 s**.

Breiter Anschluss mit privatem Legacyzaehler/Teilanrechnung: **197 bestanden,
9672 Warnungen, 82.86 s**. Zusaetzlich fehlende bisherige Privatperson abgesichert,
Reviewmetadata erhalten, Retryanzeige im Speicherfehlerfall ergaenzt.

Finaler isolierter audit_bootstrap (Python 3.12.14):

```text
tests/services/test_billbro_creditor_change.py
tests/services/test_creditor_draft_migration.py
tests/services/test_billbro_drafts.py
tests/services/test_billbro_finance.py
tests/services/test_claim_refund_balance.py
tests/services/test_private_reminders.py
tests/services/test_bank_import.py
tests/services/test_billbro_correction.py
tests/routes/test_finance_area_permissions.py
tests/routes/test_event_visibility.py
tests/routes/test_static_caching.py
-q --disable-warnings --tb=short -p no:cacheprovider
```

**201 bestanden, 9724 Warnungen, 88.45 s, Exit 0**. Node Worker/
Bestell-Edit/Bewertungsstatistik **26 bestanden**, Exit 0.
Separat Migrationsgrenzen erweitert: **5 bestanden, 0.12 s**; nach zusaetzlichem
G1-Quellgrenzfall neue G1-/Migrationsgruppe **48 bestanden, 2664 Warnungen,
21.47 s**. Diese Laeufe nicht zu einer Gesamtsuite addieren.

Abgedeckt: alle Richtungen, eigene nominale Anteile, private Legacycounter ohne
Anrechnung/Bankbeweis, bekannte 0 vs unbekannt, Teilanrechnung, Restaurantbetrag,
Geldformat/Endlichkeit/Rappen/Obergrenze, fehlende Erklaerung/Vermerke, fremde
Personen/Feldnamen, alte/neue Workflow-Isolation, direkte Anfragen bei
Organisation/Leser/Finanz/fremdem Mitglied, Eventzugriff und CSRF, abgelaufene/
manipulierte/andere Zugangsversion-Tokens, parallele Vorschauen, spaetere
Bankruecknahme/Ersetzung, Grundpflicht und Escaping, echte ORM-INSERT-/UPDATE-
und Commitfehler mit Rollback/Retry, erhaltene Reviewerhistorie und unveraenderte
Bank-/Abrechnungswerte. SQLite-Migrationszyklus/Datenerhalt/Statuschecks und
Downgrade-Sperre; keine echten PostgreSQL-Sperren nachgewiesen.

Nur synthetische Daten; kein dotenv oder ausgehendes App-Netz, keine echten
Nachrichten/Ueberweisungen, keine Produktionsmigration. Kein neuer Gesamtsuite-,
Python-3.11- oder Browser-/Geraetenachweis. Kein Push/Merge/Deploy. Bestehende
CSS-Fingerprints der Ausgangsbasis bewahrt; handgeschriebene Aenderungen
`git diff --check` sauber. Neue Hashkopie bewahrt historischen pwa.js-Whitespace.

## Naechstes zusammenhaengendes Buendel c2c

Wirksame Aktivierung erst nach eigenem Lebenszyklusvertrag fuer alte/neue
Forderungen und Ausgleichsevidenz. Vereinbarte Anrechnung darf nicht als neuer
Bankeingang in paid_rappen landen. Alte Bank-/Claim-IDs, reale Rueckfluesse und
noch offene Erstattungen erhalten; alte und neue Zahlungsaufforderung nicht
parallel aktiv lassen. Auslagenfall privat→Verein mit Eigenanteil gesondert
abgleichen. Frische Finanzfreigabe am unveraenderten Klaerungs-/Zahlungsstand,
Migrationen separat. Kein automatischer Transfer und keine historische
Privatwert-Neuinterpretation. U1/U2 insgesamt bleiben offen.

## Vertrag vor Code: c2c Erstaktivierung mit Bankabgleich

Ein bestaetigter G1-Entwurf wird mit neuer Finanzvorschau und expliziter Herkunft
der Anrechnung aktiviert. Erste G1-Aktivierung je Event; Wiederholung desselben
Tokens idempotent. Weitere Strukturkorrekturen nach G1 brauchen einen eigenen
Folgevertrag statt alte Ausgleichsevidenz automatisch neu zu verteilen. Normale
BillBro-Korrektur/Claim-Synchronisation darf solche Ausgleichsposten nicht loeschen.

Alte Forderungen behalten ID/Soll/Brutto/Status und Referenzen; ein Verweis auf
BillBroCorrection nimmt sie aus aktiven Aufforderungen. Neue ESSENSANTEIL-
Forderungen behalten nominales Soll und getrennte settlement_credit_rappen;
paid_rappen bleibt ausschliesslich Bankeingang. Anteil und Rest unterscheiden,
private Legacyzaehler nie als neuen Zahlungseingang behandeln. Rest 0 erzeugt
keine Aufforderung. Eigenanteil der neuen privaten Zielperson ohne Selbstforderung.

Fuer bisherige Vereinsforderungen waehlt die Finanzrolle je Person, welcher
Teil der vereinbarten Anrechnung aus behaltenem altem Netto-Vereinseingang stammt:
0..min(Anrechnung, Netto). Rest alter Vereinsgelder bleibt als getrennte
Rueckzahlung an das jeweilige Mitglied offen (6710). Diese Herkunft wird signiert
und historisiert. Damit wird kein bereits ausserhalb der App ausgeglichener
Betrag doppelt als Vereinsweiterleitung oder Rueckerstattung behandelt.

Bei neuer privater Zielperson und tatsaechlicher privater Restaurantzahlung
entsteht fuer behaltene Vereinsanteile ein Auslagen-/Weiterleitungsposten an
die neue auslegende Person auf 6100. Bei tatsaechlicher Restaurantzahlung durch
den Verein entsteht stattdessen eine getrennte Vereins-Ausgleichsforderung an
die neue auslegende Person: Gesamtbetrag minus behaltene Vereinsanteile. Die
Restaurantausgabe selbst muss bereits als aktiver 6100-Ausgang belegt sein.

Privat→Verein mit privater Restaurantzahlung: Auslagenposten an tatsaechlich
zahlende Person = Gesamtbetrag minus ausdruecklich anerkannte ausserhalb des
Vereins ausgeglichene Anteile (inklusive ggf. Eigenanteil). Neue Vereinsrest-
forderungen sind summengleich. Bei tatsaechlicher Vereins-Restaurantzahlung
und bereits angerechneten Zahlungen sind bestehende zugehoerige 3310-Eingangs-
Zuordnungen je Mitglied als Beleg erforderlich; kein fiktiver Bankeingang.

Auslagenposten sind keine Buchung/Ueberweisung. Reale OUT-Bankbewegungen werden
spaeter mit aktiver offener Verpflichtung auf 6100 abgeglichen; Teilbetraege,
Version/Restbetrag, Zeitpunkt, Ruecknahme und Jahresgrenzen pruefen. Bestehende
Rueckzahlungswege auf 6710 nutzen die erhaltene alte Forderung. Ruecknahme eines
bereits fuer G1 verwendeten alten Eingangs erst nach gesonderter Ausgleichs-
ruecknahme erlauben; keine unbemerkte Entwertung der Anrechnung.

Vertragsgrenzen: keine automatische Zahlung, keine private Zahlungskontrolle,
keine zweite G1-Umstrukturierung ohne Folgevertrag, keine stillen Datenverluste.
Alle drei Erstrichtungen, Eigenanteil, Teilanrechnung, Auslagen, Restaufforderung,
Bankabgleich und Fehler-/Rechte-/Wiederholfaelle zusammen liefern. Migration
separat, nur synthetische Tests. PostgreSQL/Geraete bleiben externe Abnahmen.

## Gebündelt umgesetzt: c2c Erstaktivierung und Bankabgleich (10.11.2026)

Separate Migration `b67e82e` / Revision `u217c2c20261110` nach c2a:
Forderungsverweise und getrennte Anrechnung/behaltene Vereinsanteile; Auslagen-
verpflichtungen mit unverlierbaren Bankzuordnungen. Altwerte mit Anrechnung 0
bleiben unverändert, auch inkonsistente historische Zahlungswerte; deren fachliche
Sperre bleibt im Service. Positive neue Anrechnung darf das Soll, positive behaltene
Anteile dürfen den Bruttoeingang nicht übersteigen. Downgrade bei G1-Nutzung gesperrt.
SQLite Upgrade/Downgrade/Upgrade mit synthetischen Altwerten geprüft; PostgreSQL offen.

`BillBroCreditorActivationService` liefert Finanzvorschau und atomare Anwendung
aller drei Erstrichtungen. Finanz-Klärungsnachweis bleibt erhalten; Aktivierungs-
vermerk und Zuordnung der behaltenen Anteile/Bankquellen werden zusätzlich signiert
und mit Vorher/Nachher protokolliert. Gleicher Token idempotent, zweiter Token stale.
Alte IDs/Soll/Brutto bleiben; alte Zahlungsaufforderungen werden aus sämtlichen
aktiven Lesern/Erinnerungen/Bankvorschlägen genommen. Neue Sollanteile und Anrechnung
getrennt, paid_rappen beginnt bei 0. Eigenanteil ohne private Selbstforderung.

`BillBroSettlementPaymentService` verbindet offene Auslagen mit tatsächlichen
OUT-Zuordnungen auf 6100, inklusive Teilbeträgen und Rücknahme. Bestehender 6710-
Weg erstattet nicht behaltene alte Vereinseingänge über die ursprünglichen Claims.
Bankbestand bei Aktivierung bleibt exakt gleich. Quellbelege auf 6100/3310 und
behaltene alte Eingänge lassen sich nicht durch normale Zuordnungsrücknahme
entwerten. Bereits ausgeführte Auslagenzahlungen werden vor weiterer Zuordnung
gegen Bank-/Buchungsevidenz und Aktivierungsvertrag geprüft.

UI: Finanz-Aktivierung aus bestätigtem Entwurf, Herkunft der Anrechnung und
Restaurantbelege, eigenständige wirksame Vorschau. Fehler erhalten die unveränderte
signierte Vorschau inklusive Eingaben. Historie, Auslagenzahlungen und alte
Rückzahlungen im Zahlungsstand; nur eigene Posten für Mitglieder und Banklinks
nur mit Finanz-Leserecht. Keine neue CSS-Klasse. PWA **3.16.52 / pwa.d6e543c2.js**;
Manifest, Template und Hashkopie abgeglichen, bisherige CSS-Fingerprints bewahrt.

Die Erstaktivierung ist lokal abgeschlossen. **Bewusste Folgegrenze c2d:** zweite
G1-Umstrukturierung, gewöhnliche Betrags-/Teilnahmekorrektur, Claim-Sync/Reset und
Rücknahme verwendeter Quellbelege sind gesperrt. Dafür muss der Folgevertrag bereits
anerkannte Beträge und ausgeführte Ausgänge vollständig berücksichtigen. Eine neue
Vorschau darf diese Historie nicht löschen. Vor dieser Schema-/Snapshot-Erweiterung
gespeicherte Entwürfe/Reviews erfordern einen neuen Entwurf. Keine Produktionsmigration,
Überweisung, Nachricht, Veröffentlichung oder pauschale Freigabe erfolgt.

### Reproduzierbare c2c-Abschlussprüfung

Interpreter dieser Sitzung: Python 3.12.14 in separater Testumgebung; Projektziel
3.11 nicht neu nachgewiesen. Bootstrap entfernt Umgebungswerte, sperrt dotenv und
ausgehende Verbindungen. Aus Repository-Wurzel mit vorhandenem Testinterpreter:

```python
import runpy, sys, pathlib
runpy.run_path('docs/initiatives/app-audit/run_existing_tests.py', run_name='audit_bootstrap')
import pytest
selected = sorted({str(p) for pattern in (
    'test_billbro*.py', 'test_bank*.py', 'test_*allocation*.py',
    'test_claim_refund*.py', 'test_creditor*.py', 'test_private_reminder*.py',
    'test_refund*.py', 'test_accounting_year_guards.py'
) for p in pathlib.Path('tests/services').glob(pattern)})
selected += ['tests/routes/test_billbro_finalization_boundary.py',
             'tests/routes/test_billbro_amount_validation.py',
             'tests/routes/test_event_visibility.py',
             'tests/models/test_payment_allocation_migration.py']
sys.exit(pytest.main(selected + ['-q', '--disable-warnings', '--tb=short', '-p', 'no:cacheprovider']))
```

```text
node --test tests/js/rating_statistics.test.cjs tests/js/sw_cache_isolation.test.cjs tests/js/merch_order_edit.test.cjs
```

Abgedeckt: drei Richtungen, nominaler Eigenanteil, Teilanrechnung/Rest, alte
Bruttozahlungen unverändert, 6100-/3310-Pflichtbelege, 6710-Rückzahlung und 6100-
Auszahlung mit Teilbeträgen, Rücknahme und Auszahlung in offenem Folgejahr bei
geschlossenem Ursprungsjahr, Rechte/CSRF/Eventschutz, eigene Sicht, Frist/
Zugangsversion/manipulierte Tokens, geänderte Forderung/Buchung/Review/Jahr,
zweite Vorschau, ORM-INSERT-/Commitfehler und wiederholbare Originalvorschau,
negative Legacydaten ohne Migrationsverlust. Neue G1- und Migrationsgruppe
allein ersetzt keinen Gesamt- oder PostgreSQL-Nachweis.

Im Zwischenlauf: 548 bestanden, zwei fehlgeschlagen. Ein UI-Test hatte keinen
manuell erforderlichen CSRF-Nachweis; korrigiert mit echtem Formtoken. Die neue
Checkbedingung sperrte zuvor das Speichern eines inkonsistenten Legacywerts bereits
vor der bestehenden fachlichen Prüfung; bei Anrechnung 0 jetzt Altwert unverändert
zulassen, positive neue Werte weiterhin begrenzen. Späterer UI-Test erwartete die
CHF-Reihenfolge entgegen dem bestehenden money-Makro; Erwartung korrigiert.
Ein während der UI-Erweiterung noch laufender Prozess lud bereits die neue
Vorlage mit alter importierter Route; 552 bestanden, ein Fehler wegen fehlendem
Kontext settlement_payments. Danach vollständigen Abschlusslauf frisch gestartet;
keinen Testlauf als Beleg für spätere Codeänderungen verwenden. Endergebnis unten,
nicht zu einer Gesamtsuite addieren.


**Endgültiger frischer Abschlusslauf: 553 bestanden, 17125 Warnungen,
177.82 s, Exit 0.** Dazu **26 JS-Tests bestanden**, Exit 0. Kein neuer
Gesamtsuite-Nachweis; dieser Lauf umfasst die oben bezeichnete Finanz-/BillBro-/
Bank-/Rechte-/Migrationsregression. `node --check static/js/pwa.js` und Abgleich
von Quelle/Hashkopie/Manifest/Template erfolgreich. Lokale Dokumentationslinks
vorhanden; genau ein nächstes bereites Paket. Handgeschriebener Diff sauber;
neue PWA-Hashkopie enthält den bestehenden Whitespace der Originaldatei.

Nur synthetisches SQLite, keine echte PostgreSQL-Parallelität oder -Migration,
keine neue visuelle Browser-/Geräteabnahme, kein Mail-/Drive-/Produktionszugriff.
Migration b67e82e separat; Anwendungsabschluss folgt lokal auf demselben Branch.
U1/U2 insgesamt bleiben offen; nächstes begrenztes Paket c2d.

## Vertrag vor Code: c2d Rücknahme mit Gegenposten und erneuter Vorbereitung

Eine aktive G1-Aktivierung kann mit frischer, begründeter Finanzvorschau einmal
zurückgenommen werden. Aktivierungs- und Bankhistorie bleiben unverändert erhalten;
eine eigene BillBroCreditorReversal verknüpft Aktivierung und Rücknahmehistorie.
Alle betroffenen Jahre müssen für diese Strukturkorrektur offen sein. Neue reale
Gegenbewegungen bleiben dagegen im jeweiligen offenen Zahlungsjahr (G3).

Die ursprünglichen Anteil-Claims werden unter ihren IDs wieder aktiv. Soll,
Brutto und vorhandene Rückflüsse bleiben; Status wird aus dem realen Nettostand
neu abgeleitet. Behaltene Vereinsanteile werden freigegeben. Bei ursprünglichem
Privatziel muss jede wieder geltende private Anrechnung neu ausdrücklich mit
Betrag (auch 0), Vermerk und Klärungsbestätigung erfasst werden. Auch bei vorherigem
Vereinsziel muss der private Ausgleich je Beteiligtem ausdrücklich geklärt sein;
keine private Zahlung aus einem Legacycounter oder aus Stille vermuten.

Die durch die Aktivierung erzeugten Anteil-/Restaurant-Ausgleichsforderungen
werden mit erhaltenen IDs archiviert. Ihre noch nicht zurückgezahlten realen
Vereinseingänge bleiben vollständig auf 6710 erstattbar; kein Gegenrechnen mit
anderen Personen. Nicht ausgezahlte Auslagenverpflichtungen werden unwirksam;
deren Soll, tatsächlich ausgezahlte Beträge und Bankverweise bleiben sichtbar.
Für tatsächlich ausgezahlte Auslagen entsteht je Empfänger eine getrennte
Vereinsrückforderung SONSTIGES/3620 (Rückerstattung einer zurückgenommenen Auslage).
Sie wird ausschliesslich durch echten Bankeingang beglichen, nie manuell als
bezahlt erklärt. Das erhält das Zahlungsprinzip und erfindet weder Einnahme noch
Rückzahlung. Auszahlungen, auf denen diese Rückforderung beruht, sind gegen
gewöhnliche Zuordnungsrücknahme gesperrt; Korrektur durch reale Gegenbewegung.

Erst wenn diese neuen Rückforderungen und Rückzahlungen tatsächlich erledigt
sind, wieder einen neuen G1-Entwurf vorbereiten/prüfen/aktivieren. Ursprüngliche
Anteile müssen dafür nicht vorzeitig bezahlt werden. Rücknahme alter Quellbelege
ist nach aufgehobener Aktivierung wieder nach normalen Bank-/Jahresregeln möglich.
Eine aktive neue G1-Aktivierung bindet ihre eigenen Quellen erneut. Keine pauschale
Entsperrung von Claims mit Anrechnung, keine automatische historische Neuberechnung.

Rechte vor jeder Wiederholung prüfen; 30-Minuten-Token bindet Akteur, Zugang,
Event, Aktivierung, vollständigen Finanz-/Entwurfs-/Rücknahmestand und Eingaben.
Gleicher Token idempotent, andere Vorschau stale. Event/Jahre/Claims und aktive
Auslagen sperren; alles atomar. Datenbankfehler erhalten Originalvorschau/Eingaben,
keine Bankmutation, keine Nachricht, keine Überweisung. Separate Migration;
synthetische Tests für alle Richtungen, echte Folgegelder, Eigenanteil, Gegenposten,
Wiederholung, Rechte, Stale, Rollback, Folgejahr und neuen vollständigen G1-Zyklus.

## Gebündelt umgesetzt: c2d Rücknahme, Gegenbewegungen und neuer G1-Zyklus

Migration `3dca007` / `u217c2d20261110` separat nach c2c. Neue Tabelle
billbro_creditor_reversals verbindet eine Aktivierung eindeutig mit ihrer eigenen
Rücknahmehistorie (beide FKs RESTRICT und eindeutig). Upgrade/Downgrade/Upgrade
mit synthetischer Historie, Eindeutigkeit und Downgrade-Sperre lokal geprüft.

BillBroCreditorReversalService prüft frischen Finanz-/Review-/Teilnahme-/Claim-
und Jahresstand, private Klärung je Person sowie tatsächliche Zahlungsevidenz.
Er reaktiviert Originalanteile, archiviert neue Forderungen, gibt behaltene alte
Vereinsanteile frei und erzeugt getrennte Gegenposten. Alte Soll-/Brutto-/Bank-
werte, tatsächliche Rückflüsse und ursprünglicher Review bleiben erhalten.
Alle drei Richtungen und erneute vollständige Aktivierung/Rücknahme unterstützt.

BillBroCreditorLifecycle liefert gemeinsame aktive Wirkung und offene Gegenposten.
Obligationen nach Rücknahme nicht weiter auszahlen; bisherige Auszahlungen bleiben
mit Datum und Verweis sichtbar. SONSTIGES-Rückforderungen tatsächlicher Auslagen
werden im bestehenden Bankarbeitsplatz auf 3620 beglichen, Rückzahlungen auf 6710.
Erst nach tatsächlicher Erledigung wieder neuer G1-Entwurf. Die ursprünglichen
Anteile müssen dafür nicht vorzeitig bezahlt sein. Neue echte Gegenbewegung im
Folgejahr erfordert keine Wiederöffnung des Ursprungsjahrs; weitere Struktur-
korrektur verlangt offene betroffene Jahre. Keine automatische Überweisung.

Bankrücknahme liest G1-Abhängigkeiten jetzt nach den Jahreslocks erneut. Aufgehobene
Aktivierungen blockieren ihre alten Restaurant-/Anrechnungsquellen nicht mehr;
Auszahlungen, welche neue Rückforderungen begründen, bleiben gegen gewöhnliche
Zuordnungsrücknahme geschützt. Kein Weg zum Löschen einer echten Geldbewegung.
Private Präferenzen vergleichen den verbleibenden Anteil statt allein das nominale
Soll, damit geänderte Anrechnung eine ausgeblendete Erinnerung wieder sichtbar macht.

UI-Rücknahme mit Klärung je Beteiligtem, expliziter privater Anrechnung inklusive
0 und gesonderter Finanzvorschau. Fehlgeschlagener ORM-/Commitversuch zeigt dieselbe
signierte Vorschau und Eingaben erneut. Historienlabel unterscheidet angewandte und
zurückgenommene Aktivierung; neues Formular erst nach erledigten Gegenposten.
Zahlungsstand zeigt Rückforderungen und unwirksame Auslagen mit erhaltener Bankhistorie.
PWA **3.16.53 / pwa.384ec72c.js**, vorhandene CSS-Fingerprints bewahrt, keine neue Klasse.

Die Rücknahme ist der vorgeschaltete Weg für einen Folgewechsel. Es gibt keine
beliebige direkte Neuberechnung aktiver G1-Anteile, keine gewöhnliche Änderung
noch positiver privater Anrechnung und keine automatische Verrechnung fremder
Posten. Dafür weiterhin ausdrückliche G1-Klärung statt vermuteter Privatwerte.
Vor der neuen Snapshot-Erweiterung gespeicherte Entwürfe/Reviews neu vorbereiten.
U1/U2 insgesamt bleiben offen; nächste lokale Arbeit Merch-Runden (U2-18).

### c2d-Nachweise und Grenzen

Ausgeführt mit demselben isolierten Bootstrap, Python 3.12.14 und SQLite wie c2c.
Gezielte c2d-/Migration-/Aktivierungs-/Privaterinnerungsgruppe: **94 bestanden,
6721 Warnungen, 55.11 s, Exit 0**. Nach zusätzlichen Gegenposten-/Folgezyklusfällen
c2d und Migration alleine: **36 bestanden, 2961 Warnungen, 24.49 s, Exit 0**.
Node Worker/Bestell-Edit/Bewertungsstatistik: **26 bestanden**, Exit 0.
Diese Läufe nicht addieren. Der breitere Abschlusslauf verwendet exakt den oben
bei c2c dokumentierten Auswahlbefehl, der neue test_billbro_creditor_reversal.py
und test_creditor_reversal_migration.py über die bestehenden Muster einschliesst.

Geprüft: drei Erstrichtungen, Wiederherstellung alter IDs und unveränderter
Brutto-/Nominalwerte, belegte behaltene Vereinsanteile freigeben, alte reale
Rückzahlungen erhalten, ausgezahlte Auslagen als Rückforderung ohne Cashmutation,
spätere Vereinsanteile/Restaurant-Ausgleichseingänge vollständig zurückzahlbar,
keine automatische Verrechnung, private Anrechnung neu klären, geänderter Rest
reaktiviert Erinnerung, tatsächliche 3620-/6710-Gegenbewegungen im Folgejahr,
weiterer kompletter G1-Zyklus nach Gegenposten, Quellfreigabe und Auszahlungs-
schutz, Rolle/Zugangsversion/Frist/CSRF/Eventschutz, fehlende/böse Fremdfelder,
Stale auf Jahr/Review/Claim/Bank und zweiter Vorschau, echte History-/Link-/
Recoveryclaim-INSERT-/Commitfehler mit Rollback und unveränderter Retryvorschau.

Im ersten fokussierten Lauf 5 bestanden/1 fehlgeschlagen: neuer UI-Zweig verglich
ClaimType.value kleingeschrieben; Enumwert SONSTIGES ist grossgeschrieben.
Vor grünem Gruppenlauf korrigiert und durch die echte Zahlungsansicht geprüft.
Endgültiges breites Ergebnis folgt unten. Kein neuer Gesamtsuite-/PostgreSQL-/
Browser-/Gerätebeleg; keine externen Nachrichten, produktive Migration oder
Veröffentlichung. Nur lokale Branchkette, Migration separat.


**c2d-Abschlusslauf: 589 bestanden, 20084 Warnungen, 205.24 s, Exit 0.**
Dazu **26 JS-Tests bestanden**, Exit 0. Neue und bestehende Finanz-/BillBro-/
Bank-/Jahres-/Erinnerungs-/Rechte-/Migrationsfälle im oben dokumentierten Auswahl-
lauf. Kein neuer Gesamtsuite-Nachweis. `node --check static/js/pwa.js` erfolgreich;
PWA-Quelle/Hashkopie/Manifest/Template konsistent, lokale Dokumentationslinks
vorhanden und genau ein nächstes Paket bereit. Handgeschriebener Diff sauber;
Hashkopie bewahrt historischen Whitespace aus pwa.js. Keine echten PostgreSQL-
Locks/Migrationen, Browser-/Geräteabnahme, externen Nachrichten oder Produktion.
Migration 3dca007 separat; Anwendungsabschluss lokal auf derselben Branchkette.
