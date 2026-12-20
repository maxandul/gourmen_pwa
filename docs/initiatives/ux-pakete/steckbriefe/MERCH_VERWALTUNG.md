# Seitensteckbrief: Merch-Verwaltung (Übersicht, Runde, Formulare, Sortiment, frühere Bestellungen)

Stand: 20.12.2026. **UX-6a, bestätigt 20.12.2026 (wie empfohlen, N1–N12); umgesetzt 20.12.2026 (Branch `claude/ux6-merch`, Staging-Test offen).**
Seiten: `/admin/merch` (heute `admin/merch/index.html`, Tabs Bestellungen und
Artikel), neu `/admin/merch/rounds/<id>` (Runde), `/admin/merch/rounds/new`
und `…/<id>/edit` (Runde vorbereiten / bearbeiten), `…/<id>/prices` (Preise
festlegen mit Vorschau); bestehend `/admin/merch/articles/<id>` (+ `/new`,
`/edit`), `/admin/merch/orders/<id>` (frühere Bestellung).
Fragen: [Übersicht UX-6](UX6_UEBERSICHT.md), Regeln: [Datenmodell](MERCH_DATENMODELL.md).

## 1. Zweck

**Hauptfrage Merch-Verwaltung:** In welchem Schritt steht die Runde, und was
ist jetzt zu tun?

## 2. Merch-Verwaltung (`/admin/merch`)

Ebene 2, **Arbeitsbereich** mit drei Tabs: **Runden · Sortiment · Frühere
Bestellungen**. Hauptaktion im Seitenkopf: «Runde vorbereiten» (öffnet das
Formular; fehlt, solange schon ein Entwurf existiert, dann «Entwurf
weiterbearbeiten»).

**Tab Runden:** laufende Runden als Listenzeilen: «Winter 2027» rechts
«Bestellungen sammeln», darunter «6 Bestellungen · Frist 15.01.2027».
Abgeschlossene und abgebrochene Runden im Aufklapper «Abgeschlossen 2». Leer:
«Noch keine Bestellrunde. Runde vorbereiten.»

**Tab Sortiment:** Artikel als Listenzeilen (Name, rechts «7 Ausführungen»,
darunter «Einkauf CHF 32.00–34.00»); inaktive Artikel im Aufklapper.
«Artikel erfassen» als Nebenknopf über der Liste. Zeile öffnet den Artikel.

**Tab Frühere Bestellungen:** die Bestellungen aus dem alten Shop als
Listenzeilen: Person ([Spirit-Animal] [Rufname]), rechts Betrag, darunter
«14.11.2025 · Geliefert». Nur lesen.

**Infoliste (heute)**

| # | Information heute | Empfehlung | Begründung / Ziel |
|---|---|---|---|
| 1 | Tab «Bestellungen» mit Filterklappe (Status, Member, Sortierung) und Karten je Bestellung | **Ändern:** Tab «Frühere Bestellungen» als Liste ohne Filter | 9 Bestellungen, alle geliefert. |
| 2 | Sortierung «nach Artikel» setzt still den Statusfilter (A-056) | **Weglassen** | Die Sammelliste gehört in die Runde und zeigt genau deren Bestellungen. A-056 erledigt. |
| 3 | Tab «Lieferanten» (Sammelbestellung aller offenen Bestellungen), heute nur per Adresse | **Verschieben** in die Runde, Schritt 3 | – |
| 4 | Karte je Bestellung: Bestell-Nr., Bestellt am, Geliefert am, Artikel, Gesamtbetrag, Statuschip, «Details» | **Sofort** in der Zeile: Person, Datum, Status, Betrag; Bestell-Nr. auf der Detailseite | Ruhiger. |
| 5 | Tab «Artikel» als Karten mit Farben, Grössen, Preis Lieferant/Member, Inaktiv-Chip | **Ändern:** Listenzeilen | Card in Card weg. |
| 6 | Kennzahlen «Artikel aktiv», «Gewinn» (aus dem alten Admin-Bereich, UX-4) | «Artikel aktiv» als Zahl im Tab Sortiment; **«Gewinn» weglassen** | Keine Marge (F7). Rundenkennzahlen stehen in der Runde. |
| 7 | Filter «Member» mit allen Mitgliedern | **Weglassen** | – |

## 3. Runde (`/admin/merch/rounds/<id>`)

Ebene 3, **Detail mit Schrittleiste** (wie BillBro). Rückweg «Zur
Merch-Verwaltung».

**Aufbau (Ziel)**

1. **Seitenkopf** Titel, Statuszeile «Schritt 2 von 8 · Bestellungen sammeln ·
   Frist 15.01.2027». Hauptaktion = Aktion des aktuellen Schritts (Tabelle
   unten), sonst «Runde bearbeiten» als Nebenknopf.
2. **Schrittleiste** acht Schritte (bestätigt 10/2026). Handy: aktueller
   Schritt und aufklappbare Übersicht; Computer: ganze Leiste (Musterseite,
   N11).
3. **Jetzt zu tun** (`.next-step`): ein Satz und genau eine Aktion.
4. **Kennzahlen** (`.metric-tiles`, ab Schritt 2): Bestellungen («6 von 11»),
   Warenwert, Zuschuss, Eigenanteile; ab Schritt 7 «Bezahlt 4 von 6»,
   «Übergeben 3 von 6». «vorläufig» bis zur Preisfestlegung.
5. **Bestellungen** als Personenzeilen: [Spirit-Animal] [Rufname], rechts
   Eigenanteil, darunter «3 Artikel · eingereicht 04.01.». Antippen klappt die
   Positionen auf. In Schritt 7 je Zeile «Übergeben» (Nebenknopf, danach
   «Übergeben · Rücknahme») und der Zahlungsstand aus der Buchhaltung
   («bezahlt», «CHF 72.00 offen»).
6. **Sammelliste** (ab Schritt 3): Tabelle Artikel, Ausführung, Menge,
   Einkaufspreis, Summe; Totalzeile; «Als CSV herunterladen».
7. **Angebot der Runde** (Schritt 1, danach nur lesen): bestellbare
   Ausführungen mit vorläufigem Preis.
8. **Beträge und Beleg** (ab Schritt 4): Werteliste Lieferantenkosten,
   davon Mitgliederanteile (6650) und Zuschuss (6660), Rechnungsbetrag und
   Differenz; Belege als Zeilen mit Link in die Buchhaltung.
9. **Weitere Aktionen** (zugeklappt): «Runde bearbeiten», «Wieder öffnen»
   (nur Schritt 3), «Runde abbrechen» (bis Schritt 3, Pflichtgrund), «Runde
   löschen» (nur Entwurf). Je mit Folgensatz und Bestätigungsdialog.

**Aktion je Schritt**

| Schritt | Jetzt zu tun | Hauptaktion | Bestätigung |
|---|---|---|---|
| 1 Vorbereiten | «Wähle die Ausführungen und prüfe Frist und Zuschuss.» | «Runde öffnen» | Dialog: «Alle Mitglieder können ab sofort bestellen.» |
| 2 Sammeln | «6 Bestellungen eingereicht. Frist 15.01.2027.» | «Runde schliessen» | Dialog: «6 Bestellungen werden verbindlich. Mitglieder können nicht mehr ändern.» |
| 3 Lieferant | «Bestelle die Sammelliste beim Lieferanten.» | «Lieferantenbestellung aufgegeben» | Dialog: «Danach kann die Runde nicht mehr geöffnet oder abgebrochen werden.» |
| 4 Preise | «Erfasse die effektiven Preise aus der Rechnung.» | «Preise erfassen» (Formular) | Vorschauseite (Geld) |
| 5 Beleg | «Lade die Rechnung des Lieferanten hoch.» | «Beleg hochladen»; «Weiter ohne Beleg» als Nebenknopf | – |
| 6 Wareneingang | «Prüfe, ob alles geliefert wurde.» | «Ware ist da» | Dialog |
| 7 Verteilung | «3 von 6 übergeben, 4 von 6 bezahlt.» | keine (Übergeben je Zeile) | Übergeben ohne Dialog, mit Rücknahme |
| 8 Abgeschlossen | «Alles bezahlt und übergeben.» | keine | – |

## 4. Runde vorbereiten / bearbeiten (`…/rounds/new`, `…/<id>/edit`)

Ebene 4, **Formular** (Konzept 2.7), dasselbe für Neu und Bearbeiten.
Gruppen: **Runde** (Titel*, Beschreibung, Lieferant, Frist), **Geld**
(Zuschuss je Mitglied in CHF*, Hinweis «höchstens der Warenwert, wird nicht
ausbezahlt»), **Angebot** (aktive Artikel, je Artikel die Ausführungen als
Ankreuzliste mit Einkaufspreis, «alle» je Artikel). Am Ende «Runde speichern»
/ «Abbrechen». Bearbeiten: Angebot nur im Entwurf änderbar, Frist und
Beschreibung immer bis Schritt 3, Zuschuss bis zur Preisfestlegung (N4).

## 5. Preise festlegen (`…/<id>/prices`)

Ebene 4, **Formular mit Vorschauseite** (Geld, Konzept 3).

1. Formular: Tabelle Ausführung, Menge, vorläufiger Preis, Feld «effektiver
   Preis (CHF)», vorbelegt mit dem vorläufigen. Rechnungsbetrag (optional).
   «Weiter zur Vorschau».
2. Vorschau: je Mitglied Eigenanteil vorläufig → definitiv, Summen
   (Warenwert, Zuschuss, Eigenanteile), Satz «Für 5 Mitglieder entsteht ein
   Offener Posten in der Buchhaltung, total CHF 312.00.» Knöpfe «Preise
   festlegen» und «Preise ändern».

## 6. Sortiment: Artikel (`/admin/merch/articles/…`)

Bestehende Seiten, nur angeglichen (Ebene 3 Detail, Ebene 4 Formular).

| # | Information heute | Empfehlung | Begründung / Ziel |
|---|---|---|---|
| 1 | Detail: Name, Beschreibung, Bild-URL, Basis-Lieferantenpreis, Basis-Mitgliederpreis, Basis-Gewinn, Erstellt, Aktualisiert | **Sofort:** Werteliste Name, Beschreibung, Einkaufspreis, Status; Erstellt/Aktualisiert auf Nachfrage; **Bild-URL, Mitgliederpreis, Gewinn weglassen** (N3, M13) | Runden rechnen mit dem Einkaufspreis. |
| 2 | Varianten-Tabelle mit Mitgliederpreis, Gewinn, Erstellt, Aktionen | **Ändern:** Farbe, Grösse, Einkaufspreis, Status (randlos) | Kein Knopf pro Zeile. |
| 3 | Formular: Name*, Beschreibung, Bild-URL (noch nicht aktiv), Lieferanten-Preis*, Mitglieder-Preis*, Farben*, Grössen* | **Ändern:** Mitglieder-Preis und Bild-URL entfallen; der Mitgliederpreis wird intern gleich dem Einkaufspreis gesetzt (N3) | Keine Marge, keine toten Felder. |
| 4 | «Grösse» mit ß in Tabellenkopf und Knöpfen | **Sofort** «Grösse» | Kein Eszett. |
| 5 | Neuer Artikel: kein Rückweg «Zur Merch-Verwaltung» mit Tab | Rückweg zum Tab Sortiment | Konzept 1. |

## 7. Frühere Bestellung (`/admin/merch/orders/<id>`)

Ebene 3, nur lesen. Werteliste Person, Bestellnummer, Bestellt am, Geliefert
am, Status; Positionen als Tabelle (Artikel, Ausführung, Menge, Preis); Total.
**Weglassen:** Lieferantenpreise und «Gewinn» je Position, Statusformular
(alle geliefert, alter Ablauf beendet). Die Formular-Adressen bleiben mit
denselben Rechten bestehen.

## 8. Rollen

Wie heute: `merch_manage` (Admin, Marketingchef, Freigabe «Merch verwalten»)
für alle Seiten dieses Steckbriefs; neue Seiten mit derselben Prüfung. Der
Schatzmeister sieht Merch-Posten und Belege in der Buchhaltung wie heute, aber
nicht die Merch-Verwaltung. Beleg: `tests/routes/test_ux6_access_matrix.py`.

## 9. Befunde

A-056 (Gruppierung verändert Statusfilter): erledigt, weil die Gruppierung
entfällt; die Sammelliste zeigt ausdrücklich die Bestellungen dieser Runde.

## 10. Offene Fragen

N3–N7, N11, N12 in der Übersicht.
