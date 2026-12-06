# Endlicher Weg zum Abschluss

Stand 18.11.2026 nach deaktivierten Bewertungen. Keine neue Befundsuche, keine Produktionsfreigabe.
Diese Liste ergänzt den verbindlichen IMPLEMENTATION_PLAN als Abschlusssteuerung.
Historischer Umfang: 141 Befunde, bestätigte Fachregeln und die dort genannten
externen Abnahmen. Keine zusätzlichen Refactoringziele allein aufgrund Dateigrösse
oder theoretischer Verbesserungsmöglichkeit. Neue Befunde nur aufnehmen, wenn ein
konkreter Fehler/eine erhebliche Sicherheits- oder Datenlücke belegt ist.

## Aktueller Stand 06.12.2026

[Rekonstruktionsnachweis](RECOVERY_2026_12_06.md) und
[Release-Entwurf](ABS_08_RELEASE_ENTWURF.md) ersetzen verlorene Abschlussunterlagen
als neue Nachweise auf recovery/app-audit-20261206. [141-Zeilen-Abgleich](ABS_08_ABNAHMEABGLEICH.csv).
D-01 entschieden/umgesetzt, D-02 bisherige Fenster für diesen Release bestätigt.
Neue frische Testzahlen verwenden, frühere Zahlen nicht als wiederholt ausgeben.
Reale PostgreSQL-/Geräte-/Betriebsabnahmen bleiben offen; keine weitere neue
Refactoringfolge. Ältere «nächste Pakete» unten bleiben historischer Verlauf.

## Tatsächlicher Abgleich

[ABSCHLUSSREGISTER.csv](ABSCHLUSSREGISTER.csv) erfasst alle 141 ursprünglichen IDs
eindeutig, mit Ursprung, Titel, Abschlussgruppe, aktuellen Planhinweisen und
Paketdokument-Kandidaten. Historisches PAKETREGISTER.csv unverändert. Kandidaten
sind Fundstellen, keine automatische Erledigtwertung: manche erwähnen Grenzen
oder ältere Zustände. Fehlende Zuordnung beweist umgekehrt keinen aktuellen Bug.

Beim ersten Registerabgleich nach U4-08 besassen 65 IDs einen expliziten
begrenzten lokalen Nachweishinweis im Plan. Das ist keine Zahl vollständig erledigter Befunde und kein Fortschrittsprozent.
Bei den damals übrigen 76 IDs war zuerst ein aktueller Nachweis zuzuordnen oder der alte
Befund mit einem gezielten aktuellen Gegenbeispiel zu bestätigen. Der aktuelle
Einzelstand steht im Register. Kein pauschales
Neutesten aller alten Szenarien. A-009 zusätzlich konkret abgeglichen: die zwei alten
fehlenden PNG-Mappings sind im aktuellen Manifest nicht mehr enthalten; Assetcheck
ist grün. A-008 ist mit U4-06/07/08 lokal abgedeckt, nicht mehr neue Warteschlange.

Beim Quellabgleich war ein aktueller Rest bestätigt: A-001. Registrierte
BillBro-Routen riefen billbro/index.html und billbro/calculator.html auf, diese
Templates fehlten. Jetzt kompatible Redirects zum aktuellen Event-Tab mit erhaltenen
Zugriffsprüfungen und 182 gemeinsamen Python-Prüfungen; auch benachbarter kaputter
PDF-Rückweg behoben. [Nachweis](ABS_01_BILLBRO_ALTWEGE.md). Keine echte Browserabnahme.

## Vor Veröffentlichung: acht feste Abschlussgruppen

Dies sind Ergebnisgruppen, keine Zusage von acht Chats oder acht kleinen Commits.
Je Gruppe bestehende Nachweise zuerst zuordnen, nur tatsächliche Lücken bearbeiten.

| Gruppe | Konkretes Ergebnis | Grenze / Fertigkriterium |
|---|---|---|
| ABS-01 Fachfunktionen und Rechte | Verbleibende U1/U2/U3-Befunde den lokalen Paketen zuordnen; A-001 zuerst. Bestätigte F1–F8/B01/B02/R13-/Merchverträge gegen implementierte Erfolgs-, Fehler- und Korrekturketten abgleichen. | Für jede zugeteilte ID: begrenzt belegt, aktuell widerlegt, gezielt behoben oder ausdrücklich begründete Grenze. Keine Altzahlung/Datenhistorie umdeuten; keine unbewiesene Gesamt-Erledigung aus Paketnamen. |
| ABS-02 Aktive Oberfläche und Bedienung | Verbleibende funktionale U4-Punkte: insbesondere Desktopbreite, Tab-/Filterkontext, Dialogfokus, Labels/Feldfehler, Theme/Drawer und schmale Tabellen prüfen. | Aktive Seitenfamilien mit langen/leeren/Fehlerdaten bedienen; konkrete Funktions-/Zugänglichkeitsmängel beheben. Keine universelle Card-/CSS-Umschreibung als Voraussetzung. |
| ABS-03 PWA, Versand und Laufzeit | U5-Punkte mit aktuellem Stand abgleichen: Formulare beim Update, Offlinefehler, Cron-/Versandstatus/Retry, Timeouts, Kalender und relevante Query-Skalierung. | Keine falschen Erfolgsanzeigen, Datenverlust-/Accountwechselprobleme oder unkontrollierten aktiven Versandwege. Messbare Laufzeitprobleme priorisieren; theoretische Optimierung zurückstellen. |
| ABS-04 Aktive Altwege und Abschlussdokumentation | U6-Altpfade auf tatsächliche Consumer prüfen; aktive kaputte Einstiege ersetzen/weiterleiten. Veraltete Aussagen mit aktuellen Nachweisen abgleichen. | Keine defekten registrierten/nutzbaren Wege, widersprüchlichen Startaufträge oder verlorenen Bestandsdaten. Ungenutzten Code nicht allein fürs Aufräumen löschen. |
| ABS-05 PostgreSQL und Migrationen | Isolierte PostgreSQL-Testbasis: Migrationskette, Summen-/Rollback-/Parallelitätsverträge, Einmalverbrauch, letzter Admin und Sperren prüfen. | Konkrete reproduzierbare DB-Nachweise; SQLite ersetzt sie nicht. Keine Produktionsmigration ohne eigenen Auftrag. |
| ABS-06 Browser und Geräte | Vereinbarte Desktop-/Phone-/Tablet-/PWA-Matrix: Kernabläufe, Tastatur/Fokus/Zoom, mehrere Tabs, Updates, Offline-/Kontowechsel und Widerruf. | Pro kritischem Szenario Gerät/Version/Ergebnis dokumentiert. Ausstehende reale Tests nicht durch DOM-/VM-Simulation schliessen. |
| ABS-07 Dienste und Wiederherstellung | Reale Mail-/Push-Zustellung, Drive-Rechte/Teilfehler, Cronkonfiguration, Monitoring, Backup/Restore und Admin-Notfall anhand Betriebsregister prüfen. | Gezielte Testkonten/isolierte Restoreumgebung und konkreter Auftrag. Keine unaufgeforderten Nachrichten/Freigabeänderungen. D-01 Google-Mehrfachzuordnung vor betroffenem Rollout entscheiden. |
| ABS-08 Freigabe und Auslieferung | Aktuelle gebündelte Regression, dokumentierte bekannte Grenzen und Migrations-/Rückfallplan; Freigabe des konkreten Releasepakets. | Erst nach geklärten relevanten Gruppen veröffentlichen. Lokale Commits sind keine Push-/Merge-/Deployfreigabe. |

Die Gruppen ABS-05/06/07 können parallel zur lokalen Umsetzung vorbereitet werden,
benötigen jedoch reale Umgebungen/Geräte bzw. konkrete externe Aufträge. Ihre offene
Evidenz ist kein automatisch bestätigter Fehler. Entscheidungen und technische
Nachweise bleiben getrennt. Das jetzige «ok» beauftragt diesen Abgleich, keinen
Produktionszugriff oder Versand.

## Spätere Verbesserung statt Veröffentlichungsvoraussetzung

| Gruppe | Umfang | Ausnahmeregel |
|---|---|---|
| SP-01 | Weitere gemeinsame Card-/Toolbar-/Tabellen-/Chartbausteine, CSS-/Templateaufteilung und Erstellen-/Bearbeiten-Deduplizierung (A-006/A-007/A-020). A-099: drei ungültige Werte in chip__count/search-field__input/accordion-item__content ohne Templateconsumer separat erhalten; bei konkreter Aktivierung prüfen. | Ein konkreter aktiver Funktions-/A11y-Fehler bleibt ABS-02; reine Strukturbeobachtung begründet keinen Releaseblocker. |
| SP-02 | Löschen nachweislich ungenutzter Controller, alte Hashdateien und weitere reine Bereinigung (u.a. A-097). | Aktive kaputte Consumer bleiben ABS-04; Daten/alte Clients/Weiterleitungen vor Löschen berücksichtigen. |

Weitere Performance- oder Komfortideen werden nur als spätere Verbesserungen
geführt, sofern kein konkretes Releaseproblem besteht. Keine stille Streichung
bestätigter Fachregeln oder gemeldeter Fehler.

## Verbindlicher nächster Schritt

Bisher 109 Register-IDs in neunundfünfzig begrenzten Blöcken neu abgeglichen. Das sind keine
vollständig abgeschlossenen Ergebnisgruppen oder Produktionsfreigaben; insbesondere
PostgreSQL-Rennen, reale Browser/Geräte und Betriebsnachweise bleiben separat offen.

| IDs | Konkreter lokaler Nachweis |
|---|---|
| A-001 | [BillBro-Altwege](ABS_01_BILLBRO_ALTWEGE.md) |
| A-021/A-022/A-032 | [GGL-Abgleich](ABS_01_GGL_ABGLEICH.md) |
| A-028 | [Bereinigungskontext](ABS_01_BEREINIGUNGSKONTEXT.md) |
| A-027/A-038/A-039 | [Eventpflege](ABS_01_EVENTPFLEGE.md) |
| A-034 | [Jahresplanung](ABS_01_JAHRESPLANUNG.md) |
| A-044 | [RSVP-Auswahl](ABS_01_RSVP_AUSWAHL.md) |
| A-112/A-115 | [Versandstatus/Timeout](ABS_03_VERSANDSTATUS_TIMEOUT.md) |
| A-116/A-117 | [Legacy-Push/BillBro](ABS_03_LEGACY_PUSH.md) |
| A-118 | [Mehrgeräte-Registrierung](ABS_03_MEHRGERAETE.md) |
| A-119/A-120 | [Status-/Flash-Bedienung](ABS_02_STATUS_FLASH.md) |
| A-016 | [Chart-Dialog-Fokus](ABS_02_CHART_DIALOG.md) |
| A-015 | [Tab-/Filterkontext](ABS_02_TABKONTEXT.md) |
| A-014 | [Desktop-Shell](ABS_02_DESKTOP_SHELL.md), visuelle Geometrieprüfung offen |
| A-100 | [Public-Drawer](ABS_02_PUBLIC_DRAWER.md) |
| A-098 | [Theme-Zustand](ABS_02_THEME_ZUSTAND.md) |
| A-099 | [Aktive Designwerte](ABS_02_AKTIVE_DESIGNWERTE.md) |
| A-017 | [Formularlabels](ABS_02_FORMULARLABELS.md) |
| A-018 (Teil a) | [Gemeinsame Feldfehler](ABS_02_FELDFEHLER_GEMEINSAM.md); Profil-/Eventanschluss b ebenfalls lokal geprüft |
| A-018b | [Feldfehler Profil/Events](ABS_02_FELDFEHLER_PROFIL_EVENTS.md) |
| A-122 | [Archiv-Seitennavigation](ABS_02_ARCHIV_SEITENNAVIGATION.md) |
| A-123 | [Schmale Importtabelle](ABS_02_IMPORTTABELLE.md) |
| A-056 | [Merch-Gruppierung](ABS_02_MERCH_GRUPPIERUNG.md) |
| A-124/A-125 | [Kalendervertrag](ABS_03_KALENDERVERTRAG.md) |
| A-101/A-102 | [Offlinevertrag](ABS_03_OFFLINEVERTRAG.md) |
| A-103 | [Formularerhalt bei Updates](ABS_03_UPDATE_FORMULARE.md) |
| A-107 | [Offline-Rückkehr](ABS_03_OFFLINE_RUECKKEHR.md) |
| A-109 | [Vorhandenen Mailstatus zuordnen](ABS_03_MAILSTATUS_ABGLEICH.md) |
| A-108 | [Places-Timeout und Fehlerzustand](ABS_03_PLACES_TIMEOUT.md) |
| A-106 | [Bestelllisten-Skalierung](ABS_03_BESTELLLISTEN.md) |
| A-104 | [GGL-Abfrageskalierung](ABS_03_GGL_SKALIERUNG.md) |
| A-030 | [Bereinigungsabfragen](ABS_03_BEREINIGUNG_ABFRAGEN.md) |
| A-105 | [Buchhaltungslisten](ABS_03_BUCHHALTUNGSLISTEN.md) |
| A-126/A-128/A-129/A-130 | [Ordnerauswahl](ABS_02_ORDNERAUSWAHL.md) |
| A-127 | [Upload-Formularerhalt](ABS_01_UPLOAD_FORMULARERHALT.md) |
| A-131/A-132/A-133 | [Dokumentensuche](ABS_01_DOKUMENTENSUCHE.md) |
| A-134/A-135/A-136 | [Dateiaktionen](ABS_01_DATEIAKTIONEN.md) |
| A-137/A-138 | [RSVP-Zielzustand und Auditabgleich](ABS_01_RSVP_ZIELZUSTAND.md) |
| A-139 | [Einladungszustellung](ABS_01_EINLADUNGSZUSTELLUNG.md) |
| A-140/A-141 | [Aktivierung und Linkwiderruf](ABS_01_AKTIVIERUNG_LINKWIDERRUF.md) |
| A-047 | [Deaktivierte Bewertungen](ABS_01_DEAKTIVIERTE_BEWERTUNGEN.md) |
| A-048 | [Vollständige Bestellvalidierung](ABS_01_BESTELLVALIDIERUNG.md) |
| A-050/A-054/A-055 | [Variantenhistorie und Preisbindung](ABS_01_VARIANTEN_PREISBINDUNG.md) |
| A-049/A-051/A-053 | [Merch-Beträge und Lesewege](ABS_01_MERCH_BETRAEGE_LESEWEGE.md) |
| A-057/A-058/A-060 | [Buchungswerte und Importatomarität](ABS_01_BUCHUNGSWERTE_IMPORT.md) |
| A-059/A-066/A-069/A-070/A-073/A-074 | [Revisionsgrenzen und Prüfstand](ABS_01_REVISION_PRUEFSTAND.md) |
| A-061/A-062/A-063/A-064/A-065 | [Bankimport und Zahlungskorrektur](ABS_01_BANKIMPORT_KORREKTUR.md) |
| A-067/A-068 | [Kontohistorie und Richtungssummen](ABS_01_KONTOHISTORIE.md) |
| A-071/A-072 | [Belegauswahl und Upload-Rückkehr](ABS_01_BELEGAUSWAHL_RUECKKEHR.md) |
| A-075 bis A-083 | [Anmeldung, Step-Up und MFA](ABS_01_AUTHENTIFIZIERUNG.md) |
| A-084 bis A-087 | [Mitgliederdaten und Formularvalidierung](ABS_01_MITGLIEDERDATEN.md) |
| A-088 bis A-090 | [Google-Adresse, Drive-Widerruf und letzter Admin](ABS_01_DRIVE_ZUGANG.md) |
| A-091/A-092 | [Drive-Fehler und Upload-Zuordnung](ABS_01_DRIVE_FEHLERVERTRAG.md) |
| A-093 | [Dokumentzuordnung bei Wiederherstellung](ABS_01_DOKUMENT_WIEDERKEHR.md) |
| A-094 | [Zürcher Eventtag in öffentlicher Ansicht und Dashboard](ABS_01_EVENT_TAGESGRENZE.md) |
| A-095 | [Öffentliche Fehlerzustände und Suchkontext](ABS_01_PUBLIC_FEHLERZUSTAND.md) |
| A-096 | [Restaurantidentität in der öffentlichen Hitlist](ABS_01_RESTAURANT_IDENTITAET.md) |
| A-110/A-113 | [Places-Logs und Cron-Testzugang](ABS_01_PLACES_CRON_SICHERHEIT.md) |
| A-121 | [Sicherung der Backup-Codes](ABS_01_BACKUP_CODE_SICHERUNG.md) |
| A-111/A-114 | [Cron-Wiederholung und bestehende Zeitfenster](ABS_03_CRON_WIEDERHOLUNG.md) |

Nächstes Paket **ABS-01 – Eindeutiger Merch-Bestellversuch A-052**: Bestellversuch für Legacy-Merch an Formular, Mitglied und gespeichertes Ergebnis binden. Derselbe Versuch darf bei Retry oder Doppelklick höchstens eine Bestellung anlegen. Ein neuer Versuch mit identischen Artikeln muss möglich bleiben. Bounds, Zugriff und bestehende Bestellvalidierung erhalten; Migration separat, synthetische Tests.
Danach innerhalb der festen Gruppen anhand des Registers weiterarbeiten, vorhandene
Belege zuerst zuordnen. Keine neue Befundsuche oder allgemeine Modal-/CSS-Umschreibung.

Eine belastbare Restdauer lässt sich aus der Zahl der IDs derzeit nicht ableiten.
Der nächste Fortschrittsbericht zählt konkret abgeglichene Gruppen/Zeilen und ihre
verbleibenden Fälle; er übersetzt Testzahlen nicht in Fertigstellungsprozente.
