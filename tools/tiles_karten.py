"""Tiles aller fertigen Karten je Karte in einem Ordner, Originalgroesse am 16x16-Raster -> maps/tiles_karten/ + ZIPs

  python3 tools/tiles_karten.py            (alles)
  python3 tools/tiles_karten.py objekte    (Nutzer: nur die Objekte -> maps/objekte_karten/ + objekte_karten_teilN.zip)

Nutzer: "alle Tiles in Originalgroesse auf einem 16x16-Raster sauber angeordnet, so wie vorschau_raster.png" - je Karte:
  objekte.png                 alle Objekte (jede Variante einmal) im eigenen Kachelblock, transparent, Originalgroesse
  objekte_raster.png          dasselbe auf dunklem Grund mit eingezeichnetem 16er-Raster (Ansicht, 1:1)
  objekte_animiert.png        nur die animierten Objekte am exakt selben Platz, Bilder untereinander (+ _frames/)
  boden.png                   jede Bodenkachel genau einmal (oben die animierten, darunter die unbewegten)
  boden_raster.png            dasselbe mit eingezeichnetem 16er-Raster (Ansicht, 1:1)
  boden_animiert.png          nur die animierten Bodenkacheln am selben Platz (+ _frames/)
  objekte.json, boden_raster.json, *.tmx   Platz jeder Kachel/jedes Objekts (fuer Tiled bzw. die Engine)
Quelle: maps/karteNN/tileset/ (tools/tileset_export.py); Karte 01 aus maps/karte01/tilesets/, Karte 17 aus ihrem ZIP.
Winterkarten (_xmas) und noch nicht abgenommene Karten ohne Tileset (55-66) sind nicht dabei.
ZIPs: maps/tiles_karten_teilN.zip, je unter 48 MB, ganze Karten-Ordner.
"""
import glob, io, json, os, re, shutil, sys, zipfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from PIL import Image

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
MAPS = os.path.join(ROOT, 'maps')
OUT = os.path.join(MAPS, 'tiles_karten')
T = 16
GRENZE = 48 * 1024 * 1024
DATEIEN = {'objekte_tileset.png': 'objekte.png', 'objekte_tileset_animiert.png': 'objekte_animiert.png',
           'boden_tileset.png': 'boden.png', 'boden_tileset_animiert.png': 'boden_animiert.png',
           'objekte_tileset.json': 'objekte.json', 'boden_raster.json': 'boden_raster.json'}
ORDNER = {'animiert_frames': 'objekte_animiert_frames', 'boden_animiert_frames': 'boden_animiert_frames'}


def name_von(karte):
    try:
        import paket_a02
        return paket_a02.karten_info(karte)[0]
    except Exception:
        pass
    try:
        import tiles_gesamt
        if karte in tiles_gesamt.NAMEN:
            return tiles_gesamt.NAMEN[karte]
    except Exception:
        pass
    try:
        import tileset_export
        if karte in tileset_export.KARTEN:
            return tileset_export.KARTEN[karte][1]
    except Exception:
        pass
    return karte


def raster(img):
    """Ansicht in Originalgroesse (Nutzer): Hintergrund als 16x16-Schachbrett hellblau/hellgrau, die Objekte liegen
    darueber - keine Rasterlinien auf den Objekten."""
    w, h = img.size
    yy, xx = np.mgrid[0:h, 0:w]
    feld = ((yy // T + xx // T) % 2).astype(bool)
    a = np.zeros((h, w, 4), np.uint8)
    a[..., 3] = 255
    a[~feld, :3] = (150, 192, 228)                                  # blau, dunkler (Nutzer: mehr Kontrast)
    a[feld, :3] = (216, 216, 220)                                   # hellgrau
    g = Image.fromarray(a)
    g.alpha_composite(img.convert('RGBA'))
    return g.convert('RGB')


def quelle(karte):
    """Dateien des Tilesets einer Karte als {relativer Pfad: bytes}."""
    for d in (os.path.join(MAPS, karte, 'tileset'), os.path.join(MAPS, karte, 'tilesets')):
        if os.path.exists(os.path.join(d, 'boden_tileset.png')):
            out = {}
            for p in glob.glob(os.path.join(d, '**', '*'), recursive=True):
                if os.path.isfile(p):
                    out[os.path.relpath(p, d)] = open(p, 'rb').read()
            return out
    zips = sorted(glob.glob(os.path.join(MAPS, karte, 'v*', '*.zip')))
    for zp in reversed(zips):
        z = zipfile.ZipFile(zp)
        out = {n[len('tileset/'):]: z.read(n) for n in z.namelist() if n.startswith('tileset/') and not n.endswith('/')}
        if 'boden_tileset.png' in out:
            return out
    return None


def main():
    global OUT
    nur_obj = 'objekte' in sys.argv[1:]
    praefix = 'objekte_karten' if nur_obj else 'tiles_karten'
    OUT = os.path.join(MAPS, praefix)
    if nur_obj:
        for k in [k for k in DATEIEN if not k.startswith('objekte')]:
            DATEIEN.pop(k)
        ORDNER.pop('boden_animiert_frames', None)
    if os.path.exists(OUT):
        shutil.rmtree(OUT)
    os.makedirs(OUT)
    karten = sorted(k for k in os.listdir(MAPS) if re.fullmatch(r'karte\d\d', k))
    fertig = []
    for karte in karten:
        q = quelle(karte)
        if not q:
            print('  ohne Tileset:', karte)
            continue
        name = name_von(karte)
        ziel = os.path.join(OUT, '%s_%s' % (karte, re.sub(r'[^A-Za-z0-9]+', '_', name).strip('_')))
        os.makedirs(ziel)
        for rel, data in q.items():
            teile = rel.split(os.sep)
            if teile[0] in ORDNER and len(teile) == 2:
                d = os.path.join(ziel, ORDNER[teile[0]])
                os.makedirs(d, exist_ok=True)
                open(os.path.join(d, teile[1]), 'wb').write(data)
            elif rel in DATEIEN:
                open(os.path.join(ziel, DATEIEN[rel]), 'wb').write(data)
            elif rel.endswith('.tmx') and not nur_obj:
                open(os.path.join(ziel, rel), 'wb').write(data)
        if not os.path.exists(os.path.join(ziel, 'objekte.png')):
            shutil.rmtree(ziel)
            print('  ohne Objekte:', karte)
            continue
        for n in ('objekte', 'boden'):
            p = os.path.join(ziel, n + '.png')
            if os.path.exists(p):
                raster(Image.open(p)).save(os.path.join(ziel, n + '_raster.png'))
        fertig.append((karte, name, os.path.basename(ziel)))
        print('  %s %s' % (karte, name))
    zeilen = ['# Tiles aller Karten (16x16, Originalgroesse)', '',
              'Je Karte ein Ordner. `objekte.png` / `boden.png` sind die sauberen Tilesets (transparent bzw. deckend, jede',
              'Kachel/jedes Objekt einmal, am 16er-Raster); `*_raster.png` zeigen dasselbe mit eingezeichnetem Raster.',
              'Animierte Teile liegen in `*_animiert.png` am exakt selben Platz, Bilder untereinander (Einzelbilder in',
              '`*_frames/`). `objekte.json` nennt fuer jedes Objekt Platz, Groesse und Animation.', '', '| Karte | Name | Ordner |',
              '|---|---|---|'] + ['| %s | %s | `%s` |' % f for f in fertig]
    open(os.path.join(OUT, 'README.md'), 'w').write('\n'.join(zeilen) + '\n')
    for alt in glob.glob(os.path.join(MAPS, praefix + '_teil*.zip')):
        os.remove(alt)
    # ganze Karten-Ordner auf ZIPs unter GRENZE verteilen (komprimierte Groesse wird mitgezaehlt)
    teil, z, groesse = 0, None, 0
    for (_, _, ordner) in fertig:
        dateien = sorted(glob.glob(os.path.join(OUT, ordner, '**', '*'), recursive=True))
        roh = sum(os.path.getsize(f) for f in dateien if os.path.isfile(f))
        if z is None or groesse + roh > GRENZE:
            if z:
                z.close()
            teil += 1
            z = zipfile.ZipFile(os.path.join(MAPS, praefix + '_teil%d.zip' % teil), 'w', zipfile.ZIP_DEFLATED)
            z.write(os.path.join(OUT, 'README.md'), praefix + '/README.md')
            groesse = 0
        for f in dateien:
            if os.path.isfile(f):
                z.write(f, os.path.join(praefix, os.path.relpath(f, OUT)))
        groesse += roh
    z.close()
    for p in sorted(glob.glob(os.path.join(MAPS, praefix + '_teil*.zip'))):
        print(os.path.basename(p), '%.1f MB' % (os.path.getsize(p) / 1e6))
    print('%d Karten' % len(fertig))


if __name__ == '__main__':
    main()
