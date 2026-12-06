# A-094 – Zürcher Eventtag in öffentlicher Ansicht und Dashboard

Lokale Umsetzung vom 18.11.2026. Die vorhandene Dashboard-Regel gilt jetzt
auch für den nächsten Termin auf der Landingpage und für die öffentliche
Besuchshistorie. Ein Event bleibt an seinem Zürcher Kalendertag kommend.
Ab Mitternacht des Folgetags ist es ein vergangener Besuch. Diese Grenze
gilt auch für Termine, die nur mit Datum erfasst wurden.

Die gemeinsame Funktion `event_day_start` wandelt Zeitpunkte in den Zürcher
Kalendertag um und liefert Mitternacht im lokalen Format von `Event.datum`.
Bereits lokal übergebene naive Zeitwerte behalten ihr Datum. Die Hitlist
vergleicht den gespeicherten Zeitwert direkt mit dieser Grenze. Bestehende
Publikations-, Audience- und Ratingfilter bleiben wirksam. Interne Statistik-
und RSVP-Regeln sind separat.

## Lokale Prüfung

Vier neue Routenfälle in `test_public_event_day.py` vergleichen Landingpage,
Restaurantseite und Dashboard an Zeitpunkten vor und nach dem Zeitpunkt, an
dem in Zürich der Tag wechselt. Sommer- und Winterzeit sind abgedeckt.

31 bestandene Python-Prüfungen im isolierten Runner. Die Auswahl umfasst auch
`test_event_visibility.py`, `test_disabled_rating_statistics.py`,
`test_optional_rating_summary.py` und `test_archive_pagination.py`.
Synthetische Daten, kein externes Drive oder Browserlauf.
