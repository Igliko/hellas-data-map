import json,difflib,unicodedata,re
from shapely.geometry import shape, mapping
from shapely.strtree import STRtree
g=json.load(open(D+'gb_adm3.geojson'))['features']
o=json.load(open(D+'ota/municipalities.json'))
nuts=[(f['properties']['id'],shape(f['geometry'])) for f in json.load(open(D+'nuts3.json'))['features'] if f['properties']['id'].startswith('EL')]
EX={'corfu':'kerkyra','cephalonia':'kefalonia','lesbos':'lesvos','rhodes':'rodos','santorini':'thira','thebes':'thiva','delphi':'delfi','ithaca':'ithaki','missolonghi':'messologhi','lake plastiras':'limni plastira','heraklion':'iraklio','irakleio':'iraklio','chalcis':'chalkida','kastellorizo':'megisti','naousa':'naoussa','patras':'patra','lavreotiki':'lavrio','iiton':'ios','sparta':'sparti','corinth':'korinthos','epidaurus':'epidavros','lemnos':'limnos','marousi':'amaroussio','dorida':'doris','mikonos':'mykonos','kithnos':'kythnos','halki':'chalki','psara':'psaron','kasos':'kassou','syros':'syros ermoupoli','olympia':'archea olympia','orchomenus':'orchomenos','gortyn':'gortyna','egaleo':'aegaleo','agia':'aghia','servia velventos':'servia velvendos','molos agios konstantinos':'kamena vourla','naxos and lesser cyclades':'naxos mikres kyklades','aliartos':'aliartos thespies'}
DIR={'north':'voria','south':'notia','east':'anatoliki','west':'dytiki','central':'kentrika'}
FORCE={'Municipality of Argostoli':'Cephalonia','Municipality of Lixouri':'Cephalonia','Municipality of Sami':'Cephalonia','Municipality of Nea Ionia':'Nea Ionia','Municipality of Papagos - Cholargos':'Papagou-Cholargos','Municipality of Penteli':'Penteli','Municipality of Filothei - Psychiko':'Filothei-Psychiko','Municipality of Aghii Anargyri - Kamatero':'Agioi Anargyroi-Kamatero','Municipality of Korydallos':'Korydallos','Municipality of Mytilini':'Lesbos','Municipality of Anogia':'Mylopotamos','Aghio Oros':'Mount Anthos'}
def base(s):
    s=''.join(ch for ch in unicodedata.normalize('NFD',s.lower()) if unicodedata.category(ch)!='Mn')
    s=re.sub(r'^municipality of ','',s);s=re.sub(r'^(iroiki|iera) (poli|nissos) ','',s);s=re.sub(r'[^a-z ]',' ',s);s=' '.join(s.split())
    s=EX.get(s,s); return ' '.join(DIR.get(w,w) for w in s.split())
def ph(s):
    s=base(s)
    for a,b in [('gh','g'),('ss','s'),('ae','e'),('ai','e'),('ee','e'),('ei','i'),('oi','i'),('y','i'),('ph','f'),('kh','h'),('ch','h'),('mp','b'),('dh','d'),('th','t'),('ou','u'),('nn','n'),('ll','l')]: s=s.replace(a,b)
    return s
def nuts_of(geom):
    p=geom.representative_point();best=None;bd=9
    for nid,s in nuts:
        d=s.distance(p)
        if d<bd: bd=d;best=nid
    return best
geo=[]
for f in g:
    s=shape(f['geometry']).buffer(0);nm=f['properties']['shapeName'];nu=nuts_of(s)
    if nm=='Oraiokastro' and nu.startswith('EL43'): nm='Anogia'
    geo.append(dict(name=nm,geom=s,nuts=nu,ota=[]))
byname={x['name']:x for x in geo}
for m in o:
    if m['nameLatin'] in FORCE: byname[FORCE[m['nameLatin']]]['ota'].append(m);continue
    cand=[x for x in geo if x['nuts']==m['nutsCode']] or geo
    k=ph(m['nameLatin']);b=max(cand,key=lambda x:difflib.SequenceMatcher(None,k,ph(x['name'])).ratio());b['ota'].append(m)
TER={'Π':'lowland','Η':'semi-mountainous','Ο':'mountainous'}
munis=[]
for x in geo:
    if not x['ota']: continue
    pop=sum(m['population2021'] or 0 for m in x['ota']);area=sum(m['areaKm2'] or 0 for m in x['ota'])
    names=[re.sub(r'^Δήμος ','',m['name']) for m in x['ota']]
    munis.append(dict(name=x['name'],el=' / '.join(names),pop=pop,area=round(area,1),nuts=x['nuts'],seat=', '.join(m['seat'] or '' for m in x['ota']),
        terr=TER.get(x['ota'][0]['terrain'],''),n=len(x['ota']),geom=x['geom']))
print('munis',len(munis),'pop',sum(m['pop'] for m in munis))
