import json, math, sys
from shapely.geometry import shape, Point, Polygon
from shapely.strtree import STRtree
from shapely.ops import unary_union
import os as _os
B = _os.path.dirname(_os.path.abspath(__file__)) + '/'
D = _os.path.join(B, '..', 'data') + '/'
LAT0=38.5; KX=111.32*math.cos(math.radians(LAT0)); KY=110.57
def proj(lon,lat): return ((lon-24)*KX, (lat-LAT0)*KY)
def unproj(x,y): return (x/KX+24, y/KY+LAT0)
S=5.5; W=math.sqrt(3)*S; H=1.5*S
countries={f['properties']['ADM0_A3']:shape(f['geometry']) for f in json.load(open(D+'ne_10m_admin_0_countries.geojson'))['features'] if f['properties']['ADM0_A3'] in ('GRC','ALB','MKD','BGR','TUR','CYP')}
gr=countries['GRC']
nuts=[(f['properties']['id'],shape(f['geometry'])) for f in json.load(open(D+'nuts3.json'))['features'] if f['properties']['id'].startswith('EL')]
lon0,lat0,lon1,lat1=19.2,34.7,29.9,41.9
x0,y0=proj(lon0,lat0); x1,y1=proj(lon1,lat1)
cols=int((x1-x0)/W)+2; rows=int((y1-y0)/H)+2
print('grid',cols,rows,file=sys.stderr)
def hexpoly(cx,cy):
    pts=[]
    for i in range(6):
        a=math.radians(60*i-30); pts.append(unproj(cx+S*math.cos(a),cy+S*math.sin(a)))
    return Polygon(pts)
grparts=list(gr.geoms)
cells=[]
for r in range(rows):
    for c in range(cols):
        cx=x0+c*W+(W/2 if r%2 else 0); cy=y0+r*H
        lon,lat=unproj(cx,cy)
        cells.append(dict(r=r,c=c,lon=round(lon,4),lat=round(lat,4),cx=cx,cy=cy))
# land fraction
for cell in cells:
    hp=hexpoly(cell['cx'],cell['cy'])
    cell['own']=None
    fr=gr.intersection(hp).area/hp.area if gr.intersects(hp) else 0
    cell['fr']=fr
    if fr>=0.3: cell['own']='GRC'
    else:
        for k,g in countries.items():
            if k=='GRC': continue
            if g.intersects(hp) and g.intersection(hp).area/hp.area>=0.4: cell['own']=k;break
# small islands: ensure each island polygon gets at least the hex with max overlap
idx={(c['r'],c['c']):c for c in cells}
def cell_at(x,y):
    r=round((y-y0)/H); best=None;bd=1e9
    for rr in (r-1,r,r+1):
        for cc in range(int((x-x0)/W)-1,int((x-x0)/W)+3):
            c=idx.get((rr,cc))
            if c:
                d=(c['cx']-x)**2+(c['cy']-y)**2
                if d<bd: bd=d;best=c
    return best
added=0
for p in grparts:
    if p.area<0.0004: continue  # ~4km2
    cen=p.representative_point(); c=cell_at(*proj(cen.x,cen.y))
    if c and c['own']!='GRC': c['own']='GRC'; added+=1
print('islands added',added,file=sys.stderr)
# NUTS3 by center or nearest
for c in cells:
    if c['own']!='GRC': continue
    pt=Point(c['lon'],c['lat']); best=None;bd=1e9
    for nid,g in nuts:
        d=g.distance(pt)
        if d<bd: bd=d;best=nid
        if d==0: break
    c['nuts']=best
land=[c for c in cells if c['own']=='GRC']
print('greek land hexes',len(land),file=sys.stderr)
json.dump(dict(S=S,W=W,H=H,x0=x0,y0=y0,cols=cols,rows=rows,cells=[{k:v for k,v in c.items() if k not in('cx','cy')} for c in cells]),open(D+'grid.json','w'))
