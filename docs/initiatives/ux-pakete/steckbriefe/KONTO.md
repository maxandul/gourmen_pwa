# Seitensteckbrief: Kontoseiten Profil, Sicherheit, Einstellungen

Stand: 18.12.2026. **UX-4, bestätigt 18.12.2026 (wie empfohlen), umgesetzt 18.12.2026.** Form wie [Eventdetail](EVENTDETAIL.md).
Seiten im Kontomenü, Ebene 1, ohne markierten Bereich und ohne Zurück-Link (Regel 5):

| Seite | Adresse | Template / Route | Seitentyp |
|---|---|---|---|
| Profil | `/member/profile` | `member/profile.html`, `member.profile` | Formular mit Tabs |
| Sicherheit | `/member/security` | `member/security.html`, `member.security` | Hub (Statusgruppen) |
| Einstellungen | `/member/technical` | `member/technical.html`, `member.technical` | Hub (Statusgruppen) |

Fragen tragen die Nummern der [Übersicht UX-4](UX4_UEBERSICHT.md). Eine
**Statusgruppe** ist eine Card mit Titel, zwei bis drei Werten (Status als Text) und
höchstens einem Knopf unten (Musterseite 26).

---

## A. Profil

**Zweck:** eigene Angaben pflegen. **Hauptfrage:** Stimmt, was der Verein über mich
weiss (Kontakt, Grössen, Pass)?

**Hauptaktion:** je Tab genau ein «Speichern» am Formularende.

**Aufbau (Ziel):** Seitenkopf «Profil» (V11) → Tabs **Profildaten · Sensible Daten ·
Google-Konto** (V12) → je Tab ein Formular in Gruppen (Cards wie heute) → Speichern.

| # | Information heute | Empfehlung | Begründung / Ziel |
|---|---|---|---|
| 1 | Titel «Mein Profil» | **Ändern:** «Profil» | V11, wie im Kontomenü. |
| 2 | Tabs Profildaten / Sensible Daten (Sensible Daten fragt nach dem Passwort, Step-Up) | Sofort, dazu Tab «Google-Konto» | V12. |
| 3 | Gruppen Persönliche Daten, Adresse, Körperliche Daten, Kleidergrössen, Präferenzen, Sonstiges (je Card mit Icon) | Sofort | Formulargruppen sind Cards (Grundsatz 19). |
| 4 | Labels «Straße», «Kleidergröße Oberteil/Hosen/Cap» | **Ändern:** «Strasse», «Kleidergrösse …» | Kein Eszett. |
| 5 | Fehler: zusätzlich je Feld eine Meldung oben «vorname: …» | **Weg**; Fehler am Feld und Zusammenfassung (UX-1b-3) | Konzept 4. |
| 6 | Meldung «Profil erfolgreich aktualisiert» | «Profil gespeichert» | Konzept 4. |
| 7 | Karte «Google-Konto fuers Vereins-Drive» unter dem Speichern-Knopf, mit eigenem Formular und zweitem Hauptknopf; Status «noch nicht hinterlegt / verifiziert / Bestaetigung ausstehend»; «Verifikationsmail erneut senden» als Link mit verstecktem Formular | **Eigener Tab «Google-Konto»** (V12): Statusgruppe (Kontakt-Mail, Google-Adresse, Status) und Formular mit einem Knopf «Speichern und bestätigen» bzw. «Adresse ändern»; «Bestätigungsmail erneut senden» als Nebenknopf (echtes Formular) | Regel: höchstens eine Hauptaktion; Schreibweise. |
| 8 | Tab Sensible Daten: Hinweis «verschluesselt gespeichert» in einer Filter-Card | Satz über dem Formular, ohne Card (V15) | Grundsatz 19; das war der offene Punkt «Filter als Aufklapper im Profil». |
| 9 | Gruppen Reisepass, Personalausweis, Zusätzliche Informationen (Allergien) | Sofort; «Personalausweis» → «Identitätskarte» (V15) | Schweizer Begriff, wie Reisedokumente. |
| 10 | Meldung «Sensible Daten erfolgreich gespeichert» | «Sensible Daten gespeichert» | Konzept 4. |

---

## B. Sicherheit

**Zweck:** Ist mein Konto sicher, und wie ändere ich Passwort und 2FA?
**Hauptaktion:** keine im Seitenkopf; je Statusgruppe ein Knopf.

**Aufbau (Ziel):** Seitenkopf «Sicherheit» → Statusgruppen **Zwei-Faktor-Anmeldung**
(Status, aktiv seit; Knopf «2FA einrichten», wenn aus) · **Passwort** (zuletzt
geändert, Status; «Passwort ändern») · **Backup-Codes** (nur mit 2FA; verfügbar
n; «Backup-Codes anzeigen») · **Zusätzliche Zugriffe** (eigene Freigaben oder
«Keine»; Link «Verlauf ansehen») → Aufklapper «Tipps» → **Weitere Aktionen**
(nur mit 2FA: «2FA ausschalten»).

| # | Information heute | Empfehlung | Begründung / Ziel |
|---|---|---|---|
| 1 | Titel «Sicherheit & 2FA» | **Ändern:** «Sicherheit» | V11. |
| 2 | Link «Meine zusätzlichen Zugriffe» als loser Satz ganz oben | **Ändern:** Statusgruppe «Zusätzliche Zugriffe» mit den aktiven Freigaben | V13. Ziel führt mit «Zurück zu Sicherheit» zurück. |
| 3 | 2FA: Status «Aktiv»/«Nicht aktiv», «Aktiviert am», bei aus «Sicherheit: Niedrig» | Status mit Satz: «Aus – wir empfehlen die Zwei-Faktor-Anmeldung»; «Sicherheit: Niedrig» weg | Status als Text, kein Fachjargon. |
| 4 | Knopf «2FA deaktivieren» (rot) im Fuss der 2FA-Card | Unter «Weitere Aktionen» als «2FA ausschalten» mit Folgensatz | Regel 6 (V13). |
| 5 | Knopf «2FA aktivieren» | Sofort, Text «2FA einrichten» (wie Seitentitel der Einrichtung) | Einheitlich. |
| 6 | Passwort: letzte Änderung, Status «Aktuell»/«Änderung erforderlich», Knopf «Passwort ändern» | Sofort | – |
| 7 | Backup-Codes: Anzahl (zählt auch verbrauchte), Status, Knopf | Sofort; Anzahl nur **unverbrauchte** («7 von 10 übrig») | Zählfehler. |
| 8 | Card «Sicherheitshinweise» (5 Tipps) | Aufklapper «Tipps» ohne Card | Grundsatz 19/21: Hinweise nicht in Cards. |

---

## C. Einstellungen

**Zweck:** Wie kommt Gourmen zu mir (Push, Kalender, App), und was tun, wenn etwas
hakt? **Hauptaktion:** keine im Seitenkopf; je Statusgruppe ein Knopf.

**Aufbau (Ziel):** Seitenkopf «Einstellungen» → **Push-Benachrichtigungen**
(Statusgruppe; «Benachrichtigungen aktivieren» bzw. «Test-Push senden», Meldung
direkt darunter) → **Kalender-Abo** (Statusgruppe; Link, Kopieren; Anleitung als
Aufklapper; «Link neu erzeugen», «Abo ausschalten» unten) → **App auf dem
Homescreen** (Abschnittstitel, Satz, Aufklapper-Gruppe iPhone / Android) →
**Technik** (Abschnittstitel, Aufklapper «Details und Werkzeuge» mit Version,
Service Worker, Cache und den Knöpfen «Diagnose anzeigen», «App zurücksetzen»,
Meldung direkt darunter).

| # | Information heute | Empfehlung | Begründung / Ziel |
|---|---|---|---|
| 1 | Einleitungssatz «Hier passt du App, Push und Offline an …» | **Weg** | Der Seitentitel sagt es. |
| 2 | Hub-Zeile «Konto → Sicherheit» («Verwandte Bereiche») | **Weg** | Steht im Kontomenü (V14). |
| 3 | Card Kalender-Abo an erster Stelle | Zweite Stelle (V14); Anleitung bleibt als Aufklapper, aber unter der Card statt darin | Push ist die häufigste Absicht (Kommentar im Template sagt das schon). |
| 4 | Card Push: Erklärung, Entwicklungs-Hinweis (nur lokal), grüne Box «Push ist aktiv» mit Liste der Erinnerungen, gelbe Box «noch nicht aktiv», drei Statuszeilen, Knöpfe «Benachrichtigungen aktivieren», «Test-Push senden» | Statusgruppe zuerst; «Push ist aktiv» als Statuszeile statt Box, Liste der Erinnerungen als Aufklapper «Was kommt per Push?»; Test-Push nur, wenn Push aktiv | Ruhiger; Status als Text. |
| 5 | Meldung von «Test-Push senden» erscheint im zugeklappten Technik-Aufklapper und bleibt unsichtbar | **Fehler A-119:** Meldung direkt unter dem Knopf, sichtbar und vorgelesen | Muss. |
| 6 | Card «App auf dem Homescreen» mit Satz und zwei Aufklappern | Ohne Card: Abschnittstitel, Satz, Aufklapper-Gruppe (V14) | Grundsatz 19/21; offener Punkt «Konto → Technik». |
| 7 | Card «Technik und Offline» mit Satz und Aufklapper «Details und Werkzeuge» (Version, Service Worker, Scope, installiert, Netzwerk, Cache, zwei Knöpfe, Meldung) | Ohne Card: Abschnittstitel «Technik», Satz, Aufklapper; «Scope» weg (nur für Entwickler); Meldung sichtbar (A-119) | Grundsatz 19/21; A-119. |
| 8 | Text «standardmäßig» im Entwicklungs-Hinweis | «standardmässig» | Kein Eszett. |
| 9 | Dialoge «Link neu erzeugen?», «Kalender-Abo deaktivieren?» (eigene Dialogklasse) | Sofort (bestehender Dialog bleibt; Umstellung auf `.confirm-dialog` erst, wenn er ohnehin angefasst wird) | Kein Gewinn für Mitglieder. |

---

## Rollen

Jede Seite zeigt nur die eigenen Daten des angemeldeten Mitglieds, für alle
gleich. Sensible Daten weiterhin nur nach erneuter Passworteingabe (Step-Up).

## Offene Fragen

V11–V15 in der [Übersicht UX-4](UX4_UEBERSICHT.md).

## Befunde

A-119 (Technik-Status unsichtbar). A-002 (Rückweg eigene Zugriffe, Rest aus UX-1a).
A-084 (doppelte Profil-Mail, in U1 behoben) und A-085 (Zahlenfelder) mit den
bestehenden Tests nachprüfen.
