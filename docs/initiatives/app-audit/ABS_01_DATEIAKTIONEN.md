# ABS-01: Dateiaktionen A-134/A-135/A-136

## Vertrag vor Code (18.11.2026)

Vier vorhandene Dateidialoge zeigen den vollständigen escaped Dateinamen passend
zur Aktion/Datei; Name wird bei jeder Öffnung neu gesetzt und als Beschreibung
referenziert. Trigger auf Ordner-/Detailseite mit demselben Namen versorgen. Keine
neue Modalinfrastruktur/CSS-Klasse; native POST-/CSRF-/Rückkehr- und Abbruchwege.

Restore behält bestehende Rechte-/Drive-/Quellarchivprüfungen. Ziel zusätzlich live
über Elternkette prüfen: Archiv selbst/jeder Nachkomme verboten, nur gesicherter
Pfad zur Drive-Wurzel ausserhalb erlaubt. Zyklus/fehlende Eltern/Tiefe >80 oder
Transportfehler brechen vor Move/DB/Audit ab. Keine echten Driveaufrufe.

Move mit bereits erreichtem Live-Ziel gleicht ausschliesslich abweichenden
App-Parent plus last_seen_at ab. Kein erneuter externer Move und kein erfundener
DOCUMENT_MOVED; bestehender DOCUMENT_AUTO_SYNCED-Typ für nachgewiesenen Drift.
Bereits konsistenter No-op ohne Mutation/Audit. Fehler beim lokalen Commit rollen
zurück; Klassifikation/Claims/Belege/Anhangbytes und sonstige Berechtigungen erhalten.
Normale Moves behalten bestehenden Audit-/Fehlervertrag. Keine neue atomare
Transaktion zwischen Drive/DB oder Parallelitäts-/Exactly-once-Garantie.

Nachweis mit synthetischen DOM-/Routen-/Servicefällen, insbesondere verschachteltes
Archivziel, zweiter No-op, veraltete Appzuordnung, Rechtesperre und Transport-/DB-
Fehler. Browser-/Screenreader-/Drive-/PostgreSQLabnahme separat offen.


## Umsetzung und Regression

25 neue Pythonfälle: beide Templateconsumer mit/ohne Archivdatei (vier Dialog-
beschreibungen und vollständige escaped Triggernamen), echte Restore-/Move-POSTs
mit CSRF und lokalem Rückkehrziel; Servicefälle für Archiv/Kind/Enkel, erlaubte
Root-/Unterordnerziele, Zyklus, verwaiste/mehrdeutige Eltern, Tiefe und Transport-
fehler. Gespeicherte Klassifikation bleibt erhalten. Veraltete Appzuordnung wird
einmal abgeglichen, danach No-op ohne neue Zeit/Audit; gescheiterter Commit rollt
zurück und lässt Session nutzbar. Echte Movefehler und bisheriger Moveaudit erhalten,
fehlendes Recht stoppt vor Metadaten-/Moveaufruf. Fake Drive, keine echte Datei.

13 neue Prüfungen am echten Quick-Action-Controller: alle vier Aktionen nativ/
Fallback mit zwei aufeinanderfolgenden Dateinamen, Sonderzeichen per textContent,
korrekt encodierte Dokument-ID, zurückgesetzte Move-/Restoreziele, Abbruch ohne
POST; fehlende ID bleibt wirkungslos, Rename-Basisnamensregeln erhalten.

Breite isolierte Gruppe nach Assetbuild: **401 bestanden, 4863 Warnungen,
95.47 s**. Dateigruppen: document_actions (Service/Routes), document_deletion,
document_permissions, drive_storage, drive_access, drive_membership_transport,
document_access, merch_docs_return_target, docs_upload_recovery, docs_folder_picker,
document_search (Service/Routes), primary_navigation, tabs_contract, tests/scripts.
Die Auditprüfung verwendete anfangs irrtümlich extra_data statt des Modellfelds
extra_json; Test korrigiert und gesamte Gruppe frisch bestanden.
Ganze JS-Gruppe `node --test tests/js/*.test.cjs`: **239 bestanden**.
Keine neue Gesamtsuiteabnahme; bestehende Warnungen sind nicht als neue Fehlerzahl
auszuweisen. Python mit isoliertem run_existing_tests.py-Bootstrap via runpy vor
pytest, `-q --disable-warnings --tb=short -p no:cacheprovider`; synthetisches SQLite,
kein dotenv/ausgehendes App-Netz.

Echter Assetbuild/Checker erfolgreich. PWA **3.16.88 / pwa.3c0bf86b.js**,
CSS-/Offlinehash unverändert; keine neue Migration/Abhängigkeit. Bytegleiche
Fingerprintkopie übernimmt vorhandene Quell-Whitespace wie bestehender Buildvertrag.
Reale Drive-/Browser-/Screenreader-/Geräte-/PostgreSQL- und parallele Schreib-
abnahmen offen. Keine gemeinsame Drive-/DB-Transaktion oder neue Recoverygarantie.
