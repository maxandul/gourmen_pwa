# ABS-01: Aktivierung und Linkwiderruf A-140/A-141

## Abgleichvertrag vor Tests (18.11.2026)

Bestehende U1v/U1q/U1r und R05-Korrekturen mit aktuellen Routen/Regressionen
abgleichen. A-140: Aktivierung eines Kontos mit eingerichteter MFA darf trotz
neuem Passwort/verbrauchtem Link keine Sitzung eröffnen; normale Anmeldung muss
den zweiten Faktor verlangen und nach gültigem Faktor nutzbar bleiben. Ohne
bestehende MFA bleibt die vorgesehene Aktivierung/Anmeldung nutzbar. Faktor und
Backup-Codes werden durch Aktivierung nicht ersetzt.

A-141: dokumentierte Passwort-/MFA-Änderungen entwerten ihre alten Links atomar;
Ersetzung, Frist, Hauptadresse, Konto und Zweck sind weiterhin massgebend. Ein
alter MFA-Link darf neu eingerichtete MFA/Backup-Codes nicht zerstören. Ungültige
Formulare/Commitfehler dürfen den Sicherheitszustand nicht teilweise ändern.
Bestehende Altlinkpolitik aus R05 beachten, keine neue Pflicht-MFA/Frist/Migration.

Historische Checkskripte mit damaligen Schwachstellen-Sollerwartungen nicht als
heutige Solltests ausführen. Isolierte aktuelle Regressionen verwenden und den
kompletten normalen MFA-Anmeldeweg nach Aktivierung ergänzen. Nur synthetische
Konten/Schlüssel, kein echtes Konto, Maildienst, Produktions- oder Browserzugriff.


## Quellabgleich und neue Ablaufproben

Die aktuelle auth.activate-Route prüft nach Passwort-/Linkcommit den bestehenden
MFA-Stand. Bei aktivem Faktor geht sie zur normalen Anmeldung; nur ohne aktiven
Faktor wird complete_login für genau die committed Generation versucht. Die
Widerrufswege verwenden die vorhandenen Zweck-/Adress-/Generationbindungen und
Mitgliedssperren. Kein aktueller Widerspruch in den beauftragten A-140/A-141-
Abläufen gefunden; keine Produktivlogik oder Tokenpolitik geändert.

Zwei neue vollständige Routenabläufe nutzen echten synthetischen verschlüsselten
TOTP und gehashte Backup-Codes. Aktivierung setzt neues Passwort/verbraucht Link,
erhält aber Faktor/Backup-Codes. Mit MFA: keine Loginidentität, Dashboard gesperrt,
Passwortlogin verlangt TOTP, garantiert nicht passender Code erzeugt keine Sitzung,
aktueller gültiger Code erlaubt erst dann den Dashboardzugriff. Ohne aktiven
Faktor bleibt die vorgesehene direkte Aktivierung/Anmeldung nutzbar. Die Tests
beziehen keine echten Schlüssel oder fremden Konten ein.

Bestehende Regressionen decken alte Passwort-/Onboardinglinks nach vier
Passwortänderungswegen, MFA-Resetlinks nach vier Faktoränderungen samt echter
Neueinrichtung, Frist/Zweck/Adresse, ungebundene Altlinks und andere Konten ab.
Ungültiger Nachweis, Commit-/Ausgabefehler und zwischenzeitliche Deaktivierung/
Entwertung erhalten die passenden vorherigen Zustände. Session-/Remember-cookie-
und pending-MFA-Widerruf sowie Postcommit-Generationwechsel bleiben enthalten.
Historische Schwachstellen-Checkskripte wurden nicht ausgeführt oder überschrieben.


## Frische Regression (18.11.2026)

**101 bestanden, 2087 Warnungen, 73.52 s**: activation_mfa_boundary,
auth_revocation, password_link_revocation, mfa_link_revocation,
primary_email_link_binding, mfa_reset_confirmation, audit_failure_boundary.
Isolierter run_existing_tests.py-Bootstrap via runpy vor pytest,
`-q --disable-warnings --tb=short -p no:cacheprovider`; synthetisches SQLite,
bekannte synthetische Schlüssel und echte TOTP-/Verschlüsselungsfunktionen.
Maildienste in den relevanten Fixtures ersetzt, kein dotenv/ausgehendes App-Netz.
Keine echte Mail, Credentialbeschaffung, Kontoänderung oder Bestandsmigration.

Ganze JS-Gruppe: **239 bestanden**. Read-only Assetcheck erfolgreich. Keine
Produktivcode-/Template-/CSS-/JS-/SW-Änderung, deshalb kein Build/PWA-Bump;
PWA bleibt **3.16.88 / pwa.3c0bf86b.js**. Keine aktuelle Gesamtsuite-, Browser-,
Geräte-/PostgreSQL-Sperr-/Parallelitätsabnahme. Die geprüften dokumentierten
Linkzwecke/-wege nicht zu einer Freigabe beliebiger unimplementierter Linktypen
oder der gesamten U1-/Betriebsabnahme ausweiten.

Zusammen mit dem vorherigen Paket A-139 wurden in diesem Nutzerauftrag zwei
zusammenhängende Nachweisblöcke lokal gesichert: dort 76 Prüfungen samt 15 neuen
Versandgrenzfällen, hier zwei neue komplette Aktivierungsabläufe und bestehende
Widerrufsregressionen. Keine vorhandene Produktivkorrektur unnötig neu implementiert.
