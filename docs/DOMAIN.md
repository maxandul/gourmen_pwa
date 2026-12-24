# Domain – Gourmen-Verein

Vereinsspezifische Begriffe. Wenn ein Begriff im Code oder Frontend auftaucht und nicht hier steht: ergänzen.

## Der Verein

**Gourmen** ist ein Schweizer Verein. Schwerpunkt: gemeinsame kulinarische Events ("Monatsessen"), Geselligkeit, Mitglieder-Wettbewerbe. Sitz Schweiz, deutschsprachig.

Aktueller Status: nicht im Handelsregister eingetragen – das ist für einen einfachen Verein zulässig (Statuten + Vereinsbeschluss reichen).

## Mitglieder-Rollen

### `Role` (Berechtigung im System)

| Wert | Bedeutung |
|---|---|
| `MEMBER` | Standard-Mitglied; Vereinsbereich inkl. **Lesen** der Mitgliederliste und der Seite eines Mitglieds (Kontakt, Person, Verein, Grössen; seit UX-4 18.12.2026, dieselben Angaben wie vorher in der Liste) sowie Merch (Bestellrunden, eigene Bestellungen). Zugang, Sicherheit und Drive eines Mitglieds sehen nur Admins |
| `ADMIN` | Zusätzlich: Mitglieder bearbeiten/anlegen, sensible/verschlüsselte Daten, Sicherheit (Passwort/2FA), Events erfassen, Merch-Verwaltung, Mail-Test |

### `Funktion` (Vereinsfunktion, ehrenamtlich)

| Wert | Bedeutung |
|---|---|
| `MEMBER` | normales Mitglied ohne spezielle Funktion |
| `VEREINSPRAESIDENT` | Vereinspräsident (Vorstand) |
| `KOMMISSIONSPRAESIDENT` | Kommissionspräsident (Vorstand) |
| `SCHATZMEISTER` | Kassenwart, Buchhaltung (Vorstand) |
| `MARKETINGCHEF` | Aussen-Kommunikation, Merch (Vorstand) |
| `REISEKOMMISSAR` | Organisation Ausflüge (Vorstand) |
| `RECHNUNGSPRUEFER` | Revisor, prüft Buchhaltung |

`vorstandsmitglied`-Bool im Member-Model markiert Vorstandsmitglieder unabhängig von der Funktion.

## Event-Typen (`EventType`)

| Wert | Bedeutung |
|---|---|
| `MONATSESSEN` | Monatliches Restaurant-Event, Hauptaktivität |
| `AUSFLUG` | Mehrtägige oder Tages-Ausflüge |
| `GENERALVERSAMMLUNG` | Jährliche Mitgliederversammlung |
| `VORSTANDSSITZUNG` | Sitzung des Vorstands; immer `audience=board` |
| `ESSEN_BUCHHALTUNG` | «Essen (Buchhaltung)»: Ad-hoc-Essen (z.B. auf Reisen), das mit der Vereinskarte bezahlt wird – nur damit der ZKB-Eintrag später zugeordnet und via BillBro gesplittet werden kann. Offen für alle Mitglieder, ohne GGL, ohne Erinnerungen |

### Event-Sichtbarkeit (`EventAudience`)

| Wert | Bedeutung |
|---|---|
| `all` | Für alle aktiven Mitglieder sichtbar (App + iCal) |
| `board` | Nur Vorstandsmitglieder (`Member.vorstandsmitglied`), Admins und der Organisator |

`VORSTANDSSITZUNG` setzt `audience` serverseitig immer auf `board`. Push-/RSVP-Erinnerungen (3 Wochen vor Termin, Montag vor Event) laufen für Monatsessen, GV und Vorstandssitzung; bei `board` nur an Vorstandsmitglieder.

Bei Monatsessen wird in der Regel BillBro inkl. GGL-Schätzspiel angewendet. Bei **Vorstandssitzungen** und **Essen (Buchhaltung)** läuft BillBro abgespeckt (Ess-Typ + Rechnungssplit, ohne Schätzung/Rangliste/GGL). Bei Ausflügen und Generalversammlung ist BillBro nicht zwingend.

## BillBro

**Was es ist**: Bill-Splitting-System, das den Rechnungsbetrag fair auf Teilnehmende aufteilt – nicht stumpf gleichmässig, sondern nach **Verzehrs-Rolle** (Ess-Typ).

### Rollen pro Teilnahme (`Participation.esstyp`)

Bei BillBro wählt das Mitglied eine Rolle, die das geschätzte Verzehr-Verhalten abbildet:

| Rolle | Gewicht (default) | Bedeutung |
|---|---|---|
| **sparsam** | 0.7 | wenig Essen/Trinken, einfaches Menü, keine teuren Getränke |
| **normal** | 1.0 | durchschnittlicher Konsum |
| **allin** | 1.3 | viel/teuer, Wein, Dessert, mehrere Gänge |

Gewichte sind pro Event in `Event.weights_used_json` konfigurierbar (Default: 0.7/1.0/1.3).

### Berechnung

```
1. Rechnungsbetrag erfassen (rechnungsbetrag_rappen)
2. Trinkgeld berechnen nach tip_rule (z.B. "7pct_round10" = 7% auf 10er gerundet)
3. Gesamtbetrag = Rechnung + Trinkgeld
4. Gewichte aller Teilnehmenden summieren (z.B. 3×0.7 + 5×1.0 + 2×1.3 = 9.7)
5. Exakter Anteil pro Person = Gesamtbetrag × (Gewicht / Summe)
6. Ganze Rappen abrunden, Rest nach groesstem Rechenrest verteilen
7. Bei gleichem Rechenrest erhaelt die kleinere Mitglied-ID zuerst einen Rappen
```

Bestaetigt am 18.10.2026: Die Summe der individuellen Anteile entspricht exakt
dem bestaetigten Gesamtbetrag (100 CHF / 3 = 33.34 + 33.33 + 33.33).
Massgeblich ist `Participation.calculated_share_rappen`, auch bei null.
Neue Abschluesse verwenden `rounding_rule=largest_remainder_rappen`.
Die Eventfelder `betrag_sparsam_rappen`, `betrag_normal_rappen`,
`betrag_allin_rappen` enthalten nur bei einheitlichen Kategorieanteilen einen Wert;
sonst zeigt die UI die Spanne. Historische Abschluesse werden nicht neu berechnet.

### BillBro-Schätzspiel (nur Monatsessen / GGL)

`Event.supports_ggl` ist `True` nur für `EventType.MONATSESSEN`. Nur dann:

- Teilnehmende geben zusätzlich einen Schätzbetrag ab (`guess_bill_amount_rappen`)
- Organisator sieht die Schätzungsrangliste
- Beim Erfassen der Rechnung vergibt `GGLService.calculate_event_points` GGL-Punkte
- **Schätzung gesperrt, sobald eine Rechnung gespeichert ist** (Entscheid 16.12.2026): Ist der Rechnungsbetrag erfasst, darf eine bereits abgegebene Schätzung niemand mehr ändern – auch nicht, wenn die Organisation die Runde mit «Zurück zur Anwesenheit» wieder öffnet, und auch nicht die Organisation selbst. Der Ess-Typ bleibt bei offener Runde änderbar. Wer noch keine Schätzung hat (z. B. nachträglich als anwesend markiert), darf sie einmal abgeben, sonst liesse sich die Runde nicht schliessen. «BillBro zurücksetzen» löscht die Rechnung und hebt die Sperre auf.

Bei Vorstandssitzungen (und anderen Nicht-GGL-Events) wählen Teilnehmende nur den Ess-Typ; der Organisator erfasst Rechnung, bestätigt/passt den vorgeschlagenen Gesamtbetrag (inkl. Trinkgeld) an und BillBro berechnet die Anteile – ohne Rangliste und ohne GGL-Punkte.

### BillBro-Zahlweg (Phase 04b)

Der Organisator gibt an, wie die Rechnung beglichen wird (`Event.bill_paid_by`):

- **Vereinskonto** (`VEREINSKONTO`) – bei Finalisierung entstehen pro Teilnehmer offene Posten (`MemberClaim`, Typ `ESSENSANTEIL`); Rücküberweisungen werden über den ZKB-Import den Posten zugeordnet, Aufrundungen landen auf Konto `3315`.
- **Mitglied** (`MITGLIED`) – ein teilnehmendes Mitglied legt privat aus (`Event.bill_payer_member_id`); die Anteile laufen **nicht** über die Vereinsbuchhaltung. Die App kennt private Zahlungen nicht und führt dafür keinen Zahlungsstatus (B01/B02). Betrag und Empfänger des eigenen Anteils stehen im Event unter BillBro («Dein Anteil»), der letzte Anteil auf dem Dashboard. Die persönliche Betragserinnerung (U3-01) ist seit 18.12.2026 entfernt; der frühere Eingangsbestätigungsweg ist stillgelegt (HTTP 410).

## GGL – Gourmen Guessing League

**Was es ist**: Saisonaler Wettbewerb. Wer am besten den Rechnungsbetrag eines **Monatsessens** schätzt, kriegt Punkte. Über die Saison entsteht ein Ranking.

### Punkte-Vergabe pro Event

```
1. Differenz ermitteln: |Schätzung - tatsächlicher Rechnungsbetrag|
2. Sortiere nach Differenz (kleinste = bester Tipp)
3. Fractional Ranking bei Gleichstand:
   - 2 Personen mit gleicher Differenz auf Platz 3 → beide Rang 3.5
4. Punkte = N - rank + 1, wobei N = Anzahl Teilnehmender mit gültigem Tipp
```

Beispiel mit 5 Tippenden:

| Rank | Punkte |
|---|---|
| 1 | 5 |
| 2 | 4 |
| 3.5 (Gleichstand) | 2.5 |
| 3.5 (Gleichstand) | 2.5 |
| 5 | 1 |

### Saison

Eine Saison entspricht einem Kalenderjahr (`Event.season` = Jahr aus `datum`). Saisonsieger ist, wer am Saisonende die meisten GGL-Punkte hat.

### Was zählt (Entscheide 18.12.2026, UX-3)

Alle GGL-Ansichten (Tabelle, Performance, Verlauf, Dashboard) lesen denselben
Bestand: `GGLService.scored_participations_query`.

- **Nur abgerechnete Events mit Punkten:** Es zählen Tipps mit vergebenen Punkten an
  Events mit erfasster Restaurantrechnung. Neue Punkte vergibt die App nur für
  Monatsessen. Beim Lesen wird **nicht** nach Typ gefiltert: abgeschlossene Saisons
  bleiben, wie sie waren (Nutzerentscheid 18.12.2026 «2024 bleibt»; der abgerechnete
  Ausflug vom 12.10.2024 zählt weiter zur Saison 2024).
- **Zurücksetzen und Typwechsel:** «BillBro zurücksetzen» löscht Rechnung,
  Abweichungen, Ränge **und Punkte**. Wird ein Monatsessen beim Bearbeiten zu einem
  anderen Typ umgestellt, löscht die App Abweichungen, Ränge und Punkte (die Tipps
  bleiben; `GGLService.apply_type_change`); das Event fällt damit aus der Wertung.
  Zurück zum Monatsessen mit erfasster Rechnung rechnet sie nach der Fachregel neu.
- **Saisonrang:** Punkte absteigend; bei gleichen Punkten entscheidet der Schnitt
  pro gewertetem Event. Gleicher Rang nur bei gleichen Punkten und gleichem Schnitt
  (danach Lücke: 1, 1, 3). Das Dashboard zeigt denselben Rang wie die Tabelle
  (`GGLService.get_member_rank`).
- **Wer in der Tabelle steht:** Alle mit Punkten in der Saison, auch später
  ausgetretene Mitglieder (F8: Ergebnisse bleiben erhalten), dazu alle aktiven
  Mitglieder ohne Punkte (am Schluss, 0 Punkte).
- **Exakter Tipp:** Abweichung 0 ist der beste Tipp (seit 12.12.2026 korrekt).
  Ältere Events werden nicht neu gerechnet (Entscheid 18.12.2026, «alte Werte lassen»).
- **Teilnahmepunkte ab Saison 2027** (Entscheid 18.12.2026): Jeder gewertete Tipp
  erhält zusätzlich zu den Platzpunkten fix x Punkte. Zweck: Wer an einem Monatsessen
  mit wenigen Tippenden dabei ist, holt sonst deutlich weniger Punkte als in einer
  vollen Runde; ein fixer Punktwert für Platz 1 wäre in kleinen Runden zu leicht.
  Punkte = N − Rang + 1 + x, **x = 3** (Entscheid 18.12.2026). Saison 2026 bleibt ohne
  Teilnahmepunkte, keine Neuberechnung. Eingetragen in
  `GGLService.PARTICIPATION_POINTS_FROM_SEASON` (`{2027: 3}`).

## Spirit Animal

Optionale "Tier-Persönlichkeit" pro Mitglied (`Member.spirit_animal` = String, meist ein Emoji). Steht in der Namensanzeige vor dem Rufnamen (siehe [Namensanzeige](#namensanzeige)).

Reine Vereins-Folklore, keine technische Bedeutung.

## Rufname

Spitzname, optional, in `Member.rufname`. Steht in der Namensanzeige anstelle des Vornamens; ohne Rufname gilt der Vorname.

## Namensanzeige

Regel des Nutzers vom 17.12.2026: Mitglieder erscheinen grundsätzlich **immer und überall als «Spirit Animal + Rufname»**, z. B. «🐺 Max». Standard ist `Member.display_spirit_rufname`.

- Ohne Rufname steht der Vorname, ohne Spirit Animal nur der Name.
- Gilt für Listen, Karten, Seitentitel, Auswahllisten und Filter, Flash-Meldungen, Push- und WhatsApp-Texte, Kalender, BillBro, Buchhaltung, Dokumente, Merch und die Admin-Mitgliederverwaltung.

Ausnahmen (Entscheid 17.12.2026):

| Wo | Name | Property |
|---|---|---|
| E-Mail-Anrede («Hallo …») | Rufname, sonst Vorname, ohne Spirit Animal | `Member.anrede_name` |
| Revisions-PDF der Buchhaltung («bestätigt von», gespeichert in `AccountingRevision.reviewer_name`) | bürgerlicher Name | `Member.full_name` |
| Audit-Protokoll (Namen als Text in `extra_json`) | bürgerlicher Name | `Member.full_name` |
| Admin-Mitgliederliste | zusätzliche Spalten Vorname/Nachname | Felder direkt |

Technische Verwendungen bleiben beim bürgerlichen Namen: Sortierung, Suche, Bankabgleich (`bank_import`).
Bereits gespeicherte Texte (Revisionsbestätigungen, Audit-Einträge, Verlauf der BillBro-Korrekturen)
bleiben, wie sie geschrieben wurden.

## Zimmerwunsch

Bei Ausflügen: Präferenz für Zimmer-Aufteilung (`Member.zimmerwunsch`):

- `Einzelzimmer`
- `Zweierzimmer`
- `Egal`

## Nationalitaet

Feldwerte: `CH`, `IT`, `Andere`, leer. Hat sich historisch auf diese Werte beschränkt – keine generische ISO-Nationalitäts-Liste.

## Kleider / Körper-Daten

Für Vereins-Merch und Ausflüge erfasst (alle optional):

| Feld | Inhalt |
|---|---|
| `koerpergroesse` | Körpergrösse in cm |
| `schuhgroesse` | EU-Schuhgrösse als Float (39, 39.5, 40, ...) |
| `koerpergewicht` | Gewicht in kg |
| `kleider_oberteil` | Konfektionsgrösse (S, M, L, XL, ...) |
| `kleider_hosen` | Konfektionsgrösse |
| `kleider_cap` | Konfektionsgrösse |

## Führerschein

Komma-separierte Liste der Führerscheinklassen (z.B. `"B,A1"`). Praktisch für Ausflug-Organisation (wer kann fahren?).

## Beitritt

`beitrittsjahr` als `Integer` plus `beitritt` als `Date` (Monatsbeginn). Letzteres ist neuer und genauer.

## Sensitive Daten

In `MemberSensitive` werden potentiell sensitive Felder verschlüsselt abgelegt (z.B. AHV-Nr., IBAN falls erfasst). Lese-Zugriff erfordert **Step-Up-Auth** (frische Passwort-Bestätigung).

## Vereins-Drive (Phase 03 / Phase 09 Browser)

Der Verein nutzt ein **Google Shared Drive** als zentralen Dokumentenspeicher fuer Statuten, Protokolle, Belege, Fotos und Marketing-Material. Die App folgt der **Drive-Ordnerstruktur** (rekursiv ab Shared-Drive-Root); Ordner pflegen die Vereinsmitglieder in Drive. Authoritatives Spec: `docs/capabilities/drive.md`.

### Begriffe

- **Vereins-Drive** – das eine Shared Drive `gourmen.ch` (`GOOGLE_DRIVE_ID`). Jedes verifizierte Mitglied wird als `content_manager` eingeladen.
- **Google-Login-Adresse** (`Member.google_email`) – die E-Mail-Adresse, mit der ein Mitglied sich bei Google einloggt. Muss nicht zwingend Gmail sein. Wird im Profil getrennt von der Kontakt-Mail (`Member.email`) gepflegt und per Token-Mail (`AuthTokenPurpose.GOOGLE_EMAIL_VERIFY`, 7 Tage gueltig) verifiziert.
- **Service-Account** – eigener Google-Account fuer die App-Backend-Zugriffe (kein Mensch). Authentifiziert via Base64-encoded JSON-Key in `GOOGLE_SERVICE_ACCOUNT_KEY`.
- **`drive_parent_id`** – in der DB gecachter Google-Folder, in dem die Datei liegt; bei Abweichung zu Drive korrigiert Auto-Sync still.
- **Archiv-Ordner** – dedizierter Folder im Shared Drive; seine Drive-File-ID steht in `DRIVE_ARCHIVE_FOLDER_ID`. *Archivieren* verschiebt die Datei dorthin (kein separates DB-Status-Feld).
- **Auto-Sync** – pro Detail-Aufruf (und verwandte Pfade): prueft Existenz der Datei und Obsoleszenz von `drive_parent_id`; Import/Removal bei Resync.
- **Admin-Re-Sync** – rekursiver Walk ab Root: neue Drive-Dateien mit DB-Zeilen verknuepfen, verschwundene Eintraege bereinigen.
- **Offene Drive-Aufgabe** – dauerhaft gespeicherter Entzug oder Invite einer konkreten Google-Adresse. Bei externem Fehler auf der Seite des Mitglieds (Card «Vereins-Drive», nur Admins) wiederholbar; die Mitgliederliste und der Verein-Hub zeigen Admins offene Aufgaben an; ein Entzug ist erst nach Drive-Bestätigung abgeschlossen. Alte Entzüge haben Vorrang vor neuen Einladungen.

### Audit-Aktionen (zusaetzlich zu Sektion «Audit-Aktionen»)

- `GOOGLE_EMAIL_VERIFY_REQUESTED`, `GOOGLE_EMAIL_VERIFIED`
- `DOCUMENT_UPLOADED`, `DOCUMENT_RENAMED`, `DOCUMENT_MOVED`, `DOCUMENT_ARCHIVED`, `DOCUMENT_RESTORED`, `DOCUMENT_PERMANENTLY_DELETED`, `DOCUMENT_DOWNLOADED`
- `DOCUMENT_AUTO_SYNCED`, `DOCUMENT_AUTO_IMPORTED`, `DOCUMENT_AUTO_REMOVED`
- `DRIVE_MEMBER_INVITED`, `DRIVE_MEMBER_REMOVED`
- `DRIVE_RESYNC_TRIGGERED`, `DRIVE_AUTO_SYNC_DRIFT_FIXED`, `DRIVE_HARD_DELETE_CONFIRMED`

## Audit-Aktionen

Im `AuditAction`-Enum definiert. Beispiele:

- `LOGIN`, `LOGOUT`
- `ENABLE_2FA`, `DISABLE_MFA`, `USE_BACKUP_CODE`
- `CHANGE_PASSWORD`, `RESET_PASSWORD`
- `REQUEST_2FA_RESET`, `RESET_2FA`
- `READ_SENSITIVE_DATA`
- `CALENDAR_FEED_ENABLED`, `CALENDAR_FEED_REGENERATED`, `CALENDAR_FEED_DISABLED` — persönlicher iCal-Feed (`docs/capabilities/calendar.md`); **ohne** Token-Wert im Audit-`extra_json`
- weitere bei Bedarf

## Buchhaltung (Phase 04 + 04b)

Einnahmen-/Ausgaben-Rechnung (E/A) des Vereins in der App. Authoritatives Spec: `docs/capabilities/accounting.md`.

### Begriffe

- **Geschäftsjahr** (`FiscalYear`) – Kalenderjahr mit Status-Lifecycle `open → in_review → closed`. Nur in offenen Jahren sind Buchungen möglich.
- **Konto** (`Account`) – Position aus dem Kontenplan (z.B. `6100 Ausgaben aus monatlichem Essen`), Art `income`/`expense`, gruppiert per `group_name` (Kontengruppe).
- **Buchung** (`Booking`) – einzelner Geldfluss: Datum, Beschreibung, Betrag (Rappen, Integer), Richtung `in`/`out`, Konto, optional Event/Mitglied/`payment_ref`.
- **Beleg** (`Receipt`) – Quittungs-Datei im Vereins-Drive unter `Buchhaltung/{Jahr}/`. Jedes aktive Mitglied kann Belege einreichen (Foto/PDF, optionales Pre-Tagging). `booking_id NULL` = ungebucht («Inbox» des Schatzmeisters).
- **Budget** (`BudgetEntry`) – Soll-Wert pro Konto und Jahr; Vergleich Budget vs. Ist im Tab Planen. Die GV (etwa im April) beschliesst das Budget des kommenden Jahres; danach eröffnet der Schatzmeister dieses Jahr mit Jahresbeitrag und Budget des laufenden Jahres als Vorschlag. Budgetzeilen und **Jahresbeitrag** (`FiscalYear.membership_fee_rappen`, Grundlage der Beitrags-Posten) bleiben im offenen Jahr änderbar. Wird ein Jahr vorher automatisch angelegt (Beleg, Kontoauszug), bekommt es dieselben Startwerte.
- **Revision** – der Rechnungsprüfer prüft das freigegebene Jahr in der App (read-only), hinterlässt `RevisionComment`s und bestätigt formal (`RevisionApproval`). Danach generiert die App den **Revisorenbericht** als PDF und legt ihn in Drive ab.
- **Sparkapital** – kumuliertes Ergebnis aller Vorjahre («zu Jahresbeginn» im Bericht).
- **ZKB-Import** (`BankStatementImport`/`BankTransaction`, Phase 04b) – monatlicher CSV-Export des ZKB-Vereinskontos wird hochgeladen, dedupliziert (ZKB-Referenz), Sammelbuchungen werden in Detailzeilen gesplittet; der Schatzmeister verbucht die Zeilen im Review-Screen. Der Import ist die **primäre Buchungsquelle**, manuelle Buchungen der Sonderfall. Solange noch nichts verbucht ist, kann ein Import komplett gelöscht werden (falsche Datei / erneuter Upload).
- **Offener Posten** (`MemberClaim`, Phase 04b) – erwartete Zahlung eines Mitglieds an den Verein: Mitgliederbeitrag, BillBro-Essensanteil, Merch-Bestellung, Reise. Kennt Teilzahlungen (`OFFEN → TEILWEISE → BEGLICHEN`); Überzahlungen werden als ausserordentliche Einnahme (aufgerundeter Anteil) verbucht.
- **Bank-Alias** (`MemberBankAlias`, Phase 04b) – gelernte Schreibweise eines Mitglieds im Kontoauszug (Zweitnamen etc.); verbessert die Auto-Zuordnung bei künftigen Importen.

### Rollen

- **Schatzmeister** (`Funktion.SCHATZMEISTER`) – bucht, verwaltet Budget, gibt das Jahr zur Revision frei.
- **Rechnungsprüfer / Revisor** (`Funktion.RECHNUNGSPRUEFER`) – read-only-Zugriff, Kommentare, formale Bestätigung des Jahres.
- **Admin** – kommt überall durch; verwaltet zusätzlich den Kontenplan.
- **Aktives Mitglied** – darf Belege einreichen und die eigenen Belege sehen (`/member/receipts`); sieht eigene offene Posten auf dem Dashboard und bestätigt dort Eingänge, wenn es privat ausgelegt hat.

### Kontenplan (Kurzübersicht)

Vierstellige Konto-Nummern, angelehnt an KMU-Kontenrahmen. Seit dem Refokus (Phase 04b) verschlankt auf 18 real bebuchte Konten:

- **3xxx Einnahmen**: `3000` Mitgliederbeiträge, `3100` Spenden/Sponsoring, `3310/3315` Essensanteile (inkl. Aufrundungen), `3400/3410` Merch-Zahlungen (inkl. Aufrundungen), `3500` Reisen, `3620` Sonstiges (Bussen, Rückerstattungen)
- **4xxx Aufwand Aktivitäten**: `4500` Reisen und Ausflüge
- **6xxx übriger Aufwand**: `6100` Essen mit Vereinskonto, `6541/6542` GV/Vorstandssitzungen, `6570` IT/Telefon, `6650/6660` Merch-Einkauf/-Beitrag, `6700` Sonstiges, `6710` Rückzahlungen, `6940` Konto-/Kartengebühren

Seed: `python scripts/seed_accounting_chart.py` (idempotent; Kontenplan + FiscalYears 2021–2026 inkl. `membership_fee_rappen` + Budget 2025/2026 + Ist-Sammelbuchungen 2022–2025 aus den Erfolgsrechnungen + Beitrags-Claims für 2026; optional lokale ZKB-CSVs unter `vorlagen_buchhaltung/` als pending Import; entfernt/deaktiviert Alt-Konten ohne/mit Buchungen). 2026-Einzelbuchungen kommen bewusst über den ZKB-Import-Review, nicht als Seed.

## Merchandise

Seit UX-6a (20.12.2026) wird in **Bestellrunden** bestellt. Regeln und Daten:
[Steckbrief Datenmodell](initiatives/ux-pakete/steckbriefe/MERCH_DATENMODELL.md).

- **Sortiment**: `MerchArticle` (Artikel, z.B. «Vereins-Shirt») mit `MerchVariant`
  (**Ausführung**: Farbe + Grösse). Massgebend ist der Einkaufspreis
  (`supplier_price_rappen`); der Mitgliederpreis wird intern gleich gesetzt und
  nirgends mehr gezeigt (N3). Es gibt keinen «Gewinn» und keine Vereinsmarge.
- **Runde** (`MerchRound`): eine gemeinsame Bestellung beim Lieferanten mit
  Angebot (`MerchRoundItem`, Preis beim Öffnen eingefroren), Frist (nur Anzeige)
  und **Zuschuss** je Mitglied. Acht Schritte: Vorbereiten · Bestellungen
  sammeln · Beim Lieferanten bestellen · Effektive Preise · Beleg · Wareneingang ·
  Verteilung · Abgeschlossen (berechnet: alles bezahlt und übergeben). Höchstens
  eine Runde ist offen; Abbrechen nur bis zur Lieferantenbestellung, mit Grund.
- **Rundenbestellung** (`MerchRoundOrder`): eine je Mitglied und Runde, mit
  Positionen. **Eigenanteil** = Warenwert − Zuschuss; der Zuschuss ist höchstens
  der Warenwert und wird nie ausbezahlt. Erst «Preise festlegen» macht die
  Beträge definitiv und erstellt die Offenen Posten (Typ Merch, je Bestellung
  mit Eigenanteil > 0).
- **Buchhaltung**: Anteile der Mitglieder 6650, Zuschuss 6660; die Differenz zur
  Rechnung des Lieferanten trägt der Verein (N6). Die Rechnung wird als Beleg in
  die Buchhaltung geladen (`Receipt.merch_round_id`).
- **Lieferausnahmen** (UX-6b, [Steckbrief](initiatives/ux-pakete/steckbriefe/MERCH_LIEFERAUSNAHMEN.md)):
  ab Rundenschluss korrigiert die Merch-Verwaltung **je Bestellung** statt die
  Runde zurückzusetzen: **Position stornieren** (Grund «Nicht lieferbar» oder
  «Auf Wunsch, mit Lieferant geklärt»), **Ersatz anbieten** (andere Ausführung aus
  dem Sortiment; wirkt erst, wenn das Mitglied annimmt), **Fehlt noch**
  (Teillieferung, kein Geld) und **Nachlieferung**, ab der Lieferantenbestellung
  **Ausführung fällt aus** für alle Bestellungen. Jede Änderung steht im Verlauf
  der Bestellung (`MerchRoundOrderChange`). Der Offene Posten folgt dem neuen
  Eigenanteil; was schon zu viel bezahlt ist, wird **Rückzahlungsbedarf**: der
  Schatzmeister überweist und ordnet den Ausgang (6710) im Kontoauszug zu. Die
  Runde ist erst abgeschlossen, wenn auch alle Ausnahmen erledigt sind.
- **Frühere Bestellungen**: `MerchOrder`/`MerchOrderItem` aus dem alten Shop,
  nur noch lesbar.

## Status / Workflows

### `MerchOrder.status`

Alter Shop (nur noch frühere Bestellungen): `BESTELLT` (Anzeige Offen),
`WIRD_GELIEFERT` (Bestellt), `GELIEFERT` (Geliefert). Seit UX-6a ohne
Statusformular in der Oberfläche.

### `MerchRound.status` und `MerchRoundOrder.status` (UX-6a)

Runde: `ENTWURF` → `OFFEN` ⇄ `GESCHLOSSEN` → `BESTELLT` → `PREISE_FEST` →
`BELEG_ERLEDIGT` → `GELIEFERT`; daneben `ABGEBROCHEN`. Bestellung:
`EINGEREICHT` → `VERRECHNET` (bei «Preise festlegen») oder `STORNIERT`. Eine
Bestellung, deren Positionen alle storniert sind, bleibt aktiv mit Eigenanteil 0.

### `MerchRoundOrderChange` (UX-6b)

Art: `STORNO`, `ERSATZ`, `FEHLT`, `NACHLIEFERUNG`, `AUSFALL`. Zustand: `ERLEDIGT`
(sofort wirksam) oder beim Ersatz `ANGEBOTEN` → `ANGENOMMEN` / `ABGELEHNT` /
`ZURUECKGEZOGEN`. Höchstens ein offenes Angebot je Bestellung.

### `Event.published`, `Event.allow_ratings`, `Event.billbro_closed`

- `published` = Event sichtbar für alle Members
- `allow_ratings` = Bewertungen aktiviert (default true); im Event-Formular «Bewertungen zulassen». Aus: keine Bewertung, keine Bewertungs-Erinnerung, das Event zaehlt in keiner Bewertungsstatistik (UX-2 F8, A-045)
- `beginn` = optionale Uhrzeit des Starts («ab 19:00», UX-2 F5); `datum` bleibt der Tag
- `billbro_closed` = BillBro-Eingabe gesperrt (nach Abschluss/Auswertung)

## Saisonbegriff

`Event.season` ist das Jahr des Events. Aggregationen (GGL-Ranking, Stats) gruppieren nach Saison.

## Was es **nicht** gibt (potenziell verwirrend)

- **Keine Family-/Gast-Mitglieder**: jeder Member ist gleich strukturiert
- **Keine automatische Beitrags-Einforderung**: Mitgliederbeiträge entstehen als offene Posten (`MemberClaim`) und werden über den ZKB-Import abgeglichen; es gibt aber kein aktives Mahnwesen und keine Payment-Integration (TWINT kommt erst in Phase 6)
- **Keine externen Auth-Provider**: Login ist Eigenbau (Email + Passwort + 2FA)
- **Keine native App**: nur PWA (installierbar, aber HTML/JS unter der Haube)

## Bewertungskategorien (UX-2 F7, 13.12.2026)

Essen ist Pflicht, Getraenke und Service sind optional («Keine Angabe»).
Der Gesamtwert einer Bewertung ist das Mittel der angegebenen Kategorien;
fehlende Angaben zaehlen weder als 0 noch in Durchschnitten.
Bewertet wird ab dem Eventtag, nur von Anwesenden und der Organisation (F6).

## Bewertungs-Leserecht (U1-R02, 18.10.2026)

Alle Mitglieder mit Eventzugriff duerfen Einzelbewertungen samt Namen und
Kommentaren lesen. Teilnahme betrifft das Schreiben, nicht das Lesen.
Oeffentlich bleiben nur freigegebene Aggregate aus publizierten all-Events;
Board-Eventdetails werden auch ueber Statistiken/Teaser nicht veroeffentlicht.

## Zusaetzliche Bereichsfreigabe

Gezielte, durch Systemadmin vergebene und widerrufbare Zusatzberechtigung eines
Mitglieds (F2). Ergaenzt Vereinsfunktion/Organisation, ist kein Systemadminstatus.
Vergabe-/Entzugsverlauf bleibt erhalten. Erste Umsetzung: Reisedokumente lesen,
weiterhin mit erneuter Identitaetsbestaetigung und begrenzter Feldmenge.

Wer ein Event organisiert, ist dabei (Entscheid 16.12.2026). Die App traegt die
Zusage der Organisation selbst ein: beim Erfassen des Events, in der
Jahresplanung und beim Wechsel der Organisation. Die Organisation kann nicht
absagen und im BillBro nicht als abwesend markiert werden. Wer nicht kommen kann,
gibt zuerst die Organisation an ein anderes Mitglied ab («Organisation tauschen»);
danach ist eine Absage wieder moeglich.

Wechsel der Eventorganisation: Das neue Organisationsmitglied ist damit
angemeldet (ersetzt die fruehere Regel «ein Wechsel bedeutet keine Zu- oder
Absage»). Die Antwort des bisherigen Mitglieds sowie bestehende Schaetzungen und
Anteile bleiben erhalten. Ist die BillBro-Runde schon geschlossen oder
abgerechnet, aendert der Wechsel keine Teilnahme mehr; dort gilt die Korrektur.

Aufgaben der Organisation auf der Eventseite, der Reihe nach: bis zum Event die
Details erfassen (z. B. Restaurant) oder die Organisation tauschen, am Event
nach dem Essen BillBro starten (sobald das Restaurant erfasst ist), nach dem
Abschluss das Event bewerten. Aeltere Events koennen noch ohne Zusage der
Organisation sein; dort bestaetigt sie einmal «Ich bin dabei».

BillBro abrechnen ist allein Sache der Person, die das Event organisiert
(Entscheid 17.12.2026): BillBro starten, Anwesenheit, Runde schliessen, Rechnung,
Zahlweg und Abschluss. Admins und Reiseverantwortliche koennen das fuer fremde
Events nicht; sie sehen das Event bis zum Abschluss wie jedes Mitglied. Kann die
Organisation nicht abrechnen, traegt ein Admin im Event eine andere Person (oder
sich selbst) als Organisation ein; diese rechnet dann ab. Nach dem Abschluss
bleiben «Abrechnung korrigieren» und die Finanzwege wie bisher.

BillBro hat keinen offiziellen Start (kein Start-Knopf). Als «begonnen» gilt es,
sobald die Runde geschlossen ist, die Rechnung erfasst ist oder jemand Anwesendes
Ess-Typ oder Schaetzung angegeben hat. Die App schreibt darum nirgends «BillBro
laeuft» (Entscheid 17.12.2026); sie nennt nur die Phase, sobald begonnen ist.

Nach dem Abschluss kommt fuer alle zuerst «Bewerten», dann ein noch offener
Anteil (Entscheid 16.12.2026). Der offene Anteil steht auf der Karte dabei.


Unbezahlte BillBro-Korrektur (U2-17b1): Die Organisation kann Gesamtbetrag
und Zahlweg mit Grund/Vorschau korrigieren. Alte und neue Forderungen bleiben
in der Korrekturhistorie nachvollziehbar; nur die neuen Posten sind aktuell.
Zahlungen, Buchungen oder abgeschlossene Posten verlangen den gesonderten
Finanzkorrekturweg. Restaurantrechnung/Teilnahmen bleiben in b1 unveraendert.

U2-17b2 erweitert diesen Weg um die Restaurantrechnung: GGL-Differenzen,
Raenge und Punkte vorab vergleichen und gemeinsam bestaetigen. Gleichstaende
bleiben als halbe Raenge/Punkte gespeichert; Schätzungen bleiben unveraendert.

U2-17b3a erlaubt im selben unbezahlten Korrekturweg neue Ess-Typen der bereits
anwesenden Personen. Alle Einzelanteile werden summengleich neu verteilt.
Urspruengliche Teilnahmeantwort, Schaetzungen und GGL-Werte bleiben erhalten.


GGL-Anschlusspruefung U2-17b2: Halbe Gesamtpunkte bleiben auch in persoenlichen
Punkteabstaenden erhalten. Persoenliche Saisonansicht und Tabelle verwenden
denselben berechneten Saisonrang; eine Listenposition ist bei Gleichstand
kein zusaetzlicher Rang. Gespeicherte Eventergebnisse werden nicht neu berechnet.


U2-17b3b trennt urspruengliche Zu-/Absage von tatsaechlicher BillBro-Anwesenheit.
Keine Antwort ist ein eigener Zustand, auch wenn die Organisation Anwesenheit
erfasst. Abwesende erhalten keinen Essensanteil und keine aktiven GGL-Punkte;
ihre vorhandenen Eingaben bleiben erhalten. Unbezahlte Korrektur zeigt auch
Anwesenheits- und GGL-Folgen vor Bestaetigung; bezahlte Korrektur bleibt separat.
Legacy-Werte ohne explizite Anwesenheit werden weiter wie bisher ausgewertet;
es wird keine unbekannte historische Antwort erfunden.


U2-17c0: Bei privatem Ausgangszahlweg ist paid=0 kein Unbezahlt-Nachweis.
Unbezahlte Korrektur verlangt deshalb eine ausdrueckliche Erklaerung nach
Klaerung plus Vermerk. Die Historie benennt dies als Erklaerung der Organisation,
nicht als Banknachweis. Bekannte Zahlungen bleiben gesperrt; keine laufende
private Zahlungskontrolle und keine automatische Zahlung werden eingefuehrt.
**Seit 15.12.2026 (Nutzerentscheid):** Die Erklaerung mit Vermerk ist keine
Pflicht mehr. Die Korrektur zeigt den Hinweis «Private Zahlungen kennt die
App nicht. Wer … schon bezahlt hat, gleicht eine Differenz direkt mit … aus.»
Bekannte Zahlungen bleiben gesperrt.


Vereinskorrekturentwurf (U2-17c1a): gespeicherter Vorschlag der Organisation
mit Grund, alten/neuen Anteilen, erfassten Zahlungen sowie Mehrforderung oder
Rueckzahlungsbedarf. Er aendert die laufende Abrechnung noch nicht. Rueckzug
oder neuerer Entwurf bleibt im Verlauf; Finanzberechtigte koennen mit
Eventzugriff lesen. Finanzielle Bestaetigung und tatsaechlicher Ausgang sind
getrennte Schritte des Folgepakets. Kein automatischer Zahlungsauftrag.


Zahlungsbilanz eines korrigierten Vereinspostens: erfasster Bruttoeingang und
tatsaechlicher Rueckfluss bleiben getrennt erhalten. Verbleibender Nettoeingang
deckt den korrigierten Sollbetrag. Nur ein positiver Rest ist noch zu zahlen
oder zurueckzuzahlen. Beispiel: 84 Eingang, 6 Rueckfluss, spaeter 90 Soll
ergibt 12 offen. Das ist keine neue Buchung und keine doppelte Einnahme.


U2-17c1b2 aktiviert die ausdrueckliche Finanzbestaetigung eines aktuellen
Vereinsentwurfs bei unveraendertem Glaeubiger. Die Abrechnung wird erst dann
wirksam; bisherige Zahlungseingaenge/Forderungs-IDs bleiben. Ein Soll 0
loescht keinen bezahlten Posten. Rueckzahlungsbedarf ist getrennt von einer
tatsaechlichen Rueckzahlung: erst zugeordneter Bankausgang auf 6710 reduziert
ihn. Folgejahresausgang bleibt in seinem Zahlungsjahr. Eigene Betraege sind
fuer das Mitglied lesbar, andere Posten nicht allein durch diesen Zugang.
Private Faelle und bezahlter Glaeubigerwechsel sind weiterhin gesondert.

Private Anteile (U3-01/B02, Stand 18.12.2026): Die App kennt private Zahlungen
nicht. Die persoenliche Betragserinnerung mit Aus-/Wiederanzeigen ist auf
Wunsch des Nutzers entfernt; Betrag und Empfaenger stehen im Event unter
BillBro. Legacy-Zahlungswerte bleiben Historie. Bezahlter Glaeubigerwechsel
bleibt G1.
