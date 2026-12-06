# U3-03b: Bewertungs-Eingabeerhalt (A-036)

## Vertrag vor Code

Fehlerhafte POSTs nach erfolgreichen Sichtbarkeits-/F8-Pruefungen rendern die
gebundene WTForms-Instanz direkt mit HTTP 422. Keine Texte in Redirect-URL,
Session, Browserstorage oder Logs schreiben. Erfolg behaelt POST/Redirect/GET.
GET liefert weiterhin die bisherigen internen Weiterleitungen.

Gemeinsame Bewertungsfelder im Eventdetail (neu/bearbeiten) und in der
Bereinigung: gueltige Werte und Highlight-Text erhalten, Fehler am Feld mit
aria-invalid/aria-describedby. Ungueltige/manipulierte Zahlen als fehlerhafte
Auswahl sichtbar erhalten, keine stille Ersetzung durch 5. Alle Werte escapen.
Kein neues CSS, keine optionale Kategorie in diesem Paket.

Bestehende Seitenkontexte ueber interne Renderhelfer wiederverwenden. Bei Fehler
im Bereinigungsweg das eingereichte Event anhand ID statt einer veraenderlichen
Listenposition waehlen; Fortschritt nicht weiterschalten. Ist es nicht mehr in
der offenen Liste, Eventdetail mit demselben Formular anzeigen. Erlaubtes next
nur fuer Navigation/Erfolg mit bestehendem local_return_target pruefen; beliebige
interne Ziele nicht als Renderdispatch verwenden. Edit bleibt Eventdetail.
CSRF, Login, Sichtbarkeit und effektive Anwesenheit pruefen vor Fehlerdarstellung.
Abbrechen laesst den gespeicherten Zustand unveraendert.

Regression: Neu/Bearbeiten, Event/Bereinigung, fehlende/ungueltige Zahlen,
XSS-Text, korrigierte Wiederholung, Abbruch, Bereinigungsposition, fremde next-
Ziele und unveraenderte DB/Session. Keine Migration oder externen Verbindungen.

## Ergebnis und Nachweis (10.11.2026)

Gemeinsames Makro und interne Renderhelfer umgesetzt. Edit-POST verwendet keine
DB-Objektdefaults: Ein ausgelassenes Pflichtfeld wurde im Anschlusslauf sonst
unbemerkt durch den alten Wert ersetzt (1 Fehler/125 bestanden). Diesen realen
Validierungsfehler korrigiert und den fehlenden Wert als Fehler beibehalten.
Alte Redirect-Regressionen fuer Validierungsfehler auf den neuen 422-Vertrag
angepasst. Neuer HTML-Testparser anfangs zu breit (fremde RSVP-Selects) bzw.
Session noch nicht initialisiert; Testharness eingegrenzt/initialisiert.
Weitere Schreib-/Zugriffsfaelle nicht gelockert.

Abschlusslauf, isolierter audit_bootstrap (Python 3.12.14):

```text
tests/routes/test_rating_input_preservation.py
tests/routes/test_rating_return_target.py
tests/routes/test_rating_eligibility.py
tests/services/test_cleanup_undo.py
tests/services/test_billbro_attendance.py
tests/routes/test_event_visibility.py
tests/routes/test_dashboard_ggl_rank.py
tests/routes/test_static_caching.py
-q --disable-warnings --tb=short -p no:cacheprovider
```

**142 bestanden, 3142 Warnungen, 33.54 s, Exit 0**. Node Worker/Bestell-Edit:
**24 bestanden**, Exit 0. Kein neuer Gesamtsuite-Nachweis.

Neue 18 Faelle decken Neu/Bearbeiten/Bereinigung, fehlende/leere/ungueltige Werte,
XSS-Escaping, gueltige Auswahl und mehrzeiligen Text, mehrere Feldfehler mit nur
einem Fokusziel, korrigierte Wiederholung, Abbruch per GET, stabile Bewertungs-ID,
unveraenderte Session/DB, Warteschlangenposition und Fallback aufs eigene Event ab.
Bestehende Login/CSRF/Leserechte/Schreibrechte/Rueckkehrziele weiterhin geprueft.
Antworten explizit no-store; Sidebar/Bottom-Nav bleiben auf Events aktiv.

PWA **3.16.48 / pwa.dd8a7a0b.js**, Version/Manifest/Templateverweis nachgefuehrt.
Zwei CSS-Hashabweichungen der Ausgangsbasis wie U3-02 nicht uebernommen.
`git diff --check` fuer handgeschriebene Aenderungen ohne Fehler; neue
Fingerprintkopie enthaelt unveraenderten historischen Whitespace aus pwa.js.
Kein neues CSS, keine Migration, kein Versand, kein Push/Merge/Deploy.
Nur synthetische Daten und gesperrtes App-Netz; Python 3.11, echte Browser-
Fokus-/Scroll-/Hell-/Dunkel-/Geraeteabnahme weiterhin offen.
