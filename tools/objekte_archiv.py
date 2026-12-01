"""Vollstaendiges Objekt-Archiv (Nutzer): ALLE jemals erzeugten Objekte des Projekts, englisch beschriftet, am 16x16-Raster.

  python3 tools/objekte_archiv.py   ->  maps/object_archive/ + maps/object_archive_partN.zip (je unter 48 MB)

Quellen: assets/objekte/ (alle Karten, auch unbenutzte PixelLab-Kandidaten und abgeleitete/umgefaerbte Fassungen) und
assets_xmas/objekte/ (Xmas-Fassungen, eigener Ordner 'xmas'). Nicht aufgenommen: Uebersichtsbilder, Referenz-/Vorlagen-
ausschnitte, gespiegelte Platzierungs-Kopien (varianten/*_m.png), leere Bilder. Pixelgleiche Bilder nur einmal (das
erste nach Pfad sortiert; in objects.json stehen alle weiteren Fundorte unter 'duplicates').

Je Karte (bzw. 'xmas') ein Ordner mit je Gruppe (Unterordner der Quelle):
  <group>.png        alle Objekte der Gruppe in Originalgroesse, jedes in seinem eigenen Kachelblock (Breite/Hoehe auf
                     volle 16 px aufgerundet, waagerecht mittig, Fuss auf der unteren Kachelkante), 1 Kachel Abstand
  <group>_grid.png   dasselbe auf dem blau/grauen 16x16-Schachbrett
  objects.json       je Objekt: id (englisch), group, sheet, slot (Kacheln), size_px, duplicates
"""
import glob, hashlib, json, os, re, shutil, sys, zipfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from PIL import Image
import tiles_karten as tk

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
OUT = os.path.join(ROOT, 'maps', 'object_archive')
T = 16
BREITE = 48                                    # Kacheln je Blattzeile (wird bei breiteren Objekten erweitert)
GRENZE = 46 * 1024 * 1024


def gueltig(rel):
    n = os.path.basename(rel).lower()
    if 'uebersicht' in n or 'referenz' in n or 'vorlage' in n or 'vorschau' in n:
        return False
    if '/varianten/' in '/' + rel and n.endswith('_m.png'):
        return False
    return True


def sammeln():
    """[(bereich, gruppe, rel_pfad, Bild)] in fester Reihenfolge."""
    out = []
    for basis, praefix in ((os.path.join(ROOT, 'assets', 'objekte'), None),
                           (os.path.join(ROOT, 'assets_xmas', 'objekte'), 'xmas')):
        for p in sorted(glob.glob(os.path.join(basis, '**', '*.png'), recursive=True)):
            rel = os.path.relpath(p, basis).replace(os.sep, '/')
            if not gueltig(rel):
                continue
            teile = rel.split('/')
            karte = teile[0]
            bereich = 'xmas' if praefix else tk.id_en(karte)
            gruppe = '_'.join(teile[1:-1]) if len(teile) > 2 else 'misc'
            if praefix:
                gruppe = tk.id_en(karte) + ('_' + gruppe if gruppe != 'misc' else '')
            out.append((bereich, tk.id_en(gruppe).replace('/', '_'), rel, p))
    return out


def blatt(eintraege):
    """Regalpackung: Bloecke (auf 16 px aufgerundet) mit 1 Kachel Abstand; liefert Bild und Slots."""
    breite = max([BREITE] + [-(-e['bild'].width // T) + 2 for e in eintraege])
    x, y, zeile_h, slots = 1, 1, 0, []
    for e in eintraege:
        w, h = -(-e['bild'].width // T), -(-e['bild'].height // T)
        if x + w + 1 > breite:
            x, y, zeile_h = 1, y + zeile_h + 1, 0
        slots.append((x, y, w, h))
        x += w + 1
        zeile_h = max(zeile_h, h)
    hoehe = y + zeile_h + 1
    img = Image.new('RGBA', (breite * T, hoehe * T), (0, 0, 0, 0))
    for e, (sx, sy, w, h) in zip(eintraege, slots):
        b = e['bild']
        px = sx * T + (w * T - b.width) // 2
        py = sy * T + h * T - b.height                                 # Fuss auf der unteren Kachelkante
        img.alpha_composite(b, (px, py))
    return img, slots


def main():
    if os.path.exists(OUT):
        shutil.rmtree(OUT)
    os.makedirs(OUT)
    gesehen = {}
    gruppen = {}
    leer = doppelt = 0
    for (bereich, gruppe, rel, p) in sammeln():
        try:
            im = Image.open(p).convert('RGBA')
        except Exception:
            continue
        bb = im.getbbox()
        if not bb:
            leer += 1
            continue
        im = im.crop(bb)
        h = hashlib.sha1(im.tobytes() + bytes(str(im.size), 'ascii')).hexdigest()
        quelle_en = (bereich + '/' if bereich == 'xmas' else '') + tk.id_en(rel[:-4])
        if h in gesehen:
            gesehen[h]['duplicates'].append(quelle_en)
            doppelt += 1
            continue
        e = {'id': quelle_en, 'bild': im, 'duplicates': []}
        gesehen[h] = e
        gruppen.setdefault(bereich, {}).setdefault(gruppe, []).append(e)
    gesamt = 0
    readme = []
    for bereich in sorted(gruppen):
        d = os.path.join(OUT, bereich)
        os.makedirs(d)
        liste = []
        for gruppe in sorted(gruppen[bereich]):
            ein = gruppen[bereich][gruppe]
            img, slots = blatt(ein)
            name = re.sub(r'[^A-Za-z0-9_\-]+', '_', gruppe)
            img.save(os.path.join(d, name + '.png'))
            tk.raster(img).save(os.path.join(d, name + '_grid.png'))
            for e, (sx, sy, w, h) in zip(ein, slots):
                liste.append({'id': e['id'], 'group': name, 'sheet': name + '.png',
                              'slot_tiles': {'x': sx, 'y': sy, 'width': w, 'height': h},
                              'size_px': list(e['bild'].size), 'duplicates': e['duplicates']})
        json.dump({'tile_size': T, 'objects': liste}, open(os.path.join(d, 'objects.json'), 'w'), indent=1)
        gesamt += len(liste)
        readme.append('| %s | %d | %d |' % (bereich, len(gruppen[bereich]), len(liste)))
        print('  %s: %d Gruppen, %d Objekte' % (bereich, len(gruppen[bereich]), len(liste)), flush=True)
    text = ['# Object archive - every object created for this project', '',
            'All objects (including unused generator candidates and the Christmas versions in `xmas/`), original size,',
            'each in its own tile block on the 16x16 grid (width/height rounded up to full tiles, centered, foot on the',
            'bottom tile edge, one empty tile between blocks). Pixel-identical images are stored once; `objects.json`',
            'lists the other places they came from under `duplicates`.', '',
            'Per folder: `<group>.png` (transparent sheet), `<group>_grid.png` (same on a blue/grey checkerboard),',
            '`objects.json` (id, group, sheet, slot in tiles, size in pixels).', '',
            'Total: %d unique objects (%d duplicates and %d empty images skipped).' % (gesamt, doppelt, leer), '',
            '| Folder | Groups | Objects |', '|---|---|---|'] + readme
    open(os.path.join(OUT, 'README.md'), 'w').write('\n'.join(text) + '\n')
    for alt in glob.glob(os.path.join(ROOT, 'maps', 'object_archive_part*.zip')):
        os.remove(alt)
    # Dateien nach Ordner verteilen; ein Ordner darf ueber mehrere Teile gehen (ganze Dateipaare bleiben zusammen)
    dateien = sorted(f for f in glob.glob(os.path.join(OUT, '**', '*'), recursive=True) if os.path.isfile(f)
                     and not f.endswith('README.md'))
    teil, z, groesse = 0, None, 0
    for f in dateien:
        s = os.path.getsize(f)
        if z is None or groesse + s > GRENZE:
            if z:
                z.close()
            teil += 1
            z = zipfile.ZipFile(os.path.join(ROOT, 'maps', 'object_archive_part%d.zip' % teil), 'w', zipfile.ZIP_DEFLATED)
            z.write(os.path.join(OUT, 'README.md'), 'object_archive/README.md')
            groesse = 0
        z.write(f, os.path.join('object_archive', os.path.relpath(f, OUT)))
        groesse += s
    z.close()
    for p in sorted(glob.glob(os.path.join(ROOT, 'maps', 'object_archive_part*.zip'))):
        print(os.path.basename(p), '%.1f MB' % (os.path.getsize(p) / 1e6))
    print('%d Objekte, %d Duplikate, %d leer' % (gesamt, doppelt, leer))


if __name__ == '__main__':
    main()
