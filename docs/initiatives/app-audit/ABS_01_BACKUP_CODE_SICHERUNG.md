# A-121 – Sicherung der Backup-Codes

Lokaler Abgleich vom 19.11.2026 mit dem bestehenden Vertrag aus
[U1-R06](U1_R06_BACKUP_QR.md). Das frühere, funktionslose QR-Angebot
ist in der Ausgabe weiterhin entfernt. Die einmalige Anzeige enthält
die Druckfunktion, das Kopieren als Text und die Sicherungsbestätigung.
Die Ausgabe bleibt mit `Cache-Control: no-store` geschützt.

Drei neue JavaScript-Prüfungen führen die vorhandenen Funktionen aus:
Die Zwischenablage erhält die Codes mit einem Zeilenumbruch pro Code.
Bei abgelehntem Zwischenablagezugriff nutzt die Seite den vorhandenen
lokalen Kopierpfad. Die Bestätigung entfernt die Warnung beim Verlassen
der Seite. Alle Prüfungen verwenden synthetische Werte.

## Lokale Prüfung

58 Python-Prüfungen bestanden. Die Python-Auswahl umfasst die MFA-Einrichtung, Backup-Code-
Anmeldung und den Einmalverbrauch sowie Aktivierungs- und Resetgrenzen.
247 JavaScript-Prüfungen und Assetcheck bestanden. Die Zwischenablage
wurde simuliert. Ein echter Browser-, Drucker- und Zwischenablagenachweis
steht separat aus. Die Produktionsdateien für die Backup-Code-Ausgabe
wurden in diesem Paket nicht geändert.
