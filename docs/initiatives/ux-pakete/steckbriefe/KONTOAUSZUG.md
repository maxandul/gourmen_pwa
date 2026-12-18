# Seitensteckbrief: Kontoauszug prüfen, Zahlung zuordnen, Zuordnung zurücknehmen

Stand: 18.12.2026. **UX-5, bestätigt 18.12.2026 (wie empfohlen), umgesetzt 18.12.2026.**
Seiten: `/accounting/import/review` (`import_review.html`),
`/accounting/import/tx/<id>/allocations` (`payment_allocations.html`),
Zuordnung zurücknehmen (`allocation_reverse.html`).
Ebene 4, Seitentyp **Warteschlange** (Konzept 2.9) bzw. Formular.
Fragen: [Übersicht UX-5](UX5_UEBERSICHT.md).

## 1. Zweck

Jede Bewegung eines importierten Kontoauszugs einmal entscheiden: verbuchen
(mit Zuordnung zu offenen Posten), aufteilen oder ignorieren.

**Hauptfrage Schatzmeister:** Was ist diese Zahlung, und wohin gehört sie?

## 2. Hauptaktion je Zustand

| Zustand | Anzeige |
|---|---|
| Bewegung offen | «Verbuchen und weiter» (B16) |
| Unklar | «Überspringen» (Nebenknopf), «Vorherige» |
| Keine offenen Bewegungen | «Alle Bewegungen geprüft.» mit Link «Zur Buchhaltung» |

## 3. Aufbau (Ziel)

1. **Seitenkopf** «Kontoauszug prüfen», «Zur Buchhaltung», Statuszeile
   Dateiname gekürzt.
2. **Warteschlangenkopf** (`.queue-head`): «Bewegung 1 von 3», Fortschritt.
3. **Bewegung im Fokus**: Datum, Betrag (gross, Vorzeichen), Buchungstext,
   Zahlungszweck, Gegenpartei; Vorschlag der App (Konto, Mitglied) wie heute.
4. **Formular wie heute** (Konto, Mitglied, Posten, Beschreibung); offene Posten
   des Mitglieds nur mit Werten ungleich 0.
5. **Aktionen** (`.queue-actions`): «Verbuchen und weiter», «Überspringen»,
   «Vorherige». Unter «Weitere Möglichkeiten»: Teilbeträge/Rückzahlung,
   «Ignorieren» (Dialog). Unter «Weitere Aktionen»: «Import löschen».

Die Position steht in der Adresse (`?pos=2`); «Verbuchen und weiter» springt
nach dem Speichern zur nächsten offenen Bewegung. Die Formulare senden an
dieselben Adressen wie heute; nur die Rücksprungadresse bekommt die Position.

**Zahlung zuordnen** (`payment_allocations.html`): Seitenkopf per Makro, oben
die Bewegung als Werteliste, darunter die Zuordnungen als Liste, Formular am
Ende. **Zuordnung zurücknehmen**: Seitenkopf per Makro, Folgensatz, Grund,
Knopf in Gefahrenfarbe.

## 4. Infoliste

| # | Information heute | Empfehlung | Begründung / Ziel |
|---|---|---|---|
| 1 | Alle offenen Bewegungen untereinander als lange Karten | **Ändern:** eine im Fokus (B16) | Konzept 2.9. |
| 2 | Zuordnungszeilen mit 0.00 | Nur Werte ≠ 0 | Ruhiger. |
| 3 | «Ignorieren» als gleichwertiger Knopf, `confirm()` | Unter «Weitere Möglichkeiten», Dialog | Seltener Fall. |
| 4 | Rückweg «Zurück zum Kontoabgleich» | «Zur Buchhaltung» | Einheitlich. |
| 5 | `allocation_reverse.html` ohne Makro | Sofort per Makro | – |

## 5. Rollen

Nur Schreibende, wie heute. Keine Änderung an Abgleich- oder Zuordnungslogik.

## 6. Offene Fragen

B16.
