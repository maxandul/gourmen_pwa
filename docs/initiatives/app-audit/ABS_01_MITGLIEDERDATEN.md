# A-084 bis A-087 – Mitgliederdaten und Formularvalidierung

Frischer lokaler Abgleich vom 18.11.2026. Fünf neue Ablaufprüfungen in
`tests/routes/test_member_data_lifecycle_contract.py` verbinden Fehler,
Datenstand und korrigierten Folge-POST.

- **A-084**: Profil, Admin-Bearbeitung und Anlage weisen eine Adresse mit
  Leerzeichen und abweichender Gross-/Kleinschreibung als denselben Konflikt ab.
  Formular und gespeicherter Datenstand bleiben korrigierbar. Die neue freie
  Adresse wird in allen drei Wegen normalisiert gespeichert. Einladungsversand
  ist simuliert und wird nur bei gültiger Neuanlage einmal aufgerufen.
  Bestehende Regressionen prüfen zusätzlich Datenbankkonflikte nach der
  Vorprüfung. [Profil](U1L_PROFIL_MAILKONFLIKT.md),
  [Administration](U1M_ADMIN_MAILKONFLIKT.md), [Hauptmailnormalisierung](U1_R05_LINKRESTVERTRAG.md).
- **A-085**: Wenn Mailadresse und Körpergrösse gleichzeitig fehlerhaft sind,
  zeigen alle drei Formulare beide Fehler ohne Teilspeicherung. Nach Korrektur
  werden eine leere Grösse als NULL, Gewicht 0 und Schuhgrösse 43.5 in allen
  drei Wegen gleich gespeichert. Fachliche Plausibilitätsgrenzen bleiben
  ausserhalb des bestätigten technischen Vertrags. [Zahlenfelder](U1N_ZAHLENFELDER.md).
- **A-086/A-087**: Eigene und administrative Sicht zeigen lesbare Daten
  und das Formular. Fehlendes CSRF wird vor Änderung abgewiesen. Bei einer
  temporären Entschlüsselungsstörung liefern GET und gültiger Formular-POST
  die Fehleransicht. Primärschlüssel, verschlüsselter Inhalt und Zeitstempel
  bleiben erhalten. Nach Ende der Störung speichert der korrigierte POST
  denselben Datensatz, und der nächste GET zeigt die Änderung.
  [Datenerhalt](U1A_DATENERHALT.md).

## Lokale Prüfung

`run_existing_tests.py` als Bootstrap mit synthetischem SQLite, gesperrtem
dotenv und ausgehenden Sockets. Pytest mit `-q --disable-warnings --tb=short
-p no:cacheprovider` über `test_member_data_lifecycle_contract.py`,
`test_profile_email_conflict.py`, `test_admin_email_conflict.py`,
`test_member_numeric_validation.py`, `test_sensitive_data_preservation.py`,
`test_profile_event_field_errors.py` und `test_travel_sensitive_fields.py`.
**145 bestanden, 1451 Warnungen, 72.62 s, Exit 0.** Die fünf neuen Fälle sind darin enthalten.

Zusätzliche Auswahl für A-084 mit `test_primary_email_normalization.py`,
`test_primary_email_link_binding.py` und `test_primary_email_migration.py`.
**17 bestanden, 393 Warnungen, 10.98 s, Exit 0.** Der Migrationsnachweis nutzt ausschliesslich isolierte synthetische Tabellen.

Produktivlogik, Datenbankschema und Assets erfordern im abgeglichenen Umfang
keine Änderung. Der JS-Lauf und der Assetcheck des vorherigen Pakets decken
dieselben Frontend-Bytes ab. Reale Browser- und PostgreSQL-Abnahme bleiben offen.
