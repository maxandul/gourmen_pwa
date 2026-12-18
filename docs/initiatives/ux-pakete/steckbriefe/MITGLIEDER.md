# Seitensteckbrief: Mitglieder (Liste)

Stand: 18.12.2026. **UX-4, bestätigt 18.12.2026 (wie empfohlen), umgesetzt 18.12.2026.** Form wie [Eventdetail](EVENTDETAIL.md).
Seite: `/admin/members` (Template `templates/admin/members.html`, Route `admin.members`).
Ebene 2, Seitentyp **Liste**, Muster «Finden und öffnen» (Konzept 2.4 und 5).
Fragen tragen die Nummern der [Übersicht UX-4](UX4_UEBERSICHT.md).

## 1. Zweck

Ein Mitglied finden und öffnen.

**Hauptfrage Mitglied:** Wie erreiche ich jemanden (Telefon, E-Mail)?
**Hauptfrage Admin:** Wen muss ich bearbeiten oder einladen, und ist irgendwo
etwas offen (Drive)?

## 2. Hauptaktion je Zustand

| Zustand | Anzeige |
|---|---|
| Admin | «Mitglied erfassen» im Seitenkopf (V6) |
| Mitglied | keine Hauptaktion |
| Admin, Drive-Aufgaben offen | Hinweis über der Liste «Drive-Aufgaben offen 1», je Mitglied eine Zeile zum Mitglied (V4) |

## 3. Aufbau (Ziel)

1. **Seitenkopf** «Mitglieder», «Zurück zu Verein», Statuszeile «11 aktiv ·
   1 ausgetreten» (V3), Admin: «Mitglied erfassen».
2. Admin: Hinweis offene Drive-Aufgaben (nur wenn welche offen sind).
3. **Liste der aktiven Mitglieder** (`.list-switch`): Handy `.item-list` (Name,
   Funktion rechts, darunter Telefon · E-Mail); ab 650 px Tabelle Name (Link mit
   Pfeil), Vorname, Nachname, Funktion, Telefon, E-Mail, Status (V5). Sortierung
   wie heute nach Nachname, Vorname (`docs/DOMAIN.md`: technische Sortierung).
4. **Ausgetreten** als zugeklappter Aufklapper mit Anzahl rechts, darin dieselbe
   Liste (V6).

Zeile antippen öffnet das Mitglied. Kein Knopf pro Zeile (Konzept 2.4).

## 4. Infoliste

| # | Information heute | Empfehlung | Begründung / Ziel |
|---|---|---|---|
| 1 | Seitenkopf «Mitglieder», «Zurück zu Verein» | Sofort | – |
| 2 | Knopf «Neues Mitglied» (Admin) | Sofort, Text «Mitglied erfassen» | Wie «Event erfassen». |
| 3 | Spalte Rufname (als [Spirit-Animal] [Rufname], fix links) | Sofort, als Link zum Mitglied | Konzept 5: erste Spalte öffnet das Detail. |
| 4 | Spalten Vorname, Nachname | Sofort (Ausnahme laut `DOMAIN.md`) | Handy: nur auf der Detailseite. |
| 5 | Spalte Funktion | Sofort | – |
| 6 | Spalten E-Mail, Telefon | Sofort | Hauptfrage Mitglied. |
| 7 | Spalte Status: Chips Admin, Aktiv/Inaktiv, Vorstand | Sofort, «Aktiv» entfällt (die Liste zeigt Aktive; Ausgetretene stehen getrennt) | Ruhiger; Status als Text. |
| 8 | Spalten Geboren, Nationalität, Adresse, Beitritt, Grösse, Gewicht, Schuh, Kleider, Zimmerwunsch, Spirit Animal, Führerschein | **Auf Nachfrage:** nur noch auf der Detailseite | 19 Spalten sind auf keinem Bildschirm lesbar; Leserecht bleibt gleich (V5, V16). |
| 9 | Fünf bzw. sechs Knöpfe pro Zeile: Bearbeiten, Sensible Daten, Sicherheit, Zusätzliche Zugriffe, Wiederherstellungslinks (Admin), Reisedokumente (Reiserecht) | **Weg** aus der Liste, alle auf der Detailseite | Konzept 1.1 und 2.4. |
| 10 | Ausgetretene gedimmt zwischen den Aktiven | **Ändern:** zugeklappt unten | V6. |
| 11 | Fehlt: Zahl der Aktiven | **Neu** in der Statuszeile | Ersetzt die Kennzahl des Admin-Bereichs (V3). |
| 12 | Fehlt: offene Drive-Aufgaben (stehen heute im Admin-Bereich) | **Neu** als Hinweis für Admins | V4. |
| 13 | Leerzustand | «Noch keine Mitglieder.» | Konzept 4 (kommt praktisch nie vor). |

## 5. Rollen

Lesen wie heute alle aktiven Mitglieder; «Mitglied erfassen» und der
Drive-Hinweis nur Admins. Die Liste zeigt keine neuen Daten.

## 6. Offene Fragen

V3–V6 und V16 in der [Übersicht UX-4](UX4_UEBERSICHT.md).

## 7. Befunde

Konzept 1.1 («fünf Aktionsknöpfe pro Zeile statt Detailseite»).
