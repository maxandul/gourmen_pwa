# ABS-02: Gemeinsame Feldfehler A-018a

## Vertrag vor Code (11.11.2026)

field_errors rendert bisher anonymen Span. Acht Accounting-/Adminvorlagen importieren
es; alle bestehenden Feldfehler-Consumer in diesem Paket migrieren. Neues kleines
field_input-Makro ruft bestehendes WTForms-Feld unverändert mit dessen Renderer auf,
ergänzt bei Fehler aria-invalid=true und aria-describedby mit eindeutiger Fehler-ID
<echte Feld-ID>-error. field_errors verwendet dieselbe ID, optional explizite Input-ID.
Gültige Felder bekommen keine verwaiste Fehlerreferenz. Bereits vorhandene
aria-describedby-Werte (auch render_kw), Help-Referenzen, Namen, Typen, Klassen,
Werte und WTForms-Prefixe erhalten; Fehlermeldungen weiter autoescapen. Keine neue
UI-Klasse oder allgemeine Feld-/Formulararchitektur. Hilfetexte dort mit stabiler ID
verknüpfen, wo sie bereits bei den migrierten Feldern stehen.

Zwei konkrete Consumerlücken gehören zum Fehlervertrag: /accounting/accounts leitet
bei ungültigem POST um und verliert Werte/Fehler. Bestehenden Indexrenderer intern
für gebundenes Kontoformular/Tab kontenplan wiederverwenden; Rechte, Jahr und
Erfolgsredirect erhalten, keine alte Standalone-Seite wieder aktivieren. Details
bei Formularfehler serverseitig öffnen. booking_new startet bei Fehlern in Schritt 2
weiter in Schritt 1: erste betroffene Stufe auch ohne JS sichtbar rendern und JS-
Initialzustand angleichen. Keine automatische Fokusübernahme hinzufügen.

Gemeinsamen Makrovertrag, echte ungültige Buchungs-/Konto-/Admin-/Belegantworten,
Eingabeerhalt und bestehenden Rechte-/Finanz-/Assetvertrag prüfen. Profil-/Event-
Kopien ausdrücklich nächster A-018b-Teil, A-018 noch nicht insgesamt abgeschlossen.
Reale Browser-/Screenreader-/Label-/Schrittfokusabnahme separat offen.

## Umsetzung und tatsächlicher Nachweis

field_input verwendet das vorhandene WTForms-Widget, kombiniert Render-/Aufrufer-
und Hilfereferenzen, setzt bei Feldfehler aria-invalid und die eindeutige Fehler-ID.
ID-Deduplizierung ist gross-/kleinschreibungssensitiv. field_errors verwendet dieselbe
Standard-ID; explizite Custom-ID als input_id übergeben. Prefixe und Escaping bleiben
bei WTForms/Jinja. Acht vorhandene Accounting-/Admin-Consumer migriert; zusätzlich
fehlende Fehlerausgaben der primären Accounting-Select-/Optionalfelder ergänzt.
Keine neue Klasse und keine globale Änderung an FlaskForm/WTForms.

Kontoanlegen verwendet bei Zurückweisung den intern extrahierten bisherigen
Indexrenderer mit gebundenem AccountForm und Tab kontenplan. Erfolgsredirect/Jahr
bleiben, direkte Schreibprüfung bleibt vor Aufruf. Kein Legacytemplate aktiviert.
Das Fehlerdisclosure ist nativ offen und erhält während der Fehlerantwort keinen
Persistenzkey: alter gespeicherter Zustand kann die Meldung nicht wieder verstecken.
Nach normalem GET gilt wieder derselbe bestehende Persistenzkey; kein Storagewert
wird gelöscht. Optionale Belegzuordnung öffnet sich bei Auswahlfehlern.
Buchung rendert den ersten betroffenen Schritt bereits serverseitig sichtbar und
setzt Counter/Zurückbutton/JS-initial current passend. Keine Fokusübernahme.

14 neue synthetische Fälle: Makros gültig/ungültig mit Prefix/Custom-ID, bestehenden
render_kw-/Aufrufer-/Hilfereferenzen und HTML-Escaping; reale Buchung mit Fehlerstufe
1/2/gleichzeitig, Kontoanlegen samt Retry, Kontoart/-gruppe und Originalerhalt,
Buchungsbearbeitung/Belegupload, Admin-Erstellen/-Bearbeiten und abgewiesene
Finanzleser-Schreibwege. Mengen-/Geld-/Profilvalidierung und Bestätigungswege bleiben
in bestehender gemeinsamer Regression. Keine echte Datei oder Nachricht versandt.

Breite isolierte Gruppe: **254 bestanden, 2093 Warnungen, 64.48 s, Exit 0**:
field_errors, field_labels, booking_values, services/test_accounting_account_history,
member_numeric_validation, member_creation_confirmation, tabs_contract,
disclosures_contract sowie tests/scripts. **157 JavaScript-Prüfungen bestanden**.
Nach abschliessender Gross-/Kleinschreibungspräzisierung der ID-Deduplizierung
14 gezielte Anschlussfälle separat frisch ausgeführt (Ergebnis unten).
Keine Gesamtsuite-/PostgreSQL-/Browser-/Screenreader-/Geräteabnahme.

Assetbuild/Checker: **3.16.75 / pwa.b9da1129.js**, CSS unverändert,
Altdateien erhalten, keine Migration. A-018a ist lokal geprüft; A-018b (Profil-/
Eventkopien) bleibt genau nächster Schritt, A-018 nicht insgesamt abgeschlossen.

Letzte Anschlussgruppe nach Präzisierung: **14 bestanden, 107 Warnungen, 4.80 s,
Exit 0**. Assetcheck nochmals Exit 0.

Anschluss inzwischen lokal geprüft: [Profil-/Eventfeldfehler A-018b](ABS_02_FELDFEHLER_PROFIL_EVENTS.md).
Die damalige Teilgrenze ist damit im dort beschriebenen Umfang geschlossen;
aktuelle Steuerung im Umsetzungsplan, reale Browser-/Geräteabnahme bleibt offen.
