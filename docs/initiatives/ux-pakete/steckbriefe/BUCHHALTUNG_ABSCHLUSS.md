# Seitensteckbrief: Buchhaltung, Tab Abschluss und Prüffassungen

Stand: 18.12.2026. **UX-5, bestätigt 18.12.2026 (wie empfohlen), umgesetzt 18.12.2026.**
Seiten: `/accounting/?tab=abschluss` (Template `index.html`) und
`/accounting/year/<id>/revisions` (Template `revisions.html`).
Ebene 2 (Tab) bzw. 3 (Detail). Fragen: [Übersicht UX-5](UX5_UEBERSICHT.md).

## 1. Zweck

Das Geschäftsjahr zur Prüfung freigeben, prüfen, bestätigen und die Unterlagen
dazu finden.

**Hauptfrage Schatzmeister:** Was fehlt noch, bis der Revisor bestätigen kann?
**Hauptfrage Revisor:** Ist das Jahr bereit, und was habe ich angemerkt?

## 2. Hauptaktion je Zustand (in «Jetzt zu tun»)

| Zustand | Schatzmeister | Revisor | Andere Lesende |
|---|---|---|---|
| Offen | «Jahr zur Prüfung freigeben» (Dialog) | Satz «Wartet auf Freigabe durch den Schatzmeister.» | Satz |
| In Prüfung | Satz «Wartet auf Bestätigung durch die Revision.»; «Freigabe zurückziehen» unter Weitere Aktionen (Grund) | «Jahr bestätigen» (Dialog) | Satz |
| Abgeschlossen | «Abschluss rückgängig» unter Weitere Aktionen (Grund) | – | – |

Admin kann wie heute stellvertretend handeln (gleiche Knöpfe).

## 3. Aufbau (Ziel)

1. **Schrittleiste** (`.stepper`): Offen → In Prüfung → Abgeschlossen (B12).
2. **Jetzt zu tun** (`.next-step`): eine Hauptaktion je Rolle und Zustand.
3. **Revisionsbestätigung** (wenn vorhanden): Werteliste (bestätigt am, durch,
   Fassung) mit Link «Prüffassungen».
4. **Prüfanmerkungen** als Liste (Musterseite 28): je Anmerkung Text, Art
   (Beanstandung/Hinweis), Status (offen/erledigt), Buchung als Link, Autor
   [Spirit-Animal] [Rufname] · Datum; «Erledigt» für Berechtigte; Formular
   «Anmerkung erfassen» zugeklappt. Erledigte zugeklappt.
5. **Unterlagen** als Zeilen: Journal CSV, Jahresbericht PDF, Prüffassungen.
6. **Weitere Aktionen**: Zurückziehen / Rückgängig mit Pflichtgrund.

### Prüffassungen (`revisions.html`)

Seitenkopf per Makro «Prüffassungen 2026», «Zur Buchhaltung». Je Fassung ein
Aufklapper (Datum, Fassung, durch); Inhalt als Tabelle Konto · Betrag in CHF
statt Rohtext («Konto 12: 4200 Rp»). Gleiche gespeicherte Werte.

## 4. Infoliste

| # | Information heute | Empfehlung | Begründung / Ziel |
|---|---|---|---|
| 1 | Ablauf als `.billbro-workflow` | **Ändern** in `.stepper` | Baustein vom 13.12.; `.billbro-workflow` kann danach weg. |
| 2 | Mehrere Formulare sichtbar (freigeben, zurückziehen mit Grund, bestätigen, rückgängig mit Grund) | **Ändern:** eine Hauptaktion, Rest unter Weitere Aktionen | Konzept: Gefahrenaktionen versteckt. |
| 3 | `confirm()` bei Freigeben/Bestätigen | Bestätigungsdialog mit Folgensatz | Muster. |
| 4 | Karte Revisionsbestätigung | Sofort als Werteliste | – |
| 5 | Kommentare als info-row (eng) | **Ändern** Liste Prüfanmerkungen | Musterseite 28. |
| 6 | CSV/PDF in der Jahresklappe | **Verschieben** nach Unterlagen | Gehört zum Abschluss. |
| 7 | Prüffassungen ohne Makro-Kopf, Rohtext | Sofort, Tabelle | Lesbarkeit. |
| 8 | Name des Revisors aus gespeichertem Text | Unverändert anzeigen | Fachlicher Hinweis 5. |

## 5. Rollen

Unverändert (Rechte-Test): Freigeben/Zurückziehen/Rückgängig Schatzmeister und
Admin; Bestätigen Revisor und Admin; Anmerkungen Revisor, Schatzmeister,
Freigabe «bearbeiten», Admin; Revisionsbericht Revisor, Schatzmeister, Admin.

## 6. Offene Fragen

B12.
