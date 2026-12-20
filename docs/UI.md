# UI – Designsystem & Component Registry

Verbindliche UI-Konventionen für Gourmen PWA. Vor jeder Template-, CSS- oder JS-Änderung **diese Datei lesen**.

**Gesamtkonzept zuerst:** Ebenen, Seitentypen, Aktionsregeln, Zustände und die Reihenfolge der UX-Pakete stehen in [`docs/UX_KONZEPT.md`](UX_KONZEPT.md). Diese Datei regelt die Umsetzung (Bausteine, Klassen, Cache-Buster).

## 1. Grundsatz-Entscheidungen

| Thema | Entscheidung |
|---|---|
| **CSS-Ansatz** | Custom CSS mit BEM + Design Tokens. **Kein** Tailwind, **kein** DaisyUI/Shoelace. |
| **Naming** | BEM (englisch): `block__element--modifier` |
| **Design-Werte** | Nur Tokens aus `static/css/v2/tokens.css`, keine Hex/Pixel-Magic-Numbers |
| **Theming** | `data-theme="light"` und `data-theme="dark"` gleichwertig |
| **Icons** | Lucide via SVG-Sprite (`static/icons/lucide-sprite.svg`); Font Awesome wird abgelöst |
| **Breadcrumbs** | Keine. Nutzung von `.page-back` zum Elternziel |
| **Page-Header** | Nur `h1`, kein zusätzliches Subtitle |
| **Layout** | Mobile-first, Bottom-Nav (4 Bereiche) + Sidebar ab 1024px; **horizontales Dokument-Overflow**: `html { overflow-x: clip; }`, `main.main-content` und `.container` mit `width: 100%`, `min-width: 0` damit breite Tabellen nicht die Seite aufblasen |
| **Nutzt deutscher UI-Text** | Umlaute **ä, ö, ü**; kein Eszett-Zeichen, immer **ss** (`AGENTS.md`). Keine **ae / oe / ue** in sichtbarem Text. Technische Identifier (URLs/Parameter, Code-Symbole, BEM-Klassen): ASCII |

Eine **Abweichung** von einer Grundsatz-Entscheidung erfordert User-Auftrag und einen Eintrag im Entscheidungslog (siehe Sektion 8 unten).

## 2. Datei-Struktur (CSS)

```
static/css/v2/
├── tokens.css          → Design Tokens (Farben, Spacing, Typography, Shadows)
├── base.css            → Reset, Typography, Base-Elements
├── layout.css          → Layout-Container, Grid, Sidebar, Bottom-Nav
└── components.css      → Alle Komponenten (BEM-Klassen)

static/css/
├── main-v2.css         → generiertes Bundle (scripts/build_css.py), nicht von Hand bearbeiten
└── public.css          → zusätzlich auf den öffentlichen Seiten (Landing, Über uns, Hitlist)
```

Bundle-Datei `main-v2.css` wird via Asset-Manifest mit Hash-Suffix ausgeliefert (`main-v2.<hash>.css`).

Die früheren Einzeldateien unter `static/css/` (`animations`, `components`, `core`, `features`, `layout`, `mobile-touch`, `notifications`, `pwa`, `responsive`, `utilities`) wurden von keinem Template mehr geladen und sind mit UX-1b-2 (13.12.2026) entfernt. Neue Regeln gehören in die vier v2-Quellen.

## 3. Design Tokens (Auszug)

Vollständige Liste in `static/css/v2/tokens.css`. Wichtigste Gruppen:

### Logo-Farben (Foundation)

```css
--logo-navy-dark: #1b232e;
--logo-navy-medium: #354e5e;
--logo-orange: #dc693c;
--logo-teal: #73c8a8;
```

### Brand-Paletten (50–950 Skala)

- `--brand-primary-*` (Navy)
- `--brand-accent-*` (Orange)
- `--brand-secondary-*` (Teal)
- `--brand-warm-*` (Red, Danger)

### Spacing (8px-Basis)

```css
--space-1: 4px;   --space-2: 8px;   --space-3: 12px;  --space-4: 16px;
--space-5: 24px;  --space-6: 32px;  --space-8: 48px;  --space-10: 64px;
```

### Typography (1.25-Ratio)

```css
--text-xs: 12px;   --text-sm: 14px;   --text-base: 16px;
--text-lg: 18px;   --text-xl: 20px;   --text-2xl: 24px;
--text-3xl: 30px;  --text-4xl: 36px;
```

### Semantische Tokens (Theme-abhängig)

Diese sind in `:root` für Light-Default gesetzt; `[data-theme="dark"]` überschreibt für Dunkelmodus:

- `--color-bg-base`, `--color-bg-subtle`, `--color-bg-muted`, `--color-bg-elevated`
- `--color-surface`, `--color-surface-secondary`, `--color-surface-elevated`
- `--color-border-subtle`, `--color-border-default`, `--color-border-strong`
- `--color-text-primary`, `--color-text-secondary`, `--color-text-tertiary`
- `--color-interactive-primary`, `--color-interactive-primary-hover`
- `--color-success`, `--color-warning`, `--color-error`, `--color-info`
- `--shadow-sm/md/lg/xl`

**Regel**: Komponenten verwenden **semantische Tokens**, niemals direkt Brand-Paletten oder Logo-Farben (ausser in `tokens.css` selbst).

## 4. Decision Tree – Brauche ich eine neue Klasse?

```
   Soll eine UI hinzugefügt/geändert werden?
              │
              ▼
   Existiert eine bestehende Klasse, die das abdeckt?
   (Component Registry in Sektion 5 prüfen + grep im Repo)
              │
       ┌──────┴──────┐
       │             │
      JA            NEIN
       │             │
       ▼             ▼
   Verwenden      Reicht ein Modifier (--variant)
                  einer bestehenden Klasse?
                       │
                ┌──────┴──────┐
                │             │
               JA            NEIN
                │             │
                ▼             ▼
        Modifier hinzu   Wirklich neue Klasse:
        (Registry        - User fragen
        ergänzen wenn    - Begründung im Commit
        modifier neu)    - In Component Registry
                           ergänzen + Begründung
                         - BEM-Naming verwenden
                         - Nur semantische Tokens
```

## 5. Component Registry

### 5.1 Atoms / Basis

| Klasse | Modifikatoren | Zweck |
|---|---|---|
| `.btn` | `--primary`, `--success`, `--danger`, `--outline`, `--billbro` | Buttons, einzige zugelassene Button-Klasse |
| `.icon` | `--sm`, `--md`, `--lg` | SVG-Icon (aus Lucide-Sprite) |
| `.chip` | `--small`, `--accent` | Tag/Label-Pille |
| `.alert` | `--success`, `--warning`, `--error`, `--info` | Inline-Hinweis (im Content); nicht für Flask-Flash (siehe `.flash-message`) |
| `.flash-message` | `__body`, `__icon`, `__text`; Kategorien `flash-success` / `flash-error` / `flash-warning` / `flash-info` (Flask-Kategorie `danger` bildet das Partial auf `flash-error` ab) | Server-Hinweise nach Redirect; Lucide wie Toast; Partial `templates/partials/_flash_messages.html`. `.flash-close` schliesst die Meldung sofort (Maus/Tastatur, `initializeFlashMessages` in `app.js`). Erfolg/Info verschwinden nach 5 s, Fehler/Warnung bleiben bis zum Schliessen (UX-1a, A-120). |
| `.empty-state` | `--filtered` | Leerstand-Anzeige in Listen, mit `__icon`, `__message` |

### 5.2 Layout / Navigation

| Klasse | Modifikatoren | Zweck |
|---|---|---|
| `.container` | – | Page-Container mit Max-Width |
| `.page-header` | – | Seitentitel-Bereich; nie von Hand bauen, sondern über das Makro `page_header` (siehe 5.11) |
| `.page-back` | – | „Zurück"-Link mit chevron-left. Regel 5 (`docs/UX_KONZEPT.md`): eine Ebene hoch, Text «Zurück zu <Bereich>» (z.B. «Zurück zu Verein», «Zurück zu Sicherheit»). Kontoseiten Profil/Sicherheit/Einstellungen haben keinen. |
| `.bottom-nav` | – | Bottom-Navigation Mobile. Markierter Bereich (`nav-item--active`, `aria-current="true"`) kommt aus `nav_area` (Context-Processor, `backend/services/navigation.py`), nicht aus Endpoint-Vergleichen im Template. |
| `.sidebar` | – | Desktop-Sidebar ab 1024px (200px breit). Markierung wie Bottom-Nav über `nav_area`. Angemeldet ist `.main-content` um die Sidebar-Breite schmaler (`body[data-authenticated="true"]`), sonst ragt der Inhalt rechts heraus (A-014). |
| *(Body)* | `data-layout="public"` | Nur wenn `request.endpoint.startswith('public.')`: App-Navigation nicht im Markup; Main-Content volle Breite (kein Sidebar-`margin-left`), reduziertes unteres Padding ohne Bottom-Nav. |
| `.user-bar` | `public-topnav` (zusammen auf `public.*`: `class="user-bar public-topnav"`) | Top-Bar mit Theme-Toggle (Standard Hell, Systemeinstellung wird bewusst nicht übernommen; Schalter liest das angewendete `data-theme`, A-098) und User-Menue (Hide-on-Scroll Mobile/Tablet). Public zusätzlich: Pills mittig, Hamburger + Drawer klein Viewport; bei Login: Dropdown zuerst **Zur App**, dann Profil/Sicherheit/**Einstellungen** (`member.technical`). |
| `.public-topnav__brand` | – | Cluster links: Logo + Hamburger-Button (`public-topnav__menu-btn`). |
| `.public-topnav__nav--desktop` | – | Zentrierte Pill-Navigation nur ab 1024px (kein horizontales Scrollen). |
| `.public-drawer` | mit `__panel`, `__header`, `__title`, `__close`, `__nav`, `__list`, `__link`; Schliessen-Controls mit `data-drawer-close` | Modal-Dialog-Drawer unter 1024px; JS: `static/js/v2/public-drawer.js`. Schliesst sich beim Wechsel auf ≥1024px selbst, damit der unsichtbare Modal-Dialog die Desktop-Links nicht blockiert (A-100). |
| (Data-Table Scroll-Hinweis) | `.data-table-scroll-outer` / `.data-table-scroll-inner` | JS: `static/js/v2/restaurants-table-scroll.js` — rechter Edge-Fade; `gourmenInitDataTableScroll` / `gourmenTeardownDataTableScroll` (Alias: `gourmenInitRestaurantsTableScroll` fuer AJAX auf `/restaurants`). |
| `.pill-tabs` | `--row` fuer horizontale Reihe | Oeffentliche Nav-Pills: Start → `public.landing`, Über uns → `public.about` (`/ueber-uns`), Hitlist → `public.restaurants` (`/restaurants`); `__tab`, `__tab--active`. |
| `.landing-hitlist-intro` | – | Einleitung unter dem Seitentitel auf `public.restaurants` (Kontext zur Voll-Hitlist). |
| `.landing-hitlist-meta` | mit `landing-hitlist-meta__sep` | Treffer- bzw. Gesamtzahl-Zeile über der Tabelle auf `public.restaurants` (`aria-live`). |
| `.landing-hitlist-toolbar--split` | – | Toolbar auf `public.restaurants`: Suche und Sortierung nebeneinander linksbündig (unter 768px gestapelt). |
| `.landing-hitlist-filter__submit` | – | «Suchen»-Button in der Hitlist-Toolbar; Suche per Klick oder Enter, nicht bei jedem Tastendruck. |
| `.landing-hitlist-controls` | mit `landing-hitlist-controls__label`, `landing-hitlist-controls__select` | Spalte in der Hitlist-Toolbar: Label oben, Sucheingabe bzw. Sortier-Dropdown darunter (`flex-direction: column`). |
| `.landing-hitlist-filter__field--row` | – | Suchfeld und «Zurücksetzen» in einer flexiblen Zeile. |
| `.landing-hitlist-filter__field--grow` | – | Flexible Breite des Suchfeldblocks neben dem Label «Suche» (Toolbar). |
| `.landing-restaurants--page` | – | Zusaetzlicher Abschnitts-Modifier auf `public.restaurants` fuer Layout-Feintuning. |
| `.landing-restaurants-table__col-kueche` | – | Kuechen-Spalte in der Hitlist-Tabelle (≤768px ausgeblendet). |
| `.data-table-scroll-outer` | `--fade-right` | Huellte um scrollbare `data-table-wrap` (Hitlist, `events.index` Kommend/Archiv, `ggl.index` Tabelle und «Werte als Tabelle»). Edge-Fade in `public.css` + `components.css`. |
| `.data-table-scroll-inner` | – | Scrollport (`table-responsive data-table-wrap`). |
| `.landing-hitlist-cta` | – | Zentrierter CTA unter der Top-5-Tabelle auf der Landing (`public.landing`) und auf `public.about` (Link zur Hitlist). |
| `.landing-section-title--page` | – | Pagetitle (`h1.landing-section-title`) auf `public.restaurants` und `public.about`. |
| `.landing-stat-strip` | – | KPI-Card auf `public.landing`: Kennzahl-Kacheln (`metrics-spotlight__hero`). Mobile/Tablet: Mitglieder + Restaurant-Count oben (2 Spalten), «nächstes Essen» darunter volle Breite; ab 769px drei Spalten in einer Zeile. |
| `.landing-instagram` | mit `landing-instagram__grid`, `landing-instagram__embed` | Instagram-Sektion auf `public.landing` (zwischen KPI und Hitlist): zwei offizielle Embeds (`blockquote.instagram-media` + `embed.js` nur auf der Landing). Fallback-Link im Blockquote für No-JS. |
| `.public-about` | – | Zusaetzlicher Wrapper auf `public.about` (mit `landing`): Typo/Abstaende fuer Fliesstext und Listen in `.card__body`. |
| `#top-notifications` | – | Am Anfang von `main.main-content`; **nicht** `position: fixed` — dort erscheinen nur **temporäre** PWA-Alerts aus `static/js/pwa.js` (Installieren im Browser / Push in **Standalone**). |
| `.app-shell-banner__settings-hint`, `.app-shell-banner__settings-link` | – | Fusstext in PWA-Alerts mit Verweis auf **Einstellungen → Technik** (`member.technical`). |
| `.app-shell-install-banner__steps` | mit `__body` (`.stack-vertical`), `__actions` | Struktur für Install-/Push-Alerts in `pwa.js`. |
| `.user-menu` | – | mit `__summary`, `__panel`, `__list`, `__link`, `__link--danger`, `__sep`, `__badge` |
| `.settings-nav` | – | mit `__section`, `__section-title`, `__list`, `__row`, `__icon`, `__meta`, `__label`, `__description`, `__chevron`, `__status` (`--open`). `__status`: kurzer Wert rechts in der Zeile («2 offen», «hinterlegt», «keine»); `--open` hebt ihn hervor, wenn etwas zu tun ist (Konzept 2.2, UX-4, Musterseite 25). Zeilen über das Makro `nav_row(href, icon, label, description, status, status_open)` aus `partials/_settings_nav.html` |

### 5.3 Card-Familie

| Klasse | Modifikatoren | Zweck |
|---|---|---|
| `.card` | `--collapsible`, `--filter` | Generischer Container für zusammenhängende Blöcke |
| `.card__header` | – | Card-Kopfzeile |
| `.card__body` | – | Card-Inhalt |
| `.card__footer` | – | Card-Aktionen unten |
| `.card__title` | – | Titel im Header |
| `.card__actions` | – | Aktion-Container |
| `.card__collapsible-content` | – | Inhalt einer collapsiblen Card |
| `.card__toggle` | – | Toggle-Button für collapsible |
| `.card-section` | `--subtle` | Sektion innerhalb einer Card |
| `.card-section__header` / `__title` / `__body` | – | Card-Section-Aufbau |

**Regel**: Cards für **Objekte / zusammenhängende Blöcke**. Nicht für jede Info-Liste.

### 5.4 Daten-Anzeige

| Klasse | Modifikatoren | Zweck |
|---|---|---|
| `.info-row` | – | Label/Value-Paar mit `__label`, `__value` |
| `.data-table-wrap` | – | Wrapper um Tabellen (Scroll-Container) |
| `.data-table` | `--sticky-first` | Standard-Tabelle (BEM-aligned); `--sticky-first`: erste Spalte horizontal sticky (Buchhaltung Journal/Budget/Statistik) |
| `.data-table__group-row` | – | Gruppen-Zwischenzeile (`<tr>` mit `<th colspan>`), z. B. Budget nach Kontengruppe |
| `.page-content--merch-hub` | – | Merch-Admin Hub: `min-width: 0`; gemeinsamer `.tabs__content`-Panel unter Haupt-Tabs; Scroll-Hüllen/`overscroll-behavior-x` für Statistik-Tabellen; erste Toolbar-`.form-actions` ohne Oberstrich |
| `.merch-hub-entity-row` | – | Zeilen-Wrapper Lieferanten/Sortiment im Hub: unterdrückt `border-top` auf verschachtelten `.form-actions` (keine Strich-Trennung vor Bearbeiten/Archiv) |
| `.page-content--merch-shop-round` / `.merch-round-shop-variant-stack` / `.merch-round-shop-config` | – | Rundenshop (`round_shop`): **Konfigurator** pro Artikel (Dropdown «Ausführung» wenn mehrere `MerchRoundItem`, sonst verborgenes `round_item_id`); Styling für Warenkorb-Zeilenformular und Read-only-Liste |
| `.merch-round-shop-cart-form`, `.merch-round-shop-cart-form__actions`, `.merch-round-shop-readonly-list`, `.merch-round-shop-readonly-list__*` | – | Rundenshop: keine Standard-`.form-actions`-Trennlinie an «Übernehmen»; Read-only Liste für geschlossene Runden |
| `.metrics-spotlight` | – | Hero-Kennzahlen mit `__context`, `__hero`, `__metric*` |
| `.metrics-insight-panel` | – | Panel mit `__section`, `__heading`, `__list`, `__item`, `__value` |

**Regel**: Volle `data-table`-Listen direkt im Tab/Panel, **nicht** zusätzlich in eine Card packen. Eine Tabelle, die direkt auf der Seite oder im Tab steht, bekommt `.data-table-wrap--bleed` (bzw. `.data-table-scroll-outer--bleed` bei wischbaren Tabellen): auf dem Handy randlos bis an den Bildschirmrand (Grundsatz 20, siehe 5.14). Tabellen in einem Aufklapper oder einer Card bleiben ohne Modifier.

### 5.5 Hub-Pattern (Übersichtsseiten)

| Klasse | Modifikatoren | Zweck |
|---|---|---|
| `.settings-nav` als Hub | – | Hubs (Verein, Mitglied «Zugang und Sicherheit») bestehen aus `.settings-nav__section`/`__list` mit Zeilen über `nav_row`. Kein zweiter Hub und keine Kennzahlen-Kacheln: der frühere Admin-Bereich (`.admin-hub*`) ist mit UX-4 entfallen, `GET /admin/` leitet auf den Verein-Hub. |

### 5.6 Forms

| Klasse | Modifikatoren | Zweck |
|---|---|---|
| `.form` | – | Formular-Container |
| `.form-field` | – | Form-Feld (Label + Input + Error). Label immer per `for` mit der Feld-ID verbinden (auch bei überschriebener `id`: `field.label(for_=...)`; dynamische Zeilen mit eindeutiger ID je Zeile). `.form-field__error` im selben `.form-field` wird von `app.js` (`initializeFieldErrors`) per `aria-describedby`/`aria-invalid` mit dem Feld verknüpft; das erste fehlerhafte Feld erhält den Fokus (UX-1b-1, A-017/A-018). |
| `.form-field__required` | – | Pflichtfeld-Kennzeichnung (z.B. roter Stern direkt am Label; `aria-hidden` wenn ergänzend zu serverseitiger Validierung) |
| `.form-actions` | – | Buttons-Container am Form-Ende |
| `.merch-variant-picks` | `__legend`, `__list`, `__item`, `__pill`, `__native` (mit `.sr-only`), `__face`, `__edit` | Merch-Artikelform: Farben/Grössen als **Pillen**; Verknüpfung zu Stammdaten-Seiten; `templates/admin/merch_v2/article_form.html` |
| `.merch-admin-page--round-detail` | – | Rundendetail (`round_detail.html`): Sektionen mit `.merch-admin-round-section`; reduzierte Striche bei `.form-actions` |
| `.merch-admin-round-section` | `__title` | Überschrift + Abstand zwischen logischen Bereichen einer Bestellrunde |
| `.merch-admin-round-actions` | – | Aggregat CSV / Kopieren oberhalb der Stück-Tabelle (ohne `.form-actions`-Top-Border) |
| `.merch-admin-page--round-form` | – | Neue Bestellrunde (`round_form.html`), gleicher Effekt wie oben |
| `.merch-admin-page--lookups` | – | Modifier auf `page-content`: Stammdaten Farben/Grössen; keine Aktions-Trennlinie wie oben |
| `.merch-admin-form-block` | `__title`; `--danger-tone` (optional) | Sektion ohne verschachtelte `card--flat` innerhalb der Merch-Artikelform (Abstand via `margin-top`) |
| `.merch-admin-bulk-deactivate` | `__actions` | Unterformulare Massen-Deaktivierung: kompakte Aktionen ohne Trennlinie |
| `.merch-lookup-list` | `__item` | Farben/Grössen-Stammdaten: Liste statt Tabelle |
| `.merch-lookup-create` | `__row`, `__field`, `__actions` | Neue Zeile Stammdaten (Eingabe + Anlegen nebeneinander) |
| `.merch-lookup-row` | `__slug`, `__field`, `__actions` | Umbenennen-Zeile pro Eintrag |
| `partials/_form_macros.html` | `required_mark(field)`, `field_errors(field)` | Wiederverwendbare Jinja-Makros für Pflicht-Stern (über `field.flags.required`) und erste Validierungsmeldung (mit `id="<feld-id>-error"`) |

### 5.7 Tabs / Disclosure

| Klasse | Modifikatoren | Zweck |
|---|---|---|
| `.tabs` | `--panel`, `--flat` | Tab-Container. Bereichs-Tabs (Events, Eventdetail, GGL, Buchhaltung, Konto, Merch) immer als `tabs tabs--panel tabs--flat`: Laschen wie `--panel`, Inhalt ohne eigene Fläche (Grundsatz 19, siehe 5.14) |
| `.tabs__nav` / `.tabs__tab` | – | Tab-Navigation. Verhalten zentral in `static/js/v2/tabs.js` (UX-1b-1): **Tab-Widget**, wenn gleich viele Tabs wie `.tabs__panel` und nicht alle `data-force-navigation` – W3C-Tab-Muster (ARIA-Verknüpfung, Pfeiltasten/Pos1/Ende, Enter/Leertaste), URL-Parameter `tab` inkl. Browser-Zurück auf den Standard-Tab. Sonst **Seitennavigation**: Tab-Rollen werden entfernt, aktiver Link `aria-current="page"`. Elemente mit `data-tab-sync` (Links/Formularfelder) übernehmen den aktiven `tab` (A-003, A-004, A-015). |
| `.disclosure` | – | Aufklappbares Element (für Tool-Strip) |
| `.modal` | `__backdrop`, `__container`, `__header`, `__title`, `__close`; Zustand `data-open` + `hidden`, `role="dialog" aria-modal="true"` | Chart-Vollbild (Events, GGL, Buchhaltung). Fokusführung zentral in `focus-trap.js` (`initModalFocusManagement`): Fokus auf `.modal__close`, Tab bleibt im Dialog, Fokus zurück zum Auslöser (UX-1b-1, A-016). Seitenskripte schalten nur `data-open`. |

### 5.7.1 Topbar Auto-Hide (Mobile + Tablet)

Auf Bildschirmen `< 1024px` versteckt sich die `.user-bar` beim Runterscrollen, beim Hochscrollen oder oben angekommen kommt sie zurück.

| Bestandteil | Datei | Zweck |
|---|---|---|
| Body-Modifier | `body[data-topbar-hidden="true"]` | wird per JS gesetzt, triggert CSS |
| CSS | `static/css/v2/layout.css` | `.user-bar` `transform: translateY(-100%)` + `transition` |
| JS | `static/js/v2/topbar-scroll.js` | Scroll-Listener mit Schwellwert + Modal-Pause |

**Spielregeln**:
- Nur Mobile + Tablet (`max-width: 1023px`); JS-Listener wird auf Desktop nicht angehängt.
- Schwellwert: 16 px Scroll-Down zum Verstecken, 4 px Scroll-Up zum Wiederzeigen (asymmetrisch).
- Im obersten Bereich (`scrollY < 80`) ist die Topbar immer sichtbar.
- Wenn ein Modal/Drawer offen ist (`[role="dialog"][aria-modal]`, `details.user-menu[open]`, `body[data-sidebar-open]`), pausiert die Hide-Logik – sonst springt der Header beim Bedienen.
- `prefers-reduced-motion: reduce` deaktiviert die Slide-Animation, der Toggle bleibt aber funktional.

**Erweiterung**: weitere Drawer/Dialoge müssen entweder das `aria-modal="true"`-Pattern nutzen oder zusätzliche Selektoren in `topbar-scroll.js#isModalOpen()` ergänzen.

### 5.8 Tool-Strip (Filter / Planung)

Sekundäre Toolleisten (Filter, Planung etc.) verwenden ein einheitliches Muster:

```html
<div class="card card--filter tool-surface">
  <details class="disclosure">
    <summary>...</summary>
    <div class="tool-strip__actions">
      <!-- nur Buttons, ohne Eingabefelder -->
    </div>
    <!-- ODER -->
    <form>
      ...
      <div class="form-actions">
        <button class="btn btn--primary">Filtern</button>
      </div>
    </form>
  </details>
</div>
```

Verhalten:
- **Standardmässig eingeklappt**
- **Nach GET-Submit „Filtern"**: einklappen + State in `sessionStorage`

### 5.9 Bereichs-spezifische Komponenten

#### Dashboard

| Klasse | Zweck |
|---|---|
| `.dashboard-intent` | Container mit `__heading` (Blöcke «Zu erledigen», «Zur Info», «Erkunden» des Dashboards; Aufgaben als `.item-list`, Posten in `.disclosure-group`, UX-3) |
| `.dashboard-intent__heading` | Kleine Grossbuchstaben-Zeile; Modifier `--section-gap` erhoeht `margin-top` (weil die Basis `margin`-Shorthand sonst Utilities wie `mt-*` ueberschreibt) |
| `.dashboard-info-grid` | 2-Spalten-Raster fuer Event-Uebersichts-Kacheln (`--full` = eine Zeile volle Breite) |
| `.dashboard-info-tile` | Kachel mit `__content`, `__label`, `__value`, `__line`, `__line--multiline`; Modifier `--static`, `--full` (volle Rasterbreite unter `dashboard-info-grid`) |

#### Events / Ratings

Seit UX-2 (13.12.2026) nutzen die Event-Seiten die gemeinsamen Bausteine (Abschnitt «UX-2 Events» unten); die alten `events-*`-Klassen sind entfernt.

#### GGL

| Klasse | Zweck |
|---|---|

#### BillBro

| Klasse | Zweck |
|---|---|
| `.billbro-workflow` | Workflow-Container mit `__step`, `__step--done`, `__step--current`, `__index` |
| `.merch-round-workflow` | Modifier: horizontale Scroll-Leiste für 8 Merch-Runden-Schritte |
| `.merch-round-table` | Admin Runden-Detail: `data-table` mit sticky `__col-article` / `__col-member` |
| `.merch-round-prep-open`, `.merch-round-prep-add-all-block`, `.merch-round-prep-add-all`, `.merch-round-prep-add-card`, `.merch-round-sortiment-section`, `.merch-round-orders-section`, `.merch-round-aggregate-section`, `.merch-round-aggregate-export`, `.merch-round-step-footer` | – | Runden-Detail: Primary unter Workflow; Tabellen volle Breite; Excel-Export unter Übersicht; Footer «Schritt zurück» / «Löschen» |

#### Cleanup-Workflows

| Klasse | Zweck |
|---|---|

#### Errors / PWA

| Klasse | Zweck |
|---|---|
| `.error-page` | HTTP-Fehlerseite mit `__code`, `__actions` |
| `.offline-shell` | PWA-Offline-Shell mit `__inner`, `__lead` |

#### Dokumente / Drive (Phase 03 / Phase 09 Browser)

| Klasse | Modifikatoren | Zweck |
|---|---|---|
| `.docs-browser` | mit `__toolbar-card`, `__toolbar-layout`, `__search-form`, `__query-row`, `__upload-slot`, `__section`, `__tile-grid`, `__search-list`, `__breadcrumb` | Drive-Browser-Shell (`docs/index.html`, `docs/folder.html`): Suche, Hochladen, Unterordner-Kacheln, Dateiliste, Suchtreffer. |
| `.docs-folder-head` | mit `__actions` | Ordner-Kopfzeile mit «In Drive öffnen» und Hochladen (`folder.html`). |
| `.docs-folder-tile` | `docs-folder-tile--archive` | Kachel-Link fuer Unterordner im Tile-Grid. |
| `.docs-file-row` | mit `__main`, `__title`, `__icon`, `__meta`, `__kebab`, `__kebab-panel`, `__kebab-link`, `__kebab-btn` | Dateizeile mit Kebab-Aktionen (Öffnen, Download, Rename, Move, Archiv/Restore, Details). |
| `.docs-folder-picker` | mit `__shell`, `__tree`, `__row`, `__row--selected`, `__toggle`, `__choose`, `__children` (DOM via JS) | Modal «Ordner wählen» fuer Upload/Verschieben/Wiederherstellen (`_folder_picker_modal.html` + `docs-folder-picker.js`). |
| `.docs-upload-modal__folder-row` | mit `__folder-label` | Zielordner-Zeile im Upload-Modal (Picker-Trigger). |
| `.docs-detail` | mit `__meta`, `__meta-grid`, `__actions`, `__history` | Dokument-Detail (`docs/detail.html`): Metadaten, sekundaere Aktionen/Audit-Historie. |
| `.docs-upload-modal` | mit `__dropzone`, `__dropzone--active`, `__hint`; `dialog` viewport-zentriert (`inset:0`, `margin:auto`) | Upload-Modal mit Drag-and-Drop-Zone und Datei-Picker. |
| `.docs-action-modal` | –; `dialog` wie Upload-Modal zentriert | Sekundaere Modals fuer Rename/Move/Hard-Delete (eigenstaendige `<dialog>` pro Aktion). |
| `.calendar-subscribe-card` | – | iCal-Abo; nutzt äussere `.card` |
| `.calendar-subscribe__url-row` | mit `__url-input`, `__copy-btn` | HTTPS-Feed-URL + Kopieren |
| `.calendar-subscribe__howto` | wie andere `disclosure` auf der Seite: Summary mit `chevron-down`, Inhalt in `disclosure__content` | Aufklapper «Wie binde ich den Kalender ein?», seit UX-4 als `.disclosure-group` unter der Card |
| `.calendar-subscribe__platform` | mit `__platform-title`, `__steps` | Plattform-Block (Apple / Google / Outlook) |
| `.calendar-subscribe__hint` | – | Hinweis Polling/Push |
| `.calendar-subscribe-dialog` | mit `__panel`, `__title` | Bestätigungs-`<dialog>` für Link neu / Abo aus |

#### Buchhaltung (Phase 04, Stand UX-5)

| Klasse | Modifikatoren | Zweck |
|---|---|---|
| `.accounting-receipt-capture` | `__actions`, `__preview`, `__preview-img` | Beleg-Upload: getrennte Buttons «Foto aufnehmen» / «Datei wählen» + Bildvorschau |
| `.accounting-receipt-upload__picker-panel` | – | Scrollbare Hülle für optionale Event/Kategorie-Selects (max-height, Touch-Scroll) |
| `.data-table__link` | mit `__link-label`, `__chev` | Klickbare erste Zelle in `.data-table` (Datum/Beleg): Label + `chevron-right` als ein Link (nowrap), generisches Pendant zu `.events-index-table__event-link` |
| `.data-table__sub` | – | Sekundäre, gedämpfte Zusatzzeile in einer Tabellenzelle (z. B. langer Drive-Dateiname unter dem Beleg-Anzeigenamen); `--text-xs`, umbruchfähig |
| `.form-row--inline-submit` | – | Feld + Text-Submit-Button in einer Zeile (Budget «Speichern», Beleg «Verknüpfen»); anders als `--inline-remove` behält der Button seine Textbreite |

### 5.11 Gemeinsame Bausteine UX-1b-3 (Musterseite `/demo/design-system`)

**Entschieden 13.12.2026:** Seitenkopf mit Aktion rechts (am Computer), Tabs mit Icon über Text (Handy), Filterleiste kompakt, Fokus auf die Fehlerzusammenfassung. Seitenkopf, Tabs und Fehlerzusammenfassung gelten auf allen Seiten; die Filterleiste ist entschieden und dokumentiert, die Seiten stellen erst die Bereichspakete UX-2 ff. um.

| Klasse / Datei | Modifikatoren / Teile | Zweck |
|---|---|---|
| `partials/_page_header.html` | Makro `page_header(title, icon, back_url, back_label, status, heading_id)`; Aktionen per `{% call %}` | **Einziger Weg zum Seitenkopf** (Konzept 2): Zurück-Link → `h1` → Statuszeile → Hauptaktion. Alle Seiten nutzen das Makro, keine eigenen `div.page-header` mehr (Ausnahme: Fehlerseiten 403/404/500 mit Fehlercode). Icon immer als Literal an `icon=`, `scripts/build_icon_sprite.py` scannt es. Titel oder Statuszeile mit Ausdrücken/Markup per `{% set %}…{% endset %}`. Bleibt der `{% call %}`-Inhalt leer (z. B. fehlende Rechte), entfällt der Aktionsbereich. Höchstens eine Hauptaktion (`btn--primary`), weitere Knöpfe `btn--outline`. |
| `.page-header` | `--with-action` (setzt das Makro); `__main`, `__title`, `__status`, `__actions` | Handy: Aktionen volle Breite unter dem Titel; ab 641 px rechts neben dem Titel. |
| `.tabs__nav` (Handy) | – | Bis 4 Tabs teilen sich unter 641 px die Breite, Icon über Text, nichts scrollt; ab 5 Tabs bliebe die scrollbare Leiste (seit UX-5 hat keine Seite mehr als 4 Tabs). `tabs.js` verschiebt nur noch die Tab-Leiste, nie die Seite. |
| `.filter-bar` | `__search`, `__query`, `__submit`, `__panel`, `__fields`, `__active`, `__chip`, `__reset` | Kompakte Filterleiste direkt über der Liste, getrennt von Aktionen (A-005/A-019): Suche sichtbar, Status/Sortierung/seltene Filter in der Klappe `__panel` («Filter (N aktiv)»), aktive Filter als Chips mit «Filter zurücksetzen». Zusammen mit `.tool-surface`. **Seiten stellen erst UX-2 ff. um**; bis dahin nur auf der Musterseite. |
| `.error-summary` | `__title`, `__list`; zusammen mit `.alert.alert--error` | Fehlerzusammenfassung oben im Formular, erzeugt von `app.js` (`initializeFieldErrors`) aus allen `.form-field__error` eines Formulars; bekommt den Fokus. Links springen zum Feld (öffnen Klappe/Tab). Templates brauchen nichts weiter als `.form-field__error`. |
| `.design-demo` | `__section`, `__heading`, `__lead`, `__variant`, `__state-label`, `__frame`, `__frame--page`, `__toc` | Nur Musterseite und Entwurfsseiten: Rahmen um Beispiele; `__frame--page` stapelt eine ganze Seite im Rahmen, `__toc` ist die Sprungliste. |

Entfernt mit dem Entscheid: `.docs-folder-head*`, `.docs-browser__breadcrumb`, `.docs-browser__upload-slot`/`__upload-btn` (Pfad steht in der Statuszeile, «Hochladen» im Seitenkopf), `.events-index-capture*` («Event erfassen» steht im Seitenkopf).

### 5.12 Bausteine UX-2 (Musterseite `/demo/design-system` Abschnitte 5–9)

**Entschieden 13.12.2026:** Hero als Karte mit Knöpfen darunter, Listenzeile als eine Fläche mit Trennlinien, Kennzahlen als Kacheln, Bestätigungsdialog auf dem Handy unten angedockt (Computer: Mitte), Seitenwechsel «Zurück · Seite x von y · Weiter». Erster Einsatz in UX-2 Events; CSS in `components.css` Abschnitt «UX-2 BAUSTEINE».

| Klasse | Modifikatoren / Teile | Zweck |
|---|---|---|
| `.hero` | `__eyebrow`, `__body`, `__title`, `__meta`, `__status`, `__actions` | Hero nach Konzept 2.3: nur heute/jetzt, oben auf Ebene-1-Seiten, höchstens einer (zwei Events am selben Tag untereinander, `.hero + .hero`). Serverseitig ein-/ausgeblendet. Knöpfe auf dem Handy volle Breite, ab 641 px nebeneinander. Löst `.events-today-hero` und `.dashboard-trip-hero` ab. |
| `.item-list` | `__item`, `__link`, `__icon`, `__body`, `__head`, `__title`, `__status`, `__status--open`, `__meta`, `__chev` | Listenzeile für das Muster «Finden und öffnen» unter 650 px (Konzept 5): eine Fläche mit Trennlinien, Titel und Status oben, zweite Zeile darunter, ganze Zeile öffnet das Detail. Nur «Antwort offen» farbig (`__status--open`, Hover-Linkfarbe wegen Kontrast), sonst ruhig. |
| `.metric-tiles` / `.metric-tile` | `__label`, `__value`, `__unit` | 2–4 Kennzahlen auf Auswertungen als `<dl>`: Handy 2 × 2, ab 768 px vier nebeneinander. Einheit («von 11») bricht nur als Ganzes um. Löst `.metrics-spotlight` auf Auswertungen ab. |
| `.confirm-dialog` | `__panel`, `__title`, `__text`, `__actions` | Bestätigung nach Konzept 3 (`<dialog>` + `form method="dialog"`, `showModal()`): ein Satz zur Folge, zwei benannte Knöpfe, sicherer Knopf mit `autofocus`, Escape schliesst. Unter 641 px unten angedockt (Safe Area), sonst Mitte. Ersetzt `confirm()` je Bereichspaket. Events: Makro `confirm_dialog` in `events/_event_macros.html`, Öffner `[data-dialog-open="<id>"]` (in `event-detail.js`). |
| `.pager` | `__prev`, `__next`, `__status` | Seitenwechsel unter Listen (A-122): «Zurück · Seite x von y · Weiter»; nicht mögliche Richtung als `aria-disabled` stehen lassen (Layout bleibt ruhig). Unter 400 px steht der Status über den Knöpfen. Löst `landing-pagination` und die Archiv-Knöpfe ab. |
| `.design-demo__dialog-preview` | – | Nur Musterseite: Dialog-Inhalt ohne Überlagerung zeigen. |

### 5.13 Bausteine UX-2 Runde 2 (Musterseite Abschnitte 10–18)

**Entschieden am 13.12.2026** (Assistent als eigene Seite, Diagramme als HTML-Balken bzw. Linie, Bewertung mit Zahlen 1–5, «Weitere Aktionen» zugeklappt, breite Tabellen seitlich wischbar und sortierbar, Geschichte aus den Zahlen). CSS in `components.css` Abschnitt «UX-2 BAUSTEINE RUNDE 2». Token neu: `--layout-bottom-nav-height` (Bottom-Nav, Bezug für fixierte Aktionsleisten).

| Klasse | Modifikatoren / Teile | Zweck |
|---|---|---|
| `.stepper` | `__list`, `__step`, `__step--done`, `__step--current`, `__marker`, `__label` | Schrittleiste (Konzept 2.8): erledigt mit Haken, aktuell markiert und `aria-current="step"`, Zustand zusätzlich als Text für Screenreader. Nicht anklickbar (BILLBRO_INTERAKTION). Soll `.billbro-workflow` und `.merch-round-workflow` ablösen. |
| `.wizard` | `__head`, `__step-title`, `__step-count`, `__hint`, `__body`, `__done`, `__actions`, `__back`, `__back-note`, `__pause`, `__panel` | Assistent als eigene Seite, ein Schritt auf einmal (jeder Schritt lädt neu): Schrittleiste, «Schritt x von y» mit Titel, ein Satz was zu tun ist, nur die Aufgabe des Schritts, erledigte Schritte als Einzeiler. `__actions`: Weiter benennt das Ergebnis, Zurück die Folge; unter 1024 px über der Bottom-Nav fixiert. |
| `.summary-list` | `__total` | Zweispaltige Übersicht «Bezeichnung … Wert» (Prüfschritt, Abschluss, Restaurant). Die Bezeichnung bricht nie um, lange Werte (Adresse) brechen rechtsbündig. |
| `.choice-list` | `__legend`, `__option` | Radio-Auswahl mit 44-px-Zeilen (Zahlweg, «Warst du dabei?»). |
| `.chart-panel` | `__head`, `__title`, `__meta`, `__canvas`, `__empty`, `__table` | Gemeinsamer Diagrammrahmen: Titel, Einheit/Zeitraum, Diagramm, «Werte als Tabelle», ohne Daten ein Satz. Eigener Wert Orange, andere Grau. Kein Vollbild. |
| `.chart-legend` | `__item`, `__swatch`, `__swatch--self`, `--strong`, `--dashed` | Legende nur bei mehreren Linien (Verlauf; Durchschnitt gestrichelt). |
| `.bar-list` | `--share`; `__row`, `__row--self`, `__label`, `__track`, `__bar`, `__value` | Waagrechte Balken in HTML, sortiert: Vergleiche (je Mitglied, Organisator, Restaurant) und mit `--share` Anteile «Anzahl · %» (ersetzt Kuchen- und Ringdiagramme). |
| `.ranking` | `__rank`, `__rank-icon`, `__value`, `__row--self` | Rangliste auf `.data-table`: Pokal statt «Rang», Zahl ohne Punkt, Name, Wert; eigene Zeile nur mit Fläche (für Screenreader «(du)»); Gleichstand teilt den Rang. Schmale Zellabstände, damit kurze Ranglisten auf 320 px ohne Wischen passen; nicht zusätzlich in eine Karte stecken. |
| `.next-step` | `--quiet`; `__label`, `__text`, `__actions` | Karte «Jetzt zu tun» oben auf Detailseiten: ein Satz, eine Hauptaktion; ruhige Form, wenn man nur wartet. |
| `.rating-input` | `__legend`, `__optional`, `__options`, `__option`, `__scale`, `__none` | Bewertung 1–5 ohne Vorauswahl als Radio-Gruppe; optionale Kategorien (Getränke, Service) mit «Keine Angabe». |
| `.queue-head` | `__status`, `__bar`, `__fill` | Fortschritt der Warteschlange (Konzept 2.9). |
| `.queue-actions` | – | «Speichern und weiter», «Überspringen», «Vorheriges». |
| `.undo-note` | – | Kurzer Hinweis nach dem Speichern mit «Rückgängig». |
| `.more-actions` | `__item`, `__text` | «Weitere Aktionen» am Seitenende in einer zugeklappten `.disclosure` «Weitere Aktionen (n)», jede Aktion mit Folgensatz. |
| `.btn--danger-text` | – | Textknopf in Gefahrfarbe (Löschen), keine alleinstehende Papierkorb-Schaltfläche. |
| `.data-table--sticky-start` | Hülle `.data-table-scroll-outer` > `.data-table-wrap.data-table-scroll-inner.data-table-wrap--scroll`; `.data-table__truncate`, `.data-table-legend`, `__swipe` | Tabelle mit vielen Spalten: seitlich wischen, Rang (2.25 rem) und Name (gekürzt auf 6.5 rem) bleiben stehen; kurze Spaltenköpfe, Abkürzungen einmal unter der Tabelle erklärt. Fade rechts über `restaurants-table-scroll.js`. |
| `.sort-button` | in `th` mit `aria-sort` | Sortierbarer Spaltenkopf: erster Klick sortiert in die «beste» Richtung der Spalte, zweiter dreht; der Rang bleibt der offizielle. Löst `.events-stats-sort-btn` ab. |
| `.number-story` | `__section`, `__heading`, `__fact`, `__value` | Geschichte aus den Zahlen unter den Kennzahlen (Event-Statistik, GGL): zuerst du, dann Rekorde; ein Fakt je Satz, höchstens drei je Abschnitt, Rest in «Mehr Fakten»; fehlende Daten lassen den Satz weg. Löst `.metrics-insight-panel` ab. |
| `.list-switch` | `__narrow`, `__wide` | Dieselbe Liste als Karten auf dem Handy und als Tabelle ab 650 px (Events Kommend/Archiv). Nur eine Variante ist sichtbar. |
| `.rsvp-form` | – | Formular um einen Zusagen/Absagen-Knopf; `display: contents`, damit beide Knöpfe in der umgebenden Aktionszeile stehen (Eventliste, «Jetzt zu tun», Bereinigung). |
| `.stats-filter` | – | Sichtbare Auswahl über den Kennzahlen, wechselt sofort (`data-autosubmit`): Jahr/Organisator der Event-Statistik, Saison der GGL über den Tabs (Musterseite 23, UX-3). Nie in einer Klappe. |
| `.event-links` | – | Links unter dem Restaurant im Eventdetail («Karte öffnen», «Website»), mit Icon, umbrechend. |
| `.event-notes` | – | Notizen des Events: Zeilenumbrüche wie eingegeben (`pre-line`), lange Wörter brechen. |
| `.event-highlights` | – | Abstand der Highlight-Liste unter der Bewertungstabelle. |
| `.billbro-refresh` | – | Hinweis «Neue Werte da · Aktualisieren» im Tab BillBro (`.alert`); `event-detail.js` blendet ihn ein, statt während einer Eingabe neu zu laden (#43). |
| `.event-form` | – | Formular «Event erfassen/bearbeiten»: Abstand der übernommenen Adresse (`.summary-list`) unter dem Restaurant. Places-Vorschläge über `event-form.js` (ersetzt das Inline-Skript). |

**Diagrammregeln (Abschnitt 11):** Vergleich → `.bar-list`; Anteile → `.bar-list--share`; Verlauf über die Zeit → Linie mit Chart.js im `.chart-panel__canvas`, Durchschnitt gestrichelt; Verlauf mit vielen Personen → nur «Du» (Orange) und Erster (Textfarbe) hervorgehoben, alle anderen dünn in Grau. Umsetzung je Bereich: Events in UX-2, GGL in UX-3 (Musterseite 24: «Punkte im Verlauf» als Linie, «Ø daneben je Schätzung» als `.bar-list`), Buchhaltung in ihrem Paket.

### 5.14 Bausteine UX-2 Nachbesserung (Entwürfe 11–12, Musterseite Abschnitte 19–21)

**Entschieden am 15.12.2026** nach dem Staging-Test (BillBro abrechnen in 5 Schritten, Abrechnung korrigieren in 3 Schritten, Grundsätze für Cards, Tabellen und Aufklapper). CSS in `components.css` Abschnitt «UX-2 NACHBESSERUNG». **Im Einsatz** sind die Klassen des Ablaufs und der Korrektur (`events/_billbro_wizard.html` im Tab BillBro, `billbro_correction.html`). **Seit dem Paket «Gestaltungsgrundsätze ausrollen» (17.12.2026)** gelten die Grundsätze auf den Seiten: Seitenrand auf dem Handy 16 px überall (`layout.css`: bis 640 px rückt nur `.main-content` ein, `.main-content .container` nicht mehr), alle Bereichs-Tabs ohne Fläche (`.tabs--flat`), Tabellen direkt auf der Seite randlos, Aufklapper als Gruppe mit Anzahl rechts.

**Grundsätze in Kürze (Musterseite Abschnitte 19–21):**
- **Card** nur für eine Einheit mit Titel, die man als Ganzes liest oder ausfüllt (Formulargruppe, Werteliste wie «Restaurant», «Dein Anteil»). Keine Card um Tabellen, Listen, Ranglisten, Diagramme, Hinweise, Aufklapper oder einzelne Knöpfe; darüber steht ein Abschnittstitel (`.flow__title`). Nie eine Card in einer Card.
- **Abstand:** zwischen Blöcken 24 px (`.flow` oder aktiver Tab mit `.tabs--flat`), innerhalb eines Blocks 16 px.
- **Tabellen** auf dem Handy randlos (`--bleed`), am Computer Fläche mit Rahmen.
- **Aufklapper** nur für Nebensachen; Titel mit Anzahl rechts (`.disclosure__count`); Personen als Zeilen (`.person-list`); einer oder mehrere stehen in `.disclosure-group` (Trennlinien, ganze Zeile tippbar); offen, wenn ein Fehler darin steht oder man dort arbeitet.
- **Bewusst noch nicht umgestellt** (folgt im jeweiligen Bereichspaket, weil die Seiten dort ohnehin umgebaut werden): Filter als Aufklapper in `.card--filter` (Buchhaltung; Filterleiste in UX-5; GGL seit UX-3, Profil seit UX-4 umgestellt), Card in Card bei Merch «Meine Bestellungen» (UX-6), Tabellen der Vereinskorrektur-Entwürfe (`_billbro_draft_summary.html`, stehen in Cards/Aufklappern).

| Klasse | Modifikatoren / Teile | Zweck | Stand |
|---|---|---|---|
| `.person-list` | `__item`, `__body`, `__name`, `__meta`, `__meta--missing`, `__control` | Personenliste als eine Fläche mit Trennlinien, Bedienelement rechts (Knopf «Abwesend»/«Ist da» oder Auswahl Ess-Typ). Die Zeile ist kein Link (sonst `.item-list`). Fehlende Angabe mit `__meta--missing`. | im Einsatz (BillBro Schritt 2, Korrektur Schritt 1) |
| `.settle-total` | `__label`, `__amount`, `__detail` | Betrag zum Bezahlen, rechnet beim Eintippen mit (`billbro-settle.js`, rechnet wie `MoneyService`; ohne JavaScript steht der Platzhalter «–» und der Server rechnet). | im Einsatz (BillBro Schritt 3) |
| `.flow` | `__title` | Ein Abstand zwischen Blöcken (`--space-5`), Abschnittstitel über Tabelle oder Liste statt Card-Kopf. `__title` braucht `.flow`, `.wizard__body` oder den aktiven Tab eines `.tabs--flat` als Eltern, sonst fehlt der Abstand nach unten. Was unter einer Tabelle eng dazugehört (Legende), steht mit der Tabelle in einem gemeinsamen `div`. | im Einsatz (Assistent, Korrekturverlauf, Eventdetail «Teilnehmende», Ranglisten, Vereinskorrektur-Formular) |
| `.disclosure-group` | `.disclosure__count` | Aufklapper als Gruppe mit Trennlinien (auch ein einzelner), Anzahl rechts im Titel (vor dem `span` ein Leerzeichen für Screenreader), Inhalt eingerückt. | im Einsatz («Nicht anwesend», «Weitere Aktionen», Korrekturverlauf, Eventdetail «Teilnehmende» und «So setzt sich der Anteil zusammen», Event-Statistik «Mehr Fakten») |
| `.wizard__actions .form` | – | Ein Knopf, der in der Aktionsleiste in einem eigenen Formular steckt (z. B. «Runde schliessen und weiter»), füllt die Leiste wie ein direkter Knopf. | im Einsatz |
| `.tabs--wizard` | auf `.tabs.tabs--panel` | Assistent in einem Tab (Eventdetail, Tab BillBro): Der Tab-Rahmen schneidet mit `overflow: clip` statt `hidden` ab, damit die Aktionsleiste auf dem Handy über der Bottom-Nav haften kann; die Leiste bekommt die Fläche des Tabs. Ältere Browser ohne `clip` zeigen die Leiste am Ende des Schritts. | im Einsatz (seit 16.12.2026) |
| `.tabs--flat` | auf `.tabs.tabs--panel` | Tab-Inhalt ohne eigene Fläche; der aktive Tab ordnet seine Blöcke wie `.flow` (24 px, eigene Ränder wie bei `.card` entfallen). `--tabs-panel-body-bg` ist der Seitenhintergrund (Aktionsleiste des Assistenten). | im Einsatz (alle Bereichs-Tabs, seit 17.12.2026) |
| `.data-table-wrap--bleed`, `.data-table-scroll-outer--bleed` | – | Tabelle auf dem Handy randlos bis an den Bildschirmrand (Variante A). Zieht die 16 px Seitenrand heraus; erste und letzte Spalte rücken 16 px ein. | im Einsatz (alle Tabellen direkt auf Seite oder Tab, seit 17.12.2026) |

**Regeln des Assistenten (gelten für BillBro und Korrektur):** Jeder Schritt hat ein benanntes «Zurück» um genau einen Schritt. «Weiter» benennt das Ergebnis. Bisherige Angaben sind immer eingetragen; nach einem Fehler bleiben die Eingaben stehen. Vor dem verbindlichen Speichern steht ein Schritt «Prüfen» ohne Personenliste, mit «ändern» je Zeile. Unter 1024 px haftet die Aktionsleiste unten; Fehlerzusammenfassung und Felder halten beim Hinscrollen Platz dafür frei (`scroll-margin-bottom`), damit die Leiste keinen Fehler verdeckt.

**Wo der Assistent steht (Entscheid 16.12.2026):** BillBro abrechnen steht im Tab BillBro des Events, nicht auf einer eigenen Seite (`events/_billbro_wizard.html`, Rahmen `.tabs--wizard`). Was zu einem Tab gehört, findet in diesem Tab statt; eine eigene Seite bekommt nur, was selten ist und unter «Weitere Aktionen» hängt (Abrechnung korrigieren). In der Schrittleiste trennt «Anwesen&shy;heit» auf schmalen Bildschirmen sauber (weiches Trennzeichen im Makro `billbro_stepper`).

### 5.15 UX-3 Dashboard und GGL (Musterseite Abschnitte 22–24)

**Entschieden am 18.12.2026.** Keine neuen CSS-Klassen; beide Seiten setzen bestehende Bausteine ein.

- **Hero «Heute»** als gemeinsames Makro `events/_today_hero.html` (`today_hero(event, billbro_started_ids, next_url)`, Import `with context`), Daten aus `backend/services/event_today.py` (`hero_context`). Events und Dashboard zeigen denselben Hero.
- **Dashboard:** «Zu erledigen» als `.item-list` (Betrag bzw. «Antwort offen» rechts, `__status--open`), ohne Aufgaben der Satz «Alles erledigt.». Der offene Betrag springt auf den Aufklapper «Offene Posten» (`#offene-posten`); ein Link auf ein `<details>` öffnet es (`accordion.js`). «Zur Info» bleibt `.dashboard-info-tile`, nie «TBD».
- **GGL:** Saison als `.stats-filter`, Kennzahlen `.metric-tiles`, Geschichte `.number-story` (Texte aus `GGLService._build_performance_story`), Rangliste `.ranking.data-table--sticky-start` mit `data-sortable-table`, Verlauf `.chart-panel` (Linie, `ggl-season.js`) und `.bar-list`. Punkte immer über den Filter `ggl_points` (57 bzw. 57.5).
- **Sortierbare Tabellen:** Zellen ohne Wert (`data-value=""`, Anzeige «–») stehen beim Sortieren immer am Ende (`table-sort.js`).

### 5.16 UX-4 Verein und Konto (Musterseite Abschnitte 25–26)

**Entschieden am 18.12.2026.** Eine neue Klasse: `.settings-nav__status` (`--open`), siehe 5.2.

- **Verein-Hub** (`member/index.html`): Gruppen «Für mich» und «Verwaltung» mit `nav_row`; offene Drive-Aufgaben (Admins) und offene Merch-Bestellungen (Merch-Recht) als Status rechts. Kein Platzhalter, keine Kennzahlen.
- **Mitgliederliste** (`admin/members.html`): `.list-switch` (Handy `.item-list`, ab 650 px `.data-table` mit Name, Vorname, Nachname, Funktion, Telefon, E-Mail, Status), Ausgetretene im Aufklapper, kein Knopf pro Zeile. Admins sehen offene Drive-Aufgaben als `.alert--warning` über der Liste.
- **Mitglied** (`admin/member_detail.html`, Seitentyp Detail): Cards mit `.summary-list` (leere Werte «–»), für Admins Abschnitt «Zugang und Sicherheit» (`.flow__title`, Werte-Card, `nav_row` mit Status, Aufklapper «Letzte Aktionen»), Card «Vereins-Drive» und «Weitere Aktionen».
- **Kontoseiten**: Statusgruppen = Card mit Titel, zwei bis drei Werten in `.summary-list` und höchstens einem Knopf im Fuss; Anleitungen und Technik ohne Card als `.flow__title` + `.disclosure-group`. Gefährliches unter «Weitere Aktionen».
- **Meldung nach einem Knopf** (Test-Push, Diagnose, App zurücksetzen): `.alert` mit `role="status"` und `hidden`, direkt beim Knopf. `showUpdateStatus` in `pwa.js` setzt `hidden` und die Variante `alert--info|success|error` (A-119).

### 5.17 UX-5 Buchhaltung (Musterseite Abschnitte 27–29)

**Entschieden am 18.12.2026** (B1–B18 wie empfohlen, Musterseite «so umsetzen»).

| Klasse | Modifikatoren | Zweck |
|---|---|---|
| `.data-table--compare` | `.data-table__total-row`, `__flag`, `__edit`, `__text` | Vergleichstabelle (Budget, Ergebnis je Jahr, Kontenplan, Prüfunterlagen) in `.data-table-scroll-outer` + `--scroll`: Zahlen rechts und ohne Umbruch, erste Spalte fest links mit fester Breite (9rem, ab 650 px 16rem) und Wortumbruch. Ersetzt `.accounting-budget-table` (Ursache des Spaltenfehlers auf dem Handy). `__total-row` Totalzeile einer Gruppe, `__flag` kurzer Hinweis unter dem Wert («über Budget»), `__edit` Eingabefeld + Speichern in einer Zelle (Bearbeitungsmodus), `__text` linksbündige Textspalte (Art, Gruppe, Status). Link in der ersten Spalte darf umbrechen. |
| `.flow__head` | – | Abschnittstitel mit einem kleinen Knopf rechts («Budget bearbeiten», «Buchung erfassen»). |
| `.note-list` | `__item`, `__head`, `__kind`, `__status`, `__status--open`, `__text`, `__meta`, `__actions` | Prüfanmerkungen als Liste: Art (Hinweis/Beanstandung) und Status rechts, Text, Autor · Datum · Fassung · Buchung, «Als erledigt markieren». Abschluss-Tab, Buchung, Prüffassungen. |
| `button.item-list__link` | – | Zeile der `.item-list`, die einen Bestätigungsdialog öffnet statt zu verlinken («Beitrags-Posten anlegen»). |

- **Buchhaltung** (`accounting/index.html` + `_tab_*.html`, `_macros.html`): Seitenkopf mit Status «Geschäftsjahr · Stand» und einer Hauptaktion (Schatzmeister: Bewegungen prüfen oder Kontoauszug importieren), Jahreswahl sofort wirksam (`.stats-filter`, `data-autosubmit`), vier Tabs Buchen, Journal, Planen, Abschluss. Alte Tab-Adressen leiten auf den neuen Tab (`?tab=budget` → Planen usw.), `?tab=kontenplan` auf die Seite Kontenplan.
- **Beträge** mit Tausendertrennzeichen (`CHF 11’355.00`, Makro `acc.chf`), Eingabefelder ohne (`acc.chf_input`).
- **Dialoge** der Buchhaltung über das Makro `acc.dialog` (Konzept 3) mit eigenen Feldern per `{% call %}` (Grund, Fassung); Öffner `data-dialog-open` in `accounting.js`.
- **Warteschlange** Kontoauszug: eine Bewegung, `?pos=` in der Adresse, «Verbuchen und weiter», «Überspringen», «Vorherige»; Ignorieren und Teilbeträge unter «Weitere Möglichkeiten».
- **Formulare** Buchung erfassen/bearbeiten und Beleg einreichen auf einer Seite statt in Schritten; Bearbeiten und Konto anlegen sind eigene Seiten (GET auf dieselbe Adresse wie das Speichern).


### 5.18 UX-6 Merch (Musterseite Abschnitte 30–33)

**Entschieden am 20.12.2026** («so umsetzen»; Menge mit «−» und «+», Zahl bleibt eintippbar).
Neu sind nur zwei Bausteine; alles andere auf den Abschnitten sind entschiedene Bausteine
(Seitenkopf, `.next-step`, `.metric-tiles`, `.disclosure-group`, `.person-list`,
`.summary-list`, `.data-table--compare`, `.more-actions`, `.item-list`).

| Klasse | Modifikatoren | Zweck |
|---|---|---|
| `.stepper--long` | `.stepper__overview`, `__overview-summary`, `__overview-list`, `__overview-item--done`, `__overview-item--current` | Schrittleiste mit vielen Schritten (Merch-Runde, acht). Bis 640 px nur die Punkte und darunter der aktuelle Schritt als Aufklapper mit allen Schritten; am Computer die ganze Leiste. Je Breite genau eine Textform sichtbar. |
| `.qty-list` | `__item`, `__body`, `__name`, `__meta`, `__input`, `__stepper`, `__step`, `__input--steps` | Bestellformular: eine Ausführung je Zeile mit Preis und Mengenfeld rechts; die linke Seite ist das Label. `__input` ist das schmale Zahlenfeld, auch in Tabellen (effektive Preise). `__stepper` mit «−» und «+» (je 44 px) um die eintippbare Zahl: Variante fürs Handy (Abschnitt 31, 1b). |
### 5.10 Deprecated / Legacy

Die früher hier geführten Altklassen (`.dashboard-next-event*`, `card--dash-tile*`, `.dashboard-card-link`, `.dashboard-hygiene-rows`, `.dashboard-row-link`, `.context-actions`) sind mit UX-1b-2 (13.12.2026) entfernt, ebenso weitere ungenutzte Bausteine: `.hub-grid`/`.hub-card`, `.stat-tile(s)`, `.search-field`, `.accordion`, `.breadcrumbs`, `.badge--*`, `.chip--active`/`__count`/`__remove`, `.rating-chip--1…5` (ersetzt durch `--dynamic`), `.btn--lg`, `.btn--icon-only`, `.docs-index__*` (Kopie von `.docs-browser__*`), `.flash-message-*`/`.flash-danger`, `.user-info`/`.user-name` sowie einzelne Utilities (`.mt-4`, `.mt-8`, `.max-320`, `.stack-horizontal`). Damit sind auch die letzten undefinierten Designwerte aus A-099 weg.

Mit UX-2 (13.12.2026) entfernt: `.events-index-table*`, `.events-today-hero*`, `.events-participants-table*`, `.events-ratings-others-table*`, `.event-ratings-all*`/`-toolbar*`, `.events-stats-*` (Diagramme, Sortierknöpfe, Restaurantblock), `.events-cleanup-*`, `.cleanup-undo-form`, `.events-year-planning-list`, `.dashboard-trip-hero*` (Hamburg 2026) sowie `events-monatsessen-stats.js`. `.billbro-workflow` ist mit UX-5 entfernt.

Mit UX-4 (18.12.2026) entfernt: `.admin-hub*` (samt `__drive-resync*`), `.admin-members-table*`, `.page-content--admin-members-table`, `.settings-nav__row--soon`, `.profile-google-section*`, `.calendar-subscribe__actions`; Templates `admin/index.html` und `admin/member_security_overview.html`.

Mit UX-3 (18.12.2026) entfernt: `.dashboard-intent-tile*`, `.dashboard-intent__grid`, `.ggl-ranking-table*` (samt Spaltenmessung in `restaurants-table-scroll.js`), `.ggl-chart*` und `.ggl-chart-modal*` (Vollbild, A-016). `.metrics-spotlight` bleibt für die Landing-Seite; `.metrics-insight-panel` ist mit UX-5 entfernt.

Mit UX-5 (18.12.2026) entfernt: `.accounting-budget-table`, `.accounting-year-create`, `.accounting-stats-block*`, `.accounting-chart*` (samt Vollbild-Modal), `.accounting-tab-actions`, `.budget-meter*`, `.billbro-workflow*`, `.metrics-insight-panel*`, `.cleanup-step-nav*`; Templates `accounting/stats.html`, `_tab_statistik.html`, `_tab_kontenplan.html`.

Komponenten ohne Verwendung in Templates können ohne Diskussion gelöscht werden – aber **erst** prüfen: Klasse wörtlich in `templates/`, `static/js/`, `backend/` suchen **und** dynamisch zusammengesetzte Namen (`flash-{{ … }}`, `toast--${…}`, `chip-select--{{ … }}`, `alert--' + …`) berücksichtigen. Ein Wort, das nur als Variablenname vorkommt (z. B. `breadcrumbs`), zählt nicht als Verwendung.

### Bestehende Komponenten: MFA-Reset-Bestätigung (U1k)

`auth/reset_2fa.html` verwendet Container, Page-Header, Card, Form-Field,
Form-Actions und vorhandene Danger-/Outline-Buttons. Native Checkbox mit
zugeordnetem Label, explizite Folgenbeschreibung und Abbrechen-Link;
keine neuen Klassen, Styles oder Icons. PWA-Version lokal auf 3.16.3 erhöht.

### Bestehende Komponenten: offene Drive-Aufgaben (U1s)

**Seit UX-4 (18.12.2026)** stehen offene Drive-Aufgaben beim Mitglied (Card
«Vereins-Drive» auf `admin/member_detail.html`, Hinweis über der Mitgliederliste);
`admin/index.html` gibt es nicht mehr. Historisch: Auf dem lokalen Auditbranch war `admin/index.html` die aktive
Adminübersicht (abweichende Aussagen zur späteren Hub-Zielversion oben sind hier
historische Zielangaben). Sie zeigt Admins offene Entzüge/Invites als `card` mit
`card__body`, Formular und `btn--outline`. Keine neuen Klassen oder Styles;
lange Adressen/Drive-IDs erhalten native `wbr`-Umbruchstellen. Status, Versuche,
Fehlerhinweis und Wiederholung pro Mitglied; fehlende Drive-Zuordnung muss mit
einer beschrifteten Checkbox bestätigt werden. PWA-Version lokal 3.16.4.

### Bestehende Komponenten: Aktionsbestätigung (U1w)

`partials/_action_confirmation.html` ergänzt die sechs vorhandenen Sicherheits-
formulare mit einem verborgenen Aktionsnachweis. MFA-Einrichtung und Adminaktionen
zeigen das Passwortfeld des Handelnden über bestehende `form-field`-Klassen;
Passwortwechsel/MFA-Deaktivierung nutzen ihr vorhandenes Passwortfeld. Bei
Mitgliedsbearbeitung erklärt der Hilfetext, dass nur Berechtigungsänderungen
zusätzliches Passwort benötigen. Kein neues CSS, keine neue UI-Klasse.
PWA-Version lokal 3.16.5, PWA-Fingerprint und Templateverweis nachgeführt.
Visuelle Mobile-/Desktop-/Hell-/Dunkel-Abnahme bleibt separat offen.

U1x ergänzt dasselbe Pflicht-Passwortfeld in `admin/create_member.html` für die
Anlage einschliesslich initialer Rechte. Keine neuen Klassen oder Styles.
PWA-Version 3.16.6 mit neuem Fingerprint; Geräte-/Darstellungsabnahme bleibt offen.

U1y verlinkt aus der Mitgliedsbearbeitung auf `admin/onboarding.html`: bestehende
Card-/Form-/Button-Klassen, Empfängeradresse, ehrlicher Versandstatus und frische
Passwortbestätigung für eine neue Einladung. Keine neue CSS-Klasse. PWA 3.16.7;
funktionale Templateprüfung ersetzt keine Geräte-/Hell-/Dunkel-Abnahme.

## 6. Verbote

- ❌ **Keine Inline-Styles** in HTML ausser mit explizitem User-OK + Begründung im Commit
- ❌ **Keine Hardcode-Farben** (`#FFAA00`) – Token verwenden
- ❌ **Keine Hardcode-Pixel** für Spacing – `--space-*` verwenden
- ❌ **Keine generischen Klassennamen** wie `.btn-blue`, `.card-2`, `.text-bold`
- ❌ **Keine `!important`** ausser dokumentiert (siehe `[hidden]` in `base.css` als Beispiel)
- ❌ **Kein Tailwind, DaisyUI, Bootstrap o.ä.** ohne User-Auftrag
- ❌ **Keine neuen Pattern** ohne User-OK + Registry-Update
- ❌ **Keine Brand-Farben direkt** in Komponenten – nur semantische Tokens

## 7. Cache-Buster (Pflicht nach UI-Änderungen!)

Browser- und Service-Worker-Caches werden nur invalidiert wenn die Asset-URLs sich ändern. Workflow nach **jeder** UI-Änderung:

### A) PWA-Version bumpen

Single Source of Truth: `const VERSION` in `static/sw.js` und `const PWA_VERSION` in `static/js/pwa.js`. Beide werden vom Helper-Skript synchron gehoben:

```bash
python scripts/update_pwa_version.py 3.6.1
```

Das Skript aktualisiert:

- `static/sw.js`: `const VERSION = '...'` (daraus leiten sich `CACHE_NAME` / `STATIC_CACHE`; dynamische Caches entfallen seit U1z ab)
- `static/js/pwa.js`: `const PWA_VERSION = '...'`
- `templates/base.html`: alle `?v=...` Querystrings

### B) Asset-Fingerprints regenerieren

```bash
python scripts/fingerprint_assets.py
```

Das aktualisiert `static/asset-manifest.json` und schreibt die gehashten Kopien (z. B. `pwa.<hash>.js`). **Wichtig**: Wenn ein Hash sich ändert, muss er manuell in den Templates nachgezogen werden, die ihn referenzieren – aktuell:

- `templates/partials/_head_stylesheets.html` (CSS)
- `templates/partials/_head_deferred_scripts.html` (`pwa.js`)
- `static/sw.js` (`STATIC_ASSETS` und der Pfad zur `offline.<hash>.html` in `networkOnly`)
- `templates/offline.html`, `static/offline.html`

**CRLF-Falle (Windows, `core.autocrlf=true`):** `fingerprint_assets.py` hasht die Datei im Arbeitsverzeichnis (CRLF). Eine unveränderte Datei (z. B. `app.js`) bekommt dadurch einen neuen Hash. Solche unechten Hashes zurücknehmen: Kopie löschen, Manifest-Eintrag auf den bisherigen Hash zurücksetzen. Prüfen mit `cmp <(tr -d '\r' < static/js/app.js) <(tr -d '\r' < static/js/app.<alter-hash>.js)`. Ebenso: Bildvergleiche mit einer lokal ausgecheckten Bundle-Datei (CRLF) gegen ein frisch gebautes (LF) zeigen in den berechneten Werten mehrzeiliger Custom Properties (`--gradient-brand-*`) Unterschiede, die nicht sichtbar sind – vor dem Vergleich Zeilenenden angleichen.

Alte Hash-Dateien bleiben einen Release lang liegen (Policy Release-Vorbereitung), danach entfernen.

### C) Update kommt automatisch beim User an

Dank `skipWaiting()` + `clients.claim()` + `controllerchange`-Reload-Guard (siehe `docs/ARCHITECTURE.md` → „Service-Worker Caching-Strategie") braucht der User **keinen** manuellen Cache-Clear. Innerhalb von max. 5 Minuten (oder beim nächsten Tab-Fokus) installiert sich der neue SW, claimt die Page und reloadet einmal.

HTML wird vom SW grundsätzlich nicht mehr gecacht (`networkOnly`-Strategie) – Template-Änderungen sind also auch ohne Hash-Änderung sofort sichtbar, sobald der neue SW aktiv ist. Trotzdem die Version bumpen, damit der neue SW überhaupt erkannt wird und seinen Activate-Lifecycle durchläuft.

### Wann bumpen

- ✅ **Immer**: CSS-/JS-/Template-/Icon-/Manifest-Änderung
- ⚡ **Optional**: reine Backend-Änderungen ohne Frontend-Effekt

### Versionierung

Semantic Versioning:
- **Patch** (3.6.0 → 3.6.1): Bug-Fixes, kleine Änderungen
- **Minor** (3.6.1 → 3.7.0): Neue Features (abwärtskompatibel)
- **Major** (3.7.0 → 4.0.0): Breaking Changes

## 8. Entscheidungslog

Wenn von Grundsatz-Entscheidungen abgewichen wird, hier dokumentieren.

| Datum | Entscheidung | Begründung | Betroffene Bereiche |
|---|---|---|---|
| 2026-04-03 | BEM + Tokens, kein Tailwind | Maximale Kontrolle, kein Build-Step für CSS | gesamte UI (Phase 0a Redesign) |
| 2026-12-12 | Markierter Bereich zentral über `nav_area` (UX-1a) | Eine Zuordnung für Sidebar und Bottom-Nav, nach Nutzeraufgabe statt Blueprint (A-002) | `_sidebar.html`, `_bottom_nav.html`, `backend/services/navigation.py` |
| 2026-12-12 | Theme-Standard bleibt Hell, kein Systemmodus (bestehender Entscheid 05/2026 festgehalten) | Systemwechsel-Listener entfernt, weil Schalter und Darstellung auseinanderliefen (A-098) | `static/js/v2/theme.js` |
| 2026-12-16 | BillBro abrechnen steht im Tab BillBro des Events, die eigene Seite `/billbro/<id>/abrechnen` entfällt (leitet weiter). Abweichung vom Entscheid 13.12. «Assistent als eigene Seite» für BillBro; «Abrechnung korrigieren» bleibt eine eigene Seite | Nutzerentscheid nach dem Staging-Test: Tab und eigene Seite zeigten «Deine Angaben» und die Schritte doppelt; BillBro soll an einem Ort stattfinden | `events/detail.html`, `events/_billbro_wizard.html` (ersetzt `billbro_settle.html`), `backend/routes/billbro.py`, `components.css` (`.tabs--wizard`) |
| 2026-12-15 | UX-2 Nachbesserung: BillBro abrechnen in 5 Schritten (Deine Angaben → Anwesenheit → Rechnung → Prüfen → Abschluss), Abrechnung korrigieren in 3 Schritten (Ändern → Prüfen → Gespeichert), jeder Schritt mit benanntem Zurück, bisherige Angaben immer eingetragen. Die Pflichtbestätigung zu privaten Zahlungen in der Korrektur entfällt, ein Hinweissatz ersetzt sie. Grundsätze 19–21 entschieden (Card nur für eine Einheit mit Titel, Tab ohne Fläche, Tabellen auf dem Handy randlos, Seitenrand 16 px, Aufklapper als Gruppe); Ausrollen auf die Seiten in eigenem Paket | Staging-Feedback A1–A8 und Befunde B2–B4 der Prüfung vor dem Release; Nutzerentscheid an den Entwürfen 11–12 und auf der Musterseite | `billbro_settle.html`, `billbro_correction.html`, `events/detail.html`, `components.css` Abschnitt UX-2 Nachbesserung, `billbro-settle.js` |
| 2026-12-13 | Bausteine UX-2 Runde 2: Assistent als eigene Seite mit Schrittleiste (ein Schritt auf einmal, benannte Weiter-/Zurück-Knöpfe, auf dem Handy fixiert), Diagramme ohne Kuchen/Ring (Balken in HTML für Vergleiche und Anteile, Linie für Verläufe), Bewertung 1–5 ohne Vorauswahl, «Weitere Aktionen» zugeklappt, breite Tabellen seitlich wischbar und sortierbar mit schmalen stehenden Spalten, kein «Du»-Zeichen in Ranglisten, Geschichte aus den Zahlen unter Kennzahlen | Nutzerentscheid auf der Musterseite; Leitfrage: wo bin ich, was tun, wie weiter, wie zurück; BillBro-Organisation ohne langes Scrollen; sortieren auch nach Nebenwerten | `components.css` Abschnitt UX-2 Runde 2, `demo/design-system.html` Abschnitte 10–18, Token `--layout-bottom-nav-height` |
| 2026-12-13 | Bausteine UX-2: Hero als Karte (A), Listenzeile als Fläche mit Trennlinien (A), Kennzahl-Kacheln (A), Bestätigungsdialog auf dem Handy unten angedockt (B), Seitenwechsel Zurück/Weiter mit «Seite x von y» (A) | Nutzerentscheid auf der Musterseite nach Empfehlung; grosse Tippflächen, ruhige Listen, Daumenbereich | `components.css` Abschnitt UX-2, `demo/design-system.html` Abschnitte 5–9 |
| 2026-12-13 | Gemeinsame Bausteine UX-1b-3: Seitenkopf-Makro mit Aktion rechts (Computer) bzw. darunter (Handy), Tabs mit Icon über Text, Filterleiste kompakt, Fokus auf Fehlerzusammenfassung | Nutzerentscheid auf der Musterseite (je Baustein A/B); kompakte Filter sparen Höhe auf dem Handy | `partials/_page_header.html`, alle Seitenköpfe, `components.css` Abschnitt UX-1b-3, `app.js` |
| 2026-12-17 | Gestaltungsgrundsätze 19–21 auf die Seiten ausgerollt: Seitenrand Handy 16 px auf allen Seiten, alle Bereichs-Tabs ohne Fläche (`.tabs--flat`), Tabellen direkt auf der Seite randlos (`--bleed`), Eventdetail «Teilnehmende» als Aufklapper-Gruppe mit Personenzeilen statt Card mit Fliesstext, Erklärung «So setzt sich der Anteil zusammen» unter statt in der Card, Anzahl rechts statt in Klammern («Weitere Aktionen», «Mehr Fakten»), Vereinskorrektur-Formular ohne Card um die Tabelle. Diagramme, Filter und Konto/Merch-Cards bleiben bis zu ihren Bereichspaketen | Nutzerentscheid 17.12.2026 auf die Bestandsaufnahme («wie empfohlen»); Karten auf den echten Seiten sahen noch nicht wie die Musterseite aus | `layout.css`, `components.css` (UX-2 Nachbesserung), `events/detail.html`, `events/index.html`, `_billbro_correction_form.html`, Tab-Seiten (GGL, Buchhaltung, Profil, Merch), alle Seiten mit Tabellen |
| 2026-12-18 | UX-3: Dashboard als Startseite (Hero am Eventtag als gemeinsames Makro mit Events, «Zu erledigen» als Liste, «Zur Info» ohne Platzhalter), GGL mit sichtbarer Saisonwahl, Kacheln und Geschichte, Rangliste nach Musterseite 17, Verlauf ohne Card und Vollbild (Linie «Punkte im Verlauf», Balken «Ø daneben je Schätzung») | Nutzerentscheid 18.12.2026 auf Steckbriefe und Musterseite 22–24 («wie empfohlen») | `dashboard/index.html`, `ggl/index.html`, `events/_today_hero.html`, `ggl-season.js`, `table-sort.js`, `accordion.js`, `components.css` (Altklassen entfernt) |
| 2026-12-18 | UX-4: ein Verein-Hub (Admin-Bereich entfällt, `/admin/` leitet weiter), Mitgliederliste ohne Knöpfe pro Zeile, neue Seite Mitglied (Detail) bündelt Angaben, Zugang und Sicherheit, Drive und Weitere Aktionen; Kontoseiten als Statusgruppen, Google-Adresse als Tab im Profil, Meldungen sichtbar beim Knopf (A-119). Neu `.settings-nav__status` | Nutzerentscheid 18.12.2026 auf Steckbriefe und Musterseite 25–26 («wie empfohlen», V12 A) | `member/index.html`, `admin/members.html`, `admin/member_detail.html`, `member/profile.html`, `member/security.html`, `member/technical.html`, `docs/index.html`, `partials/_settings_nav.html`, `pwa.js`, `app.js`, `components.css` (Altklassen entfernt) |
| 2026-12-18 | UX-5: Buchhaltung mit vier Tabs (Buchen, Journal, Planen, Abschluss) statt neun, Kennzahlen und «Jetzt zu tun» im Tab Buchen, Budget als Vergleichstabelle mit Bearbeitungsmodus (behebt den Spaltenfehler auf dem Handy), Auswertung ohne Kuchen (Linie, Balken), Abschluss mit Schrittleiste und einer Hauptaktion je Rolle, Kontoauszug als Warteschlange, Kontenplan als eigene Seite, Formulare ohne Schritte, Beträge mit Tausendertrennzeichen. Neu `.data-table--compare`, `.flow__head`, `.note-list` | Nutzerentscheid 18.12.2026 auf Steckbriefe B1–B18 und Musterseite 27–29 («wie empfohlen», «so umsetzen») | `accounting/*.html`, `member/receipts.html`, `backend/routes/accounting.py` (nur Darstellung und Adressen), `accounting.js`, `components.css` (Altklassen entfernt) |
| _aktuell_ | _zukünftige Einträge hier_ | | |

## 9. Workflow für UI-Änderungen

```
1. docs/UI.md lesen (diese Datei)
2. Bei aktiver Initiative: deren Phasen-Doc lesen
3. Mit grep prüfen: existiert eine passende Klasse schon?
4. Bei Lücke: Decision Tree anwenden (Sektion 4)
5. Code schreiben (BEM, Tokens)
6. Cache-Buster: `python scripts/update_pwa_version.py <new-version>` + `python scripts/fingerprint_assets.py` (+ ggf. Hashes in den `_head_*.html`-Partials nachziehen)
7. Lokal testen: Mobile + Desktop, Dark + Light
8. Bei neuer Klasse: docs/UI.md Component Registry erweitern
9. Commit
```

## 10. Demo-Page

`/demo/design-system` (Blueprint `demo`, nur angemeldet, ändert keine Daten) ist die Musterseite der gemeinsamen Bausteine (UX-Konzept Abschnitt 8, Schicht 1). **Stand 13.12.2026 (entschieden):** Seitenkopf, Tabs auf dem Handy, Filterleiste (kompakt) und Fehlerzusammenfassung (UX-1b-3) sowie Hero, Listenzeile, Kennzahlen, Bestätigungsdialog und Seitenwechsel (UX-2) in allen Zuständen, so wie sie gelten. Neue Bausteine und Varianten kommen zuerst hierher, bevor sie auf Seiten eingesetzt werden.

`/demo/events-entwurf` zeigt die Entwürfe der Event-Seiten (UX-2), nur aus entschiedenen Bausteinen gebaut, bestätigt 13.12.2026. Gemeinsame Demo-Teile liegen in `templates/demo/_billbro_wizard.html` (Assistent) und `_demo_scripts.html` (Sortieren). Die Abschnitte 11–12 (BillBro abrechnen und Abrechnung korrigieren, neuer Ablauf; Macros in `_billbro_flow2.html`) sind am 15.12.2026 entschieden und umgesetzt; der Entwurf 11 zeigt den Ablauf noch als eigene Seite, in der App steht er seit 16.12.2026 im Tab BillBro. Die Abschnitte 25–26 (Mitgliederliste und Mitglied, Statusgruppen der Kontoseiten; `_ux4.html`) sind am 18.12.2026 entschieden und mit UX-4 umgesetzt. Die Abschnitte 19–21 der Musterseite (Grundsätze, `_grundsaetze.html`) sind entschieden und seit 17.12.2026 auf den Seiten ausgerollt; die Beispiele «Heute» zeigen dort den früheren Stand. Entwurfsseiten entfallen, sobald der Bereich umgesetzt ist.

## 11. Quellen / Historie

- Component Registry initial aus Phase-0a des Redesigns (siehe `docs/initiatives/_archive/2025_redesign/REDESIGN.md`).
- Cache-Buster-Workflow ursprünglich aus `UPDATE_CHECKLIST.md` (jetzt obsolet, Inhalt hier integriert).
- Token-System aus `static/css/v2/tokens.css` (Stand 2025-01-29).


### Bestehende Komponenten: BillBro-Korrektur (U2-17b1)

Korrektur vorbereiten ersetzt die alten Finalisierung-aufheben/Reset-Aktionen
im abgeschlossenen Event. Eigene Seite mit vorhandenen form-field/form-actions,
info-row und disclosure-Klassen: Grund und neue Werte, ausdrueckliche Vorschau,
separate Bestaetigung, Abbrechen und lesbarer Verlauf. Keine neue CSS-Klasse.
Gesamtbetrag/Zahlweg sind b1; Rechnung/Teilnahme/GGL folgen getrennt. Keine
Zahlung oder automatische Nachricht. PWA 3.16.37 / pwa.c4809d76.js.
Funktionale Templatepruefung ersetzt keine reale Geraete-/Darstellungsabnahme.

U2-17b2 ergaenzt Restaurantrechnung und lesbare GGL-Vorher-/Nachher-Werte
in derselben Korrekturseite/Verlauf. Eventrangliste zeigt gespeicherten Rang
statt Listenposition; keine neue CSS-Klasse. PWA 3.16.38 / pwa.34b2a6b8.js.

U2-17b3a ergaenzt vorhandene Ess-Typ-Selects je anwesender Person sowie alte/neue
Typen in Vorschau und Verlauf. Ungueltige Eingaben korrigierbar erhalten und
escapen; keine neue UI-Klasse. PWA 3.16.39 / pwa.7dd2c898.js.


U2-17b3b zeigt Anwesenheit getrennt von urspruenglicher Antwort und erlaubt
Anwesend/Abwesend sowie Ess-Typ in der Korrekturvorschau. Organisator-Check
verwendet vorhandene info-row/form/button-Klassen; RSVP-Selects behalten
Keine-Antwort-Zustand. Verlauf zeigt Anwesenheit/Antwort/Ess-Typ und GGL.
Keine neue CSS-Klasse. PWA 3.16.40 / pwa.3be7ee61.js; reale Darstellungsabnahme offen.


U2-17c0 ergaenzt im privaten Ausgangsfall native Checkbox und Klaerungsvermerk
mit vorhandenen form-field-Klassen. Vorschau und Verlauf unterscheiden die
Erklaerung von einem Banknachweis. Keine neue Klasse. PWA 3.16.41 /
pwa.a93228ba.js; funktionale Templates geprueft, reale Geraeteabnahme offen.
**Abgeloest 15.12.2026 (UX-2 Nachbesserung):** Checkbox und Klaerungsvermerk
entfallen; ein Hinweissatz erklaert den privaten Ausgleich (Abschnitt 5.14).


U2-17c1a verwendet fuer Vereinsentwuerfe dieselben Formularfelder als Partial,
info-row, disclosure und bestehende Buttons. Gespeicherte Entwuerfe zeigen
Anteile/Anwesenheit/Ess-Typ/GGL, Zahlungsstand, offenen Betrag und moeglichen
Rueckzahlungsbedarf; ausdruecklich noch keine wirksame Abrechnung. Veralteter
Ausgangsstand wird sichtbar. Keine neue CSS-Klasse. PWA 3.16.42 /
pwa.96f8a9f1.js; Browser/Geraete und Hell-/Dunkel-Abnahme weiterhin offen.


U2-17c1b1 ergaenzt die vorhandene Entwurfszeile um Bruttoeingang, tatsaechlichen
Rueckfluss und Nettoeingang; keine neue Klasse. PWA 3.16.43 / pwa.1286f295.js.
Finanzfreigabe/Bankabgleich folgt in c1b2, reale Darstellungsabnahme offen.


U2-17c1b2 ergaenzt Finanz-Pruefansicht, Rueckgabe mit Grund, Zahlungsuebersicht
und 6710-Abgleich im vorhandenen Bankformular. Gemeinsames Vorschau-Macro,
form-field, info-row, disclosure, card und btn; keine neue CSS-Klasse.
Persoenlicher Einstieg auch fuer nachtraeglich Abwesende mit eigenem Posten.
Banklinks nur bei Finanz-Leserecht. PWA 3.16.44 / pwa.e8bff355.js.
Funktionale Templates getestet; reale Geraete-/Hell-/Dunkel-Abnahme offen.

U3-01/B02 verwendet card, form, btn, page-back und form-field__error fuer
eigene private Erinnerungen auf Dashboard, Event und eigener Liste. Keine neue
CSS-Klasse. Ausblenden entfernt auch den Betrag aus der Dashboard-Kachel
Letzter Anteil; direkte Wiederaufnahme und eigene Liste bleiben erreichbar.
PWA 3.16.45 / pwa.9af46541.js. Funktionale Tests sind keine Geraeteabnahme.

**Entfernt am 18.12.2026 (Nutzerentscheid):** Die Oberflaeche der privaten
Betragserinnerungen gibt es nicht mehr, weder auf dem Dashboard (Abschnitt und
Zeile unter «Erkunden») noch als eigene Liste noch am Event. Die Templates
`member/private_reminders.html` und `member/_private_reminder.html` sind
geloescht; `/member/private-reminders` leitet aufs Dashboard weiter. Die Kachel
«Letzter Anteil» zeigt immer den Betrag, nie mehr «Betrag ausgeblendet». Der
Hinweis «Jetzt zu tun: zahlen» am Event erscheint nur noch fuer Vereinsanteile.
Keine CSS- oder JS-Aenderung, keine Klasse entfaellt. PWA 3.19.1 / pwa.251860aa.js.
