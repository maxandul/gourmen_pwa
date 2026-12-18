# Seitensteckbrief: Dashboard

Stand: 18.12.2026. **UX-3, bestätigt 18.12.2026 (wie empfohlen; Musterseite 22: Variante B).** Form wie [Eventdetail](EVENTDETAIL.md).
**Nachtrag 18.12.2026:** «Private Betragserinnerungen» auf Wunsch des Nutzers entfernt (Zeilen 11, 14 und 15 der Infoliste).
Seite: `/dashboard/` (Template `templates/dashboard/index.html`, Route `dashboard.index`).
Ebene 1, Seitentyp **Startseite** (Konzept 2.1). Fragen tragen die Nummern der
gemeinsamen Liste in der [Übersicht UX-3](UX3_UEBERSICHT.md).

So liest man ihn: Abschnitt 1–3 sagen, wofür die Seite da ist. Abschnitt 4 listet
jede Information, die die Seite heute zeigt, mit Empfehlung. Du korrigierst nur
dort, wo du anderer Meinung bist.

## 1. Zweck

Persönlich: Was steht für mich an? Die Seite nach dem Anmelden.

**Hauptfrage Mitglied:** Muss ich heute etwas tun, und was kommt als Nächstes?
**Hauptfrage Organisation:** Fehlt bei meinem nächsten Anlass noch etwas?

## 2. Hauptaktion je Zustand

| Zustand | Anzeige |
|---|---|
| Normaltag, nichts offen | Keine Hauptaktion. «Zu erledigen» zeigt einen Satz «Alles erledigt.» |
| Normaltag, Aufgaben offen | Jede Aufgabe ist eine Listenzeile (`.item-list`) mit direktem Ziel (antippen öffnet). Keine Hauptaktion im Seitenkopf. |
| Eventtag | **Hero** oben, genau wie auf Events: Zusagen/Absagen, BillBro oder Zum Event ([G1](UX3_UEBERSICHT.md)). Zwei Events am selben Tag: gestapelt. |

## 3. Aufbau (Ziel)

1. **Seitenkopf** «Dashboard» ohne Aktion, ohne Statuszeile.
2. **Hero «Heute»**, nur am Eventtag, serverseitig, derselbe Baustein wie auf Events
   (ein gemeinsames Makro, damit beide Seiten gleich bleiben).
3. **Zu erledigen**: nur eigene, wirklich fällige Aufgaben, in dieser Reihenfolge:
   offener Betrag ans Vereinskonto bzw. an eine Person (mit Betrag), Zu-/Absage,
   Restaurant ergänzen (Organisation), Bereinigung, Bewertung ([G3](UX3_UEBERSICHT.md)).
   Ohne Aufgaben «Alles erledigt.».
4. **Zur Info**: vier Kacheln wie heute (nächstes Event, letzter Anteil, GGL, Merch),
   aber ohne «TBD» ([G4](UX3_UEBERSICHT.md)).
5. **Erkunden** (Merch, Statistik). «Private Betragserinnerungen» entfernt (Nachtrag 18.12.2026).

## 4. Infoliste

| # | Information heute | Empfehlung | Begründung / Ziel |
|---|---|---|---|
| 1 | Seitenkopf «Dashboard» | Sofort, unverändert | – |
| 2 | Kein Hero (Hamburg-Hero in UX-2 entfernt) | **Ändern:** Hero für das heutige Event wie auf Events (G1) | Konzept 2.3 und Regel 2: Hero nur für heute/jetzt, höchstens einer. |
| 3 | Kachel «BillBro – Heutiges Event» unter «Zu erledigen» | **Weg**, der Hero übernimmt | Sonst steht dasselbe zweimal oben. |
| 4 | Kachel «Bereinigung – n fehlende Angaben» | Sofort | Fällige eigene Aufgabe mit Ziel. |
| 5 | Kachel «Zu-/Absage – Monatsessen am …» (nächstes Event in 30 Tagen ohne Antwort) | Sofort | – |
| 6 | Kachel «Restaurant ergänzen – Dein Essen am …» (Organisation, 30 Tage) | Sofort | – |
| 7 | Abschnitt «Zu erledigen» verschwindet ganz, wenn nichts offen ist | **Ändern:** Überschrift bleibt, darunter «Alles erledigt.» | Konzept 2.1 und 4: ruhiger Satz statt Lücke. |
| 8 | Fehlt: Bewertung des letzten Events (dabei gewesen, noch nicht bewertet). Logik liegt ungenutzt in `rating_prompt.py` | **Neu** als Aufgabe «Bewerten» (G3) | Konzept 2.1 nennt Bewertung als Aufgabe. |
| 9 | Abschnitt «Offene Posten»: Card «Du schuldest CHF x», je Posten Art, Event/Jahr, Betrag, «Teilweise bezahlt», Hinweis Vereinskonto bzw. «Direkt an [Name] überweisen» | **Ändern:** als erste Aufgabe in «Zu erledigen» («Offener Betrag CHF x»), die Einzelposten darunter in einem Aufklapper (G3) | Konzept 2.1: offener Beitrag ist eine Aufgabe. Es gibt keine eigene Seite dafür, darum bleiben die Einzelheiten auf dem Dashboard. Vereinskonto und private Auslage weiter getrennt benannt. |
| 10 | Kachel «Nächstes Event»: Restaurant oder Ort, sonst «TBD»; Datum oder «TBD» | Sofort; am Eventtag das **nächste nach heute** (das heutige steht im Hero); ohne Event «Keines geplant» | Konzept 4: keine Platzhalter wie «TBD». |
| 11 | Kachel «Letzter Anteil»: Betrag, «Betrag ausgeblendet» oder «CHF TBD»; Datum, «Geschuetztes Event» oder «TBD» | Sofort; ohne Anteil «Noch keiner»; Schreibweise «Geschütztes Event». **Nachtrag 18.12.2026:** immer der Betrag, «Betrag ausgeblendet» entfällt | Umlaut-Fehler im Text, «TBD» weg. Ohne Ausblenden gibt es nichts zu verbergen. |
| 12 | Kachel «GGL Rang»: «Rang 3» oder «Rang TBD», ohne Punkte, Link auf Tabelle; **Rang war bei Gleichstand falsch** (A-032) | Sofort; «Rang 3 von 11» und zweite Zeile «34 Punkte · Saison 2026»; ohne Punkte «Noch keine Punkte»; Rang aus der Tabelle (korrigiert) | A-032 entschieden 18.12.; Konzept 2.1 nennt GGL-Rang als Info. |
| 13 | Kachel «Merch-Status»: Status und Datum der letzten Bestellung oder «TBD» | Sofort; ohne Bestellung «Noch keine Bestellung», Link zum Shop | – |
| 14 | Abschnitt «Private Betragserinnerungen»: Rückgängig-Knopf, Zeilen, Link «Meine Erinnerungen einschliesslich ausgeblendeter ansehen» – Überschrift steht auch ohne Erinnerungen da | ~~Sofort, aber nur mit Inhalt; Link kürzer «Alle Erinnerungen»~~ **Weg (Nachtrag 18.12.2026):** Abschnitt, Rückgängig-Knopf und eigene Seite entfallen; die alte Adresse leitet aufs Dashboard | Nutzerentscheid: «Zur Info» zeigt den letzten eigenen Anteil, das genügt. Private Zahlungen kennt die App ohnehin nicht. |
| 15 | «Erkunden»: Merch (Shop und Bestellungen), Statistiken (KPIs und Charts) | Sofort; Beschreibung «Statistik der Monatsessen» statt «KPIs und Charts». Die dritte Zeile «Private Erinnerungen» ist wieder weg (Nachtrag 18.12.2026) | Konzept 2.1 Punkt 4. Englische Fachwörter vermeiden. |
| 16 | Kacheln «Zu erledigen» als 2er-Raster (`.dashboard-intent-tile`) | **Ändern:** Liste wie die Listenzeile bei Events (`.item-list`), Betrag bzw. «Antwort offen» rechts; offene Posten als Aufklapper darunter | Entscheid 18.12. auf der Musterseite (Abschnitt 22, Variante B): ruhiger, gleiches Muster wie Events. |

## 5. Rollen

Alle Mitglieder sehen dieselbe Seite mit ihren eigenen Daten. «Restaurant ergänzen»
nur für die Organisation. Keine Verwaltungsaufgaben (Schatzmeister usw.) auf dem
Dashboard; die gehören in ihre Bereiche.

## 6. Offene Fragen

G1, G3, G4, G5 in der [Übersicht UX-3](UX3_UEBERSICHT.md). Merch-Runden-Hero (G2)
erst mit UX-6, weil v1 keine Bestellrunde kennt.

## 7. Befunde

A-032 = U3-02 (Rang bei Gleichstand, korrigiert 18.12.2026).
