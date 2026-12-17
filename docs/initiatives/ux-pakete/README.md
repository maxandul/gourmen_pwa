# Initiative: UX-Pakete

Sichtbare Überarbeitung der App nach dem [UX-Gesamtkonzept](../../UX_KONZEPT.md)
(abgenommen 12.12.2026). Arbeitsweise in drei Schichten (Bausteine, CSS,
Seitensteckbriefe): siehe Konzept Abschnitt 8. Fachregeln und offene Befunde
stammen aus der Initiative [app-audit](../app-audit/README.md).

## Status

| Paket | Inhalt | Status |
|---|---|---|
| UX-1a | Login-Checkbox, Rückwege/Markierung (A-002), Desktop-Breite (A-014, A-100), Flash (A-120), Theme (A-098) | umgesetzt auf Branch, Staging-Test offen |
| UX-1b-1 | Unsichtbare Fehler: Tabs (A-003/004/015), Chart-Dialog (A-016), Formularfelder (A-017/018), Designwerte (A-099) | umgesetzt auf Branch `claude/ux-1b1-bausteine`, Staging-Test offen |
| UX-1b-2 | CSS-Sanierung ohne sichtbare Änderung (A-006, A-007, Rest A-099), Bildvergleich | umgesetzt auf Branch `claude/ux-1b2-css-e24151`, Bildvergleich: Stile identisch, Pixel nur Kantenglättung; Staging-Test offen |
| UX-1b-3 | Sichtbare Bausteine über Musterseite: Seitenkopf, Tabs Handy, Filterleiste (A-005/019), Fehlerzusammenfassung | Entschieden 13.12.2026 (Seitenkopf A, Tabs A, Filter kompakt, Fehlerfokus A, Hauptaktionen Events/Dokumente in den Seitenkopf); umgesetzt auf Branch `claude/ux-1b3-bausteine-e2019a`: Seitenkopf-Makro auf allen Seiten, Tabs und Fehlerzusammenfassung überall, PWA 3.17.1. **Filterleiste: Seiten in UX-2 ff.** Release offen |
| UX-2 | Events | Steckbriefe für alle 8 Seiten(gruppen) bestätigt 13.12.2026, alle Empfehlungen F1–F15 angenommen ([Übersicht](steckbriefe/UX2_UEBERSICHT.md)). Bausteinrunde 1 (Hero, Listenzeile, Kennzahlen, Bestätigungsdialog, Seitenwechsel) auf der Musterseite entschieden 13.12.2026. Bausteinrunde 2 (Assistent, Diagramme, Rangliste, breite Tabellen, «Jetzt zu tun», Bewertung, Warteschlange, «Weitere Aktionen», Geschichte aus den Zahlen) entschieden 13.12.2026. Seiten-Entwürfe auf `/demo/events-entwurf` bestätigt 13.12.2026. **Umgesetzt ohne Migration** auf Branch `claude/ux-2-events-84fae8`, PWA 3.17.5 (Stand in [Übersicht](steckbriefe/UX2_UEBERSICHT.md), Schritt 4). F5 «Beginn» und F7 «Getränke/Service optional» freigegeben und umgesetzt, je mit eigener Migration (`u40120261213`, `u40220261213`). **Nachbesserung 15.12.2026** nach Staging-Test und Prüfung ([Stand](steckbriefe/UX2_NACHBESSERUNG.md)): Befunde B1–B8 behoben, BillBro abrechnen in 5 Schritten, Abrechnung korrigieren in 3 Schritten, ohne Migration; seit 16.12. steht BillBro abrechnen im Tab BillBro statt auf einer eigenen Seite (Nutzerentscheid), PWA 3.17.7; seit 16.12. gilt «Wer organisiert, ist dabei» (Zusage automatisch, keine Absage) mit einmaliger Datenmigration `u40320261216` für bestehende kommende Events; Staging-Test und Release offen. Danach eigene Pakete: Gestaltungsgrundsätze A6–A8 ausrollen, «Verein übernimmt aus Budget» (Konzept) |
| UX-3 | Dashboard und GGL | pending |
| UX-4 | Verein und Konto | pending |
| UX-5 | Buchhaltung | pending |
| UX-6 | Merch | blocked (v1/v2-Entscheid, F7) |
| UX-7 | Dokumente | pending (tiefe Priorität) |

## Steckbriefe

| Seite | Datei | Stand |
|---|---|---|
| **UX-2 Übersicht** (Kernaussagen, Bausteine, Fragen F1–F15) | [steckbriefe/UX2_UEBERSICHT.md](steckbriefe/UX2_UEBERSICHT.md) | bestätigt 13.12.2026 |
| Events (Kommend, Archiv, Hero) | [steckbriefe/EVENTS.md](steckbriefe/EVENTS.md) | bestätigt 13.12.2026 · umgesetzt |
| Event-Statistik | [steckbriefe/EVENT_STATISTIK.md](steckbriefe/EVENT_STATISTIK.md) | bestätigt 13.12.2026 · umgesetzt |
| Eventdetail | [steckbriefe/EVENTDETAIL.md](steckbriefe/EVENTDETAIL.md) | Form bestätigt; mit UX-2 ergänzt, bestätigt 13.12.2026 · umgesetzt |
| Event erfassen / bearbeiten | [steckbriefe/EVENT_FORMULAR.md](steckbriefe/EVENT_FORMULAR.md) | bestätigt 13.12.2026 · umgesetzt |
| Bereinigung | [steckbriefe/BEREINIGUNG.md](steckbriefe/BEREINIGUNG.md) | bestätigt 13.12.2026 · umgesetzt |
| Jahresplanung | [steckbriefe/JAHRESPLANUNG.md](steckbriefe/JAHRESPLANUNG.md) | bestätigt 13.12.2026 · umgesetzt |
| BillBro-Seiten (Korrektur, Entwürfe, Prüfung, Zahlungsstand, Betrag prüfen) | [steckbriefe/BILLBRO_SEITEN.md](steckbriefe/BILLBRO_SEITEN.md) | bestätigt 13.12.2026 · umgesetzt |
| Vereinsreise Hamburg 2026 | [steckbriefe/HAMBURG2026.md](steckbriefe/HAMBURG2026.md) | bestätigt 13.12.2026 · entfernt |

Pro Paket ein eigener Branch, Staging-Test durch den Nutzer vor jedem Release.
