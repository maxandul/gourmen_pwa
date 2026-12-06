# UI – Designsystem & Component Registry

Verbindliche UI-Konventionen für Gourmen PWA. Vor jeder Template-, CSS- oder JS-Änderung **diese Datei lesen**.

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
| **Layout** | Mobile-first, Bottom-Nav (4 Bereiche) + Sidebar ab 1024px; **horizontales Dokument-Overflow**: `html { overflow-x: clip; }`, `main.main-content` und `.container` mit `min-width: 0`; volle verfügbare Breite, bei angemeldeter Nicht-Public-Shell ab 1024px um `--sidebar-width` reduziert. Anonyme/Public-Seiten ohne Sidebarabstand |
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
├── animations.css      → Animations / Transitions
├── responsive.css      → Media-Query-Anpassungen
├── mobile-touch.css    → Touch-spezifisches
├── notifications.css   → Toast/Notification-Styles
├── pwa.css             → PWA-spezifisch (Install-Prompt, Update-Banner)
└── (Legacy: components.css, layout.css, core.css, features.css)
```

Bundle-Datei `main-v2.css` wird via Asset-Manifest mit Hash-Suffix ausgeliefert (`main-v2.<hash>.css`).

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
| `.alert` | `--success`, `--warning`, `--error`, `--info` | Inline-Hinweis (im Content), auch Technikstatus als Liveregion; Sichtbarkeit über hidden, je Statusbereich nur aktueller Erfolgstimer. Nicht für Flask-Flash (siehe `.flash-message`) |
| `.flash-message` | `__body`, `__icon`, `__text`; Kategorien `flash-success` / `flash-error`/`flash-danger` / `flash-warning` / `flash-info` | Server-Hinweise nach Redirect; Lucide wie Toast; native Schliessenbuttons entfernen nur eigene Meldung sofort. Fehler/Warnungen bleiben lesbar, Info/Erfolg 5 s + 300 ms. Partial `templates/partials/_flash_messages.html` |
| `.empty-state` | `--filtered` | Leerstand-Anzeige in Listen, mit `__icon`, `__message` |

### 5.2 Layout / Navigation

| Klasse | Modifikatoren | Zweck |
|---|---|---|
| `.container` | – | Page-Container mit Max-Width |
| `.page-header` | – | Seitentitel-Bereich (nur `h1`) |
| `.page-back` | – | „Zurück"-Link mit chevron-left |
| `.bottom-nav` | – | Bottom-Navigation Mobile |
| `.sidebar` | – | Desktop-Sidebar ab 1024px |
| *(Body)* | `data-layout="public"` | Nur wenn `request.endpoint.startswith('public.')`: App-Navigation nicht im Markup; Main-Content volle Breite (kein Sidebar-`margin-left`), reduziertes unteres Padding ohne Bottom-Nav. |
| `.user-bar` | `public-topnav` (zusammen auf `public.*`: `class="user-bar public-topnav"`) | Top-Bar mit Theme-Toggle und User-Menue (Hide-on-Scroll Mobile/Tablet). Public zusätzlich: Pills mittig, Hamburger + Drawer klein Viewport; bei Login: Dropdown zuerst **Zur App**, dann Profil/Sicherheit/**Einstellungen** (`member.technical`). |
| `.public-topnav__brand` | – | Cluster links: Logo + Hamburger-Button (`public-topnav__menu-btn`). |
| `.public-topnav__nav--desktop` | – | Zentrierte Pill-Navigation nur ab 1024px (kein horizontales Scrollen). |
| `.public-drawer` | mit `__panel`, `__header`, `__title`, `__close`, `__nav`, `__list`, `__link`; Schliessen-Controls mit `data-drawer-close` | Modal-Dialog-Drawer unter 1024px; JS: `static/js/v2/public-drawer.js`. Beim Desktopwechsel per MatchMedia tatsächlich schliessen, Expandedzustand abgleichen und sichtbaren aktiven/ersten Desktoplink fokussieren; geschlossener Resize ohne Fokusübernahme, kein automatisches Wiederöffnen. |
| (Data-Table Scroll-Hinweis) | `.data-table-scroll-outer` / `.data-table-scroll-inner` | JS: `static/js/v2/restaurants-table-scroll.js` — rechter Edge-Fade; `gourmenInitDataTableScroll` / `gourmenTeardownDataTableScroll` (Alias: `gourmenInitRestaurantsTableScroll` fuer AJAX auf `/restaurants`). GGL: Breite der # Spalte messen, `--ggl-rank-col-outer` fuer zweite Sticky-Spalte. |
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
| `.data-table-scroll-outer` | `--fade-right` | Huellte um scrollbare `data-table-wrap` (Hitlist, `events.index` Kommend/Archiv, `ggl.index` Tabelle). Edge-Fade in `public.css` + `components.css`. |
| `.data-table-scroll-inner` | – | Scrollport (`table-responsive data-table-wrap`). |
| `.events-index-table` | – | Events-Index Tabellen: erste Spalte ("Event": Typ-Icon + Datum + Chevron) sticky und klickbar zum Event-Detail (`__event-link`); Restaurant-Spalte verlinkt auf `event.place_website` falls vorhanden (`__restaurant-link`); Spalten-Constraints `__col-restaurant`/`__col-status`/`__col-organisator`; `components.css`. |
| `.events-today-hero` | `--stacked` (zweiter+ Hero, falls mehrere Events am selben Tag); `__title`, `__title-icon`, `__title-date`, `__actions` | Hero im Tab "Heutiges Event" (`events.index?tab=heute`): nutzt `.dashboard-intent` als Container + `.dashboard-info-grid` mit den Kacheln Teilnahme/Restaurant/(optional) Notizen + Schnellzugriff-Buttons (BillBro / Bewerten) ueber `.page-actions` (Mobile column, Desktop row). Tab + Default-Auswahl wird in `events.index` serverseitig gesetzt, wenn `today_events` existieren. |
| `.landing-hitlist-cta` | – | Zentrierter CTA unter der Top-5-Tabelle auf der Landing (`public.landing`) und auf `public.about` (Link zur Hitlist). |
| `.landing-section-title--page` | – | Pagetitle (`h1.landing-section-title`) auf `public.restaurants` und `public.about`. |
| `.landing-stat-strip` | – | KPI-Card auf `public.landing`: Kennzahl-Kacheln (`metrics-spotlight__hero`). Mobile/Tablet: Mitglieder + Restaurant-Count oben (2 Spalten), «nächstes Essen» darunter volle Breite; ab 769px drei Spalten in einer Zeile. |
| `.landing-instagram` | mit `landing-instagram__grid`, `landing-instagram__embed` | Instagram-Sektion auf `public.landing` (zwischen KPI und Hitlist): zwei offizielle Embeds (`blockquote.instagram-media` + `embed.js` nur auf der Landing). Fallback-Link im Blockquote für No-JS. |
| `.public-about` | – | Zusaetzlicher Wrapper auf `public.about` (mit `landing`): Typo/Abstaende fuer Fliesstext und Listen in `.card__body`. |
| `#top-notifications` | – | Am Anfang von `main.main-content`; **nicht** `position: fixed` — dort erscheinen nur **temporäre** PWA-Alerts aus `static/js/pwa.js` (Installieren im Browser / Push in **Standalone**). |
| `.app-shell-banner__settings-hint`, `.app-shell-banner__settings-link` | – | Fusstext in PWA-Alerts mit Verweis auf **Einstellungen → Technik** (`member.technical`). |
| `.app-shell-install-banner__steps` | mit `__body` (`.stack-vertical`), `__actions` | Struktur für Install-/Push-Alerts in `pwa.js`. |
| `.user-menu` | – | mit `__summary`, `__panel`, `__list`, `__link`, `__link--danger`, `__sep`, `__badge` |
| `.settings-nav` | – | mit `__section`, `__section-title`, `__list`, `__row`, `__icon`, `__meta`, `__label`, `__description`, `__badge`, `__chevron` |

### 5.3 Card-Familie

| Klasse | Modifikatoren | Zweck |
|---|---|---|
| `.card` | `--collapsible`, `--filter` | Generischer Container für zusammenhängende Blöcke |
| `.card__header` | – | Card-Kopfzeile |
| `.card__body` | – | Card-Inhalt |
| `.card__footer` | – | Card-Aktionen unten |
| `.card__title` | – | Titel im Header |
| `.card__actions` | `--split-toggle` | Aktion-Container |
| `.card__actions-chips` | – | Chips neben Toggle |
| `.card__collapsible-content` | – | Inhalt einer collapsiblen Card |
| `.card__toggle` | – | Toggle-Button für collapsible |
| `.card-section` | `--accent` | Sektion innerhalb einer Card |
| `.card-section__header` / `__title` / `__body` | – | Card-Section-Aufbau |

**Regel**: Cards für **Objekte / zusammenhängende Blöcke**. Nicht für jede Info-Liste.

### 5.4 Daten-Anzeige

| Klasse | Modifikatoren | Zweck |
|---|---|---|
| `.info-row` | – | Label/Value-Paar mit `__label`, `__value` |
| `.data-table-wrap` | – | Wrapper um Tabellen (Scroll-Container) |
| `.landing-pagination` / `.landing-pagination__status` | – | Bestehende gemeinsame Seitennavigation für öffentliche Listen, Event-Archiv und Legacy-Bestellkarten und Buchhaltungslisten (25/Page); Flex/Umbruch/Abstand und Status im V2-Komponentenbundle (A-122). |
| `.data-table` | `--sticky-first` | Standard-Tabelle (BEM-aligned); `--sticky-first`: erste Spalte horizontal sticky (Buchhaltung Journal/Budget/Statistik) |
| `.data-table__group-row` | – | Gruppen-Zwischenzeile (`<tr>` mit `<th colspan>`), z. B. Budget nach Kontengruppe |
| `.admin-members-table` | `__row--inactive`, `__col-email`, `__col-adresse`, `__col-kleider`, `__col-fuehrerschein`, `__col-status`, `__status-chips`, `__actions`, `__actions-inner` | Admin Mitgliederliste (`admin/members.html`): alle Mitgliedsfelder als Spalten; `data-table-scroll-*`; erste Spalte (Rufname) sticky; inaktive Zeilen gedimmt |
| `.page-content--admin-members-table` | – | Modifier: `min-width: 0` auf Flex-Spalte + Scroll-Hülle, damit horizontale Tabelle nicht die Seitenbreite aufbläht |
| `.page-content--merch-hub` | – | Merch-Admin Hub: `min-width: 0`; gemeinsamer `.tabs__content`-Panel unter Haupt-Tabs; Scroll-Hüllen/`overscroll-behavior-x` für Statistik-Tabellen; erste Toolbar-`.form-actions` ohne Oberstrich |
| `.merch-hub-entity-row` | – | Zeilen-Wrapper Lieferanten/Sortiment im Hub: unterdrückt `border-top` auf verschachtelten `.form-actions` (keine Strich-Trennung vor Bearbeiten/Archiv) |
| `.page-content--merch-shop-round` / `.merch-round-shop-variant-stack` / `.merch-round-shop-config` | – | Rundenshop (`round_shop`): **Konfigurator** pro Artikel (Dropdown «Ausführung» wenn mehrere `MerchRoundItem`, sonst verborgenes `round_item_id`); Styling für Warenkorb-Zeilenformular und Read-only-Liste |
| `.merch-round-shop-cart-form`, `.merch-round-shop-cart-form__actions`, `.merch-round-shop-readonly-list`, `.merch-round-shop-readonly-list__*` | – | Rundenshop: keine Standard-`.form-actions`-Trennlinie an «Übernehmen»; Read-only Liste für geschlossene Runden |
| `.events-index-table__event-link` | mit `__event-icon`, `__event-date`, `__event-chev` | Erste Spalte ("Event") in `events.index` Kommend/Archiv: Typ-Icon + Datum + Chevron als ein klickbares Element zum Event-Detail; nowrap, sticky-Spalte schrumpft auf Inhalt |
| `.events-index-table__restaurant-link` | mit `__restaurant-name`, `__restaurant-icon` | Restaurant-Spalte in `events.index`: optionaler externer Link auf `event.place_website` (`target="_blank"` + Lucide `external-link`); Name mit Ellipsis bei `--col-restaurant` Max-Width |
| `.events-index-table__col-restaurant` / `__col-status` / `__col-organisator` | – | Spalten-Constraints fuer `events-index-table`: Restaurant/Organisator gedeckelt mit Ellipsis (sinnvolles Maximum), Status (Teilnahme/Bewertung) `width: 1%` + `nowrap` |
| `.stat-tiles` | `--metrics-follow` | Container für Stat-Tiles |
| `.stat-tile` | – | Einzelne Kennzahl-Kachel |
| `.metrics-spotlight` | – | Hero-Kennzahlen mit `__context`, `__hero`, `__metric*` |
| `.metrics-insight-panel` | – | Panel mit `__section`, `__heading`, `__list`, `__item`, `__value` |

**Regel**: Volle `data-table`-Listen direkt im Tab/Panel, **nicht** zusätzlich in eine Card packen.

### 5.5 Hub-Pattern (Übersichtsseiten)

| Klasse | Modifikatoren | Zweck |
|---|---|---|
| `.hub-grid` | – | Auto-Fit-Grid für Hub-Seiten (Member, Settings); Admin-Übersicht nutzt `admin-hub` |
| `.admin-hub`, `.admin-hub__hero`, `.admin-hub__metrics`, `.admin-hub__cta` | – | Wird in Merch-Cockpit und verwandten Admin-Seiten fuer **Hinweise** (`admin-hub__hint`) genutzt; es gibt keine separate Admin-**Uebersichts**-Seite mehr (`GET /admin` leitet zum Verein-Hub um). |
| `.hub-card` | `--featured` | Kachel auf Hub-Grid (kombiniert mit `.card`) |

### 5.6 Forms

| Klasse | Modifikatoren | Zweck |
|---|---|---|
| `.form` | – | Formular-Container |
| `.form-field` | – | Form-Feld (Label + Input + Error) |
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
| `partials/_form_macros.html` | `required_mark(field)`, `field_errors(field)` | Wiederverwendbare Jinja-Makros für Pflicht-Stern (über `field.flags.required`) und erste Validierungsmeldung |

### 5.7 Tabs / Disclosure

| Klasse | Modifikatoren | Zweck |
|---|---|---|
| `.tabs` | `--panel` | Tab-Container (mit `--panel` für Bereichs-Tabs wie Events/GGL) |
| `.tabs__nav` / `.tabs__tab` | – | Tab-Navigation |
| `.disclosure` | – | Aufklappbares Element (für Tool-Strip) |

Lokale Tabwidgets können abhängige Nachbarlinks/GET-Filter mit
`data-tab-context-for="<Widget-ID>"` an die tatsächliche Auswahl binden. Nur
explizite gleichursprüngliche Links/GET-Hiddenfelder; keine POST-Identitäten oder
festen Filter einzelner Panels. Serverleisten bleiben nativ.

Chart-Vollbild (Events/GGL/aktive Buchhaltung, A-016) nutzt natives `<dialog>` mit
bestehendem `.modal` und showModal/cancel/close, initialem Schliessenbutton und
Fokusrückgabe. Chartnode/Platzhalter, Scroll und konkretes Resize-Ziel erhalten;
ohne API nur Inlinechart. Keine eigene Tab-Falle zusätzlich zur nativen Modalität.
Der gemeinsame dialog.modal-Reset übernimmt den bestehenden Vollbildrahmen.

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
- Wenn ein Modal/Drawer offen ist (`[role="dialog"][aria-modal]`, `dialog[open]`, `details.user-menu[open]`, `body[data-sidebar-open]`), pausiert die Hide-Logik – sonst springt der Header beim Bedienen.
- `prefers-reduced-motion: reduce` deaktiviert die Slide-Animation, der Toggle bleibt aber funktional.

**Erweiterung**: native offene `dialog` werden direkt erkannt; eigene Rollen-Dialoge müssen das `aria-modal="true"`-Pattern nutzen oder zusätzliche Selektoren in `topbar-scroll.js#isModalOpen()` ergänzen.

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
- Gemeinsamer Controller `static/js/v2/disclosures.js`: `details[data-disclosure-key]`
  nutzt bestehende Keys/1-0-Werte, Standard aus dem ursprünglichen `open`-Markup.
  `data-disclosure-close` nur auf GET-Filterform und gewählten Reset-/Aktionslinks.
  POST-Formulare, modifizierte/abgebrochene Klicks und neue Fenster nicht schliessen.
- Native Summary-/Tastaturbedienung erhalten, keine zusätzlichen ARIA-Rollen.
  Storagefehler blockieren nichts. `GourmenDisclosures.init(root)` nach AJAX-Mount
  wiederholbar; verschachtelte Instanzen bleiben unabhängig. Keine neue CSS-Klasse.
  Nicht markierte Details (z.B. Event-Top/Flop) bleiben ohne eigene Speicherung.

### 5.9 Bereichs-spezifische Komponenten

#### Dashboard

| Klasse | Zweck |
|---|---|
| `.dashboard-intent` | Container mit `__heading`, `__grid` |
| `.dashboard-intent__heading` | Kleine Grossbuchstaben-Zeile; Modifier `--section-gap` erhoeht `margin-top` (weil die Basis `margin`-Shorthand sonst Utilities wie `mt-*` ueberschreibt) |
| `.dashboard-intent-tile` | Kachel mit `__icon`, `__body`, `__title`, `__meta`, `__chev`, `--static` |
| `.dashboard-info-grid` | 2-Spalten-Raster fuer Event-Uebersichts-Kacheln (`--full` = eine Zeile volle Breite) |
| `.dashboard-info-tile` | Kachel mit `__content`, `__label`, `__value`, `__line`, `__line--multiline`; Modifier `--static`, `--full` (volle Rasterbreite unter `dashboard-info-grid`) |
| `.dashboard-trip-hero` | Hero-Card fuer zeitlich begrenzte Sondereinsaetze (z.B. Vereinsreisen). Markup: `__link`, `__logo`, `__body`, `__eyebrow`, `__title`, `__meta`, `__countdown`, `__dot`, `__cta`, `__cta-label`, `__chev`. **Server-side abgeschaltet** nach Cutoff – nicht via CSS verstecken. |

#### Events / Ratings

| Klasse | Zweck |
|---|---|
| `.events-participants-table` | Teilnehmer-Tabelle mit `__col-member`, `__col-status`, `__row--current` |
| `.events-ratings-others-table` | Andere-User-Ratings mit `__col-member`, `__col-score`, `__col-highlight`, `__highlight-text`, `__dash`, `__row--current` |
| `.event-ratings-all` | Container für alle Ratings + `__heading` |
| `.event-ratings-toolbar` | mit `__hint`, `__actions` |
| `.events-stats-restaurant-block` | Stats-Block mit `__heading`, `__caption` |
| `.events-stats-restaurant-ratings-table` | Restaurant-Ratings-Tabelle |
| `.events-stats-sort-btn` | Sort-Button mit `--active` |
| `.events-stats-inline-rating` | Inline-Rating-Anzeige |
| `.events-cleanup-hint` | Cleanup-Hinweis |

#### GGL

| Klasse | Zweck |
|---|---|
| `.ggl-ranking-table` | GGL-Rangliste: # Spalte inhaltsbreit (`width:1%`, `nowrap`); `--ggl-rank-col-outer` (Fallback `3ch`) setzt JS nach Messung der Rang-Zellen; zweite Spalte `left: calc(var(...) - 1px)` + `padding-left` +1px gegen durchscheinende Luecke; Trennlinie `#` / Member: `border-right` auf Rang. |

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
| `.cleanup-step-nav` | Schritt-Navigation mit `__counter`, `__actions` |
| `.cleanup-undo-form` | Undo-Form |

#### Errors / PWA

| Klasse | Zweck |
|---|---|
| `.error-page` | HTTP-Fehlerseite mit `__code`, `__actions` |
| `.offline-shell` | PWA-Offline-Shell mit `__inner`, `__lead`; manueller Reload des aktuellen Ziels, Browser-Netzwerkstatus ohne App-/Syncbehauptung. Keine automatische Navigation oder Frist (A-107). |

#### Dokumente / Drive (Phase 03 / Phase 09 Browser)

| Klasse | Modifikatoren | Zweck |
|---|---|---|
| `.docs-browser` | mit `__toolbar-card`, `__toolbar-layout`, `__search-form`, `__query-row`, `__upload-slot`, `__section`, `__tile-grid`, `__search-list`, `__breadcrumb` | Drive-Browser-Shell (`docs/index.html`, `docs/folder.html`): Suche, Hochladen, Unterordner-Kacheln, Dateiliste, Suchtreffer. |
| `.docs-folder-head` | mit `__actions` | Ordner-Kopfzeile mit «In Drive öffnen» und Hochladen (`folder.html`). |
| `.docs-folder-tile` | `docs-folder-tile--archive` | Kachel-Link fuer Unterordner im Tile-Grid. |
| `.docs-file-row` | mit `__main`, `__title`, `__icon`, `__meta`, `__kebab`, `__kebab-panel`, `__kebab-link`, `__kebab-btn` | Dateizeile mit Kebab-Aktionen (Öffnen, Download, Rename, Move, Archiv/Restore, Details). |
| `.docs-folder-picker` | mit `__shell`, `__tree`, `__row`, `__row--selected`, `__toggle`, `__choose`, `__children` (DOM via JS) | Modal «Ordner wählen» fuer Upload/Verschieben/Wiederherstellen (`_folder_picker_modal.html` + `docs-folder-picker.js`). Native Disclosure-/Auswahlbuttons, __children mit tokenbasiertem margin-inline-start; keine ARIA-Tree-Tastaturrolle. |
| `.docs-upload-modal__folder-row` | mit `__folder-label` | Zielordner-Zeile im Upload-Modal (Picker-Trigger). |
| `.docs-detail` | mit `__meta`, `__meta-grid`, `__actions`, `__history` | Dokument-Detail (`docs/detail.html`): Metadaten, sekundaere Aktionen/Audit-Historie. |
| `.docs-upload-modal` | mit `__dropzone`, `__dropzone--active`, `__hint`; `dialog` viewport-zentriert (`inset:0`, `margin:auto`) | Upload-Modal mit Drag-and-Drop-Zone und Datei-Picker. |
| `.docs-action-modal` | –; `dialog` wie Upload-Modal zentriert | Sekundaere Modals fuer Rename/Move/Hard-Delete (eigenstaendige `<dialog>` pro Aktion). |
| `.admin-hub__drive-resync` | mit `__drive-resync-head`, `__drive-resync-title`, `__drive-resync-lede` | **Entfernt (2026-05):** frueher Re-Sync-Karte auf der Admin-Uebersicht. CSS-Klassen duerfen noch in aelterem CSS vorkommen; keine aktive Verwendung. |
| `.profile-google-section` | mit `__status-row`, `__status`, `__status--verified`, `__status--pending` | Karte im Member-Profil fuer die Google-Login-Adresse + Verifikations-Status. Eigene Form, separater POST. |
| `.calendar-subscribe-card` | – | iCal-Abo; nutzt äussere `.card` |
| `.calendar-subscribe__url-row` | mit `__url-input`, `__copy-btn` | HTTPS-Feed-URL + Kopieren |
| `.calendar-subscribe__howto` | wie andere `disclosure` auf der Seite: Summary mit `chevron-down`, Inhalt in `disclosure__content` | Accordion «Wie binde ich den Kalender ein?» |
| `.calendar-subscribe__platform` | mit `__platform-title`, `__steps` | Plattform-Block (Apple / Google / Outlook) |
| `.calendar-subscribe__hint` | – | Hinweis Polling/Push |
| `.calendar-subscribe__actions` | – | Sekundäraktionen (Link neu / Abo aus); oben per Rand abgesetzt, unter 480px gestapelt |
| `.calendar-subscribe-dialog` | mit `__panel`, `__title` | Bestätigungs-`<dialog>` für Link neu / Abo aus |

#### Buchhaltung (Phase 04)

| Klasse | Modifikatoren | Zweck |
|---|---|---|
| `.budget-meter` | mit `__header`, `__label`, `__value`, `__track`, `__fill`, `__fill--over` | Fortschrittsbalken Budget-Auslastung pro Kontengruppe (`accounting/stats.html`). Füllgrad via Custom Property `--budget-meter-fill` (inline, da dynamischer Wert); `--over` bei >100%. Erstes Progressbar-Pattern im System. |
| `.accounting-budget-table` | – | Budget/Kontenplan/Statistik und Importhistorie: erste Spalte `max-width` + Textumbruch, übrige Spalten `nowrap` + horizontaler Scroll |
| `.accounting-receipt-capture` | `__actions`, `__preview`, `__preview-img` | Beleg-Upload: getrennte Buttons «Foto aufnehmen» / «Datei wählen» + Bildvorschau |
| `.accounting-receipt-upload__picker-panel` | – | Scrollbare Hülle für optionale Event/Kategorie-Selects (max-height, Touch-Scroll) |
| `.accounting-year-create` | – | Admin-Block «Geschäftsjahr eröffnen» unter dem Filter-Disclosure |
| `.accounting-index-actions` | `__action` | Aktionen-Block im Geschäftsjahr-Tool-Strip (`accounting/index.html`), analog `.events-index-capture`: `section-subtitle` + `tool-strip__actions`; Klick auf `__action` klappt Disclosure ein |
| `.accounting-stats-block` | `__heading` | Statistik-Sektion mit Heading + Tabelle direkt im Flow (kein Card), analog `.events-stats-restaurant-block` |
| `.accounting-chart` | `__scroll`, `__container`, `__pie-wrap`, `--pie`, `--fullscreen` | Chart-Hülle Buchhaltungs-Statistik, analog `.events-stats-chart`; `--fullscreen` im Vollbild-Modal |
| `.accounting-chart-expand-btn` | – | Vollbild-Button im `card__actions` der Chart-Cards (`data-chart-target`, `data-chart-canvas-id`) |
| `.accounting-chart-modal__container` / `__body` | – | Grössen-Constraints des Chart-Vollbild-`.modal` |
| `.accounting-tab-actions` | – | Aktions-Leiste zwischen Filter-Card und Tabelle/Liste innerhalb eines Tabs (z. B. «Buchung erfassen» im Journal-Tab, «Beleg einreichen» im Belege-Tab, «Beleg erfassen» im Buchungsdetail) |
| `.data-table__link` | mit `__link-label`, `__chev` | Klickbare erste Zelle in `.data-table` (Datum/Beleg): Label + `chevron-right` als ein Link (nowrap), generisches Pendant zu `.events-index-table__event-link` |
| `.data-table__link--wrap` | – | Umbruchfähiger Link in begrenzter Dateizelle der Importhistorie; vollständiger Name, Chevron und Fokus erhalten. Importhistorie nutzt accounting-budget-table ohne Sticky, damit alle Spalten horizontal erreichbar bleiben (A-123). |
| `.data-table__sub` | – | Sekundäre, gedämpfte Zusatzzeile in einer Tabellenzelle (z. B. langer Drive-Dateiname unter dem Beleg-Anzeigenamen); `--text-xs`, umbruchfähig |
| `.form-row--inline-submit` | – | Feld + Text-Submit-Button in einer Zeile (Budget «Speichern», Beleg «Verknüpfen»); anders als `--inline-remove` behält der Button seine Textbreite |

### 5.10 Deprecated / Legacy

Folgende Klassen existieren historisch und sollen **nicht in neuen Komponenten** verwendet werden. Bei Refactoring wenn möglich entfernen:

- `.dashboard-next-event*`, `card--dash-tile*`, `.dashboard-card-link`
- `.dashboard-hygiene-rows`, `.dashboard-row-link` (+ `--block-start`)
- `.context-actions` (mit `__title`, `__buttons`) – Sonderfall

Komponenten ohne Verwendung in Templates können ohne Diskussion gelöscht werden – aber **erst** mit `grep` verifizieren.

### Bestehende Komponenten: MFA-Reset-Bestätigung (U1k)

`auth/reset_2fa.html` verwendet Container, Page-Header, Card, Form-Field,
Form-Actions und vorhandene Danger-/Outline-Buttons. Native Checkbox mit
zugeordnetem Label, explizite Folgenbeschreibung und Abbrechen-Link;
keine neuen Klassen, Styles oder Icons. PWA-Version lokal auf 3.16.3 erhöht.

### Bestehende Komponenten: offene Drive-Aufgaben (U1s)

Auf dem lokalen Auditbranch ist `admin/index.html` weiterhin die aktive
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

### Standard: ein gemeinsamer Offline-Build

```bash
python scripts/build_assets.py --version <MAJOR.MINOR.PATCH>
```

Bei UI-/Auslieferungsänderungen eine explizite neue Version angeben. Ohne
Versionsänderung: `python scripts/build_assets.py`. Der Befehl baut CSS, erzeugt
kanonische Fingerprints in Abhängigkeitsreihenfolge, gleicht konkrete HTML-/JS-/SW-/
Webmanifest-Verweise mit dem Manifest ab und führt die Assetprüfung aus.
Zuerst temporärer Baum nur mit static/Templates; bei Validierungsfehler wird
nichts übernommen. Kopierfehler bei der anschliessenden Übernahme können einen
Teilstand hinterlassen; erneuter Build ist vorgesehen, kein atomarer Deploy.
Kein Appstart, Pruning, Logo-/Sprite-Rebuild, Commit/Push oder Deploy enthalten.
Dynamische Referenzen und neue CSS-Bundle-Abhängigkeiten benötigen eigene
Erweiterung/Renderprüfung. Die folgenden Einzelwerkzeuge bleiben für Diagnose
verfügbar; manuelle Referenzpflege ist beim Standardweg nicht mehr erforderlich.

### A) PWA-Version bumpen (Einzelwerkzeug)

Single Source of Truth: `const VERSION` in `static/sw.js` und `const PWA_VERSION` in `static/js/pwa.js`. Beide werden vom Helper-Skript synchron gehoben:

```bash
python scripts/update_pwa_version.py 3.6.1
```

Das Skript aktualisiert:

- `static/sw.js`: `const VERSION = '...'` (daraus leiten sich `CACHE_NAME` / `STATIC_CACHE`; dynamische Caches entfallen seit U1z ab)
- `static/js/pwa.js`: `const PWA_VERSION = '...'`
- `templates/base.html` und `templates/events/hamburg2026.html`: alle `?v=...` Querystrings

### B) CSS bei Quelländerungen zuerst bauen

```bash
python scripts/build_css.py
```

Nur bei Änderungen an den V2-CSS-Quellen erforderlich. Der Builder hält die
Kaskadenreihenfolge fest und schreibt Bundle, Hashkopie und Manifestzuordnung.
Allgemeines Fingerprinting ersetzt diesen Build nicht.

### C) Asset-Fingerprints regenerieren

```bash
python scripts/fingerprint_assets.py
```

Für CSS/JS/HTML/SVG normalisiert der Fingerprinter nur CRLF-Paare zu LF.
Hash und Kopie verwenden denselben Byteinhalt; Quellen bleiben unverändert,
Binärdateien bytegetreu. Ein erneuter LF-/CRLF-Lauf erzeugt dieselben Hashnamen.
BOM, einzelnes CR, Whitespace und Schlussnewline werden nicht verändert. Fremde
Builder-Einträge/alte Hashdateien bleiben erhalten; ungültiges Manifest wird vor
Kopieschreiben abgewiesen. Prüfer erlaubt eine CRLF-Quelle zur kanonischen LF-Kopie,
aber keine CRLF-Zielkopie mit lediglich passend umbenanntem Hash. Generierte
Builderoutputs (z.B. CSS-Bundle) weiter mit ihrem zuständigen Builder erzeugen.

Das aktualisiert `static/asset-manifest.json` und schreibt die gehashten Kopien (z. B. `pwa.<hash>.js`). **Wichtig**: Wenn ein Hash sich ändert, muss er manuell in den Templates nachgezogen werden, die ihn referenzieren – aktuell:

- `templates/partials/_head_stylesheets.html` (CSS)
- `templates/partials/_head_deferred_scripts.html` (`pwa.js`)
- `static/sw.js` (`STATIC_ASSETS` und der Pfad zur `offline.<hash>.html` in `networkOnly`)
- `templates/offline.html`, `static/offline.html`

### D) Offline-Konsistenz prüfen

```bash
python scripts/check_assets.py
```

Read-only, ohne Appstart/Netz/DB. Exit 1 mit Dateibezug bei fehlenden Dateien,
abweichenden Hashbytes/Quellkopien, veraltetem CSS-Bundle, PWA-Versionsabweichung
oder falschen konkreten Template-/SW-/Webmanifest-Verweisen. Keine automatische
Reparatur, keine Zeilenenden-Ausnahme. Unter anderem base.html UND Standalone-
Hamburg-versionierte URLs und CSS-/PWA-Head sowie Kern-Precache prüfen. Dynamische
Jinja-/JS-Referenzen weiterhin durch Render-/Browserprüfungen abdecken. Textdateien
nicht blind neu fingerprinten: Plattformzeilenenden vorher prüfen.

### E) Update kommt automatisch beim User an

`skipWaiting()` + `clients.claim()` aktivieren den neuen Worker weiterhin ohne Cache-Clear. Updatechecks laufen alle fünf Minuten und beim Tab-Fokus, ohne feste Zeitgarantie bei inaktiven/offline Tabs. Der gemeinsame Reloadguard lädt nur Seiten ohne Formular/Editor/Bearbeitung automatisch einmal neu. Sonst erscheint ein dauerhafter status-Hinweis mit bestehendem alert/btn-Design und «Jetzt neu laden»; keine Fokusübernahme oder Frist. Expliziter Reload fragt bei Formular-/bearbeiteter Seite nativ nach, Abbruch erhält Eingaben. input/change/submit merkt nur Aktivität im Tab, keine Werte/Dateien. Keine neue Klasse (A-103).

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

Die `/demo/design-system`-Route zeigt visuell alle Komponenten. Aktuell Stand prüfen ob noch funktional und gepflegt.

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

U3-02 uebernimmt in der vorhandenen Dashboard-GGL-Kachel den berechneten
Saisonrang inklusive Gleichstaenden. Keine neue Klasse oder Layoutaenderung.
PWA 3.16.46 / pwa.ce37939a.js; funktionaler Template-Nachweis, keine Geraeteabnahme.

U3-03a richtet vorhandene Bewertungsformulare/-aktionen an vergangenem Anlass
und tatsaechlicher Anwesenheit aus. Der Hinweis im Eventdetail beschreibt das
Schreibrecht; interne Leserechte bleiben getrennt. Keine neue Klasse/Komponente.
PWA 3.16.47 / pwa.f93e023d.js; funktionale Templates, keine Geraeteabnahme.

U3-03b verwendet `_rating_fields.html` fuer Neu/Bearbeiten/Bereinigung: bestehende
form-row/form-field/form-field__error, select und textarea. Gebundene Werte,
aria-invalid/aria-describedby, autofocus am ersten Fehler; keine neue Klasse.
Events bleiben auch auf direkt gerenderten Bewertungsfehlerseiten in Sidebar
und Bottom-Nav aktiv. PWA 3.16.48 / pwa.dd8a7a0b.js. Browser/Geraete weiterhin offen.

U3-03d1 zeigt fehlende Kategorien in bisherigen Eventlesern als Nicht bewertet
bzw. Noch nicht bewertet. Statistik-JS formatiert NULL nicht als 0.00 und sortiert
fehlende Kategorien in beiden Richtungen zuletzt. Keine neue Klasse/Komponente.
PWA 3.16.49 / pwa.16f3641b.js. Optionale Eingabe und Anzahlen folgen d2.

U3-03d2 erweitert das bestehende Bewertungsfeldmakro um optionale Beschriftung
und dauerhafte Nicht-bewertet-Auswahl (auch beim Bearbeiten vorhandener Werte).
Kategorieanzahlen bei Event und interner Statistik; auf Landing/Hitlist als
vorhandene disclosure/disclosure__content. Keine neuen Klassen/Styles.
PWA 3.16.50 / pwa.6088ddbc.js. Funktionale Templates und JS geprueft; Chromium-
Darstellungsversuch durch nicht verfuegbare Socket-Faehigkeit gescheitert, keine
visuelle Browser-/Geraeteabnahme behaupten.

G1 c2a–b nutzt vorhandene form-field/form-actions, info-row, btn, disclosure
und page-back fuer Ausgleichsvorbereitung und getrennte Finanzpruefung. Namen
statt Personalnummern; unbekannte Privatwerte, Eigenanteil, belegter Vereinsstand
und geplante Restbetraege getrennt. Keine neue Klasse/Styles. Einstieg aus
BillBro fuer Organisation/Finanz-Leserecht. PWA 3.16.51 / pwa.36804ed2.js.
Reviewbestaetigung heisst Klaerungsstand, keine wirksame neue Abrechnung.
Browser/Geraete und PostgreSQL-Abnahme weiterhin separat offen.


G1 c2c ergänzt die getrennte Finanz-Aktivierung mit Herkunft der Anrechnung,
6100-Restaurantbelegen und wirksamer Restbetragsvorschau. Nur Finanz-Schreibrecht
kann aktivieren. Bestehende form-field, form-actions, btn, page-back, disclosure
und data-table__sub weiterverwenden; keine neuen Klassen oder Styles. Aktive
Listen zeigen keine ersetzten Forderungen, Historie und offene Rückzahlungen im
Zahlungsstand. Anrechnung getrennt vom Bruttoeingang. G1-Restforderungen nur über
Bankeingang abgleichen. Auslagenabgleich im bestehenden Bankzuordnungsformular;
Person sieht nur eigene Posten, Banklinks nur mit Finanz-Leserecht.
PWA 3.16.52 / pwa.d6e543c2.js. Funktionale Templateprüfungen lokal; visuelle
Browser-/Geräteabnahme weiterhin offen.


G1 c2d ergänzt die Rücknahme aus der aktiven G1-Historie: Klärung je Beteiligtem,
explizite private Anrechnung beim ursprünglichen Empfänger, signierte Vorschau
mit wieder geltenden Anteilen, Rückforderungen und Rückzahlungen. Fehler zeigen
Originaltoken und Formwerte erneut; keine Speicherung in Session/URL. Nach Rücknahme
Historienlabel und neue Vorbereitung erst nach Erledigung der Gegenposten. Eigene
3620-Rückforderungen im vorhandenen Zahlungsstand, tatsächliche Auslagenzahlungen
auch bei aufgehobener Verpflichtung erhalten. Bestehende form-field, form-actions,
btn, disclosure und page-back; keine neue Klasse/Styles. PWA 3.16.53 /
pwa.384ec72c.js. Funktionale Templates lokal geprüft, Browser/Geräte weiterhin offen.


U2-18a ergänzt Merch-Runden mit bestehenden container/page-header/page-content,
page-back, card, form-field, form-actions, btn und disclosure. Keine neuen Klassen,
Styles oder Inlineformatierung. Einstieg aus beiden bisherigen Merch-Übersichten;
kein vorzeitiger Cutover. Verwaltung sieht Katalog/Sortiment/Preisvorschau, Mitglieder
nur eigene Bestellungen, Finanzleser alle Bestellbeträge ohne Schreibaktionen.
Rundenstatus verständlich benennen, Werte/Fehler inklusive ungültigem Rohtext und
wiederholbaren Originaltokens erhalten. Definitive Preise/Warenwert/Zuschuss/
Eigenanteil getrennt von Bankeingang zeigen. Rundentitel und Link bei v2-Claims im
Dashboard und Bankarbeitsplatz für eindeutige Zuordnung.
PWA 3.16.54 / pwa.9a3d96f8.js. Funktionale Jinja-Prüfungen lokal, visuelle Browser-/
Geräteabnahme weiterhin offen.


U2-18b ergänzt innerhalb der Merch-Runde eine Finanzansicht für zugeordnete Rechnungen,
Gutschriftvorschau, aktuelle Restbeträge und getrennten Bankverlauf. Keine neue
CSS-Klasse: bestehende form-field, form, btn, card, disclosure und page-back.
Rechnungs-Originalkosten, aktuelle Warenkosten, Zuschuss und echtes Cash getrennt
beschriften. Historische 6650/6660-Summen bei Gutschrift nicht als aktuellen Zuschuss
behaupten. Bankformular wählt Rechnung oder ausdrücklich bestimmte Position sowie
separate 3620-/6710-Rückflüsse; nur reale Bewegung abgleichen, nichts überweisen.
Gültigen Originaltoken und Rohwerte nach Fehlern erhalten, veraltete Quelle neu
wählen. Im Mitgliederdetail stornierte Menge neben Originalmenge sichtbar lassen.
Rechnungsverwaltung für merch_manage/Finanz-Schreibrecht, Gutschrift/Bankmutation
nur Finanz-Schreibrecht. Banklinks nur accounting_read. PWA 3.16.55 /
pwa.e5997b9b.js; funktionale Templates geprüft, Browser/Geräte weiterhin extern.


U2-18c1 ergänzt eine Mengenverwaltung in der vorhandenen Merch-Runde: reale Eingänge,
Teilübergaben, beide Retouren und gekennzeichnete Gegenkorrekturen. Bestehende card,
disclosure, form-field, form-actions, btn und page-back; keine neue CSS-Klasse.
Bestellt/storniert/erhalten/übergeben/offen je Position beschriften, Zahlung und
Übergabe getrennt anzeigen. Mitglieder sehen nur eigene Mengen; Merch-Verwaltung
erfasst tatsächliche Vorgänge mit Menge, Datum, Vermerk und ausdrücklicher Bestätigung.
Gültiges Originalformular samt ungültigem Rohtext und Token nach Fehler erhalten,
Fehlerformular aufklappen; korrigierte Originale im Warenverlauf sichtbar lassen.
PWA 3.16.56 / pwa.4661f1fd.js. Funktionale Templates lokal geprüft; keine neue
visuelle Browser-/Geräteabnahme. Ersatz und Rundenschluss bleiben c2.

U2-18c2 ergänzt Ersatzangebote mit vorhandenen card, form-field, form-actions,
btn, disclosure, table-responsive, data-table und page-back; keine neue Klasse.
Konkrete Artikel/Ausführung/Menge/Stückpreis und Vorher-/Nachherbeträge gemeinsam
zeigen; eigene Zustimmung, Lieferantenklärung und Finanzübernahme klar benennen.
Mitglieder sehen nur eigene Angebote, Verwaltung/Finanzleser berechtigte Angebote.
Veralteter Stand verlangt neue Zustimmung, gültige Originaltokens/Rohwerte bleiben
bei Speicherfehler erhalten. Abgelehnt/zurückgezogen/applied bleibt als Verlauf.
Detail zeigt Abschlussblockaden für Verwaltung/Finanz, begründete Retouren auch nach
Abschluss erreichbar. PWA 3.16.57 / pwa.789e863b.js; alte CSS-Hashes erhalten.
Funktionale Templates und JS geprüft, visuelle Geräteabnahme bleibt extern.

U2-18d ergänzt aus der Finanzansicht einen Sammelausfall mit vorhandenen card,
form-field, form-actions, btn und page-back. Vor Bestätigung Warenwert/Zuschuss/
Eigenanteil bisher und neu, vorhandenes Brutto-/Netto und Rückzahlungsbedarf je
Mitglied, Gutschrift/Lieferantenrückfluss je Rechnung. Keine neue Klasse oder Styles.
PWA **3.16.58 / pwa.8ad8382f.js**, funktionale Templates/JS; Geräteabnahme extern.

U2-18e verlinkt unklassifizierte Belege aus der Finanzansicht auf eine konkrete
Zuordnungsseite. Vorhandene card, form-field, form-actions, btn und page-back;
keine neue Klasse. Vorschau zeigt alle ausgewählten Mengen/Stückpreise/Positionssummen
und summengleichen Mitglieder-/Zuschussanteil, getrennte ausdrückliche Bestätigung.
Bekannte Header vorbefüllt, Beleg-ID statt geschützter Dateimetadaten, Dateioptionalität
und bestehende Dokumentrechte benennen. Gültige Originalvorschau/Rohwerte bei Fehler
erhalten. PWA 3.16.59 / pwa.3ebfd373.js, alte CSS-Hashes bewahrt.

U4-01 / A-002 verwendet in Sidebar/Bottom-Nav denselben Link-/Iconpartial und
NavigationService. Vorhandene sidebar__item/sidebar__label und nav-item/nav-icon/
nav-text sowie deren active-Modifier erhalten; keine neue CSS-Klasse oder Layoutwerte.
Buchhaltung, Dokumente, Merch einschliesslich tiefer Seiten markieren Verein;
Event-Erstellung und BillBro/Bewertungen Events. Profil/Sicherheit/Technik bleiben
Kontokontext ohne Hauptbereich. Aktive Links mit aria-current page/location,
öffentliche Seiten und anonyme Anfragen ohne App-Navigation. PWA 3.16.60 /
pwa.47bc60b7.js, CSS-Hashes bewahrt. Funktionale Seiten-/ARIA-/Linkprüfung, keine
visuelle Mobile-/Desktop-/Hell-/Dunkel-/Geräteabnahme behaupten.

U4-02 / A-003 ergänzt data-tab und data-default-tab in den sieben Standard-Tabseiten;
vorhandene tabs-Klassen/Styles erhalten. Explizite Paarung statt Panelreihenfolge,
korrektes Zurück/Vorwärts ohne/mit Tabwert, serverseitig normalisierte ungültige Werte.
Initiale Fehlerauswahl und sensible/volle Servernavigation erhalten. Hamburg-Tagesbuttons
weiter lokale Auswahl ohne URL-Historie. Keine neue Klasse. PWA 3.16.61 /
pwa.675933ad.js, alte CSS-Hashes erhalten; funktionale Simulation, keine Geräteabnahme.

U4-03 / A-004 vervollständigt die bestehenden Tabs ohne neue Klasse/Styles: lokale
Widgets mit reziproken Tab-/Panel-IDs, beschrifteter tablist, hidden und manuellem
Fokus-/Aktivierungsmodell. Native Serverleisten Events/GGL/Legacy-Merch-Verwaltung
verwenden normale Links mit aria-current statt unvollständigen Widgetrollen.
Pfeile/Home/End zum Fokus, Enter/Leertaste zur Auswahl; modifizierte/nicht passende
Tasten bleiben nativ. Bestehende globale focus-visible-Stile gelten weiter.
Hamburg-Tagesbuttons laden denselben Controller im eigenständigen Dokument, ohne
URL-Historie oder Änderung des bestehenden Ablauf-/Sichtbarkeitsdatums. Versionshelfer
aktualisiert dort ebenfalls die Script-URL. PWA 3.16.62 / pwa.9d3cdf91.js, CSS-Hashes
bewahrt. Funktionale DOM-/Tastaturprüfung ist keine Screenreader-/Geräteabnahme.

U4-05 / A-006 konsolidiert 42 bytegleiche lokale lucide_icon-Makros über den
vorhandenen Import partials/_lucide_icon.html. Klassen icon/icon--sm/--md/--lg
und weitere bereits übergebene Klassen, Sprite und dekoratives aria-hidden=true
unverändert. Benennung bleibt am umgebenden Link/Button/Text. Keine neue
CSS-Klasse, kein Sprite-/Layoutwechsel. Andere A-006-Komponenten bleiben offen.


ABS-01/A-027/A-039: gemeinsame Ortsdatenfehler in
partials/_event_location_errors.html bei Erstellung/Bearbeitung, bestehende
form-field/form-field__error-Klassen und role=alert. Keine neue CSS-Komponente.
Verborgene Ortsfelder behalten Rohwerte; Fehlermeldungen nennen das betroffene
Feld und erneute Ortsauswahl/manuelle Änderung als Korrektur. Neue Ortsauswahl
ersetzt alle alten optionalen Details, einschliesslich leerer Website; Null-
Koordinaten und Preislevel 0 erhalten, Hausnummer und Strasse getrennt.
PWA 3.16.66 / pwa.5295a0c7.js. Funktionale Formular-/DOM-Proben, keine reale
Google-/Browser-/Geräte-/Screenreaderabnahme.


ABS-02/A-119/A-120: vorhandene alert-/flash-Familien ohne neue CSS-Klasse verwendet.
Technikstatus hidden konsistent, alte Timer abbrechen, role=status/aria-live=polite;
Flash-Handler idempotent, native Buttonaktivierung und Timerbereinigung.
PWA 3.16.67 / pwa.8029fde3.js, App app.06219c2c.js. VM-/Render-/Assetbelege,
keine reale Screenreader-/Browser-/Geräteabnahme.

A-099 (11.11.2026): Aktive Bereinigungshinweise und Schrittzähler nutzen --text-sm;
nachgeordnete Event-Statistiküberschriften --color-text-tertiary. Der Settingshinweis
erbt den bestehenden Zeilenabstand statt eines undefinierten Tokens. Kein neues
Tokennamenssystem; drei ungenutzte Quellreste siehe ABS_02_AKTIVE_DESIGNWERTE.md.

A-017 (11.11.2026): Sichtbare Labels bei Eventtyp/Zielgruppe referenzieren die
vorhandenen Custom-Select-IDs. Aktive Merchfarbe/-grösse/-anzahl samt dynamischen
Zeilen haben eindeutige Artikel-/Zeilen-IDs und passende for-Ziele; keine neue
Klasse oder Feldkomponente. Vertrag: CONVENTIONS.md, Formularlabels A-017.

A-018a (11.11.2026): Vorhandenes field_errors-Makro und acht Accounting-/Admin-
Consumer verwenden field_input für eindeutige Fehler-/Hilfereferenzen, vorhandene
WTForms-Widgets/Klassen erhalten. Custom-ID auch an field_errors(input_id=...) geben.
Fehlerhafte Kontoanlage bleibt gebunden im aktuellen Kontenplan, Fehlerdetails offen;
Buchungen zeigen die erste fehlerhafte Stufe. Profil-/Eventkopien sind A-018b offen.

A-018b (11.11.2026): Profil-/Sensitive- und Eventkopien ebenfalls auf gemeinsame
Feldfehlermakros migriert, Prefix-/Custom-ID-/Formidentität und Step-Up erhalten.
Sichtbares Restaurantfeld referenziert vorhandene hidden-Places-Fehlerliste.
A-018a/b im dokumentierten Umfang lokal geprüft; Browserabnahme separat.

### Bestehende Places-Fehleranzeige (A-108)

Aktive Inlinecontroller in admin/create_event und events/edit verwenden vorhandene
places-error/places-results für einen festen Hinweis auf vorübergehende Nicht-
verfügbarkeit und manuelle Eingabe/Retry; results erhält role=status. Leerresultat
bleibt davon unterscheidbar. HTTP-/JSON-/12-s-Abortfehler verändern keine Eingaben
oder gespeicherten Ortsfelder, veraltete Antworten werden ignoriert. Keine neue
CSS-Klasse oder Controller-/Designumschreibung; reale Browserabnahme bleibt offen.

### Buchhaltungslisten im lokalen Widget (A-105)

Alle freigegebenen Panels bleiben gerendert. Sechs umfangreiche Listen erhalten
je 25 Zeilen und bestehende landing-pagination/btn-Navigation, gemeinsames
accounting/_list_pagination.html. Page-/Filterkontext bleibt über Tablinks und
History erhalten; Pagination fordert die passende Seite nativ an. Filter/Reset/
Jahreswechsel beginnt neu. Gruppierte Posten nennen vollständige Mitgliedswerte
mit «insgesamt», auch wenn ein Mitglied über mehrere Seiten verteilt ist.
Keine neue CSS-Klasse oder native Umstellung der Buchhaltungstabs.


### Docs-Ordnerauswahl (A-126/A-128/A-129/A-130)

Vorhandener nativer Dialog öffnet vor Root-Laden. Permanente role=status-Region,
aria-busy und vorhandene btn-Klassen für erneuten Versuch; keine neue CSS-Klasse.
Toggle hat aria-expanded/aria-controls und ordnerspezifischen Namen, Auswahlbutton
aria-pressed (ein Ordner). Native Tab-/Enter-/Leertastenbedienung, kein role=tree
mit unvollständiger Pfeiltastatur. Unterordnercontainer folgt direkt der Elternzeile,
rekursive Einrückung über --space-3 statt dynamischer Pixel-Inlinestyles. Bereits
geladene Zweige behalten ihren Zustand bis zum nächsten Öffnen. Fehler/Leerzustand
sichtbar, erneuter Versuch fokussiert einen erhaltenen Button. Schliessen/Abbruch
kehrt zum Auslöser zurück. Reale Screenreader-/Touch-/Browserabnahme separat.


### Upload-Korrektur mit bestehendem Dialog (A-127)

Uploadfehlerseite verwendet _upload_modal.html und denselben Ordnerpicker.
data-reopen öffnet nur Fehlerantworten und fokussiert die vorhandene alert--error-
Meldung. Dateiinput referenziert Fehler/Neuauswahlhinweis; fehlende Datei bzw. Ziel
mit aria-invalid am korrigierbaren Control. Wiederöffnen über «Upload fortsetzen»
und Zurück-Link, keine neue Klasse oder Modalinfrastruktur. Titel/Event/Ziel bleiben
erhalten; nativer Dateiinput bleibt nach Antwort leer. Dateiersatz überschreibt
keinen bearbeiteten Titel. Der Defaultordner erhält seinen tatsächlichen Labeltext
statt jeden Unterordner als Root zu beschriften. Reale Browser-/Geräteabnahme offen.


### Dokumentensuchzustände

Root-/Ordnersuche zeigen gemeinsame _search_status.html-Hinweise mit vorhandenen
alert--info/error und status/alert-Rollen. Leerer Suchwert zeigt ursprüngliches
Listing, ein Zeichen fordert mindestens zwei Zeichen an; ein Dienstfehler bietet
native Wiederholung über das erhaltene Suchformular. Bei möglicher Begrenzung
Hinweis zum Präzisieren statt falscher «Keine Treffer»-Aussage. Suchwert/Reset/
Ordnerkontext bleiben erhalten, keine neue CSS-Klasse oder neue Clientsteuerung.


### Dateikontext in Quick-Action-Dialogen

Rename/Move/Archive/Restore zeigen vorhandene docs-upload-modal__filename-Klasse
für den vollständigen aktuellen Dateinamen. Eindeutige Beschreibung je Dialog per
aria-describedby, textContent vor Öffnung statt HTML. Trigger in Ordner-/Detail-
ansicht tragen identischen escaped Namen; Zielauswahl wird weiter zurückgesetzt.
Native Buttons/POST/Close und bestehender Ordnerpicker bleiben erhalten. Keine
neue CSS-Klasse oder Modalinfrastruktur; reale Screenreader-/Browserabnahme offen.


### RSVP-Selectvertrag (A-138)

Die vorhandenen drei Event-Selectformulare senden bereits explizit teilnahme=true/
false; die Route übernimmt jetzt diese Wahl und invertiert keinen Bestand mehr.
Formular-, Chip-, Tab-/Rückkehr- und native Submitsteuerung bleiben unverändert.
Es gab in diesem Paket keine Template-/CSS-/JS-/SW-Änderung und keinen PWA-Bump.


### Gemeinsames Merch-Bestellformular (A-048)

member/merch/order.html verwendet order_edit.html mit new_order=True. Titel,
Aktion/Rückweg und Preishinweis folgen dem Modus; die Edit-Version bleibt nur
im Bearbeitungsmodus. Der vorhandene merch-order-edit.js steuert beide Wege;
data-create-order aktiviert ausschliesslich bei Neuanlage vor Submit die
Zeilencontrols, damit leere deaktivierte Controls die Arrays nicht verschieben.
Vorhandene Labels/Fehler-/Alertklassen und JSON-Escaping nutzen, keine neue Klasse.
Nicht mehr verfügbare Auswahl bei Fehler getrennt und escaped wiedergeben.
PWA 3.16.89, gemeinsame Controller-URL ebenfalls aktualisiert. Keine reale
Browser-/Touch-/Screenreaderabnahme durch die lokalen DOM-Prüfungen.


## Rekonstruktion: sichtbare Hauptaktionen (06.12.2026)

Eventanlage/Jahresplanung und berechtigter Dokumentupload stehen ausserhalb
optional geschlossener Filter; vorhandene Klassen und Zugriffsregeln erhalten.
Verschlüsselungshinweis im Profil als normale Hinweis-Card, kein Filterstil.
Keine neue Komponente. Legacy-Neubestellformular führt einen unsichtbaren signierten
Bestellversuch mit; Bearbeitungsformular bleibt am eigenen Versionsvertrag.
PWA 3.16.93 über den vorhandenen temporären Assetbuilder, CSS unverändert.
