# Islands (Wikidata + Natural Earth island shapes) and towns/villages (Wikidata), assigned to hex tiles.
# Expects to run inside build_data.py after cells, GR, hp (hex polygons), cities, nearest_gr, proj exist.
import json, math, unicodedata
from shapely.geometry import shape, Point
from shapely.strtree import STRtree

def _norm(x):
    return ''.join(ch for ch in unicodedata.normalize('NFD', (x or '').lower()) if unicodedata.category(ch) != 'Mn')

# --- islands
wd = json.load(open(D + 'wd_islands.json'))
wl = {w['el']: w for w in json.load(open(D + 'wiki_islands.json'))}
seen = set(); isl = []
wd = wd + [dict(q='m1', en='Skyros', el='Σκύρος', lat=38.88, lon=24.53, area=209.0, pop=None),
       dict(q='m2', en='Hydra', el='Ύδρα', lat=37.345, lon=23.47, area=64.4, pop=None),
       dict(q='m3', en='Fournoi', el='Φούρνοι Κορσεών', lat=37.58, lon=26.48, area=30.5, pop=None),
       dict(q='m4', en='Iraklia', el='Ηρακλειά', lat=36.84, lon=25.45, area=17.8, pop=None),
       dict(q='m5', en='Lipsi', el='Λειψοί', lat=37.30, lon=26.76, area=15.8, pop=None)]
for w in wd:
    if not w['en'] or w['q'] in seen: continue
    seen.add(w['q'])
    area = w['area']
    if w['el'] in wl and wl[w['el']]['area']: area = wl[w['el']]['area']
    name = w['en'].replace(' Island', '').replace(' island', '')
    name = {'Ýdra': 'Hydra', 'Prováti': 'Provati', 'Scyros': 'Skyros', 'Icaria': 'Ikaria', 'Donoussa': 'Donousa', 'Alonnisos': 'Alonissos'}.get(name, name)
    if any(x['name'] == name or (w['el'] and x['el'] == w['el']) for x in isl): continue
    if name in ('Delos',): area = 3.43
    if name in ('Gaidaros', 'Skylli'): area = None
    isl.append(dict(name=name, el=w['el'], lat=w['lat'], lon=w['lon'], area=area, pop=w['pop'],
                    cluster=wl.get(w['el'], {}).get('cluster')))
grc = [f for f in json.load(open(D + 'ne_10m_admin_0_countries.geojson'))['features'] if f['properties']['ADM0_A3'] == 'GRC'][0]
parts = sorted(shape(grc['geometry']).geoms, key=lambda p: -p.area)
mainland = parts[0]
# name each Natural Earth island shape after the biggest Wikidata island inside it
part_name = {}
for pi, p in enumerate(parts[1:], 1):
    pb = p.buffer(0.01)
    inside = [i for i in isl if pb.contains(Point(i['lon'], i['lat']))]
    if not inside: continue
    best = max(inside, key=lambda i: (i['area'] or 0, i['pop'] or 0))
    part_name[pi] = best['name']; best['shape'] = pi
# hex -> island (by largest overlap with a named island shape)
ptree = STRtree(parts)
for i in GR:
    best = None; ba = 0
    for k in ptree.query(hp[i]):
        if k == 0 or k not in part_name: continue
        a = hp[i].intersection(parts[k]).area
        if a > ba: ba = a; best = k
    ma = hp[i].intersection(mainland).area
    cells[i]['isl'] = part_name[best] if best is not None and ba > ma else None
# keep islands that have a tile, area or population
islands = []
for it in isl:
    h, d = nearest_gr(it['lat'], it['lon'])
    if d > 30: continue
    if not (it['area'] or it['pop'] or 'shape' in it): continue
    it['hex'] = h; it['ontile'] = d <= 9; it['tiles'] = sum(1 for i in GR if cells[i].get('isl') == it['name']) if 'shape' in it else 0
    it.pop('shape', None)
    islands.append(it)
islands.sort(key=lambda i: -(i['area'] or 0))
print('islands kept', len(islands), 'named island tiles', sum(1 for i in GR if cells[i].get('isl')))

# --- towns and villages
KEEP = {'Q486972', 'Q3957', 'Q532', 'Q515', 'Q188509'}
cityn = {_norm(c['name']) for c in cities}
towns = []; tseen = set()
for p in json.load(open(D + 'wd_places.json')):
    if not KEEP & set(p['t']) or 'Q23442' in p['t']: continue
    if any(w in p['en'] for w in ('Municipal', 'Municipality', 'Regional', 'Region', 'Prefecture')): continue
    n = _norm(p['en'])
    if n in cityn or n in tseen: continue
    if any(abs(c['lat'] - p['lat']) < 0.02 and abs(c['lon'] - p['lon']) < 0.025 for c in cities): continue
    h, d = nearest_gr(p['lat'], p['lon'])
    if d > 9: continue
    tseen.add(n)
    towns.append(dict(name=p['en'], el=p['el'], lat=p['lat'], lon=p['lon'], pop=p['pop'], hex=h))
towns.sort(key=lambda t: -t['pop'])
print('towns kept', len(towns), towns[:5])
