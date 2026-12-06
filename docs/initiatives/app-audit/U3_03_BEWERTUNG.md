# U3-03a: Bewertungs-Schreibrecht

## Vertrag vor Code (10.11.2026)

Quelle: BEWERTUNG_GGL_ENTSCHEIDUNGEN.md, bestaetigte F8-Regeln; A-041.
Neuanlage und Bearbeiten nur fuer tatsaechlich Anwesende eines sichtbaren,
fuer Bewertungen freigegebenen Events mit vergangenem Eventzeitpunkt.
Bestehende naive UTC-Zeitkonvention und Event.datum verwenden wie rating_prompt;
keinen erfundenen Endzeitpunkt oder neue Frist einfuehren. Zeit nach hinten
unbegrenzt. Organisatorrolle allein genuegt nicht. Effektive Anwesenheit aus
U2-17b3b ist massgeblich, unabhaengig von urspruenglicher RSVP-Antwort.

Gemeinsame reine Berechtigungsfunktion fuer Neuanlage, Bearbeitung,
Eventdetail/Cleanup-Formular und bestehenden Bewertungs-Prompt. Sichtbarkeit
weiterhin vorab ueber die bisherigen Eventpruefungen. Ablehnung vor Mutation;
bestehende Bewertungen bleiben gespeichert und nach bisherigen Leserrechten
lesbar, eigene Loeschmoeglichkeit bleibt unveraendert. Login/CSRF und gepruefte
Rueckkehrziele erhalten. Keine Migration, keine Benachrichtigung.

Tests mit synthetischen Daten: Zukunft/alter Anlass, zugesagt aber abwesend,
abgesagt/keine Antwort aber anwesend, nicht anwesende Organisation, vorhandene
Bewertung vor/nach Korrektur und direkte manipulierte POSTs fuer create/edit.
A-036 Eingabeerhalt, optionale Kategorien/Aggregation und A-045 Reminder bleiben
separate Folgepakete. U1 und externe Browserabnahmen bleiben offen.

## Umsetzung und tatsaechliche Nachweise

Gemeinsame Funktion in rating_prompt.py, verwendet durch beide Schreibrouten,
Eventdetail, Bereinigungsformular und bisherigen Prompt. Kontrollierte Ablehnung
vor dem Schreibzweig; F8-Hinweis im Detail nachgefuehrt. Keine neuen UI-Klassen.
PWA **3.16.47 / pwa.f93e023d.js**, Fingerprint/Templateverweis aktualisiert.
CSS-Fingerprints der Ausgangsbasis wie in U3-02 bewahrt.

Erster Anschlusslauf: **106 bestanden, 1 fehlgeschlagen**, 2228 Warnungen,
23.03 s. Grund: bisheriger isolierter Anwesenheitstest verwendete den in
round_data kuenftig angesetzten Eventtermin. Genau diesen Test auf einen
vergangenen synthetischen Anlass gesetzt, damit er weiter tatsaechliche
Anwesenheit isoliert prueft. Die neue Zukunftsregression bleibt gesondert.

Danach isolierter audit_bootstrap (Python 3.12.14):

```text
tests/routes/test_rating_eligibility.py
tests/routes/test_rating_return_target.py
tests/routes/test_event_visibility.py
tests/services/test_billbro_attendance.py
tests/services/test_cleanup_undo.py
tests/routes/test_dashboard_ggl_rank.py
tests/routes/test_static_caching.py
-q --disable-warnings --tb=short -p no:cacheprovider
```

**122 bestanden, 2515 Warnungen, 26.04 s, Exit 0**. Nach zwei zusaetzlichen
Bereinigungsansichtsfaellen test_rating_eligibility erneut: **21 bestanden,
409 Warnungen, 4.75 s, Exit 0**. Node Worker/Bestell-Edit **24 bestanden**,
Exit 0. Dies sind getrennte Laeufe, kein neuer Gesamtsuite-Nachweis.

Nachgewiesen: Zukunft fuer create/edit gesperrt; vergangener Anlass ohne
Frist; effektive Anwesenheit vor RSVP und Organisationsrolle; fehlende Teilnahme;
Aenderung auf abwesend verhindert weitere Bearbeitung und bewahrt Originalwerte;
interne API weiter lesbar; deaktivierte Bewertungen gesperrt; Formulare im
originalen Eventdetail/Bereinigungsweg konsistent. Zeitgrenze selbst und
Mitglied-/Eventbindung der gemeinsamen Funktion separat geprueft. Bestehende
Login-/CSRF-/Rueckkehr-/Event-Sichtbarkeitsregressionen bestehen.

Nur synthetisches SQLite, keine dotenv-/ausgehenden App-Verbindungen. Keine
Migration, keine historischen Datenkorrekturen, kein Versand/Push/Merge/Deploy.
Python 3.11, reale Browser/Geraete und PostgreSQL ohne neuen Nachweis; Zeitpruefung
bezieht sich auf den vorhandenen Eventzeitpunkt, kein erfundener Eventabschluss.
Naechstes Paket U3-03b/A-036: Eingabeerhalt bei Bewertungsfehlern. G1 und
optionale Kategorien/Aggregation sowie Reminder bleiben getrennte Restarbeit.
