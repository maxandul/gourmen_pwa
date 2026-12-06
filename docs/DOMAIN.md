# Domain – Gourmen-Verein

Vereinsspezifische Begriffe. Wenn ein Begriff im Code oder Frontend auftaucht und nicht hier steht: ergänzen.

## Der Verein

**Gourmen** ist ein Schweizer Verein. Schwerpunkt: gemeinsame kulinarische Events ("Monatsessen"), Geselligkeit, Mitglieder-Wettbewerbe. Sitz Schweiz, deutschsprachig.

Aktueller Status: nicht im Handelsregister eingetragen – das ist für einen einfachen Verein zulässig (Statuten + Vereinsbeschluss reichen).

## Mitglieder-Rollen

### `Role` (Berechtigung im System)

| Wert | Bedeutung |
|---|---|
| `MEMBER` | Standard-Mitglied; Vereinsbereich inkl. **Lesen** von Admin-Übersicht, Mitgliederliste und Merch-Übersicht (Organisation, Kontakte) |
| `ADMIN` | Zusätzlich: Mitglieder bearbeiten/anlegen, sensible/verschlüsselte Daten, Sicherheit (Passwort/2FA), Events erfassen, Merch pflegen, Mail-Test |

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

Bei Vorstandssitzungen (und anderen Nicht-GGL-Events) wählen Teilnehmende nur den Ess-Typ; der Organisator erfasst Rechnung, bestätigt/passt den vorgeschlagenen Gesamtbetrag (inkl. Trinkgeld) an und BillBro berechnet die Anteile – ohne Rangliste und ohne GGL-Punkte.

### BillBro-Zahlweg (Phase 04b)

Der Organisator gibt an, wie die Rechnung beglichen wird (`Event.bill_paid_by`):

- **Vereinskonto** (`VEREINSKONTO`) – bei Finalisierung entstehen pro Teilnehmer offene Posten (`MemberClaim`, Typ `ESSENSANTEIL`); Rücküberweisungen werden über den ZKB-Import den Posten zugeordnet, Aufrundungen landen auf Konto `3315`.
- **Mitglied** (`MITGLIED`) – ein teilnehmendes Mitglied legt privat aus (`Event.bill_payer_member_id`); die Anteile laufen **nicht** über die Vereinsbuchhaltung. Bestaetigtes Ziel B01/B02: Die App zeigt eine persoenliche Betragserinnerung ohne verifizierten privaten Zahlungsstatus. Der noch vorhandene Legacy-Eingangsbestaetigungsweg ist damit kein Zielablauf und muss im B02-Folgepaket ersetzt werden.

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

## Spirit Animal

Optionale "Tier-Persönlichkeit" pro Mitglied (`Member.spirit_animal` = String). Wird bei Display-Namen mit angezeigt: "🐺 Wolf Max" statt nur "Max".

Reine Vereins-Folklore, keine technische Bedeutung.

## Rufname

Spitzname, optional, in `Member.rufname`. Wird im Display bevorzugt vor Vorname verwendet, wenn gesetzt.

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

### Öffentlicher Eventtag und Dashboard

Der nächste Termin und die öffentliche Besuchshistorie wechseln an der
Mitternacht in Zürich. Events des heutigen Kalendertags bleiben kommend,
auch wenn nur das Datum erfasst ist.

Die öffentliche Hitlist zählt Restaurants pro gespeicherter Place-ID. Für
manuelle Besuche verwendet sie den normalisierten Namen mit Adresse und Ort,
soweit diese Angaben vorliegen. Anzeige und Metadaten stammen aus dem
neuesten berücksichtigten Besuch.

## Vereins-Drive (Phase 03 / Phase 09 Browser)

Der Verein nutzt ein **Google Shared Drive** als zentralen Dokumentenspeicher fuer Statuten, Protokolle, Belege, Fotos und Marketing-Material. Die App folgt der **Drive-Ordnerstruktur** (rekursiv ab Shared-Drive-Root); Ordner pflegen die Vereinsmitglieder in Drive. Authoritatives Spec: `docs/capabilities/drive.md`.

### Begriffe

- **Vereins-Drive** – das eine Shared Drive `gourmen.ch` (`GOOGLE_DRIVE_ID`). Jedes verifizierte Mitglied wird als `content_manager` eingeladen.
- **Google-Login-Adresse** (`Member.google_email`) – die E-Mail-Adresse, mit der ein Mitglied sich bei Google einloggt. Muss nicht zwingend Gmail sein. Wird im Profil getrennt von der Kontakt-Mail (`Member.email`) gepflegt und per Token-Mail (`AuthTokenPurpose.GOOGLE_EMAIL_VERIFY`, 7 Tage gueltig) verifiziert.
- **Service-Account** – eigener Google-Account fuer die App-Backend-Zugriffe (kein Mensch). Authentifiziert via Base64-encoded JSON-Key in `GOOGLE_SERVICE_ACCOUNT_KEY`.
- **`drive_parent_id`** – in der DB gecachter Google-Folder, in dem die Datei liegt; bei Abweichung zu Drive korrigiert Auto-Sync still.
- **Archiv-Ordner** – dedizierter Folder im Shared Drive; seine Drive-File-ID steht in `DRIVE_ARCHIVE_FOLDER_ID`. *Archivieren* verschiebt die Datei dorthin (kein separates DB-Status-Feld).
- **Auto-Sync** – pro Detail-Aufruf (und verwandte Pfade): prüft Verfügbarkeit und korrigiert `drive_parent_id`. Bei Abwesenheit bleiben die App-Zuordnungen erhalten.
- **Admin-Re-Sync** – rekursiver Walk ab Root: neue Drive-Dateien verknüpfen, fehlende Dateien als nicht verfügbar markieren und zurückgekehrte Dateien wieder freigeben.
- **Offene Drive-Aufgabe** – dauerhaft gespeicherter Entzug oder Invite einer konkreten Google-Adresse. Bei externem Fehler in der Adminübersicht wiederholbar; ein Entzug ist erst nach Drive-Bestätigung abgeschlossen. Alte Entzüge haben Vorrang vor neuen Einladungen.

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
- **Budget** (`BudgetEntry`) – Soll-Wert pro Konto und Jahr; Vergleich Budget vs. Ist im Budget-Tab.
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

Vereins-Shop-Logik mit Preis-Strukturen:

- **`MerchArticle`**: ein Artikel-Typ (z.B. "Vereins-T-Shirt")
- **`MerchVariant`**: konkrete Variante (Farbe + Grösse, z.B. "Schwarz/M")
- **`MerchOrder`**: Bestellung eines Members
- **`MerchOrderItem`**: einzelne Position einer Bestellung

Preis-Felder unterscheiden zwischen `supplier_price_rappen` (was der Verein an den Lieferanten zahlt) und `member_price_rappen` (was das Mitglied zahlt). Differenz = historische Vereinsmarge im Legacy-System. Für v2 gelten die nachfolgenden Rundenregeln.

## Status / Workflows

### `MerchOrder.status`

Bestehender Ablauf: `BESTELLT` (Anzeige Offen), `WIRD_GELIEFERT` (Bestellt),
`GELIEFERT` (Geliefert). Vorwaertswechsel speichern Forderung und Status atomar;
einfache Rueckschritte sind gesperrt. Geliefert behauptet keine Zahlung und
keinen Rundenschluss; das vollstaendige Runden-/Korrekturmodell folgt separat.

### `Event.published`, `Event.allow_ratings`, `Event.billbro_closed`

- `published` = Event sichtbar für alle Members
- `allow_ratings` = Bewertungen aktiviert (default true)
- `billbro_closed` = BillBro-Eingabe gesperrt (nach Abschluss/Auswertung)

## Saisonbegriff

`Event.season` ist das Jahr des Events. Aggregationen (GGL-Ranking, Stats) gruppieren nach Saison.

## Was es **nicht** gibt (potenziell verwirrend)

- **Keine Family-/Gast-Mitglieder**: jeder Member ist gleich strukturiert
- **Keine automatische Beitrags-Einforderung**: Mitgliederbeiträge entstehen als offene Posten (`MemberClaim`) und werden über den ZKB-Import abgeglichen; es gibt aber kein aktives Mahnwesen und keine Payment-Integration (TWINT kommt erst in Phase 6)
- **Keine externen Auth-Provider**: Login ist Eigenbau (Email + Passwort + 2FA)
- **Keine native App**: nur PWA (installierbar, aber HTML/JS unter der Haube)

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

Ein Wechsel der Eventorganisation bedeutet keine Zu- oder Absage. Bestehende
Teilnahmen, Schaetzungen und Anteile beider Mitglieder bleiben erhalten.
Ein neues Organisationsmitglied ohne Teilnahme muss diese separat angeben.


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
Punkteabstaenden erhalten. Dashboard, persoenliche Saisonansicht und Tabelle verwenden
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

Private Betragserinnerung (U3-01/B02): eigenes Ausblenden ist keine Zahlung.
Die App kennt private Zahlungen nicht. Wiederanzeigen ist jederzeit moeglich;
Betrags-/Empfaengerwechsel zeigt die Erinnerung erneut, Textaenderung nicht.
Legacy-Zahlungswerte bleiben Historie; bereits erlassene Posten werden nicht
als neue Erinnerung wiederbelebt. Bezahlter Glaeubigerwechsel bleibt G1.

## Bewertungskategorien (F8, U3-03d)

Essen ist Pflicht; Getraenke und Service sind optional. Nicht bewertet bedeutet
fehlend, keine null Sterne. Gesamtwert je Bewertung ist das Mittel vorhandener
Kategorien. Restaurantgesamtwert gewichtet jede abgegebene Bewertung gleich,
auch ueber mehrere Besuche. Kategorieanzahlen separat ausweisen. Einzelwerte,
Namen und Kommentare folgen dem internen Eventleserecht; oeffentlich nur
Aggregate und deren Anzahlen. Gespeicherte Altwerte bleiben erhalten.

### G1-Ausgleich vor einem Glaeubigerwechsel

Zielzahlweg ist von tatsaechlicher Restaurantzahlung zu trennen. Der Eigenanteil
bleibt auch bei Wechsel der auslegenden Person sichtbar; keine Forderung an
sich selbst. Private Zahlungen bleiben unbekannt. Eine nach Klaerung ausdruecklich
vereinbarte Anrechnung ist ein Ausnahmevorschlag, kein Bankeingang und keine
allgemeine private Zahlungskontrolle. Der Status reviewed bestaetigt nur den
Klärungsstand; Abrechnung/Forderungen bleiben bis gesonderter Aktivierung wirksam.


### Aktivierter G1-Ausgleich

Nach gesonderter Finanzfreigabe ersetzt die erste G1-Aktivierung die bisherigen
aktiven Zahlungsaufforderungen. Alte Vereinszahlungen bleiben Bruttohistorie;
nicht weiterverwendete Nettoeingänge müssen an das ursprüngliche Mitglied zurück.
Die bestätigte Anrechnung auf eine neue Forderung ist separat vom Bankeingang
sichtbar. Bei privatem Ziel wird nur der private Rest erinnert; dessen Zahlung
bleibt unbekannt. Keine Forderung der auslegenden Person an sich selbst.

Auslagen-/Empfängerausgleich bezeichnet eine offene Vereinsverpflichtung aus dem
bestätigten G1-Vertrag. Er wird erst durch Abgleich eines realen Bankausgangs auf
6100 als ausgezahlt erfasst. Alte Mitgliederrückzahlungen laufen auf 6710. Wenn
der Verein das Restaurant tatsächlich bezahlt hat, braucht es vorhandene 6100-
Bankbelege; eine neue private Zielperson schuldet den gesonderten Ausgleich an
den Verein. Weitere Umstrukturierung setzt die finanzielle Rücknahme und Erledigung ihrer
Gegenposten nach c2d voraus.


### Rücknahme eines Zahlwegwechsels

Eine Finanzrücknahme lässt die ursprünglichen Anteile wieder gelten. Sie löscht
keine reale Zahlung. Spätere Vereinseingänge auf die zurückgenommenen Forderungen
bleiben an das Mitglied zurückzuzahlen (6710). Bereits ausgezahlte Auslagen werden
als Rückforderung an den Empfänger geführt (SONSTIGES/3620, Rückerstattung einer
Auslage); erst echter Bankeingang begleicht sie. Nicht ausgezahlte Auslagen entfallen.
Private Anrechnungen beim ursprünglichen Empfänger ausdrücklich neu klären, keine
privaten Zahlungen aus alten App-Werten vermuten. Ein weiterer Zahlwegwechsel wird
nach tatsächlicher Erledigung dieser Gegenposten möglich. Strukturkorrektur braucht
offene betroffene Jahre; echte Gegenzahlung zählt im eigenen Zahlungsjahr.


### Merch-Runde (v2, U2-18a)

Eine Runde bündelt ein ausgewähltes Sortiment und genau eine Bestellung pro Mitglied.
Während der Bestellphase ist die Bestellung verbindlich, aber änder-/stornierbar.
Preise bleiben zunächst vorläufig. Nach Schliessen und tatsächlicher Lieferanten-
bestellung werden effektive Ausführungspreise festgelegt: Einkaufspreis ohne Marge,
abzüglich festem Zuschuss einmal je Mitglied/Runde, höchstens Warenwert. Restlicher
Zuschuss wird nicht ausbezahlt. Erst dann entsteht die definitive Mitgliederforderung.

Geschuldeter Eigenanteil und Bankeingang bleiben getrennt. Noch ausstehende
Mitgliederzahlungen erhöhen nicht den Vereinszuschuss. Bezahlt ist keine Übergabe;
eine Runde wird durch Bankzahlung allein nicht abgeschlossen. Liefer-/Storno-/
Ersatzfälle und Lieferanten-/Mitgliederrückflüsse folgen getrennten Nachweisen.
Alte Bestellungen bleiben als Legacy erhalten, ohne erfundene Rundenzuordnung.


### Merch-Rechnung und kommerzielle Gutschrift

Eine Lieferantenrechnung deckt konkrete Mengen bereits bestellter Ausführungen.
Ihre ursprünglichen Warenkosten bleiben erhalten. Eine vom Lieferanten akzeptierte
Gutschrift senkt die verbleibende Menge; aktueller Warenwert, gedeckelter Zuschuss
und geschuldeter Eigenanteil werden neu berechnet. Bestehende Zahlungen bleiben.
Ohne echten Rückfluss ist eine Gutschrift keine Einnahme. Bei überzahlter Rechnung
bleibt eine Rückforderung an den Lieferanten, bei überzahltem Mitgliedsanteil eine
separate Rückzahlung an dieses Mitglied offen. Beide können unabhängig stattfinden.

Lieferantenausgänge teilen sich auf 6650/6660, Mitglieder zahlen über 3400. Reale
Lieferantenrückflüsse stehen auf 3620, Mitgliederrückzahlungen auf 6710. Die aktuelle
Zuschusshöhe ist deshalb nach Gutschriften nicht allein aus historischem 6660-Brutto
ablesbar. Keine zusätzliche Ausgabe für denselben Zuschuss und kein Auszahlen
ungenutzter Zuschüsse. Zahlung allein bedeutet weder Übergabe noch Rundenschluss.


### Merch-Warenbewegungen

Wareneingang zählt tatsächlich erhaltene Stücke einer definitiven Bestellposition;
Teilübergabe zählt die tatsächlich ans Mitglied gegebenen Stücke. Eine Retoure vom
Mitglied legt sie wieder bereit, eine Retoure an den Lieferanten verringert den
erhaltenen Bestand. Das sind physische Vorgänge und keine finanziellen Gutschriften.
Fehlerhafte Erfassung wird nachvollziehbar gegenkorrigiert, ohne Originale zu löschen.
Bestellung erfüllt bedeutet: alle nicht stornierten Stücke übergeben und der belegte
Zahlungs-/Rückzahlungsrest ausgeglichen. Ein Rundenschluss verlangt zusätzlich die
Lieferanten-/Ersatz-/Erstattungsprüfung (Folgepaket c2). Keine Ersatzfreigabe durch
eine Zahlung, Übergabe oder allgemeine frühere Preisbestätigung.

### Merch-Ersatz und Nachbearbeitung

Ein Ersatzangebot benennt Original und Ersatz mit Ausführung/Menge/Stückpreis sowie
bisherigem und neuem Warenwert, gedeckeltem einmaligem Zuschuss, Eigenanteil und
belegten Zahlungen. Das betroffene Mitglied stimmt ausdrücklich zu oder lehnt ab.
Erst tatsächliche Lieferantenklärung und separate Finanzübernahme machen den Ersatz
wirksam. Veränderte Grundlagen verlangen erneute Zustimmung. Kein ungenutzter
Zuschuss wird ausbezahlt, keine künstliche Zwischenrückzahlung bei Übernahme.

Die Runde schliesst automatisch erst nach tatsächlich vollständiger Übergabe,
Rechnungszuordnung und ausgeglichenen Mitglieder-/Lieferantenposten ohne offene
Ersatzfälle. Eine spätere Bankkorrektur oder Retoure öffnet die konkrete
Nachbearbeitung, niemals die frühere allgemeine Bestellphase. Der erste Abschluss
und die auslösenden Vorgänge bleiben historisch sichtbar.

Vollständiger Merch-Lieferantenausfall: nach realer Klärung die verbleibenden
Positionen dieses Lieferanten in der konkreten Runde gesammelt gutschreiben.
Vorher Folgen je betroffenem Mitglied und Lieferantenrechnung zeigen; andere
Lieferanten bleiben erhalten. Rückzahlungen an Mitglieder und Lieferantenrückflüsse
sind weiter unabhängige offene Posten, ohne automatischen Transfer.


### RSVP als ausdrückliche Antwort

Die Teilnahmeauswahl ist eine Zu-/Absage, kein Umschalter des aktuellen Bestands.
Dasselbe bestätigte Ziel mehrfach übermitteln erhält Antwortzeit und fachlichen
Bestand; eine spätere bewusste andere Antwort bleibt möglich. Ein gespeicherter
Boolwert ohne responded_at wird beim ersten ausdrücklichen Submit bestätigt.
Eine bestehende explizite BillBro-Anwesenheit bleibt unabhängig von der RSVP-Wahl.
Keine neue Mitgliedschaftsregel oder Bestandsneuberechnung dadurch (A-138).


### Bewertungsfreigabe und Statistikbestand (A-047)

Deaktivierte Eventbewertungen zählen nicht zu internen Bewertungsaggregaten oder
öffentlicher Hitlist. Ihre gespeicherten Werte bleiben für eine Wiederaktivierung
erhalten. Das Event bleibt ein Besuch und behält Teilnahme-, Ess-/Finanz- und
Trinkgeldstatistik. Beim Trinkgeldrekord entfällt nur die Bewertungsannotation,
nicht der finanzielle Rekord. Fehlende Bewertungsbasis bedeutet kein Nullsternergebnis.


### Vollständige Merch-Neubestellung (A-048)

Eine neue Legacy-Bestellung enthält mindestens eine verfügbare Ausführung mit
positiver Menge. Jede positive Position muss gültig sein; eine unbekannte oder
inaktive Auswahl darf keine unbemerkte Teilbestellung ergeben. Es gelten die
aktuellen Katalogpreise ohne Marge, auch vollständig kostenlose Bestellungen
sind möglich. Speichern ist atomar, Bestellbezeichnungen und Stückpreise werden
wie bisher als Positionssnapshot festgehalten. Bestehende Bestell-, Forderungs-
und Zahlungshistorie bleibt erhalten. Wiederholte erfolgreiche Neuanlage bleibt
eine separate Bestellung; kein neuer Wiederholschutz oder Rundencutover.


## Bestätigte Präzisierungen 06.12.2026

Ein Legacy-Bestellformular bezeichnet einen bewussten Versuch. Dieselbe Auswahl
nochmals absenden öffnet dieselbe Bestellung; ein neu geöffnetes Formular erlaubt
bewusst eine neue gleiche Bestellung. Spätere Bearbeitung/Zahlung bleibt erhalten.
Pro Google-Adresse nur ein Mitgliedskonto; Deaktivierung gibt die gespeicherte
Adresse nicht automatisch für ein anderes Konto frei. Bisherige Reminder-Zeitfenster
bleiben für diesen Release bestehen; ausserhalb wird nicht automatisch nachgeholt.
Ausgeschiedene Mitglieder mit gültigen GGL-Ergebnissen bleiben auch in der laufenden
Saison sichtbar, ohne daraus Kontozugriffsrechte abzuleiten.
