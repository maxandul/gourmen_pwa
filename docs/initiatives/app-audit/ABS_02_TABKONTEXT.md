# ABS-02: Tab-/Filterkontext A-015

## Vertrag vor Code (11.11.2026)

U4-02/U4-03 sichern lokale Tabs samt History und nativen Server-/Step-Up-Grenzen.
Konkreter Quellrest: Events/detail-Nachbarlinks und Buchhaltungs-Jahresfilter/Reset
stehen ausserhalb des Widgets und behalten nach lokalem Wechsel den initialen Tab.
Events-/GGL-Listen und Legacy-Merch-Verwaltung navigieren bereits serverseitig;
deren Filter hier nicht erneut umbauen.

Genau vier vorhandene Kontrollstellen deklarativ mit data-tab-context-for an die
eindeutige gourmen-tabs-Instanz (in Event-Detail bisher ohne Container-ID,
dort gezielt ergänzt) binden: zwei Event-Nachbarlinks, ein
Buchhaltungs-GET-Hiddenfeld und sein Resetlink. Der gemeinsame Controller gleicht
sie bei tatsächlicher Aktivierung ab, einschliesslich initialer servergewählter
Fehleransicht und Back/Forward. Nur markierte gleichursprüngliche HTTP(S)-Links
und versteckte tab-Felder in GET-Formularen, keine Formularidentität oder POST-Werte.
Zielpfad/übrige Query/Fragment bleiben erhalten; Jahresauswahl bleibt Benutzereingabe.
Panelspezifische Filter behalten ihren festen Tab. Keine globale Linkumschreibung.

Bei Historyfehler oder notwendiger Servernavigation bleibt der bisherige Kontext
bestehen. Pfeiltasten verschieben nur Fokus. Initial ungültige/unverknüpfte Panels
nicht umdeuten; Rechte-/Step-Up-/native Submitpfade bleiben beim Server.
Originalcontroller in VM und echte synthetische Routen-/Templateproben, Assetbuild
und PWA. Reale Browser-/Geräteabnahme bleibt separat.

## Umsetzung und Nachweis

Gemeinsames tabs.js synchronisiert nur explizit markierte, zur aktiven Instanz
gehörende Links und GET-Hiddenfelder. Keine Bindung auf anderen Widgets oder
reinen Serverleisten. Nicht-Tab-Querywerte/Fragmente bleiben semantisch erhalten;
URLSearchParams kann gleichwertige Kodierung normalisieren (Leerzeichen zu +).
Zwei zusätzliche Originalcontroller-Fälle reproduzierten vor Code den alten
stale-Kontext. Vier neue JS-Verträge decken Wechsel/History, Pfeiltasten ohne
Auswahl, gebundene Fehleransicht, Historyfehler und unangetastete fremde/unmarkierte
Links, POST-/Jahres-/sichtbare Felder sowie Server-/Orphanwege ab.

Fünf neue echte Routenfälle prüfen Nachbarziele und servernormalisierte Tabs samt
nativer Navigation sowie Jahresfilter/Reset mit festen panelspezifischen Filtern.
Die Seitenprobe fand die fehlende Event-Container-ID; diese wurde ergänzt und
wird gegen die tatsächliche Binding-ID geprüft. Keine geratene ID-Verknüpfung.

Anschlussprüfung A-016: Topbar-Pause erkannte vorher nur Rollen-Dialoge und den
Public-Drawer. Nach Umstellung der Charts auf native Semantik ist der gemeinsame
Selektor jetzt dialog[open]. Originalcontroller-Scrollprobe zeigt Pause während
des Dialogs und Wiederaufnahme danach; keine separate Rollen-Doppelung nötig.

**267 Python-Prüfungen, 3178 Warnungen, 53.21 s, Exit 0** über isolierten Runner:
tabs_contract, chart_dialog_markup, disclosures_contract, primary_navigation,
event_visibility, rating_eligibility, rating_input_preservation,
rating_return_target sowie tests/scripts. **144 JavaScript-Prüfungen bestanden**,
darunter 50 Tab-/History- und eine neue Topbar-Dialogprobe. Kein realer Browser-,
Screenreader-, PostgreSQL- oder Produktionsnachweis.

Assetbuild/Checker mit **3.16.69 / pwa.7118bcb0.js**, CSS main-v2.885c10b8.css
unverändert. Alte Fingerprints erhalten, keine Migration. Nächstes Paket A-014
laut Umsetzungsplan; aktueller Quellrest gezielt bestätigt, keine neue Befundsuche.
