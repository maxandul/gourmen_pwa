# Seitensteckbrief: Mitglied (Detail, neu) und seine Unterseiten

Stand: 18.12.2026. **UX-4, bestätigt 18.12.2026 (wie empfohlen), umgesetzt 18.12.2026.** Form wie [Eventdetail](EVENTDETAIL.md).
Seite: `/admin/members/<id>` (neu, Route `admin.member_detail`, Template
`templates/admin/member_detail.html`). Ebene 3, Seitentyp **Detail** (Konzept 2.6).
Fragen tragen die Nummern der [Übersicht UX-4](UX4_UEBERSICHT.md).

## 1. Zweck

Alles zu einem Mitglied an einem Ort: Angaben lesen, und für Admins Zugang und
Sicherheit prüfen und verwalten. Ersetzt die fünf Knöpfe pro Zeile der Liste und
die Seite «Sicherheitsübersicht».

**Hauptfrage Mitglied:** Wie erreiche ich die Person, welche Grösse, welcher Zimmerwunsch?
**Hauptfrage Admin:** Kommt die Person in die App (Einladung, 2FA, Passwort), hat
sie die richtigen Zugriffe, und muss ich etwas tun?

## 2. Hauptaktion je Zustand

| Zustand | Anzeige |
|---|---|
| Mitglied schaut | keine Hauptaktion |
| Admin | «Bearbeiten» im Seitenkopf (`btn--outline`, wie beim Event) |
| Admin, Einladung möglich und nie angenommen | Zeile «Einladung» zeigt «Nicht angenommen» rechts |
| Admin, Drive-Aufgabe offen | Abschnitt «Vereins-Drive» mit Status und «Erneut ausführen» |

## 3. Aufbau (Ziel)

1. **Seitenkopf**: «Zurück zu Mitglieder», Titel [Spirit-Animal] [Rufname],
   Statuszeile «Vereinspräsident · Vorstand · Admin» (ohne Funktion «Mitglied»;
   Ausgetretene «Ausgetreten»), Admin: «Bearbeiten».
2. **Kontakt** (Card, Werteliste): E-Mail (Link), Telefon (Link), Adresse.
3. **Person** (Card): Vorname, Nachname, Geburtsdatum, Nationalität.
4. **Verein** (Card): Funktion, Vorstand, Beitritt.
5. **Grössen und Vorlieben** (Card): Körpergrösse, Gewicht, Schuhgrösse, Kleider
   (Oberteil, Hosen, Cap), Zimmerwunsch, Führerschein.
   Leere Angaben stehen als «–» (nicht weglassen, damit man sieht, was fehlt).
6. **Reisedokumente** (nur Reiserecht): eine Zeile zur bestehenden Seite (Step-Up).
7. **Zugang und Sicherheit** (nur Admins), Zeilen wie im Hub mit Status rechts:
   - Sensible Daten → `…/sensitive` (Step-Up) · «hinterlegt» / «leer»
   - Zusätzliche Zugriffe → `…/area-permissions` · «Reisedokumente lesen» bzw. «keine»
   - Einladung → `…/onboarding` · Versandstatus
   - Wiederherstellungslinks → `…/recovery-links` · Anzahl
   - Werte ohne eigene Seite: 2FA (aktiv seit / aus), Backup-Codes (n von 10),
     Passwort zuletzt geändert, Kalender-Abo (aktiv seit / aus)
   - Aufklapper «Letzte Aktionen 10» (heute «Letzte Sicherheits-Events», V9)
8. **Vereins-Drive** (nur Admins): Google-Adresse und Status (verifiziert /
   ausstehend / fehlt); bei offener Aufgabe Status, Versuche, Fehlertext und
   «Erneut ausführen» (bisher im Admin-Bereich, V4).
9. **Weitere Aktionen** (nur Admins, zugeklappt): «Passwort zurücksetzen» (Folge:
   neues Passwort, Mitglied muss es beim nächsten Login ändern) und «2FA
   zurücksetzen» (Folge: 2FA und Backup-Codes gelöscht, Anmeldungen beendet).
   Beide führen auf die bestehenden Bestätigungsseiten (V10).

## 4. Infoliste

Herkunft: Tabellenzeile der Liste, `admin/member_security_overview.html`,
`admin/edit_member_enhanced.html` (Kalender), `admin/index.html` (Drive).

| # | Information heute | Wo heute | Empfehlung |
|---|---|---|---|
| 1 | Rufname, Vorname, Nachname | Liste | Sofort: Titel bzw. Card Person |
| 2 | E-Mail, Telefon, Adresse | Liste | Sofort: Card Kontakt, E-Mail und Telefon als Link |
| 3 | Geboren, Nationalität | Liste | Sofort: Card Person |
| 4 | Funktion, Beitritt, Chip Vorstand | Liste | Sofort: Statuszeile und Card Verein |
| 5 | Grösse, Gewicht, Schuh, Kleider, Zimmerwunsch, Führerschein | Liste | Sofort: Card Grössen und Vorlieben |
| 6 | Spirit Animal (eigene Spalte) | Liste | Steht im Titel; keine eigene Zeile |
| 7 | Chips Admin, Aktiv/Inaktiv | Liste, Sicherheitsübersicht | Statuszeile («Admin», «Ausgetreten») |
| 8 | Knöpfe Bearbeiten, Sensible Daten, Sicherheit, Zusätzliche Zugriffe, Wiederherstellungslinks, Reisedokumente | Liste | Bearbeiten im Seitenkopf; Rest als Zeilen (Abschnitte 6–7) |
| 9 | Link «Einladungsstatus und erneuter Versand» | oben im Bearbeiten-Formular | Zeile «Einladung» mit Status |
| 10 | Card «Persönlicher Kalender-Feed: aktiv seit …» | im Bearbeiten-Formular (gehört nicht ins Formular) | Wert im Abschnitt Zugang |
| 11 | 2FA-Status, aktiviert, zuletzt verifiziert | Sicherheitsübersicht | Wert im Abschnitt Zugang |
| 12 | Backup-Codes «n von 10» und **erste 3 Hash-Anfänge** | Sicherheitsübersicht | Anzahl sofort; Hash-Anfänge **weg** |
| 13 | «Letzte Sicherheits-Events» (10 letzte Aktionen mit IP, Admin-ID) | Sicherheitsübersicht | Aufklapper «Letzte Aktionen», Admin als Name statt ID (V9) |
| 14 | Card «Admin-Aktionen»: Passwort zurücksetzen, 2FA zurücksetzen (rot) | Sicherheitsübersicht | Unter «Weitere Aktionen» (V10) |
| 15 | Offene Drive-Aufgaben | Admin-Bereich | Abschnitt Vereins-Drive (V4) |
| 16 | Fehlt: Passwort zuletzt geändert, Google-Adresse und deren Status | – | **Neu** für Admins (Daten vorhanden, nur Admin) |
| 17 | Fehlt: ob sensible Daten hinterlegt sind | – | **Neu** für Admins als «hinterlegt»/«leer» (ohne Entschlüsseln, kein Audit-Eintrag) |

## 5. Rollen

| Rolle | sieht |
|---|---|
| Aktives Mitglied | Abschnitte 1–5 (dieselben Angaben wie heute in der Liste) |
| Reiserecht (`travel_documents`: Admin, Reisekommissar, Freigabe) | zusätzlich Abschnitt 6 |
| Admin | alles |

## 6. Offene Fragen

V7–V10 in der [Übersicht UX-4](UX4_UEBERSICHT.md).

## 7. Befunde

Konzept 1.1 («Mitglied (neu) fehlt»). A-084 (doppelte Mail), A-085 (Zahlenfelder),
A-139 (Einladung vor Speicherung) beim Umbau mit den bestehenden Tests nachprüfen.

## 8. Unterseiten (Ebene 4): was sich ändert

Rechte und Abläufe bleiben; nur Rückweg, Titel und Ziel nach dem Speichern.

| Seite | Heute | Ziel |
|---|---|---|
| Mitglied erfassen `…/new` | «Neues Mitglied erstellen», danach zur Liste | Titel «Mitglied erfassen», danach **zum neuen Mitglied**; «Zurück zu Mitglieder» |
| Mitglied bearbeiten `…/edit` | «Zurück zur Mitgliederliste», danach zur Liste, Meldung «Mitglied erfolgreich bearbeitet»; Einladungslink oben, Kalender-Card im Formular | «Zum Mitglied», danach zum Mitglied, «Mitglied gespeichert»; Einladungslink und Kalender-Card weg (stehen auf dem Mitglied); Abbrechen zum Mitglied |
| Sensible Daten `…/sensitive` | «Zurück zur Mitgliederliste», bleibt nach Speichern auf sich | «Zum Mitglied», danach zum Mitglied, «Sensible Daten gespeichert» |
| Reisedokumente `…/travel-documents` | «Zurück zur Mitgliederliste» | «Zum Mitglied» |
| Zusätzliche Zugriffe `…/area-permissions` | «Zurück» (Admin zur Liste, sonst zu Sicherheit); markiert Verein auch für die eigenen | Admin: «Zum Mitglied»; eigene: «Zurück zu Sicherheit» ohne markierten Bereich |
| Einladung `…/onboarding` | «Zurück zum Mitglied» → Bearbeiten-Formular | «Zum Mitglied» → Detail |
| Wiederherstellungslinks `…/recovery-links` | kein Zurück-Link, unten Knopf «Mitglieder» | «Zum Mitglied», Knopf unten weg |
| Passwort / 2FA zurücksetzen | «Zurück zur Sicherheitsübersicht» | «Zum Mitglied»; danach zum Mitglied |
| Temporäres Passwort | «Zurück zur Mitgliederliste» | unverändert (Seite zeigt das Passwort genau einmal) |
| Sicherheitsübersicht `…/security-overview` | eigene Seite | leitet aufs Mitglied weiter (V9) |
