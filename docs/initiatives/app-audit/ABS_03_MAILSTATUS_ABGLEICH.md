# ABS-03: Vorhandenen Mailstatus A-109 zuordnen

## Gezielter Abgleich (12.11.2026)

Kein neuer Produktcode nötig. Aktiver MailService.send gibt ohne Resend-Key
und ohne SMTP-Host success=False/message_id=None/error=smtp_host_missing zurück.
Bei Host ohne Zugangsdaten ebenfalls success=False mit smtp_credentials_missing.
Der alte success=True-Quellrest ist durch U1-R05c bereits behoben; siehe
[vorhandener Vertrag](U1_R05_LINKRESTVERTRAG.md), Abschnitt R05c.

Bestehender test_skipped_mail_is_not_success prüft beide echten Konfigurations-
zweige mit synthetischen Werten ohne Transportaufruf. Die gesamte vorhandene
Gruppe tests/services/test_recovery_link_delivery.py frisch ausgeführt:
**11 bestanden, 320 Warnungen, 2.70 s, Exit 0**, isolierter Auditrunner.
Sie enthält zusätzlich Recovery-Claim-/Fehler-/Adminstatus-/Logschutzverträge.
Diese Elf sind ein Paketnachweis, keine Gesamtbehauptung über sämtliche
Mailconsumer oder reale Zustellung. Annahme und Zustellung bleiben getrennt;
reale Provider-/SMTP-/Postfachabnahme in ABS-07 offen. Kein Versand ausgelöst.

Keine Änderung an Mail-/Auth-/Queuearchitektur, Konfiguration, Assets oder Schema.
PWA bleibt 3.16.81. Nächster tatsächlicher Quellrest A-108: zwei Places-GETs
ohne expliziten Timeout; Fehler-/Leerzustand und manuelle Eingabe gemeinsam prüfen.
