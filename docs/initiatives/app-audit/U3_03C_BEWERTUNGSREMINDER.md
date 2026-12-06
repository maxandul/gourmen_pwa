# U3-03c: Bewertungsreminder (A-045)

## Vertrag vor Code

Cron behaelt das bestehende UTC-Vortagsfenster einschliesslich Tagesgrenzen und
MONATSESSEN-Auswahl bei; deaktivierte Bewertungen bereits dort ausschliessen.
Direkter Sender prueft erneut veroeffentlichtes vergangenes Event/allow_ratings.
Empfaenger: aktives Mitglied, Eventzugriff, effektive Anwesenheit nach F8 und
noch keine eigene Bewertung, aktive Subscription. Organisation/RSVP allein
gewaehren keinen Bewertungsaufruf. Keine realen Nachrichten im Test.

Payload zeigt per registriertem events.detail-Endpunkt auf den Bewertungs-Tab
und #event-ratings-form, statt der nicht vorhandenen /ratings/<id>/submit-Route.
URL-Bau muss auch im reinen App-Kontext des Cron ohne HTTP-Request funktionieren.
Relative URL, keine Tokens oder persoenlichen Texte. Keine neue DB oder Migration.

Keine neue Versandhistorie/Outbox: mehrmaliger Cron am selben Tag kann weiterhin
mehrfach senden. Gleichbleibender Push-tag ersetzt keine Genau-einmal-Garantie.
Transporterfolg ist keine nachgewiesene Zustellung. Teilfehler weiter im
Ergebnis sichtbar; blinde automatische Wiederholung nicht neu einfuehren.
Tests: feste Uhr, Vortagsgrenzen, deaktivierte/unveroeffentlichte Events, Zukunft,
inaktiv/abwesend/bereits bewertet/verlorener Zugriff, manueller Sender,
Zielroute als berechtigtes Mitglied, Wiederholung/Transportfehler und App-Kontext.

## Lokal umgesetzt und geprueft (10.11.2026)

Auswahl und direkter Sender pruefen Freigabe/Veroeffentlichung. Versandmenge
entsteht erst aus aktiven, sichtbarkeits- und F8-berechtigten Nicht-Bewertenden.
Payload nutzt `events.detail?tab=ratings#event-ratings-form`, ueber den
registrierten URL-Adapter mit APPLICATION_ROOT gebaut. Kein Request/Servername
in der Cron-Konfiguration noetig, keine externe Verbindung zum Bind-Host.

Erster gezielter Lauf: **86 bestanden, 1333 Warnungen, 14.93 s**, Exit 0.
Nach Ergaenzung um Mount-Praefix und fehlendes Event derselbe Lauf:

```text
tests/services/test_rating_reminders.py
tests/routes/test_rating_eligibility.py
tests/routes/test_rating_input_preservation.py
tests/routes/test_cron_test_access.py
-q --disable-warnings --tb=short -p no:cacheprovider
```

**88 bestanden, 1363 Warnungen, 16.68 s, Exit 0**. Isolierter audit_bootstrap,
Python 3.12.14, SQLite synthetisch, kein dotenv/ausgehendes App-Netz. 24 neue
Reminderfaelle: direkter Sender im reinen App-Kontext, Fehlerevents, Vergangenheit/
Zukunft/gleicher Zeitpunkt, Anwesenheitskorrektur trotz RSVP, inaktiv/bereits
bewertet/verlorene Sichtbarkeit, Subscriptionstatus, Zeitfenstergrenzen,
Cron-Vorauswahl, Aufruf der Zielseite mit Originalformular, Prefix sowie
Wiederholung und Transportfehler. Kein aktueller Gesamtsuite-Nachweis.

Alle Senderaufrufe an `_send_with_cleanup` im Test ersetzt; keine echten Pushes.
Wiederholte Laeufe koennen erneut senden, unveraendert keine persistierte
Deduplication. Batch-success bleibt Verarbeitungsstatus, sent_count zaehlt
Transportannahmen; keine Zustellgarantie. Abgelehnte Events erreichen Transport
nicht. Echtzustellung/Browsernotification und Schedulerbetrieb bleiben offen.

Keine Assetaenderung oder Migration: PWA bleibt **3.16.48 / pwa.dd8a7a0b.js**.
24 JS-Tests am U3-03b-Stand bestanden; hier ohne JS-Aenderung nicht wiederholt.
`git diff --check` ohne Fehler. Keine Produktion, kein Push/Merge/Deploy.
Naechstes Paket U3-03d1: nullable Bewertungskategorien und konsistente Auswertung
vor optionaler Formularbedienung in d2. U1, G1 und weitere Planpakete bleiben offen.

## Aktualisierung des Ergebnisvertrags (11.11.2026)

Der damalige Batch-success als reiner Verarbeitungsstatus ist durch
[ABS-03/A-112/A-115](ABS_03_VERSANDSTATUS_TIMEOUT.md) abgelöst. Verarbeitung steht
jetzt in processing_success; success=False bei Sender-/Gerätefehlern, status trennt
sent/partial/failed/skipped. F8-Auswahl/registriertes Ratingziel erhalten.
Keine neue Retry-/Deduplication-/Zustellgarantie; alte Testergebnisse oben sind historisch.
