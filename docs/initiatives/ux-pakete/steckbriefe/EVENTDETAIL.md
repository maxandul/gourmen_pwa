# Seitensteckbrief: Eventdetail

Stand: 13.12.2026. **Form und Detailgrad vom Nutzer bestätigt (12.12.2026). Mit
UX-2 ergänzt (#35–#50, Rollen, Fragen 5–8) und am 13.12.2026 bestätigt.**
Seite: `/events/<id>` (Template `templates/events/detail.html`, Tabs Infos /
BillBro / Bewertungen). Ebene 3, Seitentyp Detail mit Assistent (BillBro) im Tab.
Grundlage: [UX-Konzept](../../../UX_KONZEPT.md), bestätigter Eventdetail-Entwurf
in `docs/initiatives/app-audit/OBERFLAECHENENTWUERFE.md` und `BILLBRO_INTERAKTION.md`,
Bewertungsregeln F8 in `docs/initiatives/app-audit/BEWERTUNG_GGL_ENTSCHEIDUNGEN.md`.
Die Bewertungen haben keine eigene Seite: `/ratings/event/<id>/…` leitet nur in
den Tab Bewertungen um. Fragen tragen die Nummern der gemeinsamen Liste in der
[Übersicht UX-2](UX2_UEBERSICHT.md).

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
Ausnahme (Entscheid 17.12.2026): Auf dem Tab BillBro erscheinen die BillBro-Karten
nicht (BillBro starten, Restaurant zuerst, Schätzen / Ess-Typ wählen, Warten auf die
Abrechnung), weil der Tab dasselbe zeigt. Zu-/Absage, Zahlen und Bewerten bleiben.

| Zustand | Mitglied | Organisator |
|---|---|---|
| Antwort offen | **Zusagen** / Absagen (zwei Knöpfe) | keine Frage nach Zu- oder Absage (Entscheid 16.12.2026): die App trägt die Zusage selbst ein, eine Absage gibt es nicht. Nur ältere Events ohne Zusage: **Ich bin dabei** und «Organisation tauschen» |
| Vor dem Anlass | keine Aufgabe: «Du bist dabei» und «Antwort ändern» | ohne Restaurant: **Details erfassen** und «Organisation tauschen»; mit Restaurant ruhig: «Details ändern» und «Organisation tauschen» |
| Am Eventtag, BillBro noch nicht begonnen | – | (nicht auf dem Tab BillBro: dort steht der Hinweis bzw. stehen die Schritte im Tab selbst) ohne Restaurant: **Details erfassen** («Erfasse zuerst das Restaurant»); mit Restaurant: «Nach dem Essen kannst du hier BillBro starten.», **BillBro starten** |
| Am Abend, Schätz-/Ess-Typ-Runde offen | **Schätzen** bzw. **Ess-Typ wählen** | **Runde schliessen**, sobald alle erfasst sind (vorher «Warten auf 2 Schätzungen») |
| Rechnung fehlt | «Warten auf die Abrechnung» | **Rechnung eingeben** (mit Zahlweg) |
| Gesamtbetrag offen | «Warten auf die Abrechnung» | **Gesamtbetrag bestätigen** (Vorschlag mit 7 % Trinkgeld) |
| Abgeschlossen, bewertbar | **Bewerten**; ist der Anteil noch offen, steht er dabei, mit «Zahlungsstand ansehen» als zweitem Knopf (Entscheid 16.12.2026: Bewerten vor Zahlen) | wie Mitglied |
| Abgeschlossen, bewertet oder nicht bewertbar, Anteil offen | «Dein Anteil CHF 84.00 an <Empfänger>», **Zahlungsstand ansehen** | wie Mitglied |
| Bewertung noch nicht möglich | «Bewerten ab dem Eventtag» (F6) | wie Mitglied |
| Alles erledigt | keine Karte | keine Karte |
| Vor dem Beitritt | «Vor deinem Beitritt, keine Teilnahme möglich» | – |

## 3. Aufbau (Ziel)

1. **Zurück zu Events** (mit Tab, Filter und Position der Liste)
2. **Titel:** Eventtyp als Text plus Datum, z.B. «Monatsessen, 17.12.2026»
3. **Statuszeile:** Uhrzeit (F5) · Restaurant · eigene Teilnahme · BillBro-Phase;
   bei Vorstands-Events «Nur Vorstand»
4. **Seitenkopf-Aktion:** «Bearbeiten» (`btn--outline`) für Berechtigte, über das Makro
   `page_header`. Die eine Hauptaktion steht in der Karte darunter.
5. **Karte «Jetzt zu tun»** (Abschnitt 2)
6. **Tabs** Infos / BillBro / Bewertungen (BillBro nach F2/F4, Bewertungen nach F8)
7. Seitenende: **Vorheriges / Nächstes Event**, darunter **Weitere Aktionen**
   (Abrechnung korrigieren, Korrektur-Entwürfe ansehen, Event löschen), jeweils mit
   einem kurzen Satz, der ohne Vorwissen verständlich ist (16.12.2026: «Korrektur-Entwürfe»
   statt «Vereinskorrektur», nur wenn es Entwürfe gibt oder die einfache Korrektur
   gesperrt ist) und eigenem Bestätigungsdialog

Keine Filterleiste. Seitenkopf-Baustein und Tabs sind seit UX-1b-3 vorhanden.

## 4. Infoliste

Kategorien: **Sofort** = oben bzw. ohne Scrollen sichtbar · **Nachfrage** =
weiter unten, aufklappbar oder im Detail · **Verschieben** = gehört an einen
anderen Ort · **Weglassen**.

### Kopf (heute über den Tabs)

| # | Information heute | Empfehlung | Begründung / Ziel |
|---|---|---|---|
| 1 | Titel = Typ-Icon + Datum (Typ nur für Screenreader) | Sofort, **Typ als Text** ergänzen | Icon allein ist nicht eindeutig. |
| 2 | **Uhrzeit: fehlt heute ganz** | Sofort, Statuszeile (F5) | Wichtigste Info vor dem Anlass. |
| 3 | Vorher / Weiter (direkt unter Titel) | Verschieben ans Seitenende (F3) | Selten gebraucht, schiebt die Aufgabe nach unten. |
| 4 | Klappe «Bearbeiten» (Organisation) mit drei Knöpfen | Verschieben | Bearbeiten → Knopf im Kopf. Die anderen beiden → Zeilen 5 und 6. |
| 5 | «Bewertung verhindern / zulassen» | Verschieben ins Bearbeiten-Formular (F8) | Das ist eine Einstellung des Events, keine Aktion. |
| 6 | «Event löschen» (Admin, nur künftige Events), Bestätigung per Browser-Popup | Verschieben nach «Weitere Aktionen» | Eigener Bestätigungsdialog mit Folgen statt Browser-Popup. |
| 35 | **Fehlt:** Hinweis bei Vorstands-Events | Sofort, «Nur Vorstand» in der Statuszeile | Sichtbarkeit als Text. |

### Tab Infos

| # | Information heute | Empfehlung | Begründung / Ziel |
|---|---|---|---|
| 7 | Teilnahme als Auswahlfeld in einer Kachel | Verschieben in Statuszeile bzw. «Jetzt zu tun» (F1) | Zwei klare Knöpfe statt Auswahlfeld. Ändern bleibt möglich. |
| 8 | «Nicht verfuegbar» (vor Beitritt) | Sofort, mit Grund | Heute ohne Grund, «ue» statt «ü». |
| 9 | Restaurant (oder «TBD») | Sofort, Statuszeile, mit Kartenlink | «TBD» → «Restaurant folgt». |
| 10 | Organisator mit Spirit Animal | Sofort, Kachel | Ansprechperson. |
| 11 | Preislevel (€ bzw. «TBD») | Nachfrage, Block «Restaurant» | Für die meisten nebensächlich; leer → weglassen. |
| 12 | Notizen (oder «keine Notizen») | Sofort, wenn vorhanden | Leer → weglassen. |
| 13 | Karte «Restaurant»: Adresse, Küche, Website | Nachfrage, ein Block «Restaurant» zusammen mit #11 | Heute auf Kachel und Karte verteilt. |
| 14 | Teilnehmerliste: alle Mitglieder mit Status | Sofort, **gruppiert**: Zugesagt (n) / Abgesagt (n) / Offen (n) | Heute eine lange gemischte Liste ohne Zahlen. |
| 36 | Adresse nur als Link «Google Maps»; die gespeicherte Adresse selbst wird nicht gezeigt | Sofort im Block «Restaurant»: Adresse als Text plus Kartenlink | Man sieht heute nicht, wohin es geht. |
| 37 | Website als vollständige Adresse ausgeschrieben | Nachfrage, als Link «Website» | Lange Adressen brechen auf dem Handy. |
| 38 | Zwischentitel «Übersicht» über den Kacheln | Weglassen | Doppelt zum Tab «Infos». |
| 39 | Status «Keine Antwort» (Liste) / «Zu-/Absagen» (Auswahl) / «Offen» (Bereinigung) | Sofort, überall «Offen» | Ein Wort für denselben Zustand. |

### Tab BillBro

| # | Information heute | Empfehlung | Begründung / Ziel |
|---|---|---|---|
| 15 | Link «Vereinskorrektur: Entwürfe ansehen» (Finanzrolle), ganz oben als Textlink | Verschieben nach «Weitere Aktionen» und in die Buchhaltung (offene Posten) | Verwaltungsaufgabe, nicht Teil der eigenen Abrechnung. |
| 16 | Link «Meinen Zahlungs- und Rückzahlungsstand ansehen», ganz oben | Verschieben in den Block «Dein Anteil» | Gehört zur eigenen Zahlung. |
| 17 | Private Betragserinnerungen, ganz oben | ~~Verschieben in den Block «Dein Anteil»~~ **Weg (18.12.2026):** Karte mit Ausblenden-Knopf entfällt; «Jetzt zu tun: zahlen» nur noch für Vereinsanteile | Nutzerentscheid. Betrag und Empfänger («An») stehen im Block «Dein Anteil». |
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
| 30 | «BillBro steht nur Teilnehmenden zur Verfügung» | nach F2 | – |
| 40 | Ess-Typ angezeigt als Rohwert «ALLIN», «SPARSAM», «NORMAL» | Sofort, «All-In», «Sparsam», «Normal» | Gleiche Beschriftung wie in der Auswahl und in der Korrektur. |
| 41 | «schliessen» mit Eszett geschrieben (Hinweissatz und Knopf «Schätzrunde schliessen») | Sofort, mit ss | Grundsatz: kein Eszett. |
| 42 | Knopf «Eingaben speichern» (grün) beim Trinkgeld-Vorschlag | Sofort, «Gesamtbetrag bestätigen» (`btn--primary`) | Knopf benennt das Ergebnis; Grün ist keine Hauptaktion. |
| 43 | Hintergrund-Abgleich alle 12 s lädt die Seite neu, auch während einer Eingabe | Sofort; bei geänderten Feldern statt Neuladen Hinweis «Neue Werte da · Aktualisieren» | Eingaben dürfen nie verloren gehen (Konzept 4). |
| 44 | Ungültiger Betrag ohne JavaScript → eigene Seite «Betrag prüfen» | Verschieben: Fehler am Feld im Tab, Eingabe erhalten | Siehe [BillBro-Seiten](BILLBRO_SEITEN.md) E. |

### Tab Bewertungen

| # | Information heute | Empfehlung | Begründung / Ziel |
|---|---|---|---|
| 31 | Meldungen (Flash) zusätzlich im Tab angezeigt | Weglassen | Doppelt zur Meldung oben. |
| 32 | Durchschnitt (Anzahl, Gesamt, Essen, Getränke, Service) | Sofort | Ohne Bewertungen «Noch nicht bewertet» statt 0 (F8-Regel). |
| 33 | Eigene Bewertung: Formular bzw. Anzeige mit Bearbeiten / Löschen | Sofort; «Bewerten» als Hauptaktion in «Jetzt zu tun», Löschen klein mit Dialog | Bewertung vor dem Event heute möglich (A-041) → F6. |
| 34 | Tabelle aller Bewertungen, 6 Spalten | Sofort; mobil als Liste (Name + Gesamt, zweite Zeile Highlight), Desktop Tabelle | 6 Spalten sind auf dem Handy zu breit. |
| 45 | Formular: Essen, Getränke, Service als Pflichtfelder, je vorausgewählt 5/5 | Sofort; keine Vorauswahl; Getränke und Service optional (F7) | F8 vom 11.10.2026 bestätigt, nicht umgesetzt. Vorauswahl verfälscht. |
| 46 | Formular dreimal kopiert (neu, ändern, Bereinigung) | Weglassen als Kopie: ein Partial | Eine Stelle für Regeln und Fehler. |
| 47 | Eigene Zeile «(du)» in der Liste | Sofort, «Du» mit dezenter Fläche | Konzept 5 (Rangliste). |
| 48 | Satz «Bewertungen stehen nur Teilnehmenden oder Organisatoren zur Verfügung.» | Sofort, mit Grund je Fall: «Ab dem Eventtag möglich» bzw. «Nur für Anwesende» | Konzept 4: Grund nennen. |

### Unsichtbar (Code ohne sichtbare Wirkung)

| # | Information heute | Empfehlung | Begründung / Ziel |
|---|---|---|---|
| 49 | Skripte für Knöpfe «Push-Erinnerung an Offene senden» und «Event löschen», die es nicht gibt; dazu abgeschaltete Erinnerungsfunktion in `app.js` | Weglassen (F14) | Toter Code mit Inline-Styles und Hex-Farben. |
| 50 | Bewertungs-Erinnerung (Push) verlinkt auf nicht vorhandene Adresse und erinnert auch bei «Bewertungen aus» | Sofort: Link auf Tab Bewertungen, kein Versand bei «Bewertungen aus» | A-045, Fehler. |

## 5. Rollen

| Rolle | Unterschied |
|---|---|
| Mitglied | Zu-/Absage, eigene BillBro-Eingaben als Anwesende, eigener Anteil, Bewerten als Anwesende, alle Bewertungen lesen |
| Organisator des Events | zusätzlich Bearbeiten, Anwesenheit, Runde schliessen, Rechnung, Gesamtbetrag, Zahlweg, Korrektur; bewerten auch ohne Anwesenheit (heutige Regel). **BillBro abrechnen (alles vor dem Abschluss) nur diese Person** (Entscheid 17.12.2026) |
| Admin, der nicht organisiert | Bearbeiten (damit auch Organisation übernehmen oder tauschen) und nach dem Abschluss «Abrechnung korrigieren»; BillBro abrechnen nicht, bis zum Abschluss sonst wie ein Mitglied |
| Reisekommissar / «Reisen verwalten» | bei Ausflügen Bearbeiten wie Organisator; BillBro abrechnen nur, wenn selbst Organisation |
| Finanzrollen (Schatzmeister, Revisor) | Vereinskorrektur-Entwürfe lesen; Schatzmeister bestätigt sie |
| Admin | alles wie Organisator; zusätzlich Event löschen (nur künftige Events) |
| Vorstand | sieht Vorstands-Events |

## 6. Offene Fragen an dich

Nummern der gemeinsamen Liste ([Übersicht UX-2](UX2_UEBERSICHT.md)):

1. **Teilnahme:** zwei Knöpfe «Zusagen» / «Absagen» statt Auswahlfeld?
   Empfehlung: ja.
2. **BillBro für Nicht-Teilnehmende:** Tab ganz ausblenden oder nach Abschluss
   Ergebnis (Rangliste, Gesamtbetrag) für alle zeigen? Empfehlung: nach Abschluss
   für alle zeigen, vorher ausblenden.
3. **Vorher / Weiter** ans Seitenende? Empfehlung: ja.
4. **Eventtypen ohne Rechnung:** Laut `DOMAIN.md` ist BillBro bei Monatsessen,
   Vorstandssitzung und Essen (Buchhaltung) üblich, bei Ausflug und
   Generalversammlung «nicht zwingend». Empfehlung: Tab bei diesen beiden für
   Mitglieder erst zeigen, wenn BillBro begonnen wurde (jemand hat einen Ess-Typ
   gewählt oder die Organisation hat einen Zahlweg gesetzt); die Organisation sieht
   ihn immer mit dem Satz «BillBro ist für diesen Anlass optional». Ohne neues Feld.

Neu in UX-2, betreffen diese Seite: **F5** Uhrzeit, **F6** Bewerten ab wann,
**F7** optionale Kategorien, **F8** Bedeutung von «Bewertungen aus», **F14** toter
Erinnerungscode.

## 7. Befunde, die diese Seite betreffen

A-020 (Erfassen/Bearbeiten doppelt), A-027, A-038, A-041, A-045, A-047, A-036 (U1i),
A-003/A-004/A-015 (Tabs, erledigt UX-1b-1/-3), A-017/A-018 (Formularfelder,
erledigt UX-1b-1/-3), A-044 (RSVP-Erinnerungen, zu F14).
