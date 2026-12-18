# UX-4 Verein und Konto: Übersicht der Seitensteckbriefe

Stand: 18.12.2026. **Bestätigt und umgesetzt (18.12.2026).** Empfehlungen V1–V15 vom Nutzer «wie empfohlen»
(18.12.2026), V12 Variante A (Tab «Google-Konto» im Profil); V16: «passt so», kein
offener Punkt. Branch `claude/ux4-verein-konto` (von master `5587ac1`, PWA 3.18.0).
Form wie [UX-3](UX3_UEBERSICHT.md).

So liest man ihn: Die Kernaussagen sagen in wenigen Sätzen, was sich ändert. Die
Fragen V1–V16 unten haben je eine Empfehlung; du antwortest nur dort, wo du anders
entscheiden willst. Details je Seite stehen in den vier Steckbriefen.

## Seiten des Bereichs

| Seite | Adresse | Ebene / Seitentyp | Steckbrief |
|---|---|---|---|
| Verein | `/member/` | 1 / Hub | [VEREIN_HUB](VEREIN_HUB.md) |
| Admin-Bereich | `/admin/` | (2) / zweiter Hub | **entfällt**, leitet auf Verein weiter ([VEREIN_HUB](VEREIN_HUB.md)) |
| Mitglieder | `/admin/members` | 2 / Liste | [MITGLIEDER](MITGLIEDER.md) |
| Mitglied (neu) | `/admin/members/<id>` | 3 / Detail | [MITGLIED_DETAIL](MITGLIED_DETAIL.md) |
| Mitglied erfassen / bearbeiten, Sensible Daten, Reisedokumente, Zugriffe, Einladung, Wiederherstellungslinks, Passwort/2FA zurücksetzen | `/admin/members/…` | 4 / Formular | [MITGLIED_DETAIL](MITGLIED_DETAIL.md), Abschnitt 8 |
| Profil, Sicherheit, Einstellungen | `/member/profile`, `/member/security`, `/member/technical` | 1 / Formular mit Tabs bzw. Hub (Statusgruppen) | [KONTO](KONTO.md) |

Nicht in UX-4: Buchhaltung (UX-5), Merch-Shop und Merch-Verwaltung (UX-6),
Dokumente (UX-7), Meine Belege (unverändert). Private Erinnerungen sind in einem
eigenen Paket am 18.12.2026 entfernt worden.

## Kernaussagen je Seite

**Verein.** Ein Hub statt zwei. Gruppe «Für mich» (Merch-Shop, Meine Belege,
Dokumente) und «Verwaltung» (Mitglieder für alle; Buchhaltung und Merch-Verwaltung
nur mit Rolle). «Admin-Bereich» und «GV-Protokoll – Coming soon» verschwinden;
`/admin/` leitet auf Verein weiter.

**Mitglieder.** Statt einer Tabelle mit 19 Spalten und fünf Knöpfen pro Zeile eine
ruhige Liste: Name, Funktion, Telefon und E-Mail; antippen öffnet das Mitglied.
Ausgetretene stehen zugeklappt darunter. Offene Drive-Aufgaben sehen Admins oben
als Hinweis.

**Mitglied (neu).** Eine Seite pro Mitglied: alle Angaben, die heute in der
Tabellenzeile stehen, in Gruppen. Admins sehen zusätzlich «Zugang und Sicherheit»
(2FA, Passwort, Einladung, Zugriffe, Wiederherstellung, Kalender, Vereins-Drive)
mit Zeilen zu den bestehenden Unterseiten und unten «Weitere Aktionen» (Passwort
bzw. 2FA zurücksetzen). Die bisherige «Sicherheitsübersicht» geht darin auf.

**Konto.** Titel wie im Kontomenü (Profil, Sicherheit, Einstellungen). Profil: ein
Formular, ein Speichern je Tab; die Google-Adresse fürs Vereins-Drive bekommt einen
eigenen Tab. Sicherheit: «2FA ausschalten» unter «Weitere Aktionen», eigene
Zugriffe als Statusgruppe. Einstellungen: Push zuerst, Anleitungen als
Aufklapper statt in Karten, Meldungen von Test-Push und Diagnose werden sichtbar
(A-119).

## Rechte (bleiben unverändert)

Keine Route bekommt neue oder weniger Rechte. Was sich ändert, ist nur, wo man was
findet:

| Seite / Aktion | Wer heute | Wer danach |
|---|---|---|
| Verein-Hub | alle Angemeldeten | gleich |
| `/admin/` | alle aktiven Mitglieder (Kennzahlen); Drive-Aufgaben nur Admins | Weiterleitung auf Verein (Angemeldete); Drive-Aufgaben in Mitglieder/Mitglied, nur Admins |
| Mitgliederliste mit allen Stammdaten | alle aktiven Mitglieder | gleich (weniger Spalten in der Liste, alle Angaben auf der Detailseite) |
| **Mitglied-Detail (neu)** | – (Angaben standen in der Liste) | alle aktiven Mitglieder: dieselben Angaben wie heute in der Liste; Abschnitt «Zugang und Sicherheit», «Vereins-Drive», «Weitere Aktionen» nur Admins; Zeile «Reisedokumente» nur mit Recht `travel_documents` |
| Sicherheitsübersicht `/admin/members/<id>/security-overview` | Admins | Weiterleitung auf das Mitglied (Abschnitt nur für Admins) |
| Bearbeiten, Erfassen, Sensible Daten (Step-Up), Einladung, Wiederherstellung, Passwort/2FA zurücksetzen, Drive wiederholen | Admins | gleich |
| Reisedokumente (Step-Up) | Recht `travel_documents` (Admin, Reisekommissar, Freigabe) | gleich |
| Zusätzliche Zugriffe | Admin ändert; Mitglied liest die eigenen | gleich |
| Drive-Re-Sync | Admins, Drive eingeschaltet | gleich (Knopf auf der Seite Dokumente statt Admin-Bereich) |
| Profil, Sensible Daten (Step-Up), Sicherheit, Einstellungen | jedes Mitglied für sich | gleich |

Nachweis: ein Test ruft jede betroffene Adresse als Gast, Mitglied, Reisekommissar
und Admin auf und vergleicht mit dieser Tabelle; die bestehenden Rechte-Tests
(Reisedokumente, Bereichsfreigaben, Step-Up, Aktionsbestätigung) laufen weiter.
Keine Migration, keine Änderung an Verschlüsselung oder Anmeldung.

## Wo die Bausteine herkommen

| Baustein | Stand | Einsatz in UX-4 |
|---|---|---|
| Hub-Zeilen `.settings-nav` | im Einsatz (Verein, Einstellungen) | Verein-Hub; Zeilen «Zugang und Sicherheit» im Mitglied |
| Seitenkopf mit Statuszeile und Hauptaktion | entschieden 13.12. | alle Seiten |
| Listenzeile `.item-list` und `.list-switch` (Handy Liste, ab 650 px Tabelle) | entschieden 13.12. | Mitgliederliste |
| Werteliste `.summary-list` in einer Card mit Titel | entschieden 13.12. / Grundsatz 19 | Stammdaten im Mitglied |
| «Weitere Aktionen» `.more-actions` | entschieden 13.12. | Mitglied, Sicherheit |
| Aufklapper-Gruppe `.disclosure-group` | entschieden 15.12. | Ausgetretene, Anleitungen in Einstellungen |
| **Mitglied-Detail als Ganzes** (Statuszeile, Wertegruppen, Zugangszeilen mit Status) | **neu, Musterseite 25** | Mitglied |
| **Statusgruppe der Kontoseiten** samt sichtbarer Live-Meldung (A-119) | **neu, Musterseite 26** | Sicherheit, Einstellungen |

## Ohne Frage umgesetzt (Muss: Regel, Fehler oder Barriere)

- **A-119:** Meldungen von «Test-Push senden», «Diagnose anzeigen» und «App
  zurücksetzen» blieben unsichtbar (`hidden` gegen `style.display`); die Meldung von
  Test-Push stand zudem im zugeklappten Technik-Aufklapper. Künftig steht jede
  Meldung beim Knopf, wird über `hidden` gesteuert und vorgelesen (`role="status"`).
- Rückwege nach Regel 5: Unterseiten eines Mitglieds «Zum Mitglied»,
  Mitglied «Zurück zu Mitglieder», eigene Zugriffe «Zurück zu Sicherheit» ohne
  markierten Bereich (offen seit UX-1a). Nach Speichern bzw. Erfassen auf die
  Detailseite statt auf die Liste (Konzept 3).
- Sichtbare Schreibfehler: «Straße», «Kleidergröße» (Eszett), «fuers»,
  «Bestaetigung», «aendern», «verschluesselt», «standardmäßig»; Erfolgsmeldungen
  ohne «erfolgreich».
- Profil: Fehler werden nicht mehr zusätzlich als Liste roher Feldnamen
  («vorname: …») oben gemeldet; die Fehlerzusammenfassung (UX-1b-3) erledigt das.
- Admin-Bereich verlinkte Nicht-Merch-Verantwortliche auf die Merch-Verwaltung
  (endete in 403); fällt mit dem Hub weg.
- Sicherheitsübersicht: Rolle wurde nie als «Admin» angezeigt (Vergleich mit
  falscher Schreibweise); gekürzte Hash-Anfänge der Backup-Codes sind für niemanden
  nützlich und entfallen.
- A-084, A-085, A-139 (in U1 behoben) beim Umbau mit den bestehenden Tests
  nachgeprüft.

## Fragen mit Empfehlung

| # | Frage | Empfehlung |
|---|---|---|
| V1 | Verein-Hub mit zwei Gruppen: **Für mich** (Merch-Shop, Meine Belege, Dokumente) und **Verwaltung** (Mitglieder für alle, weil alle die Liste lesen dürfen; Buchhaltung und Merch-Verwaltung nur mit Rolle)? | Ja |
| V2 | Kleine Zahl rechts in der Hub-Zeile nur, wo man handeln muss: Merch-Verwaltung «2 offen» (Bestellungen), Mitglieder für Admins «1 Drive-Aufgabe»? Sonst keine Zahlen. | Ja |
| V3 | `/admin/` entfällt (Weiterleitung auf Verein). Kennzahlen: «Aktive» als Statuszeile der Mitgliederliste («11 aktiv · 1 ausgetreten»); «Admins», «Kommend», «Saison: n Events» entfallen (stehen bei Mitgliedern bzw. Events); Merch «Offen» als Zahl im Hub (V2), «Artikel aktiv» und «Gewinn» kommen mit UX-6 in die Merch-Verwaltung? | Ja |
| V4 | Offene Drive-Aufgaben: Admins sehen über der Mitgliederliste «Drive-Aufgaben offen (n)» mit einer Zeile je Mitglied; «Erneut ausführen» steht beim Mitglied im Abschnitt «Vereins-Drive». Der Knopf «Drive abgleichen» (Re-Sync) wandert auf die Seite Dokumente (nur Admins). | Ja |
| V5 | Mitgliederliste als Liste «Finden und öffnen»: Handy Zeilen mit Name, Funktion rechts, darunter Telefon; Computer Tabelle mit Name, Vorname, Nachname, Funktion, Telefon, E-Mail, Status. Alle anderen Angaben (Adresse, Geburtstag, Grössen, Zimmerwunsch …) nur noch auf der Detailseite. | Ja |
| V6 | Ausgetretene Mitglieder unten zugeklappt («Ausgetreten 1»), keine Filterleiste (zu wenige Einträge); Hauptaktion «Mitglied erfassen» (heute «Neues Mitglied»). | Ja |
| V7 | Mitglied-Detail für **alle aktiven Mitglieder** lesbar, mit genau den Angaben, die sie heute in der Liste sehen (keine neuen Daten). Verwaltungsabschnitte nur Admins, «Reisedokumente» nur mit Reiserecht. | Ja |
| V8 | Aufbau Mitglied: Statuszeile «Vereinspräsident · Vorstand · Admin» (Ausgetretene «Ausgetreten»), Hauptaktion «Bearbeiten» (Admin); Cards Kontakt, Person, Verein, Grössen und Vorlieben; für Admins «Zugang und Sicherheit» als Zeilen mit Status (Sensible Daten, 2FA, Passwort, Einladung, Wiederherstellungslinks, Zusätzliche Zugriffe, Kalender-Abo) und «Vereins-Drive»; ganz unten «Weitere Aktionen». Muster auf der Musterseite 25. | Ja |
| V9 | Eigene Seite «Sicherheitsübersicht» entfällt (Weiterleitung aufs Mitglied); ihre «Letzten Sicherheits-Events» sind in Wahrheit die letzten 10 Aktionen des Mitglieds und stehen als Aufklapper «Letzte Aktionen 10» im Abschnitt «Zugang und Sicherheit». | Ja |
| V10 | «Passwort zurücksetzen» und «2FA zurücksetzen» unter «Weitere Aktionen» (Regel 6), je mit Folgensatz; die Bestätigungsseiten mit «RESET» und Passwort bleiben. | Ja |
| V11 | Kontoseiten heissen wie im Kontomenü: «Profil» (heute «Mein Profil»), «Sicherheit» (heute «Sicherheit & 2FA»), «Einstellungen». | Ja |
| V12 | Google-Adresse fürs Vereins-Drive (heute zweite Karte mit eigenem Speichern unter dem Profilformular): **A** dritter Tab «Google-Konto» im Profil, **B** Statusgruppe «Vereins-Drive» in Einstellungen. | **A**: bleibt beim Profil, wo sie Mitglieder kennen; jeder Tab hat genau ein Speichern |
| V13 | Sicherheit: Statusgruppen 2FA, Passwort, Backup-Codes bleiben; neu Gruppe «Zusätzliche Zugriffe» statt Link oben; «2FA ausschalten» unter «Weitere Aktionen»; Sicherheitshinweise als Aufklapper «Tipps» statt Card. Muster auf der Musterseite 26. | Ja |
| V14 | Einstellungen: Reihenfolge Push, Kalender-Abo, App auf dem Homescreen, Technik; Anleitungen (Kalender einbinden, iPhone, Android) als Aufklapper-Gruppe statt in Cards; «App auf dem Homescreen» und «Technik» ohne Card; Verweis auf Sicherheit oben entfällt (steht im Kontomenü). | Ja |
| V15 | Profil «Sensible Daten»: Hinweis «verschlüsselt gespeichert» als Satz statt Card; «Personalausweis» heisst «Identitätskarte» wie in den Reisedokumenten. | Ja |
| V16 | Nur Hinweis, keine Änderung in UX-4: Alle aktiven Mitglieder sehen heute Geburtsdatum, Adresse, Körpergrösse, Gewicht, Kleider- und Schuhgrösse aller Mitglieder. Soll das als eigene Frage (Vorstand) geprüft werden? | **Entschieden 18.12.:** passt so, kein offener Punkt; UX-4 ändert keine Leserechte |

## Nebenbei nachgeführt

Rechtematrix `docs/initiatives/app-audit/U1_R04_RECHTEMATRIX.md`: Die Zeile «Event
bearbeiten / Teilnahme / BillBro» nannte für BillBro noch Admin und
Reisekommissar. Seit 17.12.2026 rechnet nur die Organisation ab (`docs/DOMAIN.md`).

## Nächste Schritte

1. ~~Durchsicht dieser Übersicht und der vier Steckbriefe durch den Nutzer.~~ Erledigt 18.12.
2. Musterseite: Abschnitte 25 (Mitglied-Detail und Mitgliederliste) und 26
   (Statusgruppen der Kontoseiten, Meldung A-119); Entscheid.
3. Umsetzung auf dem Branch, Rechte-Test, Vorher/Nachher (Handy, Computer, hell, dunkel).
4. Übergabe an die Leitstelle (Staging, Release).
