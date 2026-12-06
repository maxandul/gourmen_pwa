# A-075 bis A-083 – Anmeldung, Step-Up und MFA

Frischer lokaler Abgleich vom 18.11.2026 auf Basis `e6654eb`. Die folgenden
Korrekturen sind mit den vorhandenen Routenregressionen und zwei neuen
Abläufen in `tests/routes/test_auth_lifecycle_contract.py` geprüft.

| Befund | Aktueller Nachweis |
|---|---|
| A-075 | Step-Up bindet an die versionierte Identität. Logout, Kontowechsel und Wiederanmeldung räumen Freigaben ab. Der Ablauf mit Backup-Code und Pflichtpasswortwechsel verlangt für den sensiblen Tab eine neue Bestätigung. [U1c](U1C_STEP_UP.md) |
| A-076 | Die zentrale Sperre gilt auch nach erfolgreichem Backup-Code-Login für sensible Seiten und den Step-Up-Einstieg. Erst der gespeicherte Passwortwechsel gibt das ursprüngliche Ziel wieder frei. [U1t](U1T_PFLICHTWECHSEL.md) |
| A-077 | Der Passwortreset widerruft vorhandene Sitzungen und Remember-me-Cookies über die Zugangsversion. Die Regressionen umfassen auch ausstehende MFA-Anmeldungen und einen zwischenzeitlichen Widerruf nach Commit. [U1v](U1V_SITZUNGS_GERAETEWIDERRUF.md) |
| A-078 | Erlaubte Query und Fragment bleiben über den MFA-Schritt und gegebenenfalls den Pflichtwechsel erhalten. [U1g](U1G_LOGIN_RUECKKEHR.md) |
| A-079 | Gültige Backup-Codes werden gegen gespeicherte Hashes geprüft und einzeln verbraucht. Fehler beim Verbrauch, zwischenzeitliche Zustandsänderung und Wiederverwendung verhindern die Anmeldung. [U1f](U1F_BACKUP_CODES.md) |
| A-080 | Nach bestätigtem MFA-Reset und Neueinrichtung erscheinen zehn neue Codes einmalig in der geschützten POST-Antwort. Einer funktioniert im neuen Browserkontext und wird genau einmal in seinem gespeicherten Datensatz als verbraucht markiert. [U1u](U1U_MFA_BACKUP_NEUEINRICHTUNG.md) |
| A-081 | Die Regressionen erfassen gültige und ungültige Prüfungen. Der neue Ablauf prüft zusätzlich die Logs von Neueinrichtung und Backup-Login auf synthetisches Passwort, Secret und Codes. [U1b](U1B_LOGGING.md) |
| A-082 | Der bestätigte MFA-Reset entwertet Gerätevertrauen, Login und Step-Up. Nach der Neueinrichtung ist die erneute Anmeldung wieder MFA-pflichtig. Die bestehende Regression prüft die Gültigkeit früherer Gerätefreigaben auch über die Selbsteinrichtung hinweg. [U1v](U1V_SITZUNGS_GERAETEWIDERRUF.md) |
| A-083 | GET/HEAD lassen Faktor und Token unverändert. Der neue Ablauf hält beim Öffnen der Bestätigungsseite die alte Sitzung samt Step-Up aktiv. Erst der bestätigte POST mit gültigem CSRF-Token widerruft diese Sitzung und verbraucht den Link. [U1k](U1K_MFA_RESET_BESTAETIGUNG.md) |

## Lokale Prüfung

`run_existing_tests.py` als Bootstrap mit synthetischem SQLite, gesperrtem
dotenv und ausgehenden Sockets. Pytest mit `-q --disable-warnings --tb=short
-p no:cacheprovider` über `test_auth_lifecycle_contract.py`,
`test_auth_revocation.py`, `test_required_password_change.py`,
`test_mfa_backup_enrollment.py`, `test_mfa_reset_confirmation.py`,
`test_step_up_session.py`, `test_step_up_return_target.py`,
`test_login_return_target.py`, `test_backup_code_login.py`,
`test_auth_secret_logging.py`, `test_mfa_link_revocation.py`,
`test_password_link_revocation.py` und `test_activation_mfa_boundary.py`.
**224 bestanden, 2885 Warnungen, 261.99 s, Exit 0.** Die zwei neuen Fälle sind darin enthalten.

`node --test tests/js/*.test.cjs`: **241 bestanden**.
`python scripts/check_assets.py`: erfolgreich. Produktivlogik, Datenbankschema
und Assets erfordern im abgeglichenen Umfang keine Änderung. PostgreSQL-
Parallelität, echte Zustellung und Browser-/Geräteabnahme bleiben offen.
