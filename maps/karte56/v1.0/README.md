# Golden Digimentals (Film Hurricane Landing Teil 2) v1.0

112 x 38 Kacheln zu 16 px (1792 x 608 px).

## Inhalt
Drei Raeume: Blumenwiese mit See (Summer Memory), verzerrte Landschaft mit Rissen ins Nichts, Cherubimons Inneres mit Membranboden und Abgruenden; ringsum passende Baumguertel.

Alle Bodenkanten liegen am 16er-Raster mit 45-Grad-Schraegen; Objekte stehen am Raster, hohe Objekte blockieren nur
am Sockel. Kontrolliert nach allen Regeln (CLAUDE.md) inkl. Agenten-Gesamtpruefung.

## Animation
- `Golden_Digimentals_v1.0_discord_16.gif` - 16 Bilder, 110 ms (fluessige Fassung)
- `Golden_Digimentals_v1.0_discord.gif` - 4 Bilder (Takt der Tilesets)
Bewegt sich nur, was sich wirklich bewegt (Wasser, Feuer, Licht, Pflanzen im Wind, Stoff, Maschinen); Steine,
Stangen und Mauern bleiben ruhig.

## Dateien
- `Golden_Digimentals_v1.0.png` - Standbild
- `kollision/` - `kollision.json`, `kollision.txt` (1 begehbar, 2 gesperrt, 3 begehbar + verdeckt),
  `ebene2_kollision.png`, `kollision_overlay.png`
- `tileset/` - Boden- und Objekt-Tilesets am 16x16-Raster, animierte Teile am exakt selben Platz, Tiled-Karte (`.tmx`)

Erzeugt mit `tools/karte56_*.py`, `tools/kollision.py`, `tools/tileset_export.py`, `tools/paket_a02.py`.
