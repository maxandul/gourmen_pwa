# Seitensteckbrief: Eventdetail

Stand: 12.12.2026. **Probe-Steckbrief. Form und Detailgrad vom Nutzer bestätigt;
Empfehlungen und Fragen in Abschnitt 5 noch offen** (Durchsicht mit UX-2 Events).
Seite: `/events/<id>` (Template `templates/events/detail.html`, Tabs Infos /
BillBro / Bewertungen). Ebene 3, Seitentyp Detail mit Assistent (BillBro) im Tab.
Grundlage: [UX-Konzept](../../../UX_KONZEPT.md), bestätigter Eventdetail-Entwurf
in `docs/initiatives/app-audit/OBERFLAECHENENTWUERFE.md` und `BILLBRO_INTERAKTION.md`.

So liest man ihn: Abschnitt 1–3 sagen, wofür die Seite da ist. Abschnitt 4 listet
**jede Information, die die Seite heute zeigt**, mit meiner Empfehlung. Du
korrigierst nur dort, wo du anderer Meinung bist.

## 1. Zweck

Ein Anlass mit allem, was ich dafür tun muss: zusagen, am Abend BillBro, danach
zahlen und bewerten.

**Hauptfrage Mitglied:** Bin ich dabei, wann und wo ist es, und was muss ich
jetzt tun?
**Hauptfrage Organisator:** Was fehlt noch, bis der Abend abgerechnet ist?

## 2. Hauptaktion je Zustand

Oben auf der Seite, direkt unter Titel und Statuszeile, steht immer genau
**eine** Karte «Jetzt zu tun» mit einer Hauptaktion. Sie ändert sich mit dem Zustand.

| Zustand | Mitglied | Organisator |
|---|---|---|
| Antwort offen | **Zusagen** / Absagen (zwei Knöpfe) | wie Mitglied; zusätzlich «3 Antworten offen» |
| Zugesagt, vor dem Anlass | keine Aufgabe: «Du bist dabei» und «Antwort ändern» | «Bearbeiten» (Nebenaktion) |
| Am Abend, Schätz-/Ess-Typ-Runde offen | **Schätzen** bzw. **Ess-Typ wählen** | **Runde schliessen**, sobald alle erfasst sind (vorher «Warten auf 2 Schätzungen») |
| Rechnung fehlt | «Warten auf die Abrechnung» | **Rechnung eingeben** |
| Gesamtbetrag offen | «Warten auf die Abrechnung» | **Gesamtbetrag bestätigen** (Vorschlag mit 7 % Trinkgeld) |
| Abgeschlossen, Anteil offen | «Dein Anteil CHF 84.00 an <Empfänger>», **Zahlungsstand ansehen** | wie Mitglied |
| Abgeschlossen, bewertbar | **Bewerten** | wie Mitglied |
| Alles erledigt | keine Karte | keine Karte |
| Vor dem Beitritt | «Vor deinem Beitritt, keine Teilnahme möglich» | – |

## 3. Aufbau (Ziel)

1. **Zurück zu Events** (mit Filter und Position der Liste)
2. **Titel:** Eventtyp als Text plus Datum, z.B. «Monatsessen, 17.12.2026»
3. **Statuszeile:** Uhrzeit · Restaurant · eigene Teilnahme · BillBro-Phase
4. **Karte «Jetzt zu tun»** (Abschnitt 2); daneben «Bearbeiten» für Organisation
5. **Tabs** Infos / BillBro / Bewertungen
6. Seitenende: **Vorheriges / Nächstes Event**, darunter **Weitere Aktionen**
   (Bewertungen sperren/zulassen, Korrektur und Verlauf, Event löschen)

## 4. Infoliste

Kategorien: **Sofort** = oben bzw. ohne Scrollen sichtbar · **Nachfrage** =
weiter unten, aufklappbar oder im Detail · **Verschieben** = gehört an einen
anderen Ort · **Weglassen**.

### Kopf (heute über den Tabs)

| # | Information heute | Empfehlung | Begründung / Ziel |
|---|---|---|---|
| 1 | Titel = Typ-Icon + Datum (Typ nur für Screenreader) | Sofort, **Typ als Text** ergänzen | Icon allein ist nicht eindeutig. |
| 2 | **Uhrzeit: fehlt heute ganz** | Sofort, Statuszeile | Wichtigste Info vor dem Anlass. |
| 3 | Vorher / Weiter (direkt unter Titel) | Verschieben ans Seitenende | Selten gebraucht, schiebt die Aufgabe nach unten. |
| 4 | Klappe «Bearbeiten» (Organisation) mit drei Knöpfen | Verschieben | Bearbeiten → Knopf im Kopf. Die anderen beiden → Zeilen 5 und 6. |
| 5 | «Bewertung verhindern / zulassen» | Verschieben ins Bearbeiten-Formular | Das ist eine Einstellung des Events, keine Aktion. |
| 6 | «Event löschen» (Admin), Bestätigung per Browser-Popup | Verschieben nach «Weitere Aktionen» | Eigener Bestätigungsdialog mit Folgen statt Browser-Popup. |

### Tab Infos

| # | Information heute | Empfehlung | Begründung / Ziel |
|---|---|---|---|
| 7 | Teilnahme als Auswahlfeld in einer Kachel | Verschieben in Statuszeile bzw. «Jetzt zu tun» | Zwei klare Knöpfe statt Auswahlfeld. Ändern bleibt möglich. |
| 8 | «Nicht verfuegbar» (vor Beitritt) | Sofort, mit Grund | Heute ohne Grund, «ue» statt «ü». |
| 9 | Restaurant (oder «TBD») | Sofort, Statuszeile, mit Kartenlink | «TBD» → «Restaurant folgt». |
| 10 | Organisator mit Spirit Animal | Sofort, Kachel | Ansprechperson. |
| 11 | Preislevel (€ bzw. «TBD») | Nachfrage, Block «Restaurant» | Für die meisten nebensächlich; leer → weglassen. |
| 12 | Notizen (oder «keine Notizen») | Sofort, wenn vorhanden | Leer → weglassen. |
| 13 | Karte «Restaurant»: Adresse, Küche, Website | Nachfrage, ein Block «Restaurant» zusammen mit #11 | Heute auf Kachel und Karte verteilt. |
| 14 | Teilnehmerliste: alle Mitglieder mit Status | Sofort, **gruppiert**: Zugesagt (n) / Abgesagt (n) / Offen (n) | Heute eine lange gemischte Liste ohne Zahlen. |

### Tab BillBro

| # | Information heute | Empfehlung | Begründung / Ziel |
|---|---|---|---|
| 15 | Link «Vereinskorrektur: Entwürfe ansehen» (Finanzrolle), ganz oben als Textlink | Verschieben nach «Weitere Aktionen» und in die Buchhaltung (offene Posten) | Verwaltungsaufgabe, nicht Teil der eigenen Abrechnung. |
| 16 | Link «Meinen Zahlungs- und Rückzahlungsstand ansehen», ganz oben | Verschieben in den Block «Dein Anteil» | Gehört zur eigenen Zahlung. |
| 17 | Private Betragserinnerungen, ganz oben | Verschieben in den Block «Dein Anteil» | Dito. |
| 18 | Schrittleiste (Schätzrunde → Rechnung → Gesamtbetrag → Abgeschlossen) | Sofort | Bestätigt. |
| 19 | Hinweissatz je Phase und Rolle | Sofort, ein Satz unter der Schrittleiste | Bestätigt. |
| 20 | Zahlweg der Rechnung (Vereinskarte / auslegendes Mitglied), Formular für Organisation bereits in der Schätzrunde | Verschieben in den Organisatorschritt «Rechnung» | In der Schätzrunde noch nicht nötig. Mitglieder sehen den Empfänger im Block «Dein Anteil». |
| 21 | «Deine Werte»: Anteil und Ess-Typ (nach Abschluss) | Sofort, Block **«Dein Anteil»**: Betrag, Empfänger, bezahlt, offen, Zahlungsstand-Link (#16), Erinnerungen (#17) | Empfänger steht heute getrennt in der Karte «Zahlweg», bezahlt und offen fehlen hier. Alles zur eigenen Zahlung an einem Ort. |
| 22 | Rechnungsübersicht: Gesamtbetrag, Trinkgeld, Anteile je Ess-Typ | Nachfrage, aufklappbar «So setzt sich der Anteil zusammen» | Nur für Interessierte. |
| 23 | «Korrektur vorbereiten / Verlauf» (Organisation), zweimal vorhanden | Verschieben nach «Weitere Aktionen», nur einmal | Seltener, schwerer Eingriff. |
| 24 | Schätz-Rangliste (Rang, Name, Schätzung, Differenz) | Sofort nach Abschluss, unter «Dein Anteil» | Der unterhaltsame Teil des Abends. |
| 25 | Meine Schätzung / mein Ess-Typ (Anzeige + «ändern») oder Formular | Sofort in der Schätzrunde (= «Jetzt zu tun»), danach Nachfrage | Nach Abschluss in der Rangliste sichtbar. |
| 26 | Anwesenheit prüfen: alle Mitglieder mit «Nicht da / Da» (Organisation) | Sofort für Organisation in der Schätzrunde | Bestätigt; nach Abschluss ausblenden (heute auch danach sichtbar, nur ohne Knöpfe). |
| 27 | Runde schliessen / wieder öffnen | Hauptaktion Organisation | «Wieder öffnen» als Nebenaktion. |
| 28 | Rechnungsbetrag eingeben (Organisation) | Hauptaktion Organisation, Schritt «Rechnung» | – |
| 29 | Trinkgeld-Vorschlag 7 % + «Übernehmen» + manueller Betrag | Hauptaktion Organisation; manueller Betrag als Nachfrage («Anderen Betrag») | Heute zwei Karten, eine genügt. |
| 30 | «BillBro steht nur Teilnehmenden zur Verfügung» | **Offene Frage**, siehe unten | – |

### Tab Bewertungen

| # | Information heute | Empfehlung | Begründung / Ziel |
|---|---|---|---|
| 31 | Meldungen (Flash) zusätzlich im Tab angezeigt | Weglassen | Doppelt zur Meldung oben. |
| 32 | Durchschnitt (Anzahl, Gesamt, Essen, Getränke, Service) | Sofort | – |
| 33 | Eigene Bewertung: Formular bzw. Anzeige mit Bearbeiten / Löschen | Sofort; «Bewerten» als Hauptaktion in «Jetzt zu tun», Löschen klein mit Dialog | Bewertung vor dem Event heute möglich (A-041) → «Ab Eventende möglich». |
| 34 | Tabelle aller Bewertungen, 6 Spalten | Sofort; mobil als Liste (Name + Gesamt, zweite Zeile Highlight), Desktop Tabelle | 6 Spalten sind auf dem Handy zu breit. |

## 5. Offene Fragen an dich

1. **Teilnahme:** zwei Knöpfe «Zusagen» / «Absagen» statt Auswahlfeld?
   Empfehlung: ja.
2. **BillBro für Nicht-Teilnehmende:** Tab ganz ausblenden oder nach Abschluss
   Ergebnis (Rangliste, Gesamtbetrag) für alle zeigen? Empfehlung: nach Abschluss
   für alle zeigen, vorher ausblenden.
3. **Vorher / Weiter** ans Seitenende? Empfehlung: ja.
4. **Eventtypen ohne Rechnung** (z.B. GV, Vorstandssitzung ohne Essen):
   BillBro-Tab dort ausblenden? Muss fachlich geprüft werden (`DOMAIN.md`).

## 6. Befunde, die diese Seite betreffen

A-020 (Erfassen/Bearbeiten doppelt), A-027, A-038, A-041, A-036 (U1i),
A-003/A-004/A-015 (Tabs), A-017/A-018 (Formularfelder).
