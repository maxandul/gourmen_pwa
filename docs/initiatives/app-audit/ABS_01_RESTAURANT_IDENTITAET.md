# A-096 – Restaurantidentität in der öffentlichen Hitlist

Lokale Umsetzung vom 18.11.2026. Einträge mit derselben gespeicherten
Google-Place-ID teilen eine Zeile und dieselbe Bewertungsgruppe, auch nach
einem Namenswechsel. Gleichnamige Einträge mit verschiedenen IDs behalten
getrennte Bewertungen und Metadaten. Für Anzeigename, Adresse, Ort und
Küche gilt der neueste veröffentlichte Besuch der Gruppe. Für die Website
gilt der neueste nicht leere Wert.

Ohne Place-ID verwendet die Hitlist den normalisierten Namen, die
Adresse und den Ort. Fehlt die Adresse, dient der Ort zur Unterscheidung,
soweit er gespeichert ist. Sind weder Adresse noch Ort vorhanden, bleibt
der Name die verfügbare Grundlage. Manuelle Einträge und Einträge mit
Place-ID werden getrennt ausgewertet. Ohne stabile ID können daher zwei
tatsächlich zusammengehörige Einträge weiterhin separat erscheinen, etwa
wenn sich die erfasste Adresse unterscheidet. Die Gruppierung liest den
Bestand zur Laufzeit. Historische Zuordnungen werden nicht umgeschrieben.

Dieselbe Auswertung speist den Landingpage-Teaser, den Restaurant-Count
und die vollständige Hitlist. Datumsgrenze, Sichtbarkeit, Filter für
deaktivierte Bewertungen und die Berechnung der Ratingwerte folgen
weiterhin den bestehenden Regeln.

## Lokale Prüfung

35 Python-Prüfungen im isolierten Runner. Zwei neue Fälle prüfen gleiche
Namen bei getrennten Place-IDs, Umbenennung bei stabiler ID, separate
Ratings und Metadaten sowie den manuellen Schlüssel mit Adresse, Ort
und fehlenden Ortsangaben. Die Auswahl umfasst auch die öffentlichen
Routen, Sichtbarkeit, Zürcher Tagesgrenze, Paginierung und Ratingfilter.
Synthetische Daten, ohne externe Places-Abfragen.
