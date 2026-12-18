# Seitensteckbrief: Buchung (Detail, erfassen, bearbeiten)

Stand: 18.12.2026. **UX-5, bestätigt 18.12.2026 (wie empfohlen), umgesetzt 18.12.2026.**
Seiten: `/accounting/booking/<id>` (`booking_detail.html`),
`/accounting/booking/new` (`booking_new.html`), neu `/accounting/booking/<id>/edit`
als Formularseite (heute nur Ziel des Formulars im Detail).
Ebene 3 (Detail) und 4 (Formular). Fragen: [Übersicht UX-5](UX5_UEBERSICHT.md).

## 1. Zweck

Eine Buchung nachvollziehen (Konto, Betrag, Beleg, Herkunft) und bei Bedarf
korrigieren oder neu erfassen.

**Hauptfrage Revisor:** Stimmt die Buchung, und ist ein Beleg da?
**Hauptfrage Schatzmeister:** Muss ich etwas korrigieren oder einen Beleg verknüpfen?

## 2. Hauptaktion je Zustand

| Zustand | Anzeige |
|---|---|
| Schatzmeister, Jahr offen, manuelle Buchung | «Bearbeiten» im Seitenkopf → eigene Seite (B13) |
| Buchung aus Kontoauszug | kein «Bearbeiten»; Satz wie heute («Freies Bearbeiten ist gesperrt …») mit Link zur Bankbewegung |
| Jahr in Prüfung/abgeschlossen, Revisor | keine Hauptaktion |

## 3. Aufbau (Ziel)

**Detail:** Seitenkopf «Buchung» mit Beschreibung als Titel, «Zur Buchhaltung»,
Statuszeile «Ausgabe · 10.10.2026 · Jahr offen». Card mit `.summary-list`
(Datum, Betrag, Konto, Event, Mitglied, Herkunft, erfasst von). Belege als
Zeilen (öffnen den Beleg) mit «Beleg verknüpfen»/«Beleg hochladen» als
Nebenknöpfe. Prüfanmerkungen wie im Abschluss. Hinweise zu Bankzuordnung,
Rückzahlung und zurückgenommener Importbuchung bleiben als kurze Sätze mit
Link (Inhalt wie heute). Löschen gibt es heute nicht und kommt nicht dazu.

**Erfassen / Bearbeiten** (B14): ein Formular statt drei Klick-Schritten.
Gruppe «Buchung» (Datum, Beschreibung, Betrag, Richtung, Konto), Gruppe
«Zuordnung» (Event, Mitglied, Beleg), am Ende «Buchung erfassen» bzw.
«Speichern» und «Abbrechen». Kommt man von einem Beleg, steht dieser oben als
Werteliste. Felder, Prüfungen und Speicherlogik unverändert.

## 4. Infoliste

| # | Information heute | Empfehlung | Begründung / Ziel |
|---|---|---|---|
| 1 | Inline-Karte «Bearbeiten» auf der Detailseite | **Ändern:** eigene Seite (GET auf bestehende Adresse) | Konzept Regel 6. |
| 2 | Daten als info-row | Sofort als `.summary-list` | Baustein. |
| 3 | Belege mit Knöpfen | Zeilen, Knöpfe als Nebenknöpfe | Konzept 2.4. |
| 4 | Kommentare | Liste Prüfanmerkungen | Musterseite 28. |
| 5 | «Buchung erfassen» in 3 Schritten (JS) | **Ändern:** ein Formular | Konzept 2.7. |
| 6 | Rückweg «Zurück zum Journal» | «Zur Buchhaltung» (Journal-Tab) | Einheitlich. |

## 5. Rollen

Detail lesen: alle Finanzrollen. Erfassen, Bearbeiten, Belege verknüpfen: nur
Schreibende. Die neue GET-Adresse `/booking/<id>/edit` nutzt dieselbe Prüfung
wie das Speichern; der Rechte-Test belegt es.

## 6. Offene Fragen

B13, B14.
