# Initiative: Workspace + Railway (Gourmen PWA)

**Status**: aktiv  
**Start**: 2026-05  
**Branch-Prefix**: `phase/NN-workspace-<kurzname>`

**Agent-Wechsel / Einstieg**: [`AGENTS.md`](../../../AGENTS.md) → diese README (**Status-Tabelle**) → [`AGENT_HANDOFF.md`](AGENT_HANDOFF.md) (Abschnitt *Einstieg (Doc-Reihenfolge)* + Status-Quo) → bei Drive-Themen [`docs/capabilities/drive.md`](../../capabilities/drive.md).

## Zweck dieser Initiative

Neuer Master-Plan fuer Agenten nach strategischem Pivot: **Domain/DNS bleibt bei Infomaniak**, zentrale Vereinsarbeit (Mail, Shared Drive, Docs) laeuft **langfristig ueber Google Workspace**. Die **Gourmen-PWA bleibt auf Railway** (Web, Cron, Postgres, Redis).

Die fruehere Initiative liegt im Archiv unter `docs/initiatives/_archive/2026-04_modules-and-hosting/`; sie enthaelt Detail-Docs und historische Phase-Dateien als Referenz. **Massgebend fuer neue Arbeit ist dieser Ordner** plus der strategische Rahmen `docs/STRATEGY_2026.md`.

## Was bereits als Baseline gilt (nicht neu bauen)

Siehe `PHASE_00_BASELINE.md`: implementierter Code (MailService, Token-Reset-Flows, Audit-Fixes, SMTP-IPv4/Timeout-Optionen usw.) gilt als **vorhanden**. Neue Phasen **migrieren, anbinden und verifizieren** – nicht von vorn programmieren, ausser wenn explizit gefordert.

## Strategische Entscheidungen (aktuell)

> **Strategischer Rahmen**: `docs/STRATEGY_2026.md` — dort steht die vollstaendige Source-of-Truth-Karte und das Decision Log.

| Entscheidung | Begruendung |
|---|---|
| **App-Hosting: Railway Hobby** | unveraendert; Pro-Upgrade nicht noetig dank Resend |
| **Domain/DNS: Infomaniak** | Registrar und DNS-Verwaltung |
| **Vereins-Mail: Google Workspace Starter** | eine bezahlte Mailbox `kontakt@gourmen.ch`; weitere Adressen als **Alias** auf derselben Lizenz |
| **Dateien: bestehender Google Shared Drive** | alle sehen alles; App: Upload, Liste, Download, Loeschen; Bearbeitung in Google (Docs/Sheets); auch Belege fuer Buchhaltung gehen ins Drive |
| **System-Mails aus der App: Resend (free)** | Entscheid 2026-05-07 — Railway Hobby blockt outbound SMTP, Pro nicht gewuenscht. Resend HTTPS-API, DKIM via Resend |
| **Object Storage: keiner** | Merch-Bilder im Repo, Public-Bilder via Insta-Embeds, Belege via Drive — kein eigener Bucket noetig |
| **Mitglieder-Mail (Personenpost)** | nicht in der PWA; gewohnte Mail-Apps; ggf. externe Collaborators am Shared Drive |
| **Kalender** | weiterhin iCal-Feed aus der App zum Abonnieren; keine Pflicht-Kalender-UI in der PWA |
| **Auth (heute)** | Flask-Login + 2FA + Fernet bleibt; Supabase-Migration als Future Consideration in `STRATEGY_2026.md` |
| **TWINT / WhatsApp** | spaetere Phasen; Anbieter-Entscheide und Integrationsweg in `STRATEGY_2026.md` |

## Architektur-Bild

```
┌──────────────────────────────────────────────────┐
│  Railway Hobby                                   │
│  Web + Cron + Postgres + Redis                   │
└──────┬─────────────┬────────────┬────────────────┘
       │ HTTPS       │ Google API │ DNS-Lookups
       │ (Resend)    │ (Drive)    │
       ▼             ▼            ▼
┌────────────┐ ┌──────────────┐ ┌─────────────────┐
│  Resend    │ │ Google       │ │  Infomaniak     │
│  System-   │ │ Workspace    │ │  Domain/DNS     │
│  Mails     │ │ Mail + Drive │ │  (MX/SPF/DKIM)  │
└────────────┘ └──────────────┘ └─────────────────┘
```

DKIM-Signaturen kommen aus Workspace (Personenpost) und Resend (System-Mails) parallel; SPF in DNS deckt beide ab.

## Phasen (neu nummeriert)

| # | Phase | Aufwand | Voraussetzung |
|---|---|---|---|
| 0 | Baseline & Kontext | Lesen, kein Code | – |
| 1 | Workspace + DNS/MX Cutover | 0.5–2 Tage (viel manuell) | Phase 0 |
| 2 | App: System-Mail auf Workspace | ~0.5–1 Tag | Phase 1 stabil |
| 3 | App: Dateien auf Google Shared Drive | ~3–5 Tage | Phase 1, Service Account / Domain-wide Delegation geklaert |
| 4 | Buchhaltungs-Modul | ~1–2 Wochen | Phase 3 (Belege = Drive) |
| 4b | ZKB-Import + Offene Posten (`PHASE_04B_ACCOUNTING_BANK_IMPORT.md`) | ~1–2 Wochen | Phase 4 in Prod |
| 5 | Kalender (iCal) | ~1 Tag | – |
| 6 | TWINT/Payments | ~5 Tage | Phase 4, Phase 2 |
| 7 | WhatsApp | ~1 Woche + Meta-Wartezeit | Phase 2 |
| 8 | Infomaniak-Mail/Object-Storage abbauen (`PHASE_08_INFOMANIAK_DECOMMISSION.md`) | ~0.5 Tag | Phase 1–3 done |

**Empfohlene Reihenfolge**: 0 → 1 → 2 → 3 → 4 → 5 → 6 → 7 → 8  

Detail: jeweils `PHASE_NN_*.md` in diesem Ordner.

## Workflow pro Phase

1. `AGENTS.md` + diese README + die aktuelle `PHASE_NN_*.md` lesen  
2. Branch: `phase/NN-workspace-<kurzname>` von `master`  
3. Pre-Conditions pruefen  
4. Umsetzung + Anchor-Docs bei Bedarf (`ARCHITECTURE.md`, `env.example`)  
5. Status-Tabelle unten aktualisieren  

## Status-Tracker

| Phase | Status | Branch | Datum | Notizen |
|---|---|---|---|---|
| 0 | done | master | 2026-05-01 | Baseline gelesen und gegen aktuelle Strategie abgeglichen |
| 1 | in_progress | master | 2026-12-24 | Workspace/DNS/DKIM/MX stabil. Shared Drive «Gourmen Drive» eingerichtet und mit der App verbunden (8 Ordner, Stand 24.12.2026 noch keine Dateien, 3 Konten mit Zugriff). Offen: Inhalte aus dem alten geteilten Drive umziehen, Datenschutzhinweis, Mitglieder einladen und informieren — Checkliste in `docs/capabilities/drive_setup.md` |
| 2 | done | master | 2026-05-07 | Resend in Prod (PR #11); `/admin/mail/test` verifiziert. Optional nachziehen: Forgot-Password/Onboarding/2FA E2E, mail-tester.com, Resend/Privacy-Text auf oeffentlicher Seite — siehe `PHASE_02_APP_SYSTEM_MAIL.md` |
| 3 | done (legacy Kategorie-UI entfernt in Phase 9) | master | 2026-05-13 | Code merged (PR #12), Hotfix Migration `d2b4e8f5a312` auf `4377231`; DB Head `e3c5f9a6b423`. **2026-05-15:** Konzeptwende Drive-Browser → Phase 9; `scripts/setup_drive.py` entfernt. |
| 4 | done (Code; Merge + Prod-Migration/Seed offen) | `phase/04-workspace-accounting` | 2026-07-13 | Buchhaltungs-Modul komplett: Models + 3 Migrationen (Head `e1a2c7b4d905`), Seed (Kontenplan, FiscalYears 2021–2026, Budget 2025/2026), Tab-Index (inkl. Statistik/Kontenplan als Tabs), Beleg-Upload, Buchungsworkflow, Revisions-Workflow inkl. Revisorenbericht-PDF (`reportlab`), Statistik (Chart.js), CSV/PDF-Export, Kontenplan-Verwaltung. **2026-07-13 UI-Nachzug:** Journal/Belege/Meine-Belege auf `data-table` mit Chevron-Links, Tab-Aktionsbuttons (`accounting-tab-actions`), Filter-Border-Fix, `Receipt.display_name` (Anzeige-Name) + optionale Direktverknüpfung Beleg↔Buchung beim Upload; PWA 3.14.0. Spec: `docs/capabilities/accounting.md`. Nach Merge: Migrationen laufen automatisch via `preDeployCommand` (`flask db upgrade`) — nur **Seed-Script** ist manueller Einmal-Schritt (Budget-Werte brauchen `vorlagen_buchhaltung/…xlsx`, nicht im Repo). |
| 4b | done (Code; Merge + Prod-Migration/Seed offen) | `phase/04b-workspace-bank-import` | 2026-07-13 | **Refokus Buchhaltung** komplett: ZKB-CSV-Import (Upload, Dedup, Sammelbuchungs-Splitting, Auto-Vorschläge, Review-Screen), Offene Posten (`MemberClaim` inkl. Teilzahlungen und Aufrundungs-Verbuchung, Tab + Dashboard-Integration), BillBro-Zahlweg (Vereinskonto vs. auslegendes Mitglied inkl. Eingangs-Bestätigung), Kontenplan verschlankt (18 Konten, Seed mit Alt-Konten-Cleanup), EventType `ESSEN_BUCHHALTUNG`, Budget-Vorschlag bei Jahreseröffnung (Beiträge = aktive Mitglieder × `membership_fee_rappen`, Rest = Vorjahres-Ist). Migration `a4b7c2d9e015`, PWA 3.15.0. Spec: `docs/capabilities/accounting.md` Sektion 6 + 11. Nach Merge: Migration automatisch via `preDeployCommand`; Seed-Script manueller Einmal-Schritt. |
| 5 | done | master (war `phase/05-workspace-ical-feed`) | 2026-05-14 | iCal-Feed pro Mitglied (Service, Migrationen, UI Polish Disclosure/Aktionen, Rate-Limit). Spec: `docs/capabilities/calendar.md`. |
| 6 | pending | – | – | siehe `_archive/2026-04_modules-and-hosting/PHASE_06_PAYMENTS.md` |
| 7 | pending | – | – | siehe `_archive/2026-04_modules-and-hosting/PHASE_07_WHATSAPP.md` |
| 8 | pending | – | – | `PHASE_08_INFOMANIAK_DECOMMISSION.md`; nur abbauen wenn nichts mehr referenziert |
| 9 | done | master | 2026-12-24 | Drive-Browser live, `DRIVE_FEATURE_ENABLED` und `DRIVE_ARCHIVE_FOLDER_ID` in Production gesetzt. Seit UX-7 (24.12.2026) zeigt, sucht und öffnet die App nur noch; gepflegt wird im Drive ([Steckbrief](../ux-pakete/steckbriefe/DOKUMENTE.md)). Spec `docs/capabilities/drive.md` beschreibt noch den Stand vor UX-7. |

Status-Werte: `pending` / `in_progress` / `done` / `blocked`

## Nicht-Ziele

- Kein Wechsel weg von Railway fuer die App  
- Kein Ersatz von Flask-Login durch Google als einziger Auth (optional spaeter ergaenzbar)  
- Kein „alles muss im iframe in der PWA bearbeitet werden“ – oeffnen in Google ist akzeptiert  

## Verweis alte Initiative

`docs/initiatives/_archive/2026-04_modules-and-hosting/` – **historisch / Detail-Referenz**. Bei Widerspruch gewinnt **workspace-railway** + `docs/STRATEGY_2026.md`.
