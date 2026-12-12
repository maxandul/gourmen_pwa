# Release-Entwurf nach Rekonstruktion

Stand 06.12.2026. **Nicht veröffentlicht und nicht zur Veröffentlichung freigegeben.**

Aktuell ABS-13: PG17.12 und Vollvergleich ausgefuehrt. 13 bisherige Pruefungen
bestanden; neuer 14. Schemafall rot. [Nachgewiesene Luecken](ABS_13_SCHEMABEFUNDE.md):
zwei Spalten und drei Enumvertraege im frischen Migrationsschema unvollstaendig.
Dies ist jetzt konkrete Korrekturarbeit, keine bloss fehlende Abnahme. Benannte
Unterschiede vollstaendig sichern und vor Release datenvertraeglich behandeln.
Produktive Dienste unveraendert. Aeltere Hinweise zu ausstehendem PG17-Vergleich
unten sind Verlauf.

Aktuell [ABS-12](ABS_12_POSTGRES_AUSFUEHRUNG.md): isolierter Testbetrieb vom
Benutzer bedingt freigegeben, 13/13 vorbereitete PG-Faelle nach separater
historischer Enum-Korrektur auf PostgreSQL 16.16 bestanden. Produktive Dienste
unveraendert; keine Release-/Merge-/Deployfreigabe. Aeltere Nichtausfuehrungs-
angaben unten sind Verlauf. PG17 und volle Schema-/Altbestandkongruenz offen.

Nachtrag: [ABS-09](ABS_09_RUNTIME_DEPLOY.md) belegt separat Installation/SSR
auf Python 3.11.9 und korrigiert den Pre-Deploy-Lock-Connectionvertrag.
Das ersetzt weder den PostgreSQL-Lauf noch den Nachweis im Railway-Buildimage.

[ABS-10](ABS_10_POSTGRES_KONKURRENZ.md) erweitert die ausfuehrbare PG-Abnahme
auf neun Online-/vier native Faelle mit exakter Blockiererbeobachtung und
Fehlerexit bei Pflicht-Skip. Lokal gepruefte Steuerung, kein PostgreSQL-Erfolg.

[ABS-11](ABS_11_POSTGRES_CI.md) konkretisiert den separaten GitHub-Actions-Lauf;
Workflow lokal geprueft, noch kein Push/Lauf und keine entsprechende Freigabe.
Aktuelle Branch recovery/app-audit-20261206 auf erhaltener Basis 1bda9a5.
[Rekonstruktionsnachweis](RECOVERY_2026_12_06.md),
[Abgleich aller 141 IDs](ABS_08_ABNAHMEABGLEICH.csv),
[64 Migrationen](ABS_05_MIGRATION_INVENTAR.csv).

## Ergebnisgruppen

| Gruppe | Lokaler Stand | Verbleibende Abnahme |
|---|---|---|
| ABS-01 Fachfunktionen/Rechte | Bestehende lokale Pakete erhalten, A-052 und A-040 rekonstruiert, D-01 umgesetzt. Keine Historien-Neuberechnung oder Datenbereinigung | PostgreSQL-Rennen/Fehler-Rollbacks und reale Kernabläufe mit Testkonten |
| ABS-02 Oberfläche | A-019 rekonstruiert; vorhandene Tab-, Fokus-, Fehler-, Filter- und Layoutverträge erhalten | Konkrete Desktop-/Phone-/Tablet-Versionen; lange/leere/Fehlerdaten, Tastatur, Screenreader, 200 % Zoom und Rotation |
| ABS-03 PWA/Versand/Laufzeit | PWA 3.16.93, 247 JS-Prüfungen grün. Bestehende Reminder-Reservation und Fehlerstatus erhalten. Bisherige Zeitfenster für diesen Release bestätigt | Echter Workerwechsel/Offline/Kontowechsel/Mehrtab, Scheduler/Zeitzone, Transportannahme und Zustellung getrennt |
| ABS-04 Altwege/Dokumente | Aktiven Test-Push-Link und aktuelle Einstiegsbehauptungen korrigiert; alte Clients/Dateien erhalten. Dokumentregister bleibt partiell | Neuinstallation auf Zielruntime, aktuelle Deploymentmetadaten und verbleibende Detailaussagen; kein pauschales Dokument-Grün |
| ABS-05 PostgreSQL/Migrationen | PG17.12: 13 bisherige Faelle bestanden; neuer Vollvergleich rot, Rohinventare und alle 316 Differenzen gesichert (ABS-13) | Zwei fehlende Spalten/drei Enumvertraege datenvertraeglich korrigieren; Defaults/Namen beurteilen; Altbestand, weitere PG-03–06-Faelle, letzter Admin, Finanzsperren und Reminderreservation |
| ABS-06 Browser/Geräte | Lokale SSR-/VM-/Controllerverträge; kein neuer realer Browsernachweis | Versionierte Geräte-/Browser-/PWA-Matrix mit Soll/Ist und redigiertem Beleg |
| ABS-07 Dienste/Recovery | Bestehende lokale Fehler-/Rollback-/Widerrufsfälle; keine realen Serviceaufrufe | Nur vereinbarte Testempfänger/Drive-Testrechte; Monitoring, Backup-/Restore und Hosting-Adminnotfall in eigener Umgebung |
| ABS-08 Freigabe | Dieses Dossier, Migrations-/Rückfallgrenzen und frische Regression; Teilgrenzen ausdrücklich erhalten | Finalen Commit und tatsächliche Ausgangsrevision bestimmen; relevante externe Gruppen belegen oder ausdrücklich begründet ausnehmen; konkrete Veröffentlichung beauftragen |

Keine Fertigstellungsprozente aus Testzahlen oder Paketnamen ableiten. Vier spätere
Struktur-/Bereinigungs-IDs A-006/A-007/A-020/A-097 bleiben ausserhalb der Release-
Voraussetzungen, sofern kein konkreter aktiver Fehler belegt ist. Keine neue
Refactoringfolge, kein Legacy-Merch-Cutover und keine Altasset-Löschung.

## Fachentscheide vom 06.12.2026

- **D-01 entschieden und lokal umgesetzt:** pro normalisierter Google-Adresse nur
  ein Mitgliedskonto, auch bei inaktiven Konten. Vorhandene Dubletten stoppen die
  Migration ohne Datenänderung. Bei Konflikt kein Adresswechsel, Tokenverbrauch,
  neuer Invite/Widerruf oder Versand; fehlgeschlagene Transaktion rückrollbar.
- **D-02/A-114 für diesen Release entschieden:** bestehende UTC-Zeitfenster
  beibehalten. Ausserhalb des Fensters wird nicht automatisch nachgeholt. Die
  Entscheidung ersetzt keine Prüfung des tatsächlichen Schedulers.
- Ausgeschiedene Mitglieder mit eigenen gültigen GGL-Ergebnissen bleiben auch
  aktuell sichtbar; daraus entsteht kein Zugang zu einem deaktivierten Konto.

## Konkrete externe Fälle

| Fall | Soll / Nachweis |
|---|---|
| PG-01 | Leere private DB mit Original-Alembic durch beide Basen/Merge bis d0120261206; Modell-/Index-/FK-/Enumvergleich |
| PG-02 | Drei vorbereitete Bestellrennen: gleicher Versuch, neuer Versuch und abweichende Auswahl; zweiter Backendprozess wartet nachweislich auf Lock |
| PG-03 | Eindeutige Google-Adressanlage bei zwei Konten; Token-/Backup-/Bestätigungs-Einmalverbrauch, letzter Admin, Widerruf/Onboarding und Geräte-Upsert |
| PG-04 | Bank/Jahressperre/BillBro/G1 und Merch-Rechnung/Ersatz/Rundenschluss: Sperrfolge Zahlungsjahr → Runde → Rechnungen → Claims, genau eine Wirkung, später echter DB-Fehler und kompletter Rollback/Retry |
| PG-05 | Reminder-Überlappung, Savepoints/Audit, Jahresplanung/manuelle Anlage, Lösch-/Änderungsrennen und repräsentative Querypläne/Laufzeiten |
| PG-06 | Tatsächliche Ausgangsrevision read-only ermitteln; Upgrade mit synthetischem repräsentativem Altbestand, Summen/IDs/Constraintnamen erhalten, Rückfall vor/nach Nutzung proben |
| BR-01 | Kernseiten auf vereinbarten Desktop-/Phone-/Tablet-Geräten mit hell/dunkel, langen/leeren/Fehlerdaten, Zoom/Rotation |
| BR-02 | Tastatur/Screenreader, Tab/History, Dialog-/Ordner-/Filterfokus, Feldfehler, Pager/Drawer, sichtbare Hauptaktionen |
| BR-03 | Login/MFA/Remember-me/Gerätevertrauen, Pflichtwechsel und Widerruf; Konto A → Logout → B mit mehreren Tabs und HTTP-/Worker-/bfcache |
| BR-04 | Installierte PWA alter → neuer Worker bei Text/Datei/Modal, fehlgeschlagenes Update und Offline-/Online-Retry ohne Eingabeverlust |
| BR-05 | Reale Kalenderänderung/Audience/Name/ETag sowie Notificationziele und Backupcode-Kopieren/Drucken |
| OP-01 | Explizite Zuordnung von Projekt/Environment/Web/Cron/DB, aktivem Commit, Schema und Pythonversion |
| OP-02 | Vereinbarte Mail-/Push-Testempfänger: Annahme vs. Zustellung, richtige Links, Teilfehler, Timeout, Prozessabbruch/unbestätigter Ausgang |
| OP-03 | Drive-Testrechte: Verifikation/Adresswechsel/Widerruf, Gruppen-/Domain-/Einzelfreigaben, Quoten/Timeout/Retry, Datei-Abwesenheit/Wiederkehr |
| OP-04 | Scheduler-Zeitplan/Zeitzone/Überlappung und überwachte HTTP-500-/CLI-Exit-1-/unsichere Versandresultate; /health allein reicht nicht |
| OP-05 | Konsistenter DB-/Datei-/Key-Backupstand und erfolgreicher separater Restore, Aufbewahrung und autorisierter Hosting-Adminnotfall |
| OP-06 | Zielruntime Python 3.11.9, Dependencyinstallation/Bootstrap, Bild-/Inhaltsrechte und alte Clientkompatibilität |

Je Fall Commit, Schema, Runtime/Gerät/Version, synthetische Rollen/Testkonten,
Schritte, Soll/Ist, Datum und ausführende Person dokumentieren. Keine Tokens,
Secrets oder private Dateiinhalte. Fehlende Evidenz ist kein bestätigter Fehler.

## Migrations- und Rückfallentwurf

[Inventar](ABS_05_MIGRATION_INVENTAR.csv): 64 Revisionen, ein Head d0120261206;
Basen 4b01776b2e01 und 49b1c0a8c9b1 mit historischem Merge erhalten. Seit Basis
ecc7ab2 kommen zwölf Revisionen hinzu; das ist kein Beleg, dass zwölf in Produktion
fehlen. Tatsächliche Produktionsrevision bleibt unbekannt.

Die jüngsten separaten Migrationen: a05220261129 (Order-Versuchsregister;
Downgrade mit gespeicherter Historie gesperrt) und d0120261206 (Google-Unique-Index;
vorhandene Dubletten stoppen Upgrade, Downgrade schwächt die Regel). Frühere
G1-/Merch-Rückfallgrenzen sind im Rekonstruktionsnachweis und den erhaltenen
Paketunterlagen beschrieben.

Vor Auslieferung: finalen Commit/Schemastand fixieren, externe Abnahmen und
isolierten Restore nachweisen, Webschreibwege und Cron koordinieren. Vorhandenen
migrate_deploy.py-/Advisory-Lock-Ablauf samt Verbindungslebensdauer auf PostgreSQL
prüfen; hier nicht ausgeführt. Die Lockverbindung bleibt seit ABS-09 fuer das
gesamte Upgrade ausgecheckt; Erwerb/Freigabe auf gleicher Session und
Fehlerbereinigung lokal geprueft. Echte Konkurrenz-/Sperrabnahme unveraendert
offen. Kein paralleler unbewiesener Code-/Schemawechsel,
insbesondere bei *_legacy-Umbenennung. Nach Migration Head/Constraints/Summen/IDs
und Kernabläufe prüfen, erst dann Dienste kontrolliert freigeben.

Bei Fehler: Schreib-/Versandwege begrenzen, tatsächliche Teilwirkung ermitteln,
kompatiblen Vorwärtsfix bevorzugen. Kein pauschales downgrade base oder reines
Code-Rollback nach Fachnutzung. Nutzungswächter nicht umgehen. DB-Restore macht
Nachrichten, externe Freigaben oder Bankwirkungen nicht rückgängig; diese separat
abgleichen. CRYPTO_KEY/VAPID erhalten, keine automatische Überweisung/Neuberechnung.

## Veröffentlichungstext als Entwurf

Gourmen PWA: konsistente Event-/GGL-Ergebnisse, erhaltene Eingaben und
nachvollziehbare Korrekturabläufe. Wiederholte Bestellversuche öffnen die bereits
gespeicherte Bestellung. Google-Adressen gehören eindeutig einem Konto.
Navigation, Filter und Dokumentaktionen sind gezielt verbessert; PWA-Updates
schützen laufende Eingaben. Reminder unterscheiden angenommene, abgelehnte und
unbestätigte Versuche. Keine garantierte Zustellung oder automatische Nachholung
verpasster Fenster und kein Offline-Speichern von Fachformularen versprechen.

Aktuelle lokale ABS-09-Gesamtauswahl auf Python 3.11.9: **2925 Python bestanden,
keine Fehler, acht PG-Skips**; **247 JS und Assetcheck gruen**, 19 Runtime-GETs
bestanden. [Aktueller Nachweis](ABS_09_RUNTIME_DEPLOY.md), vorherige
[Rekonstruktion](RECOVERY_2026_12_06.md).
