# A-110/A-113 – Places-Logs und Cron-Testzugang

Lokaler Abgleich vom 19.11.2026 auf Basis `e298c50`.

- **A-110:** Die bestehenden Schutzregeln von [U1b](U1B_LOGGING.md) gelten
  weiterhin für beide aktiven Places-Wege. Synthetische Schlüssel,
  Sessiontokens, Suchwerte und Provider-Fehlertexte erscheinen weder
  in formatierten Anwendungslogs noch in rohen LogRecord-Argumenten.
  Zeitlimits und bisherige API-Rückgabecodes bleiben erhalten.
- **A-113:** [U1d](U1D_CRON_TEST.md) ist mit den echten Konfigurationsklassen
  und registrierten Test- und Vergleichsrouten bestätigt. ProductionConfig
  sperrt den Testpfad standardmässig. Eine ausdrücklich boolesche Freigabe
  erfordert ein konfiguriertes und gültiges Cron-Token. Der Testpfad
  beauftragt bei Ablehnung keinen Versand.
- **Benachbarter Statusfehler:** Ein freigegebener und berechtigter Testlauf
  meldet einen fehlgeschlagenen Batch jetzt als HTTP 500. Strukturierte
  Resultate bleiben auswertbar. Eine auf dieser Route gefangene Exception
  erhält eine feste Fehlerantwort, und das Log nennt nur die Fehlerklasse.
  Reguläre Cron-Wege sind von diesem Patch unberührt.

## Lokale Prüfung

87 bestandene Python-Prüfungen mit isoliertem Teststarter. Die Auswahl umfasst
`test_secret_safe_logging.py`, `test_places_contract.py`,
`test_cron_test_access.py`, `test_reminder_batch_outcomes.py` und
`test_auth_secret_logging.py`. Zwei neue Tests prüfen strukturierte
Cron-Teilfehler und unerwartete Exceptions. Synthetisches SQLite,
ersetzte Places-/Versandtransporte, keine realen Provider-Aufrufe oder Pushs.
Hostingkonfiguration, produktive Logs und externe Logquellen bleiben
ausserhalb des lokalen Nachweises.
