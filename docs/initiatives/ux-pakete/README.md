# Initiative: UX-Pakete

Sichtbare Überarbeitung der App nach dem [UX-Gesamtkonzept](../../UX_KONZEPT.md)
(abgenommen 12.12.2026). Arbeitsweise in drei Schichten (Bausteine, CSS,
Seitensteckbriefe): siehe Konzept Abschnitt 8. Fachregeln und offene Befunde
stammen aus der Initiative [app-audit](../app-audit/README.md).

## Status

| Paket | Inhalt | Status |
|---|---|---|
| UX-1a | Login-Checkbox, Rückwege/Markierung (A-002), Desktop-Breite (A-014, A-100), Flash (A-120), Theme (A-098) | **live** 13.12.2026 (PR #29) |
| UX-1b-1 | Unsichtbare Fehler: Tabs (A-003/004/015), Chart-Dialog (A-016), Formularfelder (A-017/018), Designwerte (A-099) | **live** 13.12.2026 (PR #30) |
| UX-1b-2 | CSS-Sanierung ohne sichtbare Änderung (A-006, A-007, Rest A-099), Bildvergleich | **live** 13.12.2026 (PR #30) |
| UX-1b-3 | Sichtbare Bausteine über Musterseite: Seitenkopf, Tabs Handy, Filterleiste (A-005/019), Fehlerzusammenfassung | **live** 13.12.2026 (PR #31, PWA 3.17.1). Entschieden 13.12.2026 (Seitenkopf A, Tabs A, Filter kompakt, Fehlerfokus A). **Filterleiste: Seiten in UX-3 ff.** (Events seit UX-2) |
| UX-2 | Events und BillBro | **live** 17.12.2026 (PR #33, PWA 3.17.7, Migrationen `u40120261213`, `u40220261213`, `u40320261216`). Steckbriefe, Bausteinrunden 1–2 und Entwürfe bestätigt 13.12.2026 ([Übersicht](steckbriefe/UX2_UEBERSICHT.md)); Nachbesserung nach dem Staging-Test 15.–17.12. ([Stand](steckbriefe/UX2_NACHBESSERUNG.md)): BillBro abrechnen in 5 Schritten im Tab BillBro, Abrechnung korrigieren in 3 Schritten, «Wer organisiert, ist dabei», nur die Organisation rechnet ab |
| Namen einheitlich | Mitglieder überall als [Spirit-Animal] [Rufname] (`docs/DOMAIN.md`) | **live** 17.12.2026 (PR #34) |
| Gestaltungsgrundsätze | Grundsätze 19–21 der Musterseite (A6–A8: Cards, Tabellen, Aufklapper) auf die Seiten: Seitenrand Handy 16 px, Tabs ohne Fläche, Tabellen randlos, Aufklapper als Gruppe; Eventdetail «Teilnehmende» als Personenzeilen | **live** 18.12.2026 (PR #36, PWA 3.17.8, ohne Migration; [Stand](steckbriefe/UX2_NACHBESSERUNG.md), Abschnitt 2). Diagramme, Filter und Konto/Merch-Cards folgen in UX-3 bis UX-6 (Buchhaltung seit UX-5) |
| Kostenträger Verein | «Verein übernimmt aus Budget» bei BillBro | Konzept offen ([Stand](steckbriefe/UX2_NACHBESSERUNG.md), Abschnitt 3) |
| UX-3 | Dashboard und GGL | **live** 18.12.2026 (PR #37, PWA 3.18.0, ohne Migration). Wertung entschieden (A-022, A-032, A-040; A-021 alte Werte bleiben; Teilnahmepunkte 3 ab Saison 2027). Steckbriefe und Musterseite 22–24 bestätigt ([Übersicht](steckbriefe/UX3_UEBERSICHT.md)) |
| UX-4 | Verein und Konto | **live** 18.12.2026 (PR #38, PWA 3.19.0, ohne Migration). Ein Verein-Hub (`/admin/` leitet weiter), Mitgliederliste ohne Knöpfe pro Zeile, neue Seite Mitglied, Kontoseiten als Statusgruppen, Google-Adresse als Tab im Profil, A-119 behoben. Rechte je Adresse unverändert (`tests/routes/test_ux4_access_matrix.py`). Steckbriefe und Musterseite 25–26 bestätigt ([Übersicht](steckbriefe/UX4_UEBERSICHT.md)) |
| Private Erinnerungen entfernen | Nutzerentscheid 18.12.2026 am neuen Dashboard: Abschnitt und Erkunden-Zeile, eigene Seite und die Karte am Event entfallen; «Letzter Anteil» zeigt immer den Betrag | **live** 18.12.2026 (PR #39, PWA 3.19.1, ohne Migration); die drei Altspalten auf `member_claims` bleiben ungenutzt ([Vermerk](../app-audit/U3_01_PRIVATE_ERINNERUNG.md)) |
| UX-5 | Buchhaltung | **live** 20.12.2026 (PR #40, PWA 3.20.0, ohne Migration). Vier Tabs Buchen, Journal, Planen, Abschluss; Budget als Vergleichstabelle (Spaltenfehler Handy behoben); Kontoauszug als Warteschlange; Kontenplan, Buchung bearbeiten und Konto anlegen als eigene Seiten; Formulare ohne Schritte; Meine Belege als Zeilen (A-123). Rechte je Adresse unverändert (`tests/routes/test_ux5_access_matrix.py`). Steckbriefe und Musterseite 27–29 bestätigt ([Übersicht](steckbriefe/UX5_UEBERSICHT.md)). |
| UX-6 | Merch | Entscheidungsgrundlage 20.12.2026 ([Übersicht](steckbriefe/UX6_UEBERSICHT.md)): v1 gegen v2, drei Wege (Empfehlung C: Rundenablauf auf heutigem Stand neu, Etappen 6a/6b), Fragen M1–M15. **Entschieden 20.12.2026: Weg C**, alle Empfehlungen. Rechte-Test vorher aufgenommen; Steckbriefe UX-6a und N1–N12 bestätigt 20.12.2026; Musterseite 30–33 entschieden 20.12.2026 (Menge mit «−»/«+»). **UX-6a umgesetzt** 20.12.2026 auf `claude/ux6-merch` (PWA 3.21.0, Migration `u60120261220` nur neue Tabellen/Spalten): Bestellrunden für Mitglieder und Verwaltung, alter Bestellweg abgeschaltet, Hero «Zum Shop». Rechte je Adresse unverändert (`tests/routes/test_ux6_access_matrix.py`). **UX-6a live 22.12.2026, PR #41.** UX-6b Lieferausnahmen: [Steckbrief](steckbriefe/MERCH_LIEFERAUSNAHMEN.md) bestätigt 24.12.2026 (L1–L12 wie empfohlen, L7 = R1), Musterseite 34–35; **umgesetzt** 24.12.2026 auf `claude/vigorous-meninsky-d799c0` (PWA 3.22.0, Migration `u60220261224` additiv): Storno, Ersatz mit Zustimmung, Teil- und Nachlieferung, Ausfall einer Ausführung, Rückzahlung über 6710. Rechte der UX-6a-Adressen unverändert. **UX-6b live 24.12.2026, PR #42** (PWA 3.22.0, Migration `u60220261224`) |
| UX-7 | Dokumente | [Steckbrief](steckbriefe/DOKUMENTE.md) bestätigt 24.12.2026 (D1–D11 wie empfohlen), Musterseite 36 entschieden 24.12.2026 (Nebenknopf nur Symbol). **Umgesetzt** 24.12.2026 auf `claude/ux7-dokumente` (PWA 3.23.0, ohne Migration): Dokumente zeigen, suchen und öffnen; Hochladen als eigene Seite in den offenen Ordner; Zuordnung, Löschaufträge und Umbenennen/Verschieben/Archivieren/Wiederherstellen/Löschen nur noch im Drive. Lesen und Hochladen je Rolle unverändert (`tests/routes/test_ux7_access_matrix.py`). Staging-Test und Release offen |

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
| **UX-3 Übersicht** (Wertung, Bausteine, Fragen G1–G13) | [steckbriefe/UX3_UEBERSICHT.md](steckbriefe/UX3_UEBERSICHT.md) | bestätigt 18.12.2026 |
| Dashboard | [steckbriefe/DASHBOARD.md](steckbriefe/DASHBOARD.md) | bestätigt und umgesetzt 18.12.2026 |
| GGL | [steckbriefe/GGL.md](steckbriefe/GGL.md) | bestätigt und umgesetzt 18.12.2026 |
| **UX-4 Übersicht** (Rechte vorher/nachher, Fragen V1–V16) | [steckbriefe/UX4_UEBERSICHT.md](steckbriefe/UX4_UEBERSICHT.md) | bestätigt 18.12.2026 |
| Verein-Hub (und entfallener Admin-Bereich) | [steckbriefe/VEREIN_HUB.md](steckbriefe/VEREIN_HUB.md) | bestätigt und umgesetzt 18.12.2026 |
| Mitglieder | [steckbriefe/MITGLIEDER.md](steckbriefe/MITGLIEDER.md) | bestätigt und umgesetzt 18.12.2026 |
| Mitglied (Detail) und Unterseiten | [steckbriefe/MITGLIED_DETAIL.md](steckbriefe/MITGLIED_DETAIL.md) | bestätigt und umgesetzt 18.12.2026 |
| Konto: Profil, Sicherheit, Einstellungen | [steckbriefe/KONTO.md](steckbriefe/KONTO.md) | bestätigt und umgesetzt 18.12.2026 |
| **UX-5 Übersicht** (Rechte, Fragen B1–B18, fachliche Hinweise) | [steckbriefe/UX5_UEBERSICHT.md](steckbriefe/UX5_UEBERSICHT.md) | bestätigt 18.12.2026 |
| Buchhaltung (Seitenkopf, Tab Buchen, Journal) | [steckbriefe/BUCHHALTUNG.md](steckbriefe/BUCHHALTUNG.md) | bestätigt und umgesetzt 18.12.2026 |
| Buchhaltung: Planen | [steckbriefe/BUCHHALTUNG_PLANEN.md](steckbriefe/BUCHHALTUNG_PLANEN.md) | bestätigt und umgesetzt 18.12.2026 |
| Buchhaltung: Abschluss | [steckbriefe/BUCHHALTUNG_ABSCHLUSS.md](steckbriefe/BUCHHALTUNG_ABSCHLUSS.md) | bestätigt und umgesetzt 18.12.2026 |
| Buchung (Detail, Erfassen, Bearbeiten) | [steckbriefe/BUCHUNG.md](steckbriefe/BUCHUNG.md) | bestätigt und umgesetzt 18.12.2026 |
| Kontoauszug prüfen, Zahlung zuordnen | [steckbriefe/KONTOAUSZUG.md](steckbriefe/KONTOAUSZUG.md) | bestätigt und umgesetzt 18.12.2026 |
| Beleg einreichen, Meine Belege, Kontenplan | [steckbriefe/BELEGE_KONTENPLAN.md](steckbriefe/BELEGE_KONTENPLAN.md) | bestätigt und umgesetzt 18.12.2026 |
| **UX-6 Übersicht** (v1 gegen v2, Wege A–C, Fragen M1–M15, N1–N12) | [steckbriefe/UX6_UEBERSICHT.md](steckbriefe/UX6_UEBERSICHT.md) | entschieden 20.12.2026 (Weg C) |
| Merch: Datenmodell, Schritte, Beträge, Migration | [steckbriefe/MERCH_DATENMODELL.md](steckbriefe/MERCH_DATENMODELL.md) | bestätigt und umgesetzt 20.12.2026 |
| Merch für Mitglieder (Merch, Runde, frühere Bestellung) | [steckbriefe/MERCH_MITGLIED.md](steckbriefe/MERCH_MITGLIED.md) | bestätigt und umgesetzt 20.12.2026 |
| Merch-Verwaltung (Übersicht, Runde, Formulare, Sortiment) | [steckbriefe/MERCH_VERWALTUNG.md](steckbriefe/MERCH_VERWALTUNG.md) | bestätigt und umgesetzt 20.12.2026 |
| Merch-Lieferausnahmen (UX-6b) | [steckbriefe/MERCH_LIEFERAUSNAHMEN.md](steckbriefe/MERCH_LIEFERAUSNAHMEN.md) | bestätigt und umgesetzt 24.12.2026, live (PR #42) |
| **Dokumente** (Liste, Ordner, Datei, Hochladen, Altlast Zuordnung) | [steckbriefe/DOKUMENTE.md](steckbriefe/DOKUMENTE.md) | bestätigt und umgesetzt 24.12.2026 |

Pro Paket ein eigener Branch, Staging-Test durch den Nutzer vor jedem Release.
