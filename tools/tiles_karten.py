"""Tiles aller fertigen Karten je Karte in einem Ordner, Originalgroesse am 16x16-Raster -> maps/tiles_karten/ + ZIPs

  python3 tools/tiles_karten.py            (alles)
  python3 tools/tiles_karten.py objekte    (Nutzer: nur die Objekte, alles englisch beschriftet ->
                                            maps/objects_by_map/ + objects_by_map_partN.zip)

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


NAMEN_EN = {'Wald und Strand': 'Forest and Beach', 'Startkarte': 'Primary Village', 'Startdorf': 'Starting Village'}
DATEIEN_EN = {'objekte_tileset.png': 'objects.png', 'objekte_tileset_animiert.png': 'objects_animated.png',
              'objekte_tileset.json': 'objects.json'}
ORDNER_EN = {'animiert_frames': 'objects_animated_frames'}
SCHLUESSEL_EN = {'kachel': 'tile_size', 'breite_kacheln': 'width_tiles', 'hoehe_kacheln': 'height_tiles',
                 'animationsbereich_hoehe_kacheln': 'animated_area_height_tiles', 'animationsbilder': 'animation_frames',
                 'bilddauer_ms': 'frame_duration_ms', 'objekte': 'objects', 'name': 'id', 'datei': 'source_file',
                 'animation': 'animation', 'slot_kacheln': 'slot_tiles', 'objektblock_im_slot': 'object_block_in_slot',
                 'fundstellen_karte': 'placements_on_map', 'block': 'block', 'fusskachel': 'foot_tile', 'x': 'x', 'y': 'y',
                 'breite': 'width', 'hoehe': 'height'}
WOERTER_EN = {'karte': 'map', 'bambus': 'bamboo', 'begleiter': 'companions', 'blumen': 'flowers', 'boden': 'ground', 'dorf': 'village', 'fein': 'fine', 'feld': 'field', 'fussgaengerbruecke': 'footbridge', 'gondel': 'gondola', 'halb': 'half', 'herbst': 'autumn', 'innen': 'interior', 'kern': 'core', 'konsole': 'console', 'ladendach': 'shop_roof', 'masse': 'mass', 'muehle': 'mill', 'nadel': 'needle', 'rom': 'roman', 'schiff': 'ship', 'schlamm': 'sludge', 'seite': 'side', 'spur': 'track', 'stadt': 'city', 'varianten': 'variants', 'verzerrt': 'distorted', 'wagen': 'wagon', 'wasserfall': 'waterfall', 'wiese': 'meadow', 'wueste': 'desert', 'xmasbaum': 'xmas_tree', 'bau': 'construction', 'inseln': 'islands', 'palme': 'palm', 'treib': 'drift', 'wurzel': 'root', 'burg': 'castle', 'pyramide': 'pyramid', 'dschungel': 'jungle', 'quelle': 'spring', 'abgeleitet': 'derived', 'akazie': 'acacia', 'amphore': 'amphora', 'anker': 'anchor', 'antenne': 'antenna', 'apfelbaum': 'apple_tree', 'arena': 'arena', 'asche': 'ash', 'auster': 'oyster', 'automat': 'machine', 'autos': 'cars', 'baeume': 'trees', 'bahn': 'rail', 'bahnhof': 'station', 'bank': 'bench', 'baum': 'tree', 'baumhaus': 'treehouse', 'beet': 'flowerbed', 'berg': 'mountain', 'bergstation': 'mountain_station', 'bete': 'beet', 'bett': 'bed', 'blasen': 'bubbles', 'blau': 'blue', 'blueten': 'blossoms', 'blume': 'flower', 'blumenkohl': 'cauliflower', 'bogen': 'arch', 'boot': 'boat', 'bootwrack': 'boat_wreck', 'brand': 'burnt', 'breit': 'wide', 'briefkasten': 'mailbox', 'brocken': 'boulder', 'bruecke': 'bridge', 'brueckenturm': 'bridge_tower', 'brunnen': 'fountain', 'buehne': 'stage', 'buero': 'office', 'bueschel': 'tuft', 'busch': 'bush', 'dach': 'roof', 'datenbaum': 'data_tree', 'deko': 'decor', 'dicht': 'dense', 'digifeuer': 'digifire', 'doppellaterne': 'double_lantern', 'dornbaum': 'thorn_tree', 'duerr': 'dry', 'dunkel': 'dark', 'eier': 'eggs', 'eigen': 'own', 'einrichtung': 'furniture', 'erdbeere': 'strawberry', 'evak': 'evac', 'fackel': 'torch', 'faehre': 'ferry', 'faesser': 'barrels', 'fahrrad': 'bicycle', 'farn': 'fern', 'fass': 'barrel', 'feder': 'feather', 'fels': 'rock', 'felsen': 'rocks', 'fernsehturm': 'tv_tower', 'festung': 'fortress', 'feuer': 'fire', 'feuerring': 'fire_ring', 'feuerschale': 'brazier', 'findling': 'boulder', 'flach': 'flat', 'fluss': 'river', 'flutlicht': 'floodlight', 'frei': 'free', 'fremd': 'other', 'frucht': 'fruit', 'geb': 'bldg', 'gebaeude': 'building', 'gebaut': 'built', 'gefuellt': 'filled', 'gelb': 'yellow', 'gelbalge': 'yellow_algae', 'generator': 'generator', 'gepaeck': 'luggage', 'geroell': 'rubble', 'gitter': 'grate', 'glas': 'glass', 'glut': 'embers', 'gold': 'gold', 'grab': 'grave', 'graeber': 'graves', 'graete': 'fishbone', 'gras': 'grass', 'grau': 'grey', 'gross': 'large', 'gruen': 'green', 'haeuser': 'houses', 'hafen': 'harbor', 'halle': 'hall', 'halme': 'grass_blades', 'haus': 'house', 'hecke': 'hedge', 'hoch': 'tall', 'hochofen': 'blast_furnace', 'holz': 'wood', 'huegel': 'hill', 'huelsen': 'pods', 'huette': 'hut', 'kammer': 'chamber', 'kanister': 'canister', 'kapsel': 'capsule', 'kaputt': 'broken', 'karren': 'cart', 'kegel': 'cone', 'kette': 'chain', 'kiesel': 'pebble', 'kirsche': 'cherry', 'kiste': 'crate', 'kisten': 'crates', 'klein': 'small', 'kletterkuppel': 'climbing_dome', 'klima': 'air_conditioner', 'knochen': 'bones', 'knorrig': 'gnarled', 'kocher': 'stove', 'kohl': 'cabbage', 'kolben': 'piston', 'kopf': 'head', 'koralle': 'coral', 'kralle': 'claw', 'kran': 'crane', 'krater': 'crater', 'kraut': 'herb', 'kreuz': 'cross', 'kristall': 'crystal', 'kruege': 'jugs', 'krypta': 'crypt', 'kuebel': 'bucket', 'kuehlbox': 'cooler', 'kuppel': 'dome', 'kurz': 'short', 'labor': 'lab', 'laden': 'shop', 'laeden': 'shops', 'lager': 'camp', 'lampe': 'lamp', 'land': 'land', 'lang': 'long', 'laterne': 'lantern', 'laub': 'leaves', 'laubbaum': 'deciduous_tree', 'leere': 'void', 'leuchter': 'candelabra', 'leuchtturm': 'lighthouse', 'liegend': 'lying', 'lila': 'purple', 'lilie': 'lily', 'links': 'left', 'lkw': 'truck', 'loren': 'mine_carts', 'mais': 'corn', 'mauer': 'wall', 'mauerrest': 'wall_ruin', 'maulwurf': 'mole', 'meer': 'sea', 'mine': 'mine', 'mitte': 'middle', 'mittel': 'medium', 'moebel': 'furniture', 'moehre': 'carrot', 'monitor': 'monitor', 'monument': 'monument', 'motorrad': 'motorcycle', 'muell': 'trash', 'muschel': 'shell', 'muscheln': 'shells', 'natur': 'nature', 'netz': 'net', 'neu': 'new', 'nutzer': 'user', 'obelisk': 'obelisk', 'oben': 'top', 'obst': 'fruit', 'opfer': 'offering', 'orange': 'orange', 'pagode': 'pagoda', 'palmen': 'palms', 'paprika': 'pepper', 'pavillon': 'pavilion', 'pfeiler': 'pillar', 'pfosten': 'post', 'pfuetze': 'puddle', 'pilz': 'mushroom', 'platz': 'plaza', 'poller': 'bollard', 'portal': 'portal', 'portalraum': 'portal_room', 'prellbock': 'buffer_stop', 'puppen': 'puppets', 'quer': 'sideways', 'rand': 'edge', 'ranke': 'tendril', 'rathaus': 'city_hall', 'raum': 'room', 'reaktor': 'reactor', 'rechts': 'right', 'regal': 'shelf', 'reifen': 'tire', 'repariert': 'repaired', 'riesenrad': 'ferris_wheel', 'rohr': 'pipe', 'rosa': 'pink', 'rose': 'rose', 'rot': 'red', 'rote': 'red', 'rucksack': 'backpack', 'runenstein': 'runestone', 'rutsche': 'slide', 'sack': 'sack', 'saecke': 'sacks', 'saeule': 'column', 'sand': 'sand', 'sandsack': 'sandbag', 'sauber': 'clean', 'schaedel': 'skull', 'schale': 'bowl', 'schaukel': 'swing', 'scheune': 'barn', 'schild': 'sign', 'schlafsack': 'sleeping_bag', 'schlange': 'snake', 'schloss': 'castle', 'schmal': 'narrow', 'schnee': 'snow', 'schrein': 'shrine', 'schutt': 'debris', 'schwamm': 'sponge', 'schwarz': 'black', 'seegras': 'seagrass', 'seerose': 'water_lily', 'segel': 'sail', 'senk': 'vertical', 'skelett': 'skeleton', 'speier': 'gargoyle', 'sperre': 'barrier', 'spiel': 'play', 'spielplatz': 'playground', 'spross': 'sprout', 'stamm': 'trunk', 'stand': 'stall', 'statue': 'statue', 'stein': 'stone', 'steinbrocken': 'stone_chunk', 'steine': 'stones', 'steinlaterne': 'stone_lantern', 'strand': 'beach', 'strasse': 'street', 'strommast': 'power_pole', 'strudel': 'whirlpool', 'stumpf': 'stump', 'tafel': 'board', 'taube': 'pigeon', 'tentakel': 'tentacle', 'teppich': 'carpet', 'theke': 'counter', 'thron': 'throne', 'tisch': 'table', 'tomate': 'tomato', 'tor': 'gate', 'torii': 'torii', 'totbaum': 'dead_tree', 'trauben': 'grapes', 'traum': 'dream', 'treppe': 'stairs', 'tresen': 'bar_counter', 'turm': 'tower', 'ubahn': 'subway', 'uhr': 'clock', 'unten': 'bottom', 'unterstand': 'shelter', 'vorrat': 'supplies', 'wache': 'guard', 'wald': 'forest', 'wand': 'wall', 'wasser': 'water', 'wegweiser': 'signpost', 'weizen': 'wheat', 'wfels': 'wall_rock', 'wohn': 'residential', 'wohnblock': 'apartment_block', 'wolken': 'clouds', 'wrack': 'wreck', 'zahnrad': 'gear', 'zeitung': 'newspaper', 'zelt': 'tent', 'zelte': 'tents', 'zentrum': 'center', 'zirkuszelt': 'circus_tent', 'zug': 'train', 'zweig': 'twig', 'stuetze': 'support', 'ruestung': 'armor', 'waffen': 'weapons', 'truhe': 'chest', 'balliste': 'ballista', 'fussballtor': 'soccer_goal', 'tuer': 'door', 'fenster': 'window', 'kerze': 'candle', 'glocke': 'bell'}
ANIM_EN = {'ampel18': 'traffic_light', 'antenne': 'antenna', 'auge': 'eye', 'automat': 'machine', 'automat22': 'slot_machine',
           'bass': 'speaker', 'bildschirm': 'screen', 'bildschirm16': 'screen', 'blinken': 'blink', 'boot': 'boat',
           'brunnen_strahl': 'fountain_jet', 'daten': 'data', 'fackel': 'torch', 'fahne18': 'flag', 'fahnen_tuch': 'flag_cloth',
           'flagge': 'flag', 'flammen18': 'flames', 'frosch': 'frog', 'funken': 'sparks', 'glitzern': 'sparkle',
           'glocke': 'bell', 'greifarm': 'grabber_arm', 'juwel': 'jewel', 'kaktus': 'cactus', 'kamin': 'chimney',
           'konsole': 'console', 'kran': 'crane', 'lampions': 'paper_lanterns', 'laterne18': 'lantern', 'laub_wehen': 'leaves_sway',
           'leuchten': 'glow', 'lumpen': 'rags', 'marionette': 'marionette', 'maschine': 'machine', 'muehle20': 'windmill',
           'musik': 'music', 'portal_box': 'portal', 'portalwirbel': 'portal_swirl', 'pulsieren': 'pulse', 'rauch20': 'smoke',
           'rechtecke': 'rectangles', 'riesenrad': 'ferris_wheel', 'rotlicht': 'red_light', 'saeule': 'column',
           'schall': 'sound', 'schaukeln': 'rock', 'schmiede': 'forge', 'schuessel': 'dish', 'schweben': 'hover',
           'server': 'server', 'teil_drehen': 'part_rotate', 'terminal': 'terminal', 'tor16': 'gate', 'tornado': 'tornado',
           'treiben': 'drift', 'uhr': 'clock', 'vorhang': 'curtain', 'wechselblinker': 'alternating_blink',
           'werkstatt': 'workshop', 'wimpel': 'pennant', 'wippen': 'bob', 'zirkus': 'circus',
           'wehen': 'sway', 'baum': 'tree_wind', 'blume': 'flower', 'fahne': 'flag', 'standarte': 'banner',
           'kerzen': 'flames', 'feuer': 'fire', 'feuer_kamin': 'fireplace', 'feuer_lila': 'purple_fire', 'lampe': 'lamp',
           'laterne': 'lantern', 'brunnen': 'fountain', 'rauch': 'smoke', 'portal': 'portal', 'kristall': 'crystal',
           'dreh': 'rotate', 'ranke': 'tentacle', 'ranke_quer': 'tentacle_side', 'ranke_senk': 'tentacle_down',
           'masse_puls': 'mass_pulse', 'windrad': 'wind_wheel', 'ampel': 'traffic_light', 'signal': 'signal',
           'reaktor': 'reactor', 'glimmen': 'glow', 'kessel': 'cauldron', 'geisterlicht': 'ghost_light'}


def id_en(t):
    """Objekt-Id englisch: Pfad ohne Karten-/Ordnerpraefix, deutsche Woerter ueber WOERTER_EN uebersetzt."""
    t = re.sub(r'^(\.\./)+karte(\d\d)/', r'map\2/', str(t))
    teile = re.split(r'([/_\-\.]|\d+)', t)
    return ''.join(WOERTER_EN.get(x, x) for x in teile)


def json_en(d):
    if isinstance(d, dict):
        out = {}
        for k, v in d.items():
            k2 = SCHLUESSEL_EN.get(k, k)
            if k == 'animation' and isinstance(v, str):
                v = ANIM_EN.get(v, v)
            if k == 'datei':                                          # interner Pfad, fuer den Nutzer ohne Bedeutung
                continue
            if k == 'name':
                v = id_en(v)
            out[k2] = json_en(v)
        return out
    if isinstance(d, list):
        return [json_en(x) for x in d]
    return d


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
    praefix = 'objects_by_map' if nur_obj else 'tiles_karten'
    teilname = '_part%d.zip' if nur_obj else '_teil%d.zip'
    OUT = os.path.join(MAPS, praefix)
    if nur_obj:                                                       # Nutzer: nur Objekte, alles englisch
        DATEIEN.clear(); DATEIEN.update(DATEIEN_EN)
        ORDNER.clear(); ORDNER.update(ORDNER_EN)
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
        if nur_obj:
            name = NAMEN_EN.get(name, name)
        ziel = os.path.join(OUT, '%s_%s' % (karte.replace('karte', 'map') if nur_obj else karte, re.sub(r'[^A-Za-z0-9]+', '_', name).strip('_')))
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
        if not os.path.exists(os.path.join(ziel, 'objects.png' if nur_obj else 'objekte.png')):
            shutil.rmtree(ziel)
            print('  ohne Objekte:', karte)
            continue
        if nur_obj:
            jp = os.path.join(ziel, 'objects.json')
            json.dump(json_en(json.load(open(jp))), open(jp, 'w'), indent=1, ensure_ascii=False)
            raster(Image.open(os.path.join(ziel, 'objects.png'))).save(os.path.join(ziel, 'objects_grid.png'))
        for n in () if nur_obj else ('objekte', 'boden'):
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
    if nur_obj:
        zeilen = ['# Objects of all maps (16x16 grid, original size)', '',
                  'One folder per map:', '',
                  '- `objects.png` - every object of the map once, each in its own tile block, transparent, original size,',
                  '  aligned to the 16x16 grid',
                  '- `objects_grid.png` - the same on a 16x16 checkerboard (blue/grey) for viewing',
                  '- `objects_animated.png` - only the animated objects at exactly the same position, frames stacked',
                  '  vertically (single frames in `objects_animated_frames/`)',
                  '- `objects.json` - per object: id, animation, slot in the sheet (in tiles), object block within the slot',
                  '  and its placements on the map', '', '| Map | Name | Folder |', '|---|---|---|'] + \
                 ['| %s | %s | `%s` |' % (k.replace('karte', 'map'), n, o) for (k, n, o) in fertig]
    open(os.path.join(OUT, 'README.md'), 'w').write('\n'.join(zeilen) + '\n')
    for alt in glob.glob(os.path.join(MAPS, praefix + teilname.replace('%d', '*'))):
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
            z = zipfile.ZipFile(os.path.join(MAPS, praefix + teilname % teil), 'w', zipfile.ZIP_DEFLATED)
            z.write(os.path.join(OUT, 'README.md'), praefix + '/README.md')
            groesse = 0
        for f in dateien:
            if os.path.isfile(f):
                z.write(f, os.path.join(praefix, os.path.relpath(f, OUT)))
        groesse += roh
    z.close()
    for p in sorted(glob.glob(os.path.join(MAPS, praefix + teilname.replace('%d', '*')))):
        print(os.path.basename(p), '%.1f MB' % (os.path.getsize(p) / 1e6))
    print('%d Karten' % len(fertig))


if __name__ == '__main__':
    main()
