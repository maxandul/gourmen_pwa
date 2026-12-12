# Testliste Staging

Ziel: selbst pruefen, ob die Aenderungen seit dem 06.09.2026 deinem Wunsch
entsprechen, bevor irgendetwas live geht. Hintergrund:
[RELEASE_AUSWIRKUNGEN.md](RELEASE_AUSWIRKUNGEN.md).

## Zugang

- **URL:** https://web-staging-staging-4d39b507.up.railway.app (Railway-Umgebung
  `staging`, Service `web-staging`, Branch `codex/app-audit-implementation-plan`)
- **Konten und Passwort:** lokal in `instance/staging_testlogin.txt` (nicht im
  Repo). Admin: Max Mueller. Mitglied: Lisa Weber. Weitere Testmitglieder
  stehen in der Mitgliederliste; alle haben dasselbe Passwort.
- Nur erfundene Testdaten. Keine Mails, kein Push, kein Drive, keine
  Erinnerungs-Cronjobs, keine Google-Places-Suche (bewusst ohne Schluessel).
- Die Live-App ist davon unberuehrt.

Notiere zu jedem Punkt kurz: **passt** / **passt nicht, weil ...** / **egal**.

## Pflicht vor dem Release (rund 30 Minuten, auf dem Handy)

Nur das hier kann kein lokaler Test ersetzen und betrifft alle bzw. Geld:

1. **Anmelden auf dem Handy** in Safari/Chrome (nicht im Claude-Browser): mit
   "Angemeldet bleiben", Browser schliessen, wieder oeffnen, noch angemeldet?
   Abmelden, wieder anmelden. (Sitzungslogik U1v ist komplett neu.)
2. **2FA einmal durchspielen**: einrichten, ab- und anmelden mit Code und mit
   Backup-Code, "Geraet merken", danach 2FA wieder ausschalten. Nur wenn jemand im
   Verein 2FA nutzt; sonst optional.
3. **Service Worker im echten Browser**: Seite auf dem Handy laden, keine rote
   Meldung "Service Worker konnte nicht registriert werden". (Im Browser der
   Claude-App scheitert die Registrierung auch auf der Live-App; das ist dort normal.)
4. **Ein BillBro-Abend als Organisator** (Admin Max): Event anlegen, als zwei
   Mitglieder zusagen und schaetzen, Rechnung erfassen, abschliessen, Anteile
   pruefen (ergeben sie exakt die Rechnung?), danach eine Korrektur ueber den
   neuen Korrekturweg. BillBro wird jeden Monat gebraucht und wurde stark umgebaut.
5. **Nur wer den Bankimport nutzt** (Schatzmeister): eine ZKB-CSV importieren und
   eine Zahlung zuordnen.

Alles andere in der Liste ist nice-to-have.

## 1. Anmelden und Konto (als Lisa)

- [ ] Anmelden, abmelden, mit "Angemeldet bleiben" anmelden (Login-Checkbox ist
      bewusst fuer die UX-Phase zurueckgestellt)
- [ ] Profil ansehen und z.B. Telefonnummer aendern
- [ ] Passwort aendern: wird das aktuelle Passwort im Formular verlangt? Passt das?
- [ ] 2FA einrichten (Authenticator-App, Eintrag heisst "Gourmen Staging"),
      Backup-Codes ansehen, abmelden, mit Code wieder anmelden,
      "Geraet merken" ausprobieren. 2FA danach wieder ausschalten.
- [ ] Mit einem Backup-Code statt App-Code anmelden

## 2. Dashboard, Events, GGL (als Lisa)

- [ ] Dashboard: Sind die Kacheln (Zu erledigen, Naechstes Event, Anteil, GGL-Rang,
      Offene Posten) verstaendlich und richtig?
- [ ] **Private Betragserinnerungen** (ersetzt "privat bezahlt bestaetigen"):
      ansehen, ausblenden, wieder einblenden. Gefaellt dir das Konzept?
- [ ] Event-Archiv, ein vergangenes Event: Infos, BillBro, Bewertungen
- [ ] Bereinigung: eine fehlende Angabe nachtragen (Bewertung oder "Nicht dabei")
- [ ] GGL: Tabelle, Performance, Spielverlauf; Raenge und halbe Punkte plausibel?
- [ ] Merch: Shop ansehen, eine Bestellung aufgeben und bearbeiten

## 3. Organisation und BillBro (als Max)

- [ ] Neues Event anlegen (ohne Restaurant-Suche, die ist auf Staging aus)
- [ ] Bei einem Event BillBro durchspielen: Schaetzungen, Rechnung erfassen,
      abschliessen
- [ ] Nach dem Abschluss etwas aendern wollen: Statt direkt zu aendern gibt es
      jetzt den **Korrekturweg** mit Begruendung und Vorschau. Ist das fuer euch
      zu kompliziert oder genau richtig?
- [ ] Bei einer Korrektur die Anwesenheit aendern (jemand war doch nicht da)

## 4. Verwaltung (als Max)

- [ ] Mitglied anlegen (verlangt dein Passwort), Mitglied bearbeiten
- [ ] Rolle/Funktion eines Mitglieds aendern, z.B. Lisa zur Schatzmeisterin
- [ ] Bereichsfreigaben ansehen (z.B. Reisen, Merch, Finanzen)
- [ ] Passwort-/2FA-Reset fuer ein anderes Mitglied (Mail wird nicht verschickt)
- [ ] Merch-Verwaltung: Artikel, Varianten, Bestellstatus

## 5. Buchhaltung (als Max)

- [ ] Uebersicht, Buchung erfassen, Belege
- [ ] Bankimport mit einer ZKB-CSV (am besten eine alte, echte Datei ohne
      Bedenken, oder eine Testdatei), Zahlungen Forderungen zuordnen, Zuordnung
      zuruecknehmen
- [ ] Budget, Revision/Abschluss ansehen: verstaendlich?

## 6. Handy und PWA

- [ ] Staging-URL auf dem Handy oeffnen, anmelden, durch Dashboard/Event/GGL
- [ ] Optional als App installieren (erscheint getrennt von der echten App;
      danach wieder entfernen, um Verwechslungen zu vermeiden)

## Danach

Rueckmeldungen an den Agenten geben. Daraus entsteht das Anpassungspaket
(Dokumentenregel, keine erzwungene Neuanmeldung, und was der Test zeigt). Die
Staging-Umgebung kostet laufend etwas Railway-Guthaben; nach dem Test stoppen
oder loeschen lassen.
