# Initiatives

Übersicht aller zeitlich begrenzten Vorhaben (Initiatives) im Repo.

## Was ist eine Initiative?

Eine Initiative ist ein **zeitlich begrenztes Vorhaben** mit klarem Anfang und Ende, das nicht in den stabilen Anchor-Docs (ARCHITECTURE, CONVENTIONS, DOMAIN, UI) lebt, weil es einen begrenzten Lebenszyklus hat.

Beispiele:
- Plattform-Migration (Hosting wechseln, neue Module integrieren)
- Major-Refactoring (z.B. Tech-Stack-Update)
- Vereins-Initiativen (z.B. Mitglieder-App-Roll-out)

## Struktur

Jede Initiative bekommt einen eigenen Slug-Ordner:

```
docs/initiatives/<slug>/
├── README.md                    ← Master-Plan, Strategie, Phasen-Tabelle, Status-Tracker
├── AGENT_HANDOFF.md             ← optional: Status quo bei Agent-Wechsel (nicht jede Initiative)
├── PHASE_NN_<name>.md           ← Detail-Doc pro Phase mit Pre-Conditions,
│                                  Tasks, Acceptance-Criteria, Cursor-Briefing
└── ggf. weitere Detail-Docs
```

## Lifecycle

### Aktive Initiative

- Lebt unter `docs/initiatives/<slug>/`
- README enthält Phasen-Tabelle mit Status (`pending`, `in_progress`, `done`, `blocked`)
- Pro Phase ein eigener Branch `phase/NN-<slug>-<name>`
- Nach jeder Phase: README-Status aktualisieren

### Abgeschlossene Initiative

- Bleibende Erkenntnisse werden in stabile Anchor-Docs (ARCHITECTURE, CONVENTIONS, DOMAIN, UI) verschoben
- Initiative-Ordner wird verschoben nach `docs/initiatives/_archive/<datum>_<slug>/`
  - Datum-Präfix Format: `YYYY-Q<n>` oder `YYYY-MM` (für Sortierung)
- Initiative-spezifische Cursor-Rules werden entfernt
- Diese README hier aktualisieren (Status-Tabelle)

## Aktuelle Initiativen

| Slug | Status | Beschreibung | Start | Ende |
|---|---|---|---|---|
| `workspace-railway` | aktiv | Google Workspace (Mail + Shared Drive) + Railway-PWA; Domain/DNS Infomaniak; System-Mail via Resend | 2026-05 | – |
| [`app-audit`](app-audit/README.md) | aktiv | U1a–U1y lokal umgesetzt; U1 insgesamt offen. [Verbindlicher Umsetzungsplan U1–U6](app-audit/IMPLEMENTATION_PLAN.md), nächstes lokales Paket U1z; externe Abnahmen und Veröffentlichung separat | 2026-09-06 | – |
| [`ux-pakete`](ux-pakete/README.md) | aktiv | Sichtbare UX-Überarbeitung nach [UX_KONZEPT.md](../UX_KONZEPT.md), Pakete UX-1 bis UX-7 | 2026-12-12 | – |

Strategischer Rahmen für alle aktiven Initiativen: **`docs/STRATEGY_2026.md`**.

## Archiv

| Slug | Datum | Beschreibung |
|---|---|---|
| `2025_redesign` | 2025–2026 | UX-Redesign mit BEM + Tokens, abgeschlossen vor `2026-04_modules-and-hosting` |
| `2026-04_modules-and-hosting` | 2026-04 bis 2026-05 | Erster Modul-Phasenplan (Infomaniak Mail/Object Storage, R2-Pfade); inhaltlich abgeloest durch `workspace-railway` |
| `2026-05_public-area` | 2026-05 | Oeffentliche Shell (Landing, Ueber uns, Hitlist), Login-Pfad, Partial-Topnav |

## Cursor-Rule

Das generische Initiative-Pattern ist in `.cursor/rules/initiatives.mdc` definiert. Diese Rule greift in `docs/initiatives/**` und beschreibt Workflow, Branch-Naming, Doc-Pflege.
