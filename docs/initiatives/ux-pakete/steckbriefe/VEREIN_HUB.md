# Seitensteckbrief: Verein (Hub) und Admin-Bereich

Stand: 18.12.2026. **UX-4, bestätigt 18.12.2026 (wie empfohlen), umgesetzt 18.12.2026.** Form wie [Eventdetail](EVENTDETAIL.md).
Seiten: `/member/` (Template `templates/member/index.html`, Route `member.index`) und
`/admin/` (`templates/admin/index.html`, `admin.index`, entfällt).
Ebene 1, Seitentyp **Hub** (Konzept 2.2). Fragen tragen die Nummern der
[Übersicht UX-4](UX4_UEBERSICHT.md).

## 1. Zweck

Einstieg in alles, was den Verein als Organisation betrifft.

**Hauptfrage Mitglied:** Wo finde ich Shop, Belege, Dokumente und die Kontakte?
**Hauptfrage Vorstand/Admin:** Wo verwalte ich Mitglieder, Buchhaltung, Merch, und
muss ich gerade etwas tun?

## 2. Hauptaktion je Zustand

Keine Hauptaktion (Hub). Was zu tun ist, zeigt eine kleine Zahl rechts in der
Zeile (V2).

## 3. Aufbau (Ziel)

1. **Seitenkopf** «Verein», ohne Zurück-Link, ohne Statuszeile.
2. **Für mich**: Merch-Shop · Meine Belege · Dokumente (nur wenn das Drive
   eingeschaltet ist).
3. **Verwaltung**: Mitglieder (alle; für Admins «1 Drive-Aufgabe», wenn offen) ·
   Buchhaltung (Leserecht) · Merch-Verwaltung (Merch-Recht; «2 offen»).

Kein zweiter Hub, keine Kennzahlen (Regel 1, Konzept 2.2).

## 4. Infoliste

| # | Information heute | Empfehlung | Begründung / Ziel |
|---|---|---|---|
| 1 | Seitenkopf «Verein» | Sofort, unverändert | – |
| 2 | Gruppe «Member» | **Ändern:** «Für mich» | Konzept 1.1, Regel 1. |
| 3 | Zeile «Merch – Shop und Bestellungen» | Sofort, Titel «Merch-Shop» | Unterscheidet sich von «Merch-Verwaltung». |
| 4 | Zeile «Meine Belege – Quittungen einreichen und Status verfolgen» | Sofort | – |
| 5 | Zeile «Dokumente»; ohne Drive grau «Bald verfügbar» | Sofort; ohne Drive **weglassen** | Konzept 4: nichts zeigen, was man nicht nutzen kann. |
| 6 | Gruppe «Vereinsverwaltung» | **Ändern:** «Verwaltung» | Konzept 2.2. |
| 7 | Zeile «Übersicht – Zahlen und Einstieg Admin-Bereich» | **Weg** | Regel 1: nur eine Hub-Ebene (V3). |
| 8 | Zeile «Mitglieder – Mitgliederliste; Bearbeiten nur für Admins» | Sofort (für alle, V1); Beschreibung je Rolle: «Kontakte und Angaben» bzw. Admins «Verwalten, einladen, Zugänge» | Kein Rechtehinweis als Beschreibung. |
| 9 | Zeile «Merch-Verwaltung» (Merch-Recht) | Sofort; rechts «n offen», wenn Bestellungen offen sind (V2) | Konzept 2.2. |
| 10 | Zeile «Buchhaltung» (Leserecht) | Sofort | – |
| 11 | Zeile «GV-Protokoll – Coming soon» | **Weg** | Platzhalter (Konzept 4). |

### Admin-Bereich `/admin/` (entfällt)

| # | Information heute | Empfehlung | Ziel |
|---|---|---|---|
| A1 | Seitenkopf «Admin-Bereich», «Zurück zu Verein» | **Weg**, Adresse leitet auf Verein weiter | Regel 1. |
| A2 | Hinweis für Nicht-Admins «Bearbeiten … nur für Admins» | **Weg** | Konzept 4: Aktionen, die man nie haben kann, nicht zeigen statt erklären. |
| A3 | Karte Mitglieder: «Aktive», «Admins», «Kommend», «Saison 2026: n Events erfasst», Knopf «Mitglieder verwalten» | «Aktive» als Statuszeile der Mitgliederliste; Rest **weg** (V3) | Kennzahlen gehören in ihre Bereiche. |
| A4 | Karte Merch: «Artikel aktiv», «Offen», «CHF Gewinn», Knopf «Merch verwalten» (für alle sichtbar, endete ohne Merch-Recht in 403) | «Offen» als Zahl in der Hub-Zeile; «Artikel aktiv» und «Gewinn» mit UX-6 in die Merch-Verwaltung (V3) | Fehlerhafter Link fällt weg. |
| A5 | «Offene Drive-Aufgaben» (Admins): je Aufgabe Karte mit Google-Adresse, Drive-ID, Status, Versuche, Fehler, Knopf «Offene Aufgaben dieses Mitglieds erneut ausführen» | Hinweis über der Mitgliederliste, Details und Knopf beim Mitglied (V4) | Konzept 1.1: Drive-Aufgaben → Mitglieder. |
| A6 | «Drive-Re-Sync» (Admins, Drive an): Erklärung und Knopf «Re-Sync jetzt starten» mit `confirm()` | Auf die Seite Dokumente als «Drive abgleichen» unter «Weitere Aktionen» (V4); Bestätigungsdialog statt `confirm()` | Gehört fachlich zu den Dokumenten. |

## 5. Rollen

Alle sehen «Für mich» und die Zeile Mitglieder. Buchhaltung und Merch-Verwaltung
erscheinen nur mit dem jeweiligen Recht (unverändert). Die Weiterleitungen von
Drive-Wiederholung, Mail-Test und Re-Sync, die heute auf `/admin/` führen, zeigen
auf das Mitglied, Verein bzw. Dokumente.

## 6. Offene Fragen

V1–V4 in der [Übersicht UX-4](UX4_UEBERSICHT.md).

## 7. Befunde

Konzept 1.1 und 7.2 («Hub im Hub»). Keine eigene Befundnummer.
