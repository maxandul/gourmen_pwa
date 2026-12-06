# ABS-01: Einladungszustellung A-139

## Abgleichvertrag vor Tests (18.11.2026)

Aktuelle create_member-Route und OnboardingService mit U1x/U1y abgleichen, keine
neue Implementierung allein wegen alten Registertexts. Mitglied, Verbrauchsnachweis
und gehashter Link müssen vor Mail gesichert sein. Fehler vor dem ersten Commit
versenden nichts; Fehler in Mail/Resultatspeicherung löschen keinen bereits
gesicherten Link. Annahme beim Maildienst ist keine Zustellbestätigung.

Vor Versand überholte/abgelaufene/verwendete oder an andere Adresse/Zugangsversion
gebundene Links dürfen keine Mail mehr auslösen. Status accepted/unconfirmed/
obsolete nicht nochmals versenden. Unsicheres Resultat bleibt pending, keine
automatische Wiederholung; bewusste neue Einladung ersetzt den alten Link nach
bestehender Passwort-/CSRF-/Admin-/Aktionsbindung. Spätes Resultat betrifft nur
seinen alten Versuch. Keine neue Outbox/Token-/Migrations- oder Authpolitik.

Bestehende Routen-/Replay-/Adress-/Rechtesperr- und synthetische Schemaproben frisch
laufen lassen. Zusätzlich bisher fehlende unmittelbare Pre-Send-Sperrproben und
echte Audit-/Resultatspeicherfehler nach Versand prüfen. Nur Fake-Mail und frische
SQLite-Testdaten; keine echte Mail, bestehende DB oder produktive Migration.


## Ergebnis des aktuellen Quellabgleichs

A-139 war im Register noch nicht eindeutig nachgewiesen, ist aber durch U1y bereits
korrigiert. Aktuelle create_member-Route ruft prepare vor _commit_member_form auf;
Mitglied, Einmalverbrauch und Token bestehen vor deliver. Bewusste erneute Einladung
committet Ersetzung/Aktionsverbrauch vor Transport. Keine aktuelle Lücke in diesem
beauftragten Ablauf gefunden; keine Produktivlogik geändert.

15 neue Servicegrenzfälle ergänzen die vorhandenen Routenproben: abgelaufen,
verbraucht, andere Adresse/Zugangsversion, inaktiv oder falsches Rohmaterial vor
Transport; fehlender/fremder Tokenzweck und ungebundener Altbestand ohne Versand.
Bereits dokumentiertes accepted/unconfirmed/obsolete löst keinen neuen Transport
oder Audit aus. Echte ORM-Audit-INSERT-Ausnahme und echter Commitfehler nach
angenommener Fake-Mail rollen nur Ergebnis/Audit zurück: gespeicherter pending-
Link und Konto bleiben gültig, Session nutzbar, keine Geheimnisse im Log. Die
Versandprobe rollt im Fake-Mailaufruf die DB-Sitzung zurück und bestätigt danach
den weiterhin vorhandenen gehashten Token samt Konto/Empfänger. Damit genügt
blosses Flushen vor Versand dem Test nicht.

Vorhandene echte Routenproben decken Anlage-/Ersetzungscommitfehler, Cookie-Replay,
CSRF/Passwort/Admin-/Zielbindung, Adresskorrektur, Aktivierung, spätes Resultat und
Fehler bei sensiblen Angaben ab. Die Schema-Probe migriert ausschliesslich eine
neu erzeugte SQLite-In-Memory-Tabelle mit Upgrade/Downgrade/Upgrade; sie migriert
keine bestehende lokale oder produktive Datenbank. Historische Schemaänderung
bleibt U1y, keine neue Migration in diesem Paket.

## Frische Regression (18.11.2026)

**76 bestanden, 863 Warnungen, 46.92 s**: services/test_onboarding_delivery_boundary,
routes/test_onboarding_delivery, routes/test_member_creation_confirmation,
routes/test_admin_email_conflict, models/test_onboarding_delivery_migration.
Isolierter run_existing_tests.py-Bootstrap via runpy vor pytest mit
`-q --disable-warnings --tb=short -p no:cacheprovider`, synthetische Konten/SQLite,
MailService vollständig ersetzt, kein dotenv/ausgehendes App-Netz.

Read-only Assetcheck erfolgreich; keine Template-/CSS-/JS-/SW-Änderung und kein
Build notwendig. PWA bleibt **3.16.88 / pwa.3c0bf86b.js**. Kein vollständiger
Gesamtsuitelauf, kein echter Versand/Zustellnachweis und keine PostgreSQL-
Parallelitätsabnahme. Ein offener pending-Stand erlaubt dem Produktablauf nur
bewusste neue Einladung; keine automatische Wiederholung oder externe Exactly-once-
Zusage. Token-/Snapshotfristen und bestehende Altlinkpolitik unverändert.
