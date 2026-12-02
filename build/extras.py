# Extra layers: transport lines, sites, faith, health, ancient names, Natura 2000, power plants (GPPD),
# earthquakes (EMSC), climate (Open-Meteo ERA5), Eurostat demography/labour/tourism, Blue Flag, PDO/PGI.
# Runs inside build_data.py (needs cells, GR, nearest_gr, proj, regions, munis, cities, towns, D, json, math).
import csv, unicodedata, difflib, re

def _n(x): return ''.join(ch for ch in unicodedata.normalize('NFD', (x or '').lower()) if unicodedata.category(ch) != 'Mn')

def near_land(lat, lon, km):
    h, d = nearest_gr(lat, lon)
    return (h if d <= km else None), d

# ---------- transport lines
def ne_lines(fn, kind_of):
    out = []
    for f in json.load(open(D + fn))['features']:
        g = f['geometry']
        if not g: continue
        k = kind_of(f['properties'])
        if not k: continue
        parts = g['coordinates'] if g['type'].startswith('Multi') else [g['coordinates']]
        for part in parts:
            pts = [(round(x, 3), round(y, 3)) for x, y in part if 19 <= x <= 30 and 34.5 <= y <= 42.2]
            if len(pts) > 1: out.append([k, pts])
    return out
def road_kind(p):
    if p.get('featurecla') == 'Ferry': return 'ferry'
    return 'hwy' if p.get('type') == 'Major Highway' else 'road'
roads = ne_lines('ne_10m_roads.geojson', road_kind)
rails = ne_lines('ne_10m_railroads.geojson', lambda p: 'rail')
lines_out = []
for k, pts in roads + rails:
    if k == 'ferry':
        da = nearest_gr(pts[0][1], pts[0][0])[1]; db = nearest_gr(pts[-1][1], pts[-1][0])[1]
        if da <= 30 and db <= 30: lines_out.append([k, pts])
        elif min(da, db) <= 12:
            for _, seg in clipnear([[k, pts]], 35): lines_out.append([k, seg])
    else:
        for _, seg in clipnear([[k, pts]], 6): lines_out.append([k, seg])
print('transport lines', len(lines_out), {k: sum(1 for l in lines_out if l[0] == k) for k in ('hwy', 'road', 'rail', 'ferry')})

# ---------- Wikidata points
def wd_points(fn, rules):
    out = []
    for o in json.load(open(D + fn)):
        for t, kind, minsl in rules:
            if t in o['t'] and o['sl'] >= minsl:
                h, d = near_land(o['lat'], o['lon'], 6)
                if h is None: break
                out.append(dict(kind=kind, name=o['en'], el=o['el'], lat=round(o['lat'], 4), lon=round(o['lon'], 4), sl=o['sl']))
                break
    return out
xp = wd_points('wd_sites.json', [('Q839954', 'site', 8), ('Q23413', 'castle', 5), ('Q33506', 'museum', 8)])
xp += wd_points('wd_faith.json', [('Q44613', 'monastery', 5), ('Q2977', 'cathedral', 1), ('Q16917', 'hospital', 0)])
# drop sites that duplicate a UNESCO wonder name
wn = {_n(p['name']) for p in pois if p['kind'] == 'wonder'}
xp = [p for p in xp if not any(_n(p['name']) in w or w in _n(p['name']) for w in wn)]
# Natura 2000
for o in json.load(open(D + 'wd_natura.json')):
    h, d = near_land(o['lat'], o['lon'], 6)
    if h is None or not o['en']: continue
    xp.append(dict(kind='natura', name=o['en'], el=o['el'], lat=round(o['lat'], 4), lon=round(o['lon'], 4), area=round((o['area'] or 0) / 100, 1), code=o['nid']))
# Power plants (WRI Global Power Plant Database)
for r in csv.DictReader(open(D + 'gppd.csv')):
    if r['country'] != 'GRC': continue
    lat, lon = float(r['latitude']), float(r['longitude'])
    if near_land(lat, lon, 8)[0] is None: continue
    xp.append(dict(kind='plant', name=r['name'], lat=round(lat, 4), lon=round(lon, 4), sub=r['primary_fuel'], mw=round(float(r['capacity_mw']))))
print('extra points', {k: sum(1 for p in xp if p['kind'] == k) for k in sorted({p['kind'] for p in xp})})

# ---------- ancient names (polis on Wikidata within 4 km of a city or town)
poleis = []
for o in json.load(open(D + 'wd_polis.json')):
    if not (19 < o['lon'] < 30 and 34.5 < o['lat'] < 42.2): continue
    if near_land(o['lat'], o['lon'], 5)[0] is None: continue
    poleis.append(o)
def kmd(a, b):
    x1, y1 = proj(a['lon'], a['lat']); x2, y2 = proj(b['lon'], b['lat']); return math.hypot(x1 - x2, y1 - y2)
def _pn(o): return _n(o['en']).replace('ancient ', '').replace('classical ', '').replace(' island', '').strip()
modern = {_n(x['name']) for x in cities + towns} | {_n(x['name']) for x in islands}
claim = {}
blocked = set()
for o in poleis:
    pn = _pn(o)
    if pn not in modern: continue
    for ct in cities + towns:
        if _n(ct['name']) == pn and kmd(o, ct) < 10: blocked.add(id(ct))
for o in poleis:
    pn = _pn(o)
    if pn in modern: continue          # the modern place already carries the old name
    best = None; bd = 3.0
    for ct in cities + towns:
        if abs(o['lat'] - ct['lat']) > 0.04 or abs(o['lon'] - ct['lon']) > 0.05: continue
        d = kmd(o, ct)
        if d < bd and id(ct) not in blocked: bd = d; best = ct
    if best is not None and (id(best) not in claim or claim[id(best)][0] > bd): claim[id(best)] = (bd, o, best)
for bd, o, ct in claim.values():
    nm = re.sub(r' \(.*?\)| ancient city', '', o['en'].replace('Ancient ', '').replace(' Island', ''))
    if _n(nm) != _n(ct['name']): ct['ancient'] = nm
ruins = [dict(kind='polis', name=o['en'], lat=round(o['lat'], 4), lon=round(o['lon'], 4), sl=o['sl']) for o in poleis if o['sl'] >= 6]
xp += ruins
print('ancient names', sum(1 for c in cities + towns if c.get('ancient')), 'ruins', len(ruins))

# ---------- earthquakes (EMSC, M4+, 1998-2026) within 40 km of Greek land
quakes = []
for l in open(D + 'raw_quakes.txt').read().split('\n')[1:]:
    f = l.split('|')
    if len(f) < 13: continue
    try: lat, lon, dep, mag = float(f[2]), float(f[3]), float(f[4] or 0), float(f[10])
    except ValueError: continue
    if near_land(lat, lon, 40)[0] is None: continue
    quakes.append([round(lat, 3), round(lon, 3), round(mag, 1), int(f[1][:4]), round(dep)])
quakes.sort(key=lambda q: -q[2])
for i in GR: cells[i]['eq'] = 0; cells[i]['eqmax'] = 0
for q in quakes:
    qx, qy = proj(q[1], q[0])
    for i in GR:
        c = cells[i]
        if abs(c['x'] - qx) < 25 and abs(c['y'] - qy) < 25 and (c['x'] - qx) ** 2 + (c['y'] - qy) ** 2 < 625:
            c['eq'] += 1; c['eqmax'] = max(c['eqmax'], q[2])
print('quakes kept', len(quakes), 'strongest', quakes[:3])

# ---------- climate (Open-Meteo ERA5 2023-2024), IDW + lapse rate to each tile's elevation
clim = json.load(open(D + 'climate.json'))
for o in clim: o['x'], o['y'] = proj(o['lon'], o['lat'])
for i in GR:
    c = cells[i]; ws = []
    for o in clim:
        d2 = (c['x'] - o['x']) ** 2 + (c['y'] - o['y']) ** 2 + 1
        ws.append((1 / d2 ** 1.5, o))
    ws.sort(key=lambda t: -t[0]); ws = ws[:6]; W = sum(w for w, _ in ws)
    dz = lambda o: (o['elev'] - max(0, c['elev'])) * 0.0065
    c['clim'] = [round(sum(w * (o['t'] + dz(o)) for w, o in ws) / W, 1), round(sum(w * o['rain'] for w, o in ws) / W),
                 round(sum(w * (o['jan'] + dz(o)) for w, o in ws) / W, 1), round(sum(w * (o['jul'] + dz(o)) for w, o in ws) / W, 1)]

# ---------- Eurostat extra indicators
e2 = json.load(open(D + 'eurostat2.json'))
for nid, r in regions.items():
    r.update(e2['n3'][nid]); r.update({k: v for k, v in e2['n2'][nid[:4]].items()})
n2pop = {}
for r in regions.values(): n2pop[r['nuts2']] = n2pop.get(r['nuts2'], 0) + r['pop']
for r in regions.values(): r['npr'] = round(r['nights'] / n2pop[r['nuts2']], 1)

# ---------- Blue Flag beaches 2024 per municipality
bf = json.load(open(D + 'blueflag_2024.json')); unmatched = []
comp = []
for mi, m in enumerate(munis):
    m['bf'] = 0
    for part in m['el'].split(' / '): comp.append((_n(part), mi))
keys = [k for k, _ in comp]
for name, n in bf.items():
    k = _n(name); hit = [mi for kk, mi in comp if kk == k]
    if not hit:
        cm = difflib.get_close_matches(k, keys, 1, 0.8)
        hit = [mi for kk, mi in comp if cm and kk == cm[0]]
    if hit: munis[hit[0]]['bf'] += n
    else: unmatched.append(name)
print('blue flags matched', sum(m['bf'] for m in munis), 'unmatched', unmatched)

# ---------- PDO / PGI products (Ministry of Rural Development list, 2014)
PDO = [  # name, Greek, type, lat, lon, category
 ('Agios Mattheos Kerkyras olive oil', 'Άγιος Ματθαίος Κέρκυρας', 'PGI', 39.49, 19.88, 'olive'), ('Apokoronas Chanion olive oil', 'Αποκορώνας Χανίων', 'PDO', 35.42, 24.15, 'olive'),
 ('Archanes Irakliou olive oil', 'Αρχάνες Ηρακλείου', 'PDO', 35.24, 25.16, 'olive'), ('Viannos Irakliou olive oil', 'Βιάννος Ηρακλείου', 'PDO', 35.05, 25.41, 'olive'),
 ('Vorios Mylopotamos olive oil', 'Βόρειος Μυλοπόταμος Ρεθύμνης', 'PDO', 35.37, 24.75, 'olive'), ('Trizinia olive oil', 'Τροιζηνία', 'PDO', 37.50, 23.35, 'olive'),
 ('Thrapsano olive oil', 'Θραψανό', 'PDO', 35.19, 25.28, 'olive'), ('Selino Kritis olive oil', 'Σέλινο Κρήτης', 'PDO', 35.25, 23.75, 'olive'),
 ('Zakynthos olive oil', 'Ζάκυνθος', 'PGI', 37.78, 20.85, 'olive'), ('Thassos olive oil', 'Θάσος', 'PGI', 40.68, 24.65, 'olive'),
 ('Kefalonia olive oil', 'Κεφαλονιά', 'PGI', 38.20, 20.55, 'olive'), ('Kolymvari Chanion olive oil', 'Κολυμβάρι Χανίων', 'PDO', 35.54, 23.78, 'olive'),
 ('Kranidi Argolidas olive oil', 'Κρανίδι Αργολίδας', 'PDO', 37.38, 23.16, 'olive'), ('Krokees Lakonias olive oil', 'Κροκεές Λακωνίας', 'PDO', 36.89, 22.55, 'olive'),
 ('Olympia olive oil', 'Ολυμπία', 'PGI', 37.64, 21.63, 'olive'), ('Chania Kritis olive oil', 'Χανιά Κρήτης', 'PGI', 35.45, 24.0, 'olive'),
 ('Lakonia olive oil', 'Λακωνία', 'PGI', 36.85, 22.65, 'olive'), ('Lesvos / Mytilini olive oil', 'Λέσβος', 'PGI', 39.2, 26.3, 'olive'),
 ('Lygourio Asklipiiou olive oil', 'Λυγουριό Ασκληπιείου', 'PDO', 37.61, 23.03, 'olive'), ('Peza Irakliou olive oil', 'Πεζά Ηρακλείου', 'PDO', 35.26, 25.21, 'olive'),
 ('Petrina Lakonias olive oil', 'Πέτρινα Λακωνίας', 'PDO', 36.88, 22.45, 'olive'), ('Preveza olive oil', 'Πρέβεζα', 'PGI', 39.0, 20.8, 'olive'),
 ('Finiki Lakonias olive oil', 'Φοινίκι Λακωνίας', 'PDO', 36.52, 22.95, 'olive'), ('Rodos olive oil', 'Ρόδος', 'PGI', 36.25, 27.95, 'olive'),
 ('Samos olive oil', 'Σάμος', 'PGI', 37.72, 26.8, 'olive'), ('Kalamata olive oil', 'Καλαμάτα', 'PDO', 37.05, 22.08, 'olive'),
 ('Sitia Lasithiou olive oil', 'Σητεία Λασιθίου', 'PDO', 35.15, 26.05, 'olive'), ('Agoureleo Chalkidikis', 'Αγουρέλαιο Χαλκιδικής', 'PDO', 40.3, 23.4, 'olive'),
 ('Messara olive oil', 'Μεσσαρά', 'PDO', 35.05, 24.85, 'olive'),
 ('Kalamata olives', 'Ελιά Καλαμάτας', 'PDO', 37.03, 22.0, 'olive'), ('Throumpa Ampadias olives', 'Θρούμπα Αμπαδιάς Ρεθύμνης', 'PDO', 35.2, 24.6, 'olive'),
 ('Throumpa Thassou olives', 'Θρούμπα Θάσου', 'PDO', 40.66, 24.6, 'olive'), ('Throumpa Chiou olives', 'Θρούμπα Χίου', 'PDO', 38.35, 26.05, 'olive'),
 ('Konservolia Amfissis olives', 'Κονσερβολιά Αμφίσσης', 'PDO', 38.52, 22.40, 'olive'), ('Konservolia Artas olives', 'Κονσερβολιά Άρτας', 'PGI', 39.16, 20.98, 'olive'),
 ('Konservolia Atalantis olives', 'Κονσερβολιά Αταλάντης', 'PDO', 38.65, 23.0, 'olive'), ('Konservolia Piliou Volou olives', 'Κονσερβολιά Πηλίου Βόλου', 'PDO', 39.35, 23.05, 'olive'),
 ('Konservolia Rovion olives', 'Κονσερβολιά Ροβιών', 'PDO', 38.78, 23.18, 'olive'), ('Konservolia Stylidas olives', 'Κονσερβολιά Στυλίδας', 'PDO', 38.91, 22.62, 'olive'),
 ('Green olives of Chalkidiki', 'Πράσινες Ελιές Χαλκιδικής', 'PDO', 40.35, 23.3, 'olive'),
 ('Anevato cheese', 'Ανεβατό', 'PDO', 40.08, 21.43, 'cheese'), ('Graviera Agrafon', 'Γραβιέρα Αγράφων', 'PDO', 39.08, 21.6, 'cheese'),
 ('Graviera Kritis', 'Γραβιέρα Κρήτης', 'PDO', 35.25, 24.9, 'cheese'), ('Graviera Naxou', 'Γραβιέρα Νάξου', 'PDO', 37.08, 25.45, 'cheese'),
 ('Kalathaki Limnou', 'Καλαθάκι Λήμνου', 'PDO', 39.88, 25.2, 'cheese'), ('Katiki Domokou', 'Κατίκι Δομοκού', 'PDO', 39.13, 22.3, 'cheese'),
 ('Kopanisti', 'Κοπανιστή', 'PDO', 37.45, 25.33, 'cheese'), ('Ladotyri Mytilinis', 'Λαδοτύρι Μυτιλήνης', 'PDO', 39.1, 26.5, 'cheese'),
 ('Metsovone', 'Μετσοβόνε', 'PDO', 39.77, 21.18, 'cheese'), ('Xygalo Siteias', 'Ξύγαλο Σητείας', 'PDO', 35.2, 26.1, 'cheese'),
 ('Xynomyzithra Kritis', 'Ξυνομυζήθρα Κρήτης', 'PDO', 35.3, 24.6, 'cheese'), ('Pichtogalo Chanion', 'Πηχτόγαλο Χανίων', 'PDO', 35.45, 23.95, 'cheese'),
 ('San Michali', 'Σαν Μιχάλη', 'PDO', 37.45, 24.92, 'cheese'), ('Sfela', 'Σφέλα', 'PDO', 37.0, 22.2, 'cheese'),
 ('Formaella Arachovas Parnassou', 'Φορμαέλλα Αράχωβας', 'PDO', 38.48, 22.58, 'cheese'),
 ('Pieria kiwis', 'Ακτινίδιο Πιερίας', 'PGI', 40.25, 22.5, 'fruit'), ('Sperchios kiwis', 'Ακτινίδιο Σπερχειού', 'PDO', 38.88, 22.35, 'fruit'),
 ('Rodochori crunchy cherries', 'Κεράσια τραγανά Ροδοχωρίου', 'PDO', 40.62, 22.12, 'fruit'), ('Naoussa peaches', 'Ροδάκινα Νάουσας', 'PDO', 40.63, 22.07, 'fruit'),
 ('Corfu kumquat', 'Κουμ Κουάτ Κέρκυρας', 'PGI', 39.62, 19.9, 'fruit'), ('Zagora Piliou apples', 'Μήλα Ζαγοράς Πηλίου', 'PDO', 39.45, 23.1, 'fruit'),
 ('Pilafa Tripoleos apples', 'Μήλα Ντελίσιους Πιλαφά Τριπόλεως', 'PDO', 37.52, 22.4, 'fruit'), ('Kastoria apples', 'Μήλο Καστοριάς', 'PGI', 40.52, 21.27, 'fruit'),
 ('Maleme oranges', 'Πορτοκάλια Μάλεμε Χανίων', 'PDO', 35.52, 23.83, 'fruit'), ('Firiki Piliou apples', 'Φιρίκι Πηλίου', 'PDO', 39.38, 23.05, 'fruit'),
 ('Chios mandarin', 'Μανταρίνι Χίου', 'PGI', 38.35, 26.12, 'fruit'),
 ('Kato Nevrokopi potatoes', 'Πατάτα Κάτω Νευροκοπίου', 'PGI', 41.34, 23.86, 'veg'), ('Naxos potatoes', 'Πατάτα Νάξου', 'PGI', 37.05, 25.45, 'veg'),
 ('Tsakoniki aubergine of Leonidio', 'Τσακώνικη μελιτζάνα Λεωνιδίου', 'PDO', 37.17, 22.86, 'veg'), ('Santorini cherry tomato', 'Τοματάκι Σαντορίνης', 'PDO', 36.4, 25.45, 'veg'),
 ('Prespa giant beans', 'Φασόλια Γίγαντες Πρεσπών', 'PGI', 40.75, 21.1, 'veg'), ('Kastoria giant beans', 'Φασόλια Γίγαντες Καστοριάς', 'PGI', 40.52, 21.3, 'veg'),
 ('Kato Nevrokopi beans', 'Φασόλια Κάτω Νευροκοπίου', 'PGI', 41.34, 23.86, 'veg'), ('Santorini fava', 'Φάβα Σαντορίνης', 'PDO', 36.4, 25.43, 'veg'),
 ('Feneos vanilla beans', 'Φασόλια Βανίλιες Φενεού', 'PGI', 37.92, 22.33, 'veg'),
 ('Fthiotida pistachios', 'Κελυφωτό φυστίκι Φθιώτιδας', 'PDO', 38.9, 22.5, 'nuts'), ('Vostitsa currants', 'Κορινθιακή Σταφίδα Βοστίτσα', 'PDO', 38.25, 22.08, 'nuts'),
 ('Zakynthos currants', 'Σταφίδα Ζακύνθου', 'PDO', 37.78, 20.88, 'nuts'), ('Ilia currants', 'Σταφίδα Ηλείας', 'PGI', 37.75, 21.4, 'nuts'),
 ('Vravrona figs', 'Σύκα Βραυρώνας', 'PGI', 37.9, 23.97, 'nuts'), ('Kymi dried figs', 'Ξερά σύκα Κύμης', 'PDO', 38.63, 24.1, 'nuts'),
 ('Aegina pistachios', 'Φυστίκι Αίγινας', 'PDO', 37.74, 23.47, 'nuts'), ('Megara pistachios', 'Φυστίκι Μεγάρων', 'PDO', 38.0, 23.35, 'nuts'),
 ('Kozani saffron (Krokos)', 'Κρόκος Κοζάνης', 'PDO', 40.25, 21.8, 'saffron'), ('Chios mastic', 'Μαστίχα Χίου', 'PDO', 38.25, 26.0, 'mastic'),
 ('Chios mastic oil', 'Μαστιχέλαιο Χίου', 'PDO', 38.23, 26.02, 'mastic'), ('Cretan rusk (paximadi)', 'Κρητικό παξιμάδι', 'PGI', 35.25, 24.95, 'bread'),
 ('Messolonghi avgotaracho', 'Αυγοτάραχο Μεσολογγίου', 'PDO', 38.37, 21.43, 'fish'), ('Mainalo fir honey (Vanilia)', 'Μέλι Ελάτης Μαινάλου Βανίλια', 'PDO', 37.6, 22.25, 'honey'),
 ('Elassona lamb', 'Αρνάκι Ελασσόνας', 'PDO', 39.9, 22.2, 'cattle'), ('Elassona kid', 'Κατσικάκι Ελασσόνας', 'PDO', 39.88, 22.17, 'cattle'),
]
NATIONAL_PDO = ['Feta (Φέτα)', 'Kasseri (Κασέρι)', 'Kefalograviera (Κεφαλογραβιέρα)', 'Manouri (Μανούρι)', 'Galotyri (Γαλοτύρι)', 'Batzos (Μπάτζος)', 'Chios gum (Τσίχλα Χίου)']
for n, el, t, la, lo, cat in PDO:
    xp.append(dict(kind='pdo', name=n, el=el, lat=la, lon=lo, sub=cat, pdo=t))
print('pdo placed', len(PDO))

# ---------- yields from the new points (Civ culture / faith / production / food)
for p in xp:
    h, _ = nearest_gr(p['lat'], p['lon']); y = cells[h]['yl']
    k = p['kind']
    if k == 'site': y[4] += 2 if p.get('sl', 0) >= 20 else 1
    elif k in ('castle', 'museum'): y[4] += 1
    elif k == 'monastery': y[5] += 2
    elif k == 'cathedral': y[5] += 1
    elif k == 'plant' and p['sub'] in ('Wind', 'Solar', 'Hydro'): y[1] += 1
    elif k == 'pdo': y[0] += 1
print('culture total', sum(cells[i]['yl'][4] for i in GR), 'faith total', sum(cells[i]['yl'][5] for i in GR))
