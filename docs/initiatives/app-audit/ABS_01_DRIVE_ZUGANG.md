# A-088 bis A-090 – Google-Adresse, Drive-Widerruf und letzter Admin

Lokaler Abgleich vom 18.11.2026 auf Basis `c65605a`. Zwei neue Abläufe
in `tests/routes/test_drive_membership_lifecycle.py` verbinden Profil- und Adminrouten
mit der echten Aufgabenpersistenz und simulierten Mail- und Drive-Transporten.

- **A-088:** Beim Wechsel von A nach B und zurück bestätigt nur der neueste
  Link die aktuelle Adresse. Die Prüfung des alten Links lässt die Adresse
  unverifiziert. Eine Wiederholung des gültigen Links erzeugt keinen neuen
  Auftrag. [Adressbindung](U1O_GOOGLE_VERIFIKATION.md)
- **A-089:** Beide Widerrufsaufträge behalten den beim Adresswechsel gespeicherten
  Drive. Trotz bestätigter Adresse bleibt die Einladung bei einem Transportfehler
  ausstehend. Der Admin-Retry holt die beiden Widerrufe in Reihenfolge nach,
  lädt die bestätigte Adresse anschliessend einmal ein und lässt abgeschlossene
  Schritte bei Wiederholung unangetastet. [Drive-Aufgaben](U1S_DRIVE_WIDERRUF.md)
- **A-090:** Der letzte aktive Admin kann sich auch mit gültiger Passwortbestätigung
  nicht deaktivieren. Name, Aktivstatus und Verifikation bleiben erhalten, und es
  wird kein Drive-Auftrag angelegt. Nach der Übergabe an ein aktives Mitglied
  gelingt die Deaktivierung samt einmaligem Drive-Widerruf. [Admin-Schutz](U1P_LETZTER_ADMIN.md)

## Lokale Prüfung

`run_existing_tests.py` als Bootstrap mit synthetischem SQLite und gesperrtem
dotenv und Netzwerk. Pytest mit `-q --disable-warnings --tb=short -p no:cacheprovider`
über `test_drive_membership_lifecycle.py`, `test_google_email_verification.py`,
`test_last_active_admin.py`, `test_drive_access.py`,
`test_drive_access_migration.py` und `test_auth_revocation.py`.
**85 bestanden, 1254 Warnungen, 72.52 s, Exit 0.** Die zwei neuen Fälle sind darin
enthalten. Der separate Migrationstest verwendet isolierte synthetische Tabellen.

Die bestehende Produktivlogik deckt die drei Fälle ab. D-01 zur Zuordnung einer
Google-Adresse an mehrere Mitglieder, reale Drive-Rechte, Mailzustellung sowie
Geräte- und PostgreSQL-Paralleltests bleiben offen.
