# Seitensteckbrief: Beleg einreichen, Meine Belege, Kontenplan

Stand: 18.12.2026. **UX-5, bestätigt 18.12.2026 (wie empfohlen), umgesetzt 18.12.2026.**
Fragen: [Übersicht UX-5](UX5_UEBERSICHT.md).

## A. Beleg einreichen

Seite `/accounting/receipt/upload` (`receipt_upload.html`), Ebene 4, Formular.
Für alle Mitglieder (Spesen, Quittungen).

**Hauptfrage:** Wie reiche ich meine Quittung schnell ein?

Aufbau (B15): Seitenkopf «Beleg einreichen», Rückweg «Meine Belege» bzw. «Zur
Buchung». Ein Formular: Foto aufnehmen / Datei wählen (wie heute), Anzeige-Name,
Kommentar, Aufklapper «Event, Kategorie, Buchung (optional)»; am Ende
«Beleg einreichen». Der Prüfschritt (zweiter Schritt) entfällt. Mitglieder
sehen wie heute keine Buchungsauswahl; nach dem Einreichen «Meine Belege»
(A-072 nachgeprüft, erledigt).

| # | Heute | Empfehlung | Grund |
|---|---|---|---|
| 1 | Zwei Schritte (Datei, dann Angaben) per JS | Ein Formular | Konzept 2.7. |
| 2 | Felder Event/Kategorie immer sichtbar | Zugeklappt (optional) | Fokus auf Foto + Name. |

## B. Meine Belege

Seite `/member/receipts` (`templates/member/receipts.html`), Ebene 2, Liste.
Alle Mitglieder sehen ihre eigenen Belege.

Aufbau (B18): Seitenkopf «Meine Belege», Hauptaktion «Beleg einreichen»;
`.list-switch`: Handy Zeilen (Name, Status rechts «offen/verbucht», darunter
Datum · Vorschlag), Computer Tabelle mit gekürztem Dateinamen. Leer: Satz
«Du hast noch keine Belege eingereicht.» statt Card.

| # | Heute | Empfehlung | Grund |
|---|---|---|---|
| 1 | Tabelle mit fixer 1. Spalte, langer Dateiname verdeckt alles | Zeilen auf dem Handy | A-123. |
| 2 | Leerzustand als Card | Satz | Konzept 4. |

## C. Kontenplan, Konto anlegen und bearbeiten

Seiten `/accounting/accounts` (heute Weiterleitung auf Tab, künftig eigene
Seite), neu `/accounting/accounts/new` (Formular), `/accounting/accounts/<id>/edit`
(`account_edit.html`). Ebene 3/4. Nur Schreibende.

Aufbau (B17): Seitenkopf «Kontenplan», «Zur Buchhaltung», Hauptaktion «Konto
anlegen» (eigene Formularseite, gleiches Formular wie Bearbeiten). Tabelle
Nummer (Link zum Bearbeiten, fix links), Name, Art, Gruppe, Status
(«inaktiv» als Text); kein Knopf pro Zeile. Auf dem Handy wischbar mit
Mindestbreite der ersten Spalte. Das Anlegen sendet an dieselbe Adresse wie
heute (POST `/accounting/accounts`).

| # | Heute | Empfehlung | Grund |
|---|---|---|---|
| 1 | Tab Kontenplan mit Formular «Konto anlegen» über der Tabelle | Eigene Seite, Formular eigene Seite | Verwaltungsaufgabe, Okt.-Entscheid. |
| 2 | Knopf «Bearbeiten» je Zeile | Nummer als Link | Konzept 2.4. |
| 3 | Altseiten `accounts.html`, `stats.html` (unbenutzt) | Löschen | Aufräumen (B18). |

## Rollen

Beleg einreichen und Meine Belege: alle angemeldeten Mitglieder (unverändert).
Kontenplan: nur Schreibende (unverändert). Neue Adressen mit derselben Prüfung.

## Offene Fragen

B15, B17, B18.
