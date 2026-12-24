# UX-6 Merch: Entscheidungsgrundlage v1 oder v2 und offene Fragen F7

Stand: 20.12.2026. **Entschieden 20.12.2026: Weg C, M1–M13 und M15 wie
empfohlen; M14: Umbau jetzt (Weg C). Steckbriefe UX-6a und N1–N12 bestätigt
20.12.2026 («Passt, wie empfohlen»). Musterseite 30–33 entschieden («so
umsetzen», Menge mit «−»/«+»). UX-6a umgesetzt 20.12.2026** auf Branch
`claude/ux6-merch` (von master `412265d`), PWA 3.21.0; **live 22.12.2026, PR #41.**
UX-6b Lieferausnahmen umgesetzt 24.12.2026 ([Steckbrief](MERCH_LIEFERAUSNAHMEN.md),
PWA 3.22.0, Migration `u60220261224`). Staging-Test und Release macht die Leitstelle. Form wie [UX-5](UX5_UEBERSICHT.md).

So liest man ihn: Die Kurzfassung sagt, worum es geht. Danach der Vergleich
(heute v1 gegen Branch v2), dann drei Wege mit Empfehlung und die offenen
Fragen M1–M15, jede mit Empfehlung. Du antwortest nur dort, wo du anders
entscheiden willst. Erst danach entstehen die Seitensteckbriefe.

## Kurzfassung

- **Heute (v1)** ist Merch ein Dauershop: Mitglieder bestellen jederzeit, die
  Verwaltung setzt jede Bestellung von «Offen» über «Bestellt» auf «Geliefert»,
  beim Liefern entsteht die Forderung als Offener Posten in der Buchhaltung.
  Seit Oktober 2026 hat v1 mehrere Fehlerbehebungen aus dem App-Audit erhalten.
- **v2** auf `phase/10-merch-wip` (Mai 2026) ist ein Umbau auf **Bestellrunden**
  mit Zuschuss je Mitglied, vorläufigen und definitiven Preisen und acht
  Verwaltungsschritten. Du hast im Oktober 2026 entschieden, dass dieser Ablauf
  das Ziel ist, und die Fachregeln F7 grösstenteils bestätigt.
- **Aber:** Der Branch ist 255 Commits hinter master. Er kennt die Buchhaltung
  (Offene Posten, Kontoauszug), die Bereichsrechte, die UX-Bausteine und die
  Audit-Korrekturen nicht und widerspricht an drei Stellen den bestätigten
  F7-Regeln. Ihn «einfach übernehmen» geht nicht ohne grossen Umbau.
- **Empfehlung: Weg C.** Den Rundenablauf von v2 auf dem heutigen Stand neu
  aufbauen, v2 als Bauplan und Codequelle nutzen, in zwei Etappen (UX-6a
  Kernablauf, UX-6b Lieferausnahmen). Alte Bestellungen bleiben unverändert und
  lesbar.

## Was heute läuft (v1 auf master)

| Bereich | Heute |
|---|---|
| Mitglieder | `/member/merch` mit Tabs «Shop» und «Meine Bestellungen». Shop zeigt alle aktiven Artikel, Bestellung als Formular (Farbe, Grösse, Menge je Zeile). Eigene Bestellung bearbeiten, solange sie «Offen» ist. |
| Verwaltung | `/admin/merch` mit Tabs «Bestellungen» (Filter Status/Mitglied, Gruppierung nach Mitglied oder Artikel) und «Artikel». Bestelldetail mit Statuswechsel. Artikel mit Varianten (Farbe × Grösse) und Preis je Ausführung. |
| Preise | Je Variante Lieferantenpreis und Mitgliederpreis; Mitgliederpreis darf seit U2-11 den Einkaufspreis nicht übersteigen (keine Marge). Kein Zuschuss je Runde. |
| Geld | Beim Wechsel auf «Geliefert» entsteht ein Offener Posten (`MemberClaim`, Art Merch) über den Mitgliederpreis; Bezahlung über die Kontoauszug-Zuordnung in der Buchhaltung (Konten 3400/3410). |
| Rechte | Verwaltung: Bereichsrecht `merch_manage` (Admin, Marketingchef, Freigabe «Merch verwalten»). Shop: alle angemeldeten Mitglieder. |
| Audit-Korrekturen seit 10/2026 | U2-11 exakte Preise, U2-13 Shop verändert beim Anschauen nichts mehr, U2-14 stabile Varianten (Migration `u21420261018`, Bezeichnung je Position gesichert), U2-15 Preise beim Bearbeiten gebunden, U2-16a Status und Forderung atomar, U1-R04b4 Rechte über `merch_manage`. |
| Bekannte Fehler offen | **A-048** leere Bestellung (Menge 0, unbekannte Grösse) wird als Bestellung zu CHF 0 gespeichert; **A-052** zweimal Absenden ergibt zwei Bestellungen; **A-056** Gruppierung «nach Artikel» setzt still den Statusfilter auf «Offen». |

## Was v2 ist (Branch `phase/10-merch-wip`)

17 Commits vom 15. bis 27.05.2026, Basis `ee4eea1` (15.05.2026). Kern:
Datenmodell `merch_v2.py`, Verwaltung `merch_admin.py` (rund 2000 Zeilen),
Mitgliedershop `merch.py`, fünf neue Services, rund 2700 Zeilen Tests,
15 Templates, 6 Migrationen. Der Rest der 49'000 geänderten Zeilen sind
CSS-/JS-Kopien mit Fingerabdruck aus dem damaligen Release.

**Für Mitglieder:** Merch-Übersicht mit laufenden Runden und eigenen
Bestellungen. Pro Runde ein Shop mit Artikelwahl (Ausführung als Auswahl),
Warenkorb und «Bestellung einreichen». Fortschritt in vier Schritten:
Bestellen → Eingereicht, Preise folgen → Bezahlen → Abgeschlossen. Solange die
Runde offen ist: Bestellung ändern oder stornieren. Eine Bestellung je Mitglied
und Runde. Dashboard-Kachel zur eigenen Runde.

**Für die Verwaltung:** Merch-Hub mit Runden, Lieferanten, Sortiment,
Stammdaten Farben/Grössen und Statistik. Pro Runde acht Schritte:
Vorbereiten → Bestellungen sammeln → Beim Lieferanten bestellen → Effektive
Preise → Beleg → Wareneingang → Verteilung → Abgeschlossen. Sammelliste für den
Lieferanten (Excel), mehrere Lieferantenbelege je Runde (Drive),
Artikelbilder über Drive mit Zwischenspeicher, «Schritt zurück», Runde
stornieren, Altbestand-Forderungen als Leseansicht.

## Vergleich und bestätigte Zielregeln

«Zielregel» = im Oktober 2026 von dir bestätigt
([Mitgliedersicht](../../app-audit/MERCH_MITGLIEDER_ENTWURF.md),
[Verwaltung](../../app-audit/MERCH_VERWALTUNG_ENTWURF.md)).

| Thema | v1 heute | v2 Branch | Zielregel (bestätigt) |
|---|---|---|---|
| Bestellzeitraum | Shop immer offen | Bestellrunde mit Frist | Bestellrunde |
| Preis beim Bestellen | fester Mitgliederpreis | vorläufiger Preis, definitiver später | verbindlich trotz vorläufigem Preis, keine zweite Bestätigung |
| Zuschuss | keiner | Betrag je Mitglied und Runde, höchstens Warenwert | so |
| Marge | seit U2-11 keine | keine | Einkaufspreis je Ausführung minus Zuschuss, keine Marge |
| Wiederöffnen der Runde | – | setzt eingereichte Bestellungen auf Entwurf zurück | **eingereichte bleiben eingereicht** (v2 weicht ab) |
| Rundenschluss | – | automatisch, sobald alle abgeholt sind | **erst wenn bezahlt und übergeben** und keine Ausnahme offen (v2 weicht ab) |
| Warenkorb nicht eingereicht beim Schliessen | – | wird automatisch eingereicht | nicht geregelt → Frage M1 |
| Forderung und Zahlung | Offener Posten, Kontoauszug | eigener «Stub», «bezahlt» von Hand | nicht geregelt; Buchhaltung kennt Offene Posten → Frage M5 |
| Lieferantenrechnung | – | Betrag und Belege an der Runde | Lieferantenausgabe, Aufteilung 6650/6660, kein zusätzlicher Zuschussabgang (B01) |
| Teillieferung, nicht lieferbar, Ersatz, Lieferantenausfall, Rückzahlung | – | **fehlt** | alle bestätigt (Ersatz nur mit Zustimmung, Rückzahlungsbedarf statt Auszahlung) |
| Ändern nach Rundenschluss | – | nur über «Schritt zurück» der ganzen Runde | über Verwaltung je Bestellung; nach Lieferantenauftrag erst Möglichkeit klären; nach Zahlung Vorher/Nachher |
| Doppeltes Absenden (A-052) | möglich | strukturell gelöst (eine Bestellung je Runde) | – |
| Leere Bestellung (A-048) | möglich | leere Entwürfe verfallen beim Schliessen | – |

## Datenmodell und Migrationen

**v2 bringt sechs Migrationen:**

| Migration | Was sie tut | Fasst bestehende Daten an? |
|---|---|---|
| `f8e91d4c3b2a` | benennt `merch_articles`, `merch_variants`, `merch_orders`, `merch_order_items` in `…_legacy` um | **ja**: alle v1-Tabellen, Verweise darauf |
| `a9c81e2d4f03` | legt neue Tabellen mit den alten Namen an (Lieferanten, Artikel, Varianten, Runden, Rundenartikel, Bestellungen, Positionen) | nein (neu) |
| `b7c2e8f91d04` | 18 neue Audit-Aktionen | nein |
| `c4e8a9012b71` | Stammdaten Farben/Grössen, Variantenschlüssel; füllt Varianten nach | nur v2-Varianten |
| `d8f2a1c04e19` | Zeitpunkt «Beleg erledigt» an der Runde | nur v2-Runden |
| `e7f3b2a91c04` | mehrere Lieferantenbelege je Runde | nur v2-Runden |

**Warum das so nicht auf master passt:**

1. **Kette:** Die erste v2-Migration hängt an `d4e8f1a2b903` (Mai). master hat
   seither 30 Migrationen darüber, unter anderem `u21420261018`, das
   Spalten an `merch_order_items` (v1) ergänzt. v2 müsste neu angehängt werden.
2. **Buchhaltung:** `member_claims.merch_order_id` zeigt heute auf
   `merch_orders` (v1). Nach der Umbenennung zeigt der Verweis in der
   Datenbank auf `merch_orders_legacy`, im Code aber auf die neue v2-Tabelle.
   Offene Posten (Anlegen und Anzeige der Merch-Forderung) und die
   BillBro-Korrektur lesen diesen Verweis. Das wäre ein stiller Bruch an
   Geld-Daten.
3. **Gleiche Namen, anderer Inhalt:** Neue Tabellen unter alten Namen machen
   Backups, Auswertungen und das Nachzählen vor dem Release fehleranfällig.

**Production:** Die v2-Migrationen sind dort nie gelaufen (production
migriert nur die master-Kette, und dort kommt v2 nicht vor). Ob Staging sie
einmal hatte, ist nicht geprüft.

**Bestand in Production** (von der Leitstelle am 20.12.2026 nur lesend
gezählt, ohne Namen): 9 Bestellungen von 9 Mitgliedern, alle «Geliefert»,
erfasst zwischen 14.11. und 29.12.2025; keine offene Bestellung. 55
Positionen, 7 Artikel (alle aktiv), 60 Varianten. **0 Merch-Posten** in der
Buchhaltung: Die 9 Bestellungen wurden geliefert, bevor die Buchhaltung
Merch-Forderungen anlegte; ihre Bezahlung lief ausserhalb der App. Vor dem
Release erneut zählen (Werte müssen gleich bleiben).

## Aufwand, v2 auf den heutigen Stand zu bringen

| Baustelle | Was zu tun wäre |
|---|---|
| Oberfläche | Alle 15 v2-Templates stammen aus der Zeit vor UX-1: kein Seitenkopf-Makro, alte Tabs, Card in Card, Schrittleiste als `.billbro-workflow` statt `.stepper`, eigene Klassen. Praktisch neu bauen. |
| Rechte | v2 prüft Funktion direkt (Admin, Marketingchef; Schatzmeister für «bezahlt» und Statistik). Heute gilt `merch_manage` mit Bereichsfreigaben. Umbau auf den Scope; Schatzmeister wäre eine Rechte-Erweiterung. |
| Buchhaltung | v2 führt Forderungen selbst und markiert «bezahlt» von Hand. Anschluss an Offene Posten, Kontoauszug und Belege fehlt ganz (gab es im Mai noch nicht). |
| F7 | Wiederöffnen, Rundenschluss, automatisches Einreichen korrigieren; Lieferausnahmen und Änderung je Bestellung neu bauen. |
| Audit-Korrekturen | U2-11 bis U2-16a und U1-R04b4 hängen an den v1-Klassen, die v2 umbenennt. Für v2 neu nachweisen (Preise exakt, Lesewege ohne Änderung, atomare Wechsel). |
| Abhängigkeiten | Schalter `MERCH_V2_ENABLED`, Drive-Ordner für Bilder und Belege, Redis-Zwischenspeicher für Bilder, neue Bibliothek `openpyxl` für Excel. |
| Namensregel | v2 nutzt schon `display_spirit_rufname` in den Rundenlisten; Rest beim Neubau prüfen. |

Grob geschätzt: übernehmbar sind das Datenmodell (angepasst), die Zuschuss-
und Rundenlogik der Services und viele Tests. Templates, Routen, Rechte und
Buchhaltungsanbindung sind Neubau. Das ist mehr Arbeit als UX-5.

## Risiken für bestehende Bestellungen

Der heutige Bestand ist klein und abgeschlossen (9 gelieferte Bestellungen,
keine offene, keine Merch-Posten). Das Risiko liegt deshalb im Code, nicht in
den Daten:

- **Umbenennen der v1-Tabellen** (Weg B) bricht die Verknüpfung zwischen
  Merch-Posten und Bestellung im Code; heute gibt es zwar keine solchen
  Posten, aber jede künftige v1-Forderung wäre betroffen. Mit Weg C entfällt
  das: v1-Tabellen bleiben unverändert.
- **Die 9 alten Bestellungen** dürfen sich nicht ändern (Positionen, Beträge,
  Status). Prüfung vor dem Release: Anzahl und Summen vorher = nachher.
- **Keine nachträglichen Forderungen:** Die Umstellung legt für die alten
  Bestellungen keine Merch-Posten an (sie wurden ausserhalb der App bezahlt).

## Drei Wege

| | A: v1 behalten, nur Oberfläche | B: v2 übernehmen | **C: Rundenablauf neu auf heutigem Stand (Empfehlung)** |
|---|---|---|---|
| Was Mitglieder merken | Shop und Bestellungen nach Konzept, keine leeren und doppelten Bestellungen mehr. Ablauf bleibt Dauershop. | Bestellrunden, Zuschuss, Fortschritt in vier Schritten | wie B, mit Zahlung über die Buchhaltung wie heute; frühere Bestellungen bleiben sichtbar |
| Merch-Verwaltung | Liste und Artikel nach Konzept, Gruppierung ohne Filterfehler | acht Schritte je Runde, Lieferanten, Stammdaten, Statistik | acht Schritte je Runde mit heutigen Bausteinen; Sortiment bleibt wie heute (Artikel mit Varianten) |
| Bestätigte F7-Regeln | nicht erfüllt (kein Zuschuss, keine Runde) | teilweise, drei Abweichungen | erfüllt (UX-6b für die Lieferausnahmen) |
| Datenmodell | unverändert | Umbenennung + 7 neue Tabellen | nur **neue** Tabellen für Runden und Rundenbestellungen, ein neuer Verweis an `member_claims`; v1-Tabellen und ihre Daten bleiben unberührt |
| Buchhaltung | wie heute | fehlt | Forderung als Offener Posten wie heute |
| Rechte | unverändert | Umbau nötig | unverändert (`merch_manage`; Zahlungen wie heute in der Buchhaltung) |
| Aufwand | klein, ein Paket wie UX-4 | sehr gross, hohes Risiko | gross, zwei Pakete (6a Kernablauf, 6b Ausnahmen) |
| Nachteil | Arbeit am System, das du stilllegen willst; Zuschuss weiterhin nur über tiefere Preise | bricht Geld-Daten, verliert Audit-Korrekturen | dauert; v2-Code wird nur teilweise wiederverwendet |

**Empfehlung C.** Du willst den Rundenablauf, und er ist fachlich schon
entschieden. A wäre Oberflächenarbeit am Altsystem, die mit der Umstellung
weggeworfen wird. B übernimmt alte Fehler und gefährdet die Verknüpfung mit
der Buchhaltung. C nutzt v2 als Bauplan, schliesst an das an, was heute
funktioniert (Sortiment, Offene Posten, Kontoauszug, Rechte), und fasst
bestehende Bestellungen nicht an.

**Einschränkung:** Steht in den nächsten Monaten keine Merch-Bestellung an,
kann UX-6 auch warten; die drei Fehler A-048/A-052/A-056 lassen sich dann
klein in v1 beheben (halber Tag, ohne Oberflächenumbau). Frage M14.

**Vorschlag Etappen für C:**

- **UX-6a Kernablauf:** Runde vorbereiten (Name, Frist, Zuschuss, Lieferant als
  Text, Artikel aus dem Sortiment), Bestellungen sammeln (Mitgliedershop),
  schliessen und wieder öffnen nach Zielregel, Sammelliste für den Lieferanten,
  definitive Preise, Forderungen als Offene Posten, Lieferantenbeleg, Übergabe,
  Abschluss bei «bezahlt und übergeben». Dazu: Mitglieder-Merch neu, Verwaltung
  neu, v1-Bestellungen als «Frühere Bestellungen» lesbar, Hero «Zum Shop» auf
  dem Dashboard. Eine Migration (nur neue Tabellen und eine neue Spalte).
- **UX-6b Lieferausnahmen:** Position nicht lieferbar (Neuberechnung,
  Rückzahlungsbedarf), Ersatz mit Zustimmung des Mitglieds, Teillieferung,
  Lieferantenausfall, Änderung einer Bestellung nach Rundenschluss mit
  Vorher/Nachher.

## Entscheid (20.12.2026)

Nutzer: «Weg C wie empfohlen». Damit gelten alle Empfehlungen M1–M13 und M15;
M14 ist mit der Wahl von C beantwortet (Umbau jetzt, nicht warten). Nächster
Schritt sind die Seitensteckbriefe für UX-6a mit dem genauen Datenmodell,
das vor jeder Migration nochmals vorgelegt wird.

## UX-6a: Steckbriefe (bestätigt 20.12.2026, N1–N12 wie empfohlen)

| Seite | Adresse | Ebene / Seitentyp | Steckbrief |
|---|---|---|---|
| Datenmodell, Schritte, Beträge, Buchhaltung, Migration | – | – | [MERCH_DATENMODELL](MERCH_DATENMODELL.md) |
| Merch, Runde, frühere Bestellung; Dashboard und Hub | `/member/merch`, `/member/merch/rounds/<id>`, `/member/merch/order/<id>` | 2 Liste, 3 Detail mit Formular | [MERCH_MITGLIED](MERCH_MITGLIED.md) |
| Merch-Verwaltung, Runde, Runde vorbereiten, Preise festlegen, Sortiment, frühere Bestellung | `/admin/merch…` | 2 Arbeitsbereich, 3 Detail mit Schrittleiste, 4 Formular | [MERCH_VERWALTUNG](MERCH_VERWALTUNG.md) |

**Was Mitglieder merken:** Bestellt wird nur noch, wenn eine Runde offen ist,
mit Hinweis auf dem Dashboard. Jede Ausführung steht mit vorläufigem Preis
da; man sieht Zuschuss und Eigenanteil, prüft und reicht verbindlich ein. Bis
zum Schliessen kann man ändern oder stornieren. Danach zeigt die Runde den
definitiven Betrag; bezahlt wird wie die anderen Vereinsposten. Die alten
Bestellungen stehen unter «Frühere Bestellungen».

**Was die Merch-Verwaltung merkt:** Statt Einzelbestellungen mit Status führt
sie Runden in acht Schritten, je mit einem Satz «Jetzt zu tun» und einem
Knopf. Sammelliste je Runde, Preise festlegen mit Vorschau, Beleg geht in die
Buchhaltung, Übergabe je Person. Kein «Gewinn» und kein Mitgliederpreis mehr
im Sortiment.

**Migration:** ja, eine (vier neue Tabellen, zwei neue leere Spalten,
Audit-Aktionen); fasst keine bestehenden Daten an. Details im Datenmodell.

**Rechte:** unverändert (`merch_manage` für die Verwaltung, alle Mitglieder
für den Shop); neue Adressen mit derselben Prüfung wie die heutigen.

### Neue Bausteine für die Musterseite (vor der Umsetzung)

| Baustein | Warum neu |
|---|---|
| Schrittleiste mit acht Schritten, Handy mit aufklappbarer Übersicht | `.stepper` ist bisher für 3–5 Schritte entschieden |
| Bestellformular: Ausführungen als Zeilen mit Mengenfeld, Betrag mit Zuschuss und Eigenanteil (vorläufig/definitiv) | gibt es noch nicht |
| Personenzeile mit Übergabe (Knopf, Rücknahme) und Zahlungsstand | Personenzeile ist entschieden, die zwei getrennten Zustände nicht |
| Vorschau Preisfestlegung: je Person vorläufig → definitiv | ähnlich BillBro-Korrektur, mit Zuschuss |

### Fragen zu den Steckbriefen

Du antwortest nur, wo du anders willst.

| # | Frage | Empfehlung |
|---|---|---|
| N1 | Bestellformular: jede Ausführung als eigene Zeile mit Mengenfeld (statt heute Farbe wählen → Grösse wählen → Anzahl, «Weitere Variante hinzufügen»). Bei vielen Ausführungen je Artikel ein Aufklapper. | Ja |
| N2 | Vor dem Einreichen eine **Prüfseite** (Positionen, Beträge, Satz zur Verbindlichkeit), erst dann «Bestellung verbindlich einreichen». | Ja |
| N3 | Im Sortiment entfallen **Mitgliederpreis**, **Gewinn** und das tote Feld **Bild-URL**; Runden rechnen mit dem Einkaufspreis. Beim Speichern eines Artikels wird der Mitgliederpreis intern gleich dem Einkaufspreis gesetzt; gespeicherte Werte der alten Bestellungen bleiben. | Ja |
| N4 | Ändern einer Runde: Angebot nur im Entwurf; Frist und Beschreibung bis zur Lieferantenbestellung; **Zuschuss bis zur Preisfestlegung** (die Beträge der Mitglieder rechnen sich dann neu, vorläufig). | Ja |
| N5 | Schritt «Beleg» lässt sich auch **ohne Datei** abschliessen («Weiter ohne Beleg»), weil eine fehlende Belegdatei nach B01 nichts blockiert. | Ja |
| N6 | Ist die Rechnung höher als die Summe der effektiven Preise (z.B. Versand), trägt der **Verein** die Differenz; sie wird angezeigt, nicht auf Mitglieder verteilt. | Ja |
| N7 | «Übergeben» je Person ohne Dialog, mit «Rücknahme», solange die Runde nicht abgeschlossen ist. | Ja |
| N8 | Dashboard: **Hero** «Merch-Runde … · bestellen bis …» mit «Zum Shop», solange offen und noch nicht eingereicht; Kachel «Merch» zeigt den Stand der jüngsten Rundenbestellung. | Ja |
| N9 | Beim Öffnen einer Runde **eine Push-Mitteilung** an alle Mitglieder mit Push («Merch-Runde Winter 2027 offen, bestellen bis 15.01.»). Keine weiteren Mitteilungen in UX-6a. | Ja |
| N10 | Mitglied: alte Bestellungen im Aufklapper «Frühere Bestellungen»; eigene Detailseite statt Weiterleitung. | Ja |
| N11 | Runde der Verwaltung: Schrittleiste mit acht Schritten, «Jetzt zu tun» mit einem Knopf, Kennzahlen, Bestellungen als Personenzeilen (Musterseite zuerst). | Ja |
| N12 | In Schritt 2 zeigt die Runde auch, **wer noch nicht bestellt hat** («5 Mitglieder ohne Bestellung», aufklappbar mit Namen), damit die Verwaltung erinnern kann. | Ja |

## Offene Fragen F7 (fachlich)

| # | Frage | Empfehlung |
|---|---|---|
| M1 | Was passiert mit einem Warenkorb, den das Mitglied beim Schliessen der Runde **nicht eingereicht** hat? (v2 reicht ihn automatisch ein.) | Er verfällt. Verbindlich ist nur, was das Mitglied selbst einreicht. Im Shop steht deutlich «Noch nicht eingereicht». |
| M2 | Schliesst die Runde **automatisch an der Frist** oder von Hand? | Von Hand durch die Merch-Verwaltung; die Frist wird angezeigt. |
| M3 | Eine Bestellung je Mitglied und Runde, die man bis zum Schliessen ändern kann? | Ja (löst A-052). |
| M4 | **Rückschritte** der Runde nach «Beim Lieferanten bestellt»? | Keine. Bis dahin «Wieder öffnen» nach Zielregel. Danach Korrekturen nur je Bestellung (UX-6b). |
| M5 | **Wann entsteht die Forderung** und wie wird bezahlt? | Mit dem Festlegen der definitiven Preise als Offener Posten (Art Merch, Betrag = Eigenanteil). Bezahlt wird wie heute über die Kontoauszug-Zuordnung; kein «bezahlt»-Knopf in Merch. Eigenanteil 0 ergibt keinen Posten. |
| M6 | **Lieferantenrechnung** in der Buchhaltung? | Die Merch-Verwaltung lädt den Beleg an der Runde hoch; er landet als Beleg in der Buchhaltung. Die Runde zeigt die Aufteilung (Mitgliederanteile → 6650, Zuschuss → 6660). Buchen macht der Schatzmeister wie heute; keine automatische Buchung. |
| M7 | Zuschuss je Runde: Pflichtfeld, 0 erlaubt? | Ja. |
| M8 | Mehrere Runden **gleichzeitig offen**? | Nein, höchstens eine offene Runde (einfacher Shop und Hero). Abgeschlossene Runden bleiben einsehbar. |
| M9 | Lieferausnahmen erst in **UX-6b**? Bis dahin regelt die Verwaltung solche Fälle ausserhalb der App (Forderung in der Buchhaltung erlassen bzw. anpassen). | Ja. |

## Offene Fragen zum Umfang

| # | Frage | Empfehlung |
|---|---|---|
| M10 | Sortiment: heutige Artikel mit Varianten und Preis je Ausführung weiter nutzen (statt v2-Stammdaten für Farben/Grössen)? | Ja. Das heutige Sortiment ist seit U2-14 stabil; keine zweite Artikelverwaltung. |
| M11 | Lieferant als eigene Liste (v2) oder als Textfeld an der Runde? | Textfeld an der Runde. |
| M12 | **Alte v1-Bestellungen:** bleiben unverändert und lesbar («Frühere Bestellungen» beim Mitglied, «Altbestand» in der Verwaltung); neue Bestellungen nur noch über Runden. Der Bestellweg von v1 wird abgeschaltet (heute keine offene v1-Bestellung). | Ja. |
| M13 | Artikelbilder über Drive mit Zwischenspeicher (v2) und Excel-Export? | Nein. Bilder wie heute (Bildadresse am Artikel), Sammelliste als Tabelle und CSV. Keine neuen Dienste oder Bibliotheken. |
| M14 | Steht in den nächsten Monaten eine Merch-Bestellung an? | Bitte angeben. Wenn ja: C jetzt. Wenn nein: A-048/A-052/A-056 klein in v1 beheben und UX-6a später. |
| M15 | Hero «Laufende Merch-Runde · Zum Shop» auf dem Dashboard in UX-6a? | Ja, solange eine Runde offen ist und man noch nichts eingereicht hat (danach nur die Kachel unter «Zur Info»). |

## Rechte

Mit Weg C bleiben die Rechte gleich: Merch-Verwaltung nur mit
`merch_manage` (Admin, Marketingchef, Freigabe «Merch verwalten»), Shop für
alle angemeldeten Mitglieder, Zahlungen in der Buchhaltung mit den heutigen
Buchhaltungsrechten. Neue Seiten bekommen dieselbe Prüfung wie die heutigen
Merch-Verwaltungsseiten. Beleg: Test nach dem Muster
`tests/routes/test_ux5_access_matrix.py`, Vorher-Tabelle auf master als erster
Commit. Statistik für den Schatzmeister (v2) wäre eine Erweiterung und ist
nicht vorgesehen.

## Doku weicht vom Code ab (mit UX-6a nachgeführt)

- `docs/ARCHITECTURE.md` (Blueprint `admin`): Merch-Verwaltung jetzt korrekt
  «nur mit `merch_manage`».
- `docs/DOMAIN.md` (Merchandise): «Differenz = Vereinsmarge» ersetzt durch
  Runde, Zuschuss, Eigenanteil und die Konten 6650/6660.
- `docs/UI.md`: die v2-Klassen (`.merch-round-*`, `.merch-admin-*`,
  `.page-content--merch-*`), die auf master kein CSS und kein Template hatten,
  sind aus dem Register entfernt.

## Nächste Schritte

1. ~~Entscheid Weg und M1–M15~~ erledigt 20.12.2026 (Weg C).
2. ~~Rechte-Test mit Vorher-Tabelle~~ erledigt (eigener Commit).
3. ~~Seitensteckbriefe~~ bestätigt 20.12.2026.
4. ~~Musterseite 30–33~~ entschieden 20.12.2026.
5. ~~Migration, Code, Doku~~ UX-6a umgesetzt 20.12.2026.
6. Staging-Test durch den Nutzer und Release (Leitstelle). Vor dem Release in
   Production nachzählen: `merch_orders`, `merch_order_items`, `merch_articles`,
   `merch_variants`, `member_claims`, `receipts` vorher = nachher; neue Tabellen
   `merch_rounds`, `merch_round_items`, `merch_round_orders`,
   `merch_round_order_items` leer.
7. UX-6b (Lieferausnahmen, M9) und Aufräumen (alter Bearbeitungsdienst,
   `merch_catalogue`, `merch-order-edit.js`).
