# ABS-03: GGL-Abfrageskalierung A-104

## Vertrag vor Code (12.11.2026)

Aktuelle Route berechnet alle verfügbaren Saisonstatistiken/Ranglisten vorab,
ausgewählte Rangliste nochmals und Performancekontext mit eigener Rangliste für
jeden Tab. get_season_ranking lädt Teilnahme je Event; Memberattachment je Person.
Rennen enthält ebenfalls wiederholte Teilnahmequeries. Keine Rang-/Punkteänderung.

Ranglisten-Teilnahmen gesammelt über Season-Join laden, dieselben Filter/Null-/
Inaktiv-/Summen-/Durchschnitts-/Gleichstandsregeln erhalten. Originalregeln umfassen
alle gespeicherten Saison-Events unabhängig von Publikation/Typ; hier nicht ändern.
Memberattachment gesammelt laden. Route berechnet nur angeforderten nativen Tab,
pro tatsächlich benötigter Saison Rangliste/Memberstatistik höchstens einmal.
Performancehelper nimmt optionale vorbereitete Daten an, Standaloneaufrufer bleiben
kompatibel. Kein prozessweiter Cache oder private Crossrequestdaten. Nicht benötigte
hidden-Panelinhalte bleiben leer; vorhandene native Tablinks laden ihre eigene
Serveransicht. Saison-/Altlink-/ungültiger Tab-/Fallbackkontext erhalten.

Rennen gruppiert eine geladene Teilnahmeauswahl nach Event; alle bestehenden
Fortschreibungs-/Rang-/Differenzalgorithmen unverändert. Leer-/Nullpunktfälle und
inaktive historische Teilnehmende beibehalten. Kein Nachberechnen gespeicherter
Punkte oder neue Sichtbarkeits-/Teilnahmepolitik. Globaler A-030-Kontext ist kein
Teil dieses Pakets und darf in Messungen nicht als eigene Einsparung addiert werden.

Synthetische echte Routen mit 5/30 Events, 5/30 Mitgliedern und 1/6 Saisons prüfen
SQL-/Methodenaufrufe, gleichbleibende Ergebnisse/IDs, Bruchteile/Gleichstand und
keine GET-Mutation. Historienfixture nutzt unveröffentlichte Altereignisse zur
Trennung vom globalen Bereinigungskontext. Keine Behauptung produktiver Laufzeit.

## Umsetzung und tatsächlicher Nachweis

Saisonrangliste verwendet einen Teilnahme-/Event-Join statt Eventschleifenqueries.
Rennen gruppiert einen Teilnahmebatch; die ursprüngliche Fortschreibungslogik
bleibt erhalten. Memberattachment per IN-Batch; Performancehelper übernimmt
optionale vorbereitete Inputs, Standalonepfad bleibt gleich. Route lädt nur
angeforderten nativen Tab, lokale Dicts verhindern doppelte Saisonaufbereitung.
Bisheriger Fallback bei nicht gelisteter ausgewählter Saison bleibt erhalten;
keine neue Saison-/Publikations-/Nullpunkte-/Inaktivpolitik und keine Neuberechnung.

21 neue Fälle in test_ggl_scaling: zwölf echte Render-/SQLproben, sparsame
Rennteilnahmen/inaktive Historie, vorbereitet versus eigenständig berechneter
Performancekontext, Saison-/ungültiger Tab-/Fallback und drei Nullpunkteansichten.
Bruchteile, Gleichstand 1/1/3, fehlende Rennteilnahme mit fortgeschriebenem Stand,
signierte/absolute Differenzen, native Tablinks und keine GET-DML. Erste Fixture
versuchte das schreibgeschützte Hybridattribut billbro_attending zu setzen;
korrigiert auf vorhandene Teilnahmegrundlage. Kein gültiger Rot-Grünbeleg aus
diesem Fixturefehler.

Separater Vorher/Nachher-Vergleich lädt die originale HEAD-Route/-Serviceklasse
vor dem Paket rein im Testprozess aus git show und die aktuelle Implementierung,
mit identischer Seedfunktion/frischen App-/DB-/Requestkontexten. Kein Checkoutreset,
kein Netz und keine Schlüssel. Jede Zahl ist ein tatsächlicher SQL-Aufrufzähler;
keine produktive Latenz oder Browsermessung. Historienevents unveröffentlicht, um
globale A-030-Arbeit nicht als GGL-Gewinn mitzuzählen.

| Events / Member / Saisons | Tabelle vorher → nachher | Performance vorher → nachher | Rennen vorher → nachher |
|---|---|---|---|
| 5 / 5 / 1 | 41 → 6 | 41 → 13 | 47 → 6 |
| 30 / 5 / 1 | 116 → 6 | 116 → 13 | 172 → 6 |
| 5 / 30 / 1 | 66 → 6 | 66 → 13 | 47 → 6 |
| 5 / 5 / 6 | 86 → 6 | 86 → 13 | 92 → 6 |

Gemeinsamer aktueller Lauf **113 bestanden, 6210 Warnungen, 32.80 s, Exit 0**:
ggl_scaling, ggl_fractional_display, dashboard_ggl_rank, ggl_mutation_consistency,
tabs_contract, event_visibility, billbro_invoice_correction. **197 JS-Prüfungen**
und Assetcheck Exit 0. Keine Template-/Asset-/Schemaänderung, PWA bleibt 3.16.83.
SQLite/isolierte Modelle, keine PostgreSQL-/Browser-/Produktionsabnahme.
