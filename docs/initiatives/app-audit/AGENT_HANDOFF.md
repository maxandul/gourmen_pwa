# Agenteneinstieg nach Rekonstruktion

## Aktuell nach ABS-14

[Schemaausgleich e1420261211 und isolierte Abnahme](ABS_14_SCHEMA_AUSGLEICH.md).
Beide Spalten sind in der laufenden Datenbank bestätigt. Vor einem Release
die produktive Alembic-Revision, Enum-Wertelisten und die erwartete
Nullbarkeit prüfen. Rohdifferenzen des strikten Abgleichs separat bewerten.
Produktionsmigration und Release bleiben offen.

**Aktuell ABS-13:** PostgreSQL 17.12 und vollstaendiger Anwendungsschemavergleich
ausgefuehrt. 13 bisherige Faelle bestanden, neuer 14. Schemafall rot: zwei fehlende
Spalten (members.beitritt, events.billbro_closed), drei Enumabweichungen und
Namens-/Layout-/Defaultdifferenzen. [Befunde](ABS_13_SCHEMABEFUNDE.md),
[Rohinventare und Ausfuehrung](ABS_13_POSTGRES17_SCHEMAVERGLEICH.md).
Naechstes Paket ist die datenvertraegliche Ausgleichsmigration dieser Luecken;
keine kosmetischen Tabellen-/Sequenzneubauten fuer einen gruenen Vergleich.
Lokale Quellkette erhalten. Letzter getesteter Quellstand 06c4d1a, inhaltsgleicher
GitHub-Snapshot 66a31cf auf ci/gourmen-pg-acceptance. Produktion vor/nachher
unveraendert (master und dieselben Deployments). Kein Merge/Deploy/Produktionszugriff.
Die folgenden aelteren Naechst-/Nichtausfuehrungsangaben sind Verlauf.

Aktuell nach ABS-12: [13 echte PostgreSQL-Faelle bestanden](ABS_12_POSTGRES_AUSFUEHRUNG.md)
auf PostgreSQL 16.16/Python 3.11.9, ohne Skips. Historischen Bootstrapfehler
separat in 3f8dcb0 korrigiert, 28 lokale Zusatztests bestanden. Isolierter
Testbetrieb bedingt freigegeben; aktuelle App blieb unveraendert (Web/Cron master,
identische Deployment-IDs). Snapshots auf origin/ci/gourmen-pg-acceptance sind
inhaltsgleich, ersetzen nicht die lokale Historie. Aeltere Aussagen zu fehlender
Freigabe/Ausfuehrung unten sind Verlauf. Naechstes Paket PG-01: volle Schema-/
Enumkongruenz und passende isolierte Testversion PostgreSQL 17. Keine Produktion.

Stand 06.12.2026. **U1 und Gesamtinitiative bleiben offen.**
Aktuelle Branch recovery/app-audit-20261206 auf Basis 1bda9a5, Vorfahr 5b6d28d
bewahrt. Ursprüngliche Branch unverändert. Kein Reset/Neustart von master.

Lies [Startauftrag](START_NEXT_AGENT.md), [Rekonstruktionsnachweis](RECOVERY_2026_12_06.md),
[Plan](IMPLEMENTATION_PLAN.md), [Release-Entwurf](ABS_08_RELEASE_ENTWURF.md) und
[141-Zeilen-Abgleich](ABS_08_ABNAHMEABGLEICH.csv). AGENTS/Anchor-Docs vor Code.
Verlorene Commits bis f66f064 nicht als verfügbar oder bytegleich rekonstruiert
behaupten. Neue lokale Commits und frische Prüfungen verwenden.

Fortsetzung nach bb6d2d4: [ABS-09 Zielruntime/Migrationssperre](ABS_09_RUNTIME_DEPLOY.md).
Python 3.11.9 separat installiert; chardet fuer Requests/ReportLab festgelegt,
Deploylock auf derselben ausgecheckten Verbindung bis Upgrade-Ende gehalten,
Runtimecheck mit gueltiger Loginidentitaet und bewerteten Sollantworten. Frische
Pruefungen dort; PostgreSQL-Sperrwirkung weiterhin extern offen.

ABS-10: [fuenf weitere Konkurrenzfaelle und Pruefsteuerung](ABS_10_POSTGRES_KONKURRENZ.md).
Neun Online-/vier native Pflichtfaelle, exakter Blockierer-PID, Workerzeitlimits,
Skip im privaten Modus bedeutet Fehlerexit. 67 lokale Pruefungen bestanden,
13 PG-Skips; keine PostgreSQL-Ausfuehrung. Naechster Schritt ist diese Ausfuehrung
in separater geeigneter Umgebung, keine erneute Socketprobe oder weitere
ersatzweise Simulationsfolge hier.

ABS-11: [ausfuehrbarer CI-Weg](ABS_11_POSTGRES_CI.md) mit zwei GitHub-hosted
Jobs lokal vorbereitet. Einmaliger Push auf ci/gourmen-pg-acceptance wuerde den
Lauf ausloesen; Benutzerfreigabe dafuer steht aus. Kein Push/Lauf erfolgt.

## Aktueller Umfang

Bestellversuche A-052 atomar/mitgliedgebunden mit Replay statt Duplikat;
A-011 Testnotification zum registrierten Technikziel; A-012/A-013 aktuelle
Einstiegs-/Regressionstexte; A-019 erlaubte Hauptaktionen ausserhalb der Filter;
A-040 gemeinsame gültige GGL-Ergebnisse und ausgeschiedene Spieler mit eigenen
Ergebnissen auch aktuell; bedingte feste Iconzweige im Sprite-Sammler;
privater PostgreSQL-Runner seit ABS-10 mit vier nativen/neun Onlinefaellen vorbereitet.

D-01 bestätigt/umgesetzt: pro normalisierter nichtleerer Google-Adresse nur ein
Konto einschliesslich inaktiver/unverifizierter Konten. Keine automatische
Adress-/Dublettenbereinigung. D-02 bestätigt: bestehende Reminder-Zeitfenster für
diesen Release; kein automatisches Nachholen. Nicht nochmals pauschal abstimmen.

PWA 3.16.93 / pwa.6a906ba6.js. Head d0120261206, 64 Revisionen mit zwei Basen/Merge.
Migrationen separat 7536f3f / 819c028, nicht live angewandt. Exakte frische
Testauswahl und Einschränkungen im Rekonstruktionsnachweis.

## Erhaltene Fachverträge

- F1/F2/R13: aktive Serverrechte/Step-Up, interne Bewertungen bei Eventzugriff;
  unklassifizierte Dokumente nur Systemadmin, reale Drive-Rechte separat.
- BillBro rappengenau, grösster Rest und Mitglied-ID bei Gleichstand; RSVP und
  effektive Anwesenheit getrennt, bezahlte Korrektur mit Finanzfreigabe.
- Originalbankbewegungen/Claims erhalten, Rückzahlungen gesondert; 3620 Überschuss,
  6710 Mitgliederrückzahlung, keine Überweisung und keine private Zahlungsbehauptung.
- G1-Aktivierung/Rücknahme mit Auslagen-/Anrechnungshistorie, Folgekorrekturen
  anhand tatsächlicher offener Gegenposten; keine automatische Bestandsneuberechnung.
- Merch Zuschuss einmal pro Mitglied/Runde, gedeckelt am Restwarenwert. Eigene
  konkrete Ersatzzustimmung, Lieferantenklärung und separate Finanzübernahme;
  veränderte Basis braucht neue Zustimmung. Originale/Claims/Cash erhalten.
- Runde erst nach Waren-/Rechnungs-/Zahlungsabgleich ohne offene Ersatzfälle
  schliessen. Retoure/Bankrücknahme öffnet Nachbearbeitung, niemals OPEN.
- Banksperrfolge Zahlungsjahr → Runde → Rechnungen → Claims. Neue Aktions-/Link-
  historien vor Abschlussableitung füllen; JSON nach Flush als neues Dict zuweisen.

## Fortsetzung und Grenzen

Reale Abnahmen PG-01–06/BR-01–05/OP-01–06 konkret belegen; SQLite und VM sind
kein PostgreSQL-/Geräte-/Betriebsnachweis. Kein weiterer generischer Gesamtaudit.
Keine erneute Socketprobe hier, keine externe Bestands-DB als Workaround.

Nur synthetische Daten, kein dotenv/ausgehendes App-Netz. Keine normalen Appstarts,
Produktions-/vorhandenen DB-Migrationen, Nachrichten, Secrets, Schlüsselrotation,
Push ausserhalb des freigegebenen isolierten Testbetriebs, Merge/Deploy oder
automatisch neue Agenten. Lokale Commits, getrennte
Migrationen und dauerhafte Sicherung der neuen unpublizierten Rekonstruktion.

Letzte volle ABS-09-Auswahl auf **Python 3.11.9: 2925 bestanden, keine Fehler, acht
PG-Skips** (197 disjunkte Dateien, vier Prozesse), 247 JS und Assetcheck gruen.
19 Runtime-GETs bestanden; aktueller Nachweis in ABS_09_RUNTIME_DEPLOY.md.
