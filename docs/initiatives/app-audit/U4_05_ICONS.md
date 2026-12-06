# U4-05 / A-006: Gemeinsames Icon-Makro

## Vertrag vor Code (11.11.2026)

A-006, UI-Registry, CONVENTIONS und vorhandenes partials/_lucide_icon.html
geprüft. Vollständiges Makroinventar: eine einzige bytegleiche Definition in
43 Dateien (gemeinsame Quelle plus 42 lokale Kopien). Migrationsgruppe sind
alle 42 identischen Kopien unten. Bestehende Imports in Auth/Docs/Partials erhalten.

Signatur lucide_icon(symbol_id, icon_class='icon'), Escaping, SVG-viewBox 0 0 24 24,
fill none, stroke currentColor, stroke-width 2 und aria-hidden true unverändert.
Sprite icons/lucide-sprite.072ce5e4.svg und Fragment unverändert. Die Icons sind
dekorativ; Benennung erfolgt weiter am umgebenden Link/Button/Text, keine neue
benannte Icon-API. Standard-/Positions-/Keyword-Aufrufe und verschachtelte
event_type_icon-Makros erhalten. Kein CSS-/Sprite-/Layout-/Fach-/Rechteumbau.

Ersetzung ausschliesslich durch denselben bestehenden from-Import. Keine neue
Abhängigkeit. Isolierte Render-/Routenregression und Vorher-/Nachhervergleich
mit eingefrorenen lokalen Vorlagen; keine Browser-/Screenreaderabnahme.
PWA/Anker/Plan/Handoff aktualisieren, nur lokaler Commit. Weitere A-006-Bausteine
bleiben separat offen.

## Vollständige Migrationsgruppe

- `accounting/account_edit.html`
- `accounting/accounts.html`
- `accounting/booking_detail.html`
- `accounting/booking_new.html`
- `accounting/import_review.html`
- `accounting/index.html`
- `accounting/receipt_upload.html`
- `accounting/stats.html`
- `admin/create_event.html`
- `admin/create_member.html`
- `admin/edit_member_enhanced.html`
- `admin/member_security_overview.html`
- `admin/member_sensitive.html`
- `admin/members.html`
- `admin/merch/article_detail.html`
- `admin/merch/article_form.html`
- `admin/merch/index.html`
- `admin/merch/order_detail.html`
- `admin/reset_member_2fa.html`
- `admin/reset_member_password.html`
- `admin/temp_password.html`
- `dashboard/index.html`
- `errors/403.html`
- `errors/404.html`
- `errors/500.html`
- `events/cleanup.html`
- `events/detail.html`
- `events/edit.html`
- `events/index.html`
- `events/year_planning.html`
- `ggl/index.html`
- `member/merch/index.html`
- `member/merch/order.html`
- `member/merch/order_edit.html`
- `member/merch/orders.html`
- `member/profile.html`
- `member/receipts.html`
- `member/security.html`
- `member/technical.html`
- `public/about.html`
- `public/landing.html`
- `public/restaurants.html`

## Aufrufinventar und unveränderte Varianten

Jinja-AST aller HTML-Templates: 450 direkte lucide_icon-Aufrufe, davon 408 mit
einem Positionsargument und 42 mit zwei Positionsargumenten. Keine Keyword-,
Splat- oder abweichende lokale Signatur im Bestand. Das gemeinsame Makro
unterstützt weiterhin Keywords; eigene Probe dafür. Drei lokale event_type_icon-
Wrapper (Events Index/Detail/Cleanup) bleiben unverändert, einschliesslich deren
Vereinsbegriffen und Symbolwahl. Direkte SVG-/Sprite-Verwendungen ausserhalb
dieses Makros und eigene Hamburg-Icons bleiben ausserhalb der Migrationsgruppe.

Vorher-/Nachherquellen für die 42 Templates wurden vor dem Ersetzen lokal
eingefroren. Bis auf den exakten Makroblock und den PWA-Queryversionswechsel
in base.html bleibt das Template unverändert. Alte Quellen und einmalige
Vergleichsproben dienen nur lokal als Messwerkzeug, keine zweite Makroquelle
im Repository. Dauerhafte Tests prüfen gemeinsame SVG-/Escaping-/Importverträge,
kompilieren alle Templates und prüfen die drei verschachtelten Eventtyp-Wrapper.

## Prüfverfahren und Grenzen

Isolierter Bootstrap run_existing_tests.py als audit_bootstrap (kein dotenv,
ausgehende Sockets gesperrt, synthetisches SQLite), pytest -q --disable-warnings
--tb=short -p no:cacheprovider. Auswahl:
- tests/routes/test_icon_contract.py
- einmalige lokale _icon_parity_tmp.py (21 Vorher-/Nachher-Renderproben)
- tests/routes/test_disclosures_contract.py, test_tabs_contract.py,
  test_primary_navigation.py, test_rating_input_preservation.py,
  test_optional_rating_forms.py, test_event_visibility.py, test_docs_smoke.py,
  test_merch_prices.py, test_merch_read_only.py,
  test_billbro_finalization_boundary.py, test_billbro_amount_validation.py
- alle tests/services/test_accounting*.py

Einmaliger Vergleich: Makroquellen vor Änderung in /tmp eingefroren (entsprechen
Commit cd980c7), im Test ChoiceLoader([DictLoader(originale), bisheriger Loader])
mit geleertem Jinja-Cache einsetzen, danach Loader/Cache wiederherstellen.
Status sowie geordnete SVG- und use-Attribute beider tatsächlicher Responses
vergleichen; keine zweite dauerhafte Makroquelle. Einstiege: Dashboard, Events-Liste,
Eventdetail und Ratings-Tab, GGL, Profil/Sicherheit/Technik/Belege, Mitglied-/Admin-
Merch, Eventerfassung, Mitglieder, Buchhaltung Übersicht/Journal/Kontenplan/Statistik,
öffentliche Start-/Über-uns-/Restaurantseite und 404. Öffentliche Startseite anonym
prüfen, weil angemeldete Nutzer absichtlich zum Dashboard umgeleitet werden.
Anfangsannahmen über relative Flask-Templatepfade und diesen Redirect wurden nur
im Test korrigiert; kein App-Verhalten geändert.

```text
node --test tests/js/disclosures.test.cjs tests/js/tabs_history.test.cjs tests/js/rating_statistics.test.cjs tests/js/sw_cache_isolation.test.cjs tests/js/merch_order_edit.test.cjs
node --check static/js/pwa.js
```

**111 JS-Prüfungen bestanden, Exit 0**. Keine JS-Logikänderung; vorhandene
Tab-/Disclosure-/PWA-/Merch-Regressionen erneut grün. PWA **3.16.64 /
pwa.ba9d4379.js**, Quelle/Hashkopie/Manifest/Head und Standalone-Hamburg-Version
konsistent, bisherige CSS-Hashzuordnungen erhalten. Keine neue Migration,
Abhängigkeit, Klasse oder Styles. Browser-/Screenreaderabnahme bleibt extern,
weitere A-006-Komponenten bleiben offen. Nächstes U4-06/A-008: begrenzte
Offline-Konsistenzprüfung des vorhandenen Asset-Workflows vor weiterem Buildumbau.

Abschliessende obige Python-Auswahl: **375 bestanden, 5122 Warnungen, 89.21 s,
Exit 0**, einschliesslich der 21 einmaligen Rendervergleichsproben. Die temporäre
Vergleichsdatei danach entfernt; acht dauerhafte Icon-Vertragsproben verbleiben
im Repository. Frühere 314/1289-Zahlen sind historische Gruppen, kein neuer
Gesamtsuitebeleg. Alle 42 Templateänderungen zusätzlich gegen eingefrorene Quellen
als exakte Makro-zu-Import-Ersetzung geprüft.
