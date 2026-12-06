# U4-04 / A-005: Gemeinsame Disclosure-Steuerung

## Vertrag vor Code (11.11.2026)

Quellen: FINDINGS A-005, IMPLEMENTATION_PLAN, UI 5.7/5.8 sowie die fünf
Templates Events-Index/-Detail, GGL-Index, Accounting-Index/-Stats. Acht bisherige
bindDisclosure-Instanzen mit unveränderten sessionStorage-Keys und Standard zu.
Keine neue CSS-Klasse, keine Verschiebung bisher sichtbarer/verborgener Aktionen,
keine Fach-/Rechte-/Formularänderung. Native details/summary bleiben zuständig.

Deklarativ: details[data-disclosure-key] speichert nur 1/0; Standard ist das
ursprüngliche open-Markup. Explizites data-disclosure-close markiert ausschliesslich
bisherige GET-Filterformulare sowie Reset-/Erfassungs-/Exportlinks. POSTs bleiben
unberührt. Keine Eingabewerte oder neuen Trackingkeys speichern. Lese- und
Schreibfehler einschliesslich gesperrtem sessionStorage dürfen die restliche
Seite und native Bedienung nicht blockieren. Submit wird nicht verhindert;
abgebrochene Submit-Ereignisse und modifizierte/neue-Fenster-/Download-Linkklicks
lassen den Bereich offen. Keine neue Tastatursteuerung neben nativer Summary.

Gemeinsamer Controller mit idempotentem init(root), delegierten Aktionen und
Ownership zum nächsten verwalteten details, damit verschachtelte Instanzen sich
nicht gegenseitig schliessen. Bestehender Events-AJAX-Mount ruft init explizit auf;
keine globale MutationObserver-Überwachung. bfcache-pageshow gleicht gespeicherten
Zustand ab, ohne neue Navigation oder Form-/Fokusmutation. Nicht verwaltete Details
(z.B. Top-/Flop-Rangliste) bleiben vollständig nativ ohne Speicherung.

Nachweis: echter Controller unter Node/vm mit synthetischem DOM/Storage/Events;
SSR-Integration auf fünf echten Routen mit isolierten synthetischen DB-Fixtures.
Filter-/Reset-/Aktionsziele, Hidden-Filterkontext und POST-Formulare erhalten.
Keine App normal starten, kein Netz/dotenv/Produktionszugriff; Browser-/Geräte-
und Screenreader-Abnahme weiterhin extern. PWA/Version, Anker, Plan und Übergabe
nachziehen, lokaler Commit; keine Migration oder neue Abhängigkeit.

## Umsetzung und Nachweis

Acht Instanzen in fünf Haupttemplates plus accounting/_tab_kontenplan.html
migriert; keine alte bindDisclosure/collapseDisclosure-Steuerung dort übrig.
Der Kontenplan-Erfassungsbereich lebt im Partial, sein POST bleibt unmarkiert.
Bestehende Filter-/Erfassungs-/Exportaktionen bleiben an ihren bisherigen Orten.
/accounting/stats leitet bereits auf tab=statistik um; die alte Statistikvorlage
ist kompatibel migriert und separat mit dem echten Index-Kontext gerendert,
keine Behauptung eines direkten Routeneinstiegs in diese Legacy-Vorlage.

Gemeinsames Script über base.html defer/versioniert. Events-AJAX-Mount ruft init
nach innerHTML-Ersatz auf. Deklarative Ownership und wiederholte Initialisierung
ohne doppelte Handler; bfcache-pageshow wiederhergestellt, bei Lesefehler nativen
aktuellen Zustand erhalten. Keine URL-/History-/Fokus-/Formwertmutation.

Isolierter Python-Bootstrap wie START_NEXT_AGENT (runpy mit run_name audit_bootstrap),
pytest mit -q --disable-warnings --tb=short -p no:cacheprovider. Auswahl:
- tests/routes/test_disclosures_contract.py
- tests/routes/test_tabs_contract.py
- tests/routes/test_primary_navigation.py
- tests/routes/test_rating_input_preservation.py
- tests/routes/test_optional_rating_forms.py
- tests/routes/test_event_visibility.py
- tests/routes/test_billbro_finalization_boundary.py
- tests/routes/test_billbro_amount_validation.py
- tests/routes/test_dashboard_ggl_rank.py
- alle tests/services/test_accounting*.py

**314 bestanden, 4687 Warnungen, 77.30 s, Exit 0**. Neue SSR-Proben enthalten
alle aktiven Ansichten, unveränderte Reset-/Exportziele und Hidden-Kontexte,
POST-Ausnahme, lesende Buchhaltungsrechte und weiterhin 403 für Kontenerfassung,
nicht verwaltete Statistik-Details sowie getrennten Redirect-/Legacy-Rendernachweis.
Anfängliche Testannahmen über Export-URL-Reihenfolge und Statistik ohne vergangenes
Event wurden anhand registrierter Route und vollständiger synthetischer Fixture
korrigiert; keine App-Rechte oder Statistikbedingungen gelockert.

```text
node --test tests/js/disclosures.test.cjs tests/js/tabs_history.test.cjs tests/js/rating_statistics.test.cjs tests/js/sw_cache_isolation.test.cjs tests/js/merch_order_edit.test.cjs
node --check static/js/v2/disclosures.js
```

**111 bestanden, Exit 0**, davon 39 neue Disclosure-Proben. Echter Controller in vm,
synthetische DOM-/Storage-/Eventumgebung: getter/read/write-Fehler, echte 1/0-Werte,
Markupstandard, native Submit/Klickwege, Modifier, Downloads, neue Fenster, abgebrochene
Aktionen, Inputerhalt, unabhängige/verschachtelte Instanzen, Delegation bei neuen
Kindern, init am neuen AJAX-Root, erneute Initialisierung ohne Zustandsverlust,
DOMContentLoaded und persisted pageshow einschliesslich gesperrtem Lesen.
Keine echte Browser-/Back-Forward-Cache-/Screenreader-/Geräteabnahme behauptet.

PWA **3.16.63 / pwa.2ca15422.js**, Quelle/Hashkopie/Manifest/Head und
Standalone-Hamburg-Version konsistent, bestehende CSS-Hashzuordnungen erhalten.
Keine neue Klasse/Styles/Backendlogik/Abhängigkeit/Migration. Nur lokale Arbeit.
Vorherige 1289-Python-Gruppe ist historisch U4-03, kein erneut ausgeführter
Gesamtsuitebeleg. Nächstes begrenztes Paket U4-05/A-006 gemeinsame Icon-Makros;
weitere Komponenten und U1 bleiben offen.
