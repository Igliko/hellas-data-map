import json, math, sys
sys.path.insert(0, __import__('os').path.dirname(__import__('os').path.abspath(__file__)))
from poi import *
from shapely.geometry import shape, Point
import os as _os
B = _os.path.dirname(_os.path.abspath(__file__)) + '/'
D = _os.path.join(B, '..', 'data') + '/'
G = json.load(open(D + 'grid.json'))
cells = G['cells']
LAT0 = 38.5; KX = 111.32 * math.cos(math.radians(LAT0)); KY = 110.57
def proj(lon, lat): return ((lon - 24) * KX, (lat - LAT0) * KY)
idx = {(c['r'], c['c']): i for i, c in enumerate(cells)}
for c in cells:
    c['x'], c['y'] = proj(c['lon'], c['lat'])

def neighbors(r, c):
    if r % 2:  # odd rows shifted right
        d = [(0, -1), (0, 1), (-1, 0), (-1, 1), (1, 0), (1, 1)]
    else:
        d = [(0, -1), (0, 1), (-1, -1), (-1, 0), (1, -1), (1, 0)]
    for dr, dc in d:
        j = idx.get((r + dr, c + dc))
        if j is not None: yield j

GR = [i for i, c in enumerate(cells) if c['own'] == 'GRC']
def nearest_gr(lat, lon):
    x, y = proj(lon, lat); best = None; bd = 1e18
    for i in GR:
        c = cells[i]; d = (c['x'] - x) ** 2 + (c['y'] - y) ** 2
        if d < bd: bd = d; best = i
    return best, math.sqrt(bd)

# terrain
for i in GR:
    c = cells[i]; e = max(c['elev'], 0)
    nb = [cells[j] for j in neighbors(c['r'], c['c'])]
    c['coast'] = any(n['own'] != 'GRC' and n['own'] is None for n in nb)
    if e < 250: t = 'plains'
    elif e < 700: t = 'hills'
    elif e < 1300: t = 'highlands'
    elif e < 1900: t = 'mountains'
    else: t = 'peaks'
    c['t'] = t

# NUTS3 data
es = json.load(open(D + 'eurostat.json'))
emp_raw = json.load(open(D + 'emp_raw.json'))
ids = sorted(es)
NACE = ['TOTAL', 'A', 'B-E', 'F', 'G-I', 'J', 'K', 'L', 'M_N', 'O-Q', 'R-U']
nuts_names = {f['properties']['id']: f['properties']['na'] for f in json.load(open(D + 'nuts3.json'))['features'] if f['properties']['id'].startswith('EL')}
nuts2 = {f['properties']['id']: f['properties']['na'] for f in json.load(open(D + 'nuts2.json'))['features'] if f['properties']['id'].startswith('EL')}
regions = {}
for gi, nid in enumerate(ids):
    emp = {k: emp_raw.get(str(ni * 52 + gi), 0) for ni, k in enumerate(NACE)}
    regions[nid] = dict(id=nid, name=nuts_names[nid].replace('  ', ' '), nuts2=nid[:4], nuts2name=nuts2.get(nid[:4], ''),
                        pop=es[nid]['pop'] * 1000, gdp=es[nid]['gdp'], emp=emp)
natemp = {k: sum(r['emp'][k] for r in regions.values()) for k in NACE}
for r in regions.values():
    r['gdppc'] = r['gdp'] * 1e6 / r['pop']
    r['share'] = {k: r['emp'][k] / r['emp']['TOTAL'] for k in NACE[1:]}
    r['lq'] = {k: r['share'][k] / (natemp[k] / natemp['TOTAL']) for k in NACE[1:]}
    r['hexes'] = 0

# cities: 2021 census (Wikipedia list of cities in Greece) + Natural Earth + regional capitals
import unicodedata
def norm(x): return ''.join(ch for ch in unicodedata.normalize('NFD', x.lower()) if unicodedata.category(ch) != 'Mn').replace('-', ' ')
wiki = json.load(open(D + 'wiki_cities.json'))
cities = []
for w in wiki:
    cities.append(dict(name=w['name'], lat=w['lat'], lon=w['lon'], pop=w['p21'], p11=w['p11'], p01=w['p01'], p91=w['p91'],
                       rank=w['rank'], src='census', capital=w['name'] == 'Athens'))
have = {norm(c['name']) for c in cities}
ALT = {'patra': 'patras', 'iraklio': 'heraklion', 'ioanina': 'ioannina', 'hania': 'chania', 'rodos': 'rhodes', 'seres': 'serres',
       'komatini': 'komotini', 'kerkira': 'corfu', 'mitilini': 'mytilene', 'hios': 'chios', 'pirgos': 'pyrgos', 'sparti': 'sparta',
       'elefsina': 'eleusis', 'messolonghi': 'missolonghi', 'aigio': 'aigio', 'chalkida': 'chalcis'}
metro = {}
ne = [f for f in json.load(open(D + 'ne_10m_populated_places.geojson'))['features'] if f['properties']['ADM0_A3'] == 'GRC']
for f in ne:
    p = f['properties']; lon, lat = f['geometry']['coordinates']; n = norm(p['NAME']); n = ALT.get(n, n)
    metro[n] = p['POP_MAX']
    if n not in have:
        cities.append(dict(name=p['NAME'], lat=lat, lon=lon, pop=p['POP_MAX'], src='ne', capital=False)); have.add(n)
EXTRA = [('Kozani', 40.30, 21.79), ('Grevena', 40.08, 21.43), ('Kastoria', 40.52, 21.27), ('Florina', 40.78, 21.41),
         ('Edessa', 40.80, 22.05), ('Kilkis', 40.99, 22.87), ('Drama', 41.15, 24.15), ('Trikala', 39.555, 21.77),
         ('Karditsa', 39.365, 21.92), ('Arta', 39.16, 20.985), ('Igoumenitsa', 39.505, 20.265), ('Preveza', 38.96, 20.75),
         ('Zakynthos', 37.785, 20.90), ('Lefkada', 38.83, 20.705), ('Karpenisi', 38.915, 21.795), ('Amfissa', 38.53, 22.38),
         ('Livadeia', 38.435, 22.875), ('Nafplio', 37.57, 22.80), ('Rethymno', 35.365, 24.475), ('Agios Nikolaos', 35.19, 25.715),
         ('Samos', 37.755, 26.975), ('Myrina', 39.875, 25.06), ('Fira', 36.415, 25.43), ('Naxos', 37.105, 25.375), ('Aigio', 38.25, 22.08)]
for n, lat, lon in EXTRA:
    k = ALT.get(norm(n), norm(n))
    if k not in have:
        cities.append(dict(name=n, lat=lat, lon=lon, pop=None, src='capital', capital=False)); have.add(k)
for ct in cities:
    m = metro.get(norm(ct['name']))
    if m and ct['pop'] and m > ct['pop'] * 1.3: ct['metro'] = m
DISPLAY = {'Patra': 'Patras', 'Iraklio': 'Heraklion', 'Hania': 'Chania', 'Rodos': 'Rhodes', 'Seres': 'Serres', 'Komatini': 'Komotini',
           'Kerkira': 'Corfu', 'Mitilini': 'Mytilene', 'Hios': 'Chios', 'Pirgos': 'Pyrgos', 'Sparti': 'Sparta'}
nuts_shapes = [(f['properties']['id'], shape(f['geometry'])) for f in json.load(open(D + 'nuts3.json'))['features'] if f['properties']['id'].startswith('EL')]
def nuts_of(lat, lon):
    pt = Point(lon, lat); best = None; bd = 1e9
    for nid, g in nuts_shapes:
        d = g.distance(pt)
        if d < bd: bd = d; best = nid
    return best
for ct in cities:
    ct['name'] = DISPLAY.get(ct['name'], ct['name'])
    ct['nuts'] = nuts_of(ct['lat'], ct['lon'])
    ct['hex'], _ = nearest_gr(ct['lat'], ct['lon'])
    ct['elev'] = int(cells[ct['hex']]['elev'])
    ax, ay = proj(23.7275, 37.9838); cx, cy = proj(ct['lon'], ct['lat'])
    ct['dAth'] = round(math.hypot(cx - ax, cy - ay))
print('cities', len(cities), 'census', sum(1 for c in cities if c['src'] == 'census'))

# population per hex from the 2021 census by municipality (area-weighted), GDP by population share
exec(open(B + 'muni.py').read())
from shapely.geometry import Polygon
from shapely.strtree import STRtree
def hexpoly(c):
    pts = []
    for k in range(6):
        a = math.radians(60 * k - 30); x = c['x'] + G['S'] * math.cos(a); y = c['y'] + G['S'] * math.sin(a)
        pts.append((x / KX + 24, y / KY + LAT0))
    return Polygon(pts)
hp = {i: hexpoly(cells[i]) for i in GR}
tree = STRtree([hp[i] for i in GR]); order = list(GR)
for i in GR: cells[i]['pop'] = 0.0; cells[i]['mov'] = {}
for mi, m in enumerate(munis):
    hits = []
    for k in tree.query(m['geom']):
        i = order[k]; a = hp[i].intersection(m['geom']).area
        if a > 0: hits.append((i, a))
    if not hits:
        c0 = m['geom'].representative_point(); i, _ = nearest_gr(c0.y, c0.x); hits = [(i, 1)]
    T = sum(a for _, a in hits)
    for i, a in hits:
        cells[i]['pop'] += m['pop'] * a / T; cells[i]['mov'][mi] = cells[i]['mov'].get(mi, 0) + a
    m['hexes'] = len(hits)
for i in GR:
    c = cells[i]; mv = c['mov']
    if mv: c['muni'] = max(mv, key=mv.get)
    else:
        best = min(range(len(munis)), key=lambda mi: munis[mi]['geom'].distance(hp[i])); c['muni'] = best
tot = {}
for i in GR: tot[cells[i]['nuts']] = tot.get(cells[i]['nuts'], 0) + cells[i]['pop']
for i in GR:
    c = cells[i]; r = regions[c['nuts']]; r['hexes'] += 1
    c['gdp'] = round(r['gdp'] * c['pop'] / tot[c['nuts']], 2) if tot[c['nuts']] else 0
    c['pop'] = round(c['pop'])
# land cover per hex (Esri Sentinel-2 10 m land cover, sampled along each hex row)
LC = json.load(open(D + 'landcover.json'))
LCK = ['trees', 'crops', 'rangeland', 'built', 'bare']
for i, lc in zip(GR, LC):
    t = sum(lc.get(k, 0) for k in LCK) + lc.get('snow', 0) + lc.get('flooded', 0)
    c = cells[i]
    c['lc'] = [round(lc.get(k, 0) / t, 2) for k in LCK] if t else [0, 0, 1, 0, 0]
    c['lcn'] = t
exec(open(B + 'places.py').read())
for mi, m in enumerate(munis):
    hs = [i for i in GR if cells[i]['muni'] == mi]
    m['tiles'] = len(hs)
    if not hs:
        _c = m['geom'].representative_point(); hs = [nearest_gr(_c.y, _c.x)[0]]
    m['lc'] = [round(sum(cells[i]['lc'][k] for i in hs) / len(hs), 2) for k in range(5)]

def near(lat, lon, km):
    x, y = proj(lon, lat); out = []
    for i in GR:
        c = cells[i]
        if (c['x'] - x) ** 2 + (c['y'] - y) ** 2 <= km * km: out.append(i)
    return out

def place(lst, kind, fields):
    out = []
    for item in lst:
        d = dict(zip(fields, item)); d['kind'] = kind
        d['hex'], dist = nearest_gr(d['lat'], d['lon']); out.append(d)
    return out
pois = []
pois += place(WONDERS, 'wonder', ['name', 'lat', 'lon', 'year', 'note'])
pois += place(NATURAL, 'natural', ['name', 'lat', 'lon', 'sub', 'value'])
pois += place(UNIV, 'univ', ['name', 'lat', 'lon'])
pois += place(ENERGY, 'energy', ['name', 'lat', 'lon', 'sub'])
pois += place(MINES, 'mine', ['name', 'lat', 'lon', 'sub'])
pois += place(PORTS, 'port', ['name', 'lat', 'lon'])
pois += place(AIRPORTS, 'airport', ['name', 'iata', 'lat', 'lon'])
pois += place(RESOURCES, 'resource', ['name', 'lat', 'lon', 'sub'])
pois += place(DISASTERS, 'disaster', ['name', 'lat', 'lon', 'year', 'sub', 'note'])

# yields per hex (Civ language)
hexpoi = {}
for p in pois: hexpoi.setdefault(p['hex'], []).append(p)
for i in GR:
    c = cells[i]; r = regions[c['nuts']]; ps = hexpoi.get(i, [])
    food = {'plains': 3, 'hills': 2, 'highlands': 1, 'mountains': 0, 'peaks': 0}[c['t']] + (1 if c['coast'] else 0)
    food = round(food * min(1.6, 0.6 + 0.4 * r['lq']['A']) * (0.6 + 1.2 * c['lc'][1]))
    prod = {'plains': 1, 'hills': 2, 'highlands': 2, 'mountains': 1, 'peaks': 0}[c['t']]
    prod = round(prod * min(1.8, 0.5 + 0.5 * r['lq']['B-E'])) + round(2 * c['lc'][0]) + sum(2 for p in ps if p['kind'] in ('energy', 'mine'))
    gold = round(math.log10(1 + c['gdp'] * 10) * 2) + sum(1 for p in ps if p['kind'] in ('port', 'airport'))
    sci = sum(3 for p in ps if p['kind'] == 'univ')
    cul = sum(4 for p in ps if p['kind'] == 'wonder') + sum(1 for p in ps if p['kind'] == 'natural')
    faith = sum(2 for p in ps if p['kind'] == 'wonder' and any(k in p['name'] for k in ('Meteora', 'Athos', 'Patmos', 'Daphni', 'Mystras', 'Delos', 'Delphi', 'Christian')))
    c['yl'] = [food, prod, gold, sci, cul, faith]

# cities: districts from location quotients + citizens
DIST = {'A': 'Farmland', 'B-E': 'Industrial Zone', 'F': 'Builders Yard', 'G-I': 'Harbor & Market',
        'J': 'Tech Campus', 'K': 'Bank', 'L': 'Real Estate', 'M_N': 'Commercial Hub', 'O-Q': 'Government Plaza', 'R-U': 'Theater Square'}
for ct in cities:
    r = regions[ct['nuts']]
    ds = sorted([(r['lq'][k], k) for k in DIST if r['lq'][k] >= 1.15], reverse=True)[:4]
    ct['districts'] = [[DIST[k], round(l, 2)] for l, k in ds]
    near_h = set(near(ct['lat'], ct['lon'], 25))
    ct['nearby'] = sorted(set(p['name'] for p in pois if p['hex'] in near_h and p['kind'] in ('wonder', 'univ', 'port', 'airport', 'energy', 'mine', 'natural')))[:14]
    ct['region'] = r['name']
    _pt = Point(ct['lon'], ct['lat']); _k = norm(ct['name'])[:5]
    _nm = [mi for mi in range(len(munis)) if norm(munis[mi]['name']).startswith(_k) and munis[mi]['geom'].distance(_pt) < 0.15]
    ct['muni'] = _nm[0] if _nm else min(range(len(munis)), key=lambda mi: munis[mi]['geom'].distance(_pt))
    cx, cy = proj(ct['lon'], ct['lat'])
    for kind in ('airport', 'port', 'univ', 'wonder'):
        best = min((p for p in pois if p['kind'] == kind), key=lambda p: (proj(p['lon'], p['lat'])[0] - cx) ** 2 + (proj(p['lon'], p['lat'])[1] - cy) ** 2)
        bx, by = proj(best['lon'], best['lat'])
        ct['n_' + kind] = [best['name'] + (' (' + best['iata'] + ')' if kind == 'airport' else ''), round(math.hypot(bx - cx, by - cy))]

# compact output
out_cells = []
for c in cells:
    if c['own'] == 'GRC':
        out_cells.append([c['r'], c['c'], 'G', int(c['elev']), c['t'][:2], c['nuts'], c['pop'], c['gdp'], c['yl'], 1 if c['coast'] else 0, c['lc'], c['muni'], c.get('isl')])
    elif c['own']:
        pass
# rivers & lakes (Natural Earth) clipped to bbox, projected later in JS
def lines(fn, keep):
    feats = json.load(open(D + fn))['features']; out = []
    for f in feats:
        g = f['geometry']
        if not g: continue
        parts = g['coordinates'] if g['type'].startswith('Multi') else [g['coordinates']]
        for part in parts:
            if g['type'].endswith('Polygon'): part = part[0]
            pts = [(round(x, 3), round(y, 3)) for x, y in part if 19 <= x <= 30 and 34.5 <= y <= 42.2]
            if len(pts) > 1 and keep(f['properties']): out.append([f['properties'].get('name') or '', pts])
    return out
def clipnear(ls, km):
    import math as _m
    keys = {}
    for i in GR:
        c = cells[i]; keys.setdefault((int(c['x'] // 20), int(c['y'] // 20)), []).append((c['x'], c['y']))
    def ok(lo, la):
        x, y = proj(lo, la)
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                for (px, py) in keys.get((int(x // 20) + dx, int(y // 20) + dy), []):
                    if (px - x) ** 2 + (py - y) ** 2 < km * km: return True
        return False
    out = []
    for name, pts in ls:
        seg = []
        for p in pts:
            if ok(*p): seg.append(p)
            else:
                if len(seg) > 1: out.append([name, seg])
                seg = []
        if len(seg) > 1: out.append([name, seg])
    return out
rivers = lines('ne_10m_rivers_lake_centerlines.geojson', lambda p: True) + lines('ne_10m_rivers_europe.geojson', lambda p: True)
lakes = lines('ne_10m_lakes.geojson', lambda p: True)
rivers = clipnear(rivers, 7)
lakes = [l for l in lakes if sum(1 for p in l[1] if True) and len(clipnear([l], 6)) and sum(len(x[1]) for x in clipnear([l], 6)) > len(l[1]) * 0.3]
exec(open(B + 'extras.py').read())
for k, i in enumerate(GR):
    c = cells[i]; out_cells[k] += [c['eq'], c['eqmax'], c['clim']]
for ct in cities + towns: ct.pop('hex', None) if False else None
data = dict(meta=dict(S=G['S'], cols=G['cols'], rows=G['rows'], x0=G['x0'], y0=G['y0'], lat0=LAT0),
            cells=out_cells, islands=[{k: (round(v, 4) if isinstance(v, float) else v) for k, v in i.items() if k != 'hex'} for i in islands], towns=[{k: (round(v, 4) if isinstance(v, float) else v) for k, v in t.items() if k != 'hex'} for t in towns], munis=[{k: v for k, v in m.items() if k != 'geom'} for m in munis], regions=regions, cities=cities, pois=pois, rivers=rivers, lakes=lakes, rules=RULES, lines=lines_out, xp=xp, quakes=quakes, pdo_nat=NATIONAL_PDO,
            nat=dict(emp=natemp, pop=sum(r['pop'] for r in regions.values()), gdp=sum(r['gdp'] for r in regions.values())))
for r in regions.values(): r['emp'] = {k: round(v, 2) for k, v in r['emp'].items()}
json.dump(data, open(D + 'data.json', 'w'), separators=(',', ':'))
print('cells', len(out_cells), 'cities', len(cities), 'pois', len(pois), 'rivers', len(rivers), 'lakes', len(lakes))
import os; print(os.path.getsize(D + 'data.json'))
# a few checks
for ct in cities[:5]: print(ct['name'], ct['nuts'], ct['districts'])
J = natemp['J'] / natemp['TOTAL']; print('national J share', J)
for nid in ('EL303', 'EL522', 'EL632'): print(nid, regions[nid]['share']['J'], regions[nid]['gdppc'])
