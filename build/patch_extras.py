import re
import os
P = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'template.html')
s = open(P).read()
def rep(old, new, n=1):
    global s
    assert s.count(old) == n, (s.count(old), old[:80])
    s = s.replace(old, new)

# 1. cell fields
rep("o.isl=a[12]||null;o.pois=[];}", "o.isl=a[12]||null;o.eq=a[13];o.eqmax=a[14];o.cl=a[15];o.pois=[];}")

# 2. extra points join the POI list; ancient names; projected lines & quakes
rep("for(const ct of DATA.cities){ct.cell=nearestLand(ct.lon,ct.lat);",
"""for(const p of DATA.xp){p.cell=nearestLand(p.lon,p.lat);p.cell.pois.push(p);DATA.pois.push(p);}
const TL=DATA.lines.map(([k,pts])=>[k,pts.map(([lo,la])=>proj(lo,la))]);
const QK=DATA.quakes.map(([la,lo,m,yr,d])=>{const [x,y]=proj(lo,la);return {x,y,m,yr,d};});
const XK={site:'Archaeological site',castle:'Castle',museum:'Museum',monastery:'Monastery',cathedral:'Cathedral',hospital:'Hospital',natura:'Natura 2000 area',plant:'Power plant',polis:'Ancient city',pdo:'PDO / PGI product'};
const XN=k=>DATA.pois.filter(p=>p.kind===k).length;
for(const ct of DATA.cities){ct.cell=nearestLand(ct.lon,ct.lat);""")

# 3. icons
rep("const PIC={wonder:'🏛',natural:'⛰',univ:'🎓',energy:'⚡',mine:'⛏',port:'⚓',airport:'✈️',resource:'✦',disaster:'⚠'};",
"const PIC={wonder:'🏛',natural:'⛰',univ:'🎓',energy:'⚡',mine:'⛏',port:'⚓',airport:'✈️',resource:'✦',disaster:'⚠',site:'🏺',castle:'🏰',museum:'🖼',monastery:'☦️',cathedral:'⛪',hospital:'🏥',natura:'🦋',polis:'⚱️'};\n"
"const FIC={Wind:'🌬',Solar:'☀️',Hydro:'💧',Gas:'🔥',Coal:'🏭',Oil:'🛢',Waste:'♻️'};\n"
"const PDOIC={olive:'🫒',cheese:'🧀',fruit:'🍎',veg:'🥔',nuts:'🥜',saffron:'🌸',mastic:'🌿',bread:'🍞',fish:'🐟',honey:'🍯',cattle:'🐑'};")
rep("function poiIcon(p){if(p.kind==='resource')",
    "function poiIcon(p){if(p.kind==='plant')return FIC[p.sub]||'⚡';if(p.kind==='pdo')return PDOIC[p.sub]||'✦';if(p.kind==='resource')")

# 4. poi lines for the new kinds
rep("function poiLine(p){let extra='';if(p.kind==='wonder')",
"""function poiLine(p){let extra='';if(XK[p.kind]){extra=p.kind==='natura'?` · Natura 2000 ${p.code||''}${p.area?' · '+p.area.toLocaleString()+' km²':''}`:p.kind==='plant'?` · ${p.sub} · ${p.mw} MW`:p.kind==='pdo'?` · ${p.pdo}${p.el?' · '+p.el:''}`:` · ${XK[p.kind].toLowerCase()}${p.el&&p.kind!=='polis'?' · '+p.el:''}`;}else if(p.kind==='wonder')""")

# 5. lens groups + new lenses
rep(" {id:'terrain',name:'🏔 Terrain',", " {g:'Map',id:'terrain',name:'🏔 Terrain',")
rep(" {id:'growth',name:'📈 City growth',", " {g:'People',id:'growth',name:'📈 City growth',")
NEW = r""" {g:'People',id:'medage',name:'🎂 Median age',desc:'Median age of residents by regional unit (Eurostat 2023)',val:c=>R[c.nuts].medage,fmt:v=>v.toFixed(1)+' yrs',ramp:ramp([[40,90,140],[90,160,170],[230,210,140],[220,120,70],[150,50,50]])},
 {g:'People',id:'o65',name:'👴 Aged 65+',desc:'Share of residents aged 65 or more by regional unit (Eurostat 2023)',val:c=>R[c.nuts].o65/100,fmt:pct,ramp:ramp([[40,90,140],[90,160,170],[230,210,140],[220,120,70],[150,50,50]])},
 {g:'People',id:'tert',name:'🎓 University degree',desc:'Share of people aged 25–64 with a university degree, by region (Eurostat, NUTS2)',val:c=>R[c.nuts].tert/100,fmt:pct,ramp:RAMPB},
 {g:'Economy',id:'unemp',name:'💼 Unemployment',desc:'Unemployment rate by region (Eurostat, NUTS2)',val:c=>R[c.nuts].unemp/100,fmt:pct,ramp:ramp([[40,110,70],[150,190,90],[240,210,100],[230,120,60],[170,40,40]])},
 {g:'Economy',id:'inc',name:'🏠 Household income',desc:'Disposable household income per person by region (Eurostat, NUTS2)',val:c=>R[c.nuts].inc,fmt:v=>'€'+fmt(v),ramp:RAMPG},
 {g:'Economy',id:'tourism',name:'🛏 Tourism',desc:'Nights spent in hotels, rooms and campsites per resident, by region (Eurostat, NUTS2)',val:c=>R[c.nuts].npr,log:true,fmt:v=>v.toFixed(1)+' nights',ramp:RAMPB},
 {g:'Nature',id:'blueflag',name:'🏖 Blue Flag beaches',desc:'Blue Flag beaches in each municipality (2024 list, 625 beaches)',val:c=>DATA.munis[c.mu].bf||0,log:true,fmt:v=>Math.round(v)+' beaches',ramp:ramp([[50,55,60],[40,110,170],[60,180,220],[150,230,240],[255,255,255]])},
 {g:'Nature',id:'natura',name:'🦋 Natura 2000',desc:XN('natura')+' protected Natura 2000 areas (Wikidata, one point per area)',pois:['natura']},
 {g:'Climate & hazards',id:'temp',name:'🌡 Temperature',desc:'Average temperature 2023–24 (ERA5 via Open-Meteo), adjusted for each tile’s height',val:c=>c.cl[0],fmt:v=>v.toFixed(1)+' °C',ramp:ramp([[60,80,170],[90,170,200],[240,230,150],[240,150,60],[190,40,40]])},
 {g:'Climate & hazards',id:'july',name:'🔥 Summer heat',desc:'Average July temperature 2023–24 (ERA5 via Open-Meteo), adjusted for height',val:c=>c.cl[3],fmt:v=>v.toFixed(1)+' °C',ramp:ramp([[60,80,170],[90,170,200],[240,230,150],[240,150,60],[190,40,40]])},
 {g:'Climate & hazards',id:'jan',name:'❄️ Winter cold',desc:'Average January temperature 2023–24 (ERA5 via Open-Meteo), adjusted for height',val:c=>c.cl[2],fmt:v=>v.toFixed(1)+' °C',ramp:ramp([[230,240,255],[140,180,230],[80,130,200],[240,220,150],[230,150,70]])},
 {g:'Climate & hazards',id:'rain',name:'🌧 Rainfall',desc:'Rain per year, average of 2023–24 (ERA5 via Open-Meteo)',val:c=>c.cl[1],fmt:v=>Math.round(v)+' mm',ramp:ramp([[200,170,110],[220,220,160],[130,190,170],[50,130,190],[30,50,130]])},
 {g:'Climate & hazards',id:'quakes',name:'💥 Earthquakes',desc:DATA.quakes.length.toLocaleString()+' earthquakes of magnitude 4+ since 1998 (EMSC). Colour = how many within 25 km; circles = magnitude 5.5+',val:c=>c.eq,log:true,fmt:v=>Math.round(v)+' quakes',ramp:ramp([[40,45,60],[110,60,90],[200,70,60],[240,150,50],[255,240,140]])},
 {g:'Culture & faith',id:'history',name:'🏺 History',desc:'Archaeological sites, castles, museums and ancient cities (Wikidata; better-known places only)',pois:['site','castle','museum','polis']},
 {g:'Culture & faith',id:'faith',name:'☦️ Faith',desc:'Monasteries and cathedrals (Wikidata; better-known ones)',pois:['monastery','cathedral']},
 {g:'Economy',id:'pdo',name:'🧀 Local products',desc:'Protected products (PDO/PGI) from the Ministry of Rural Development list, placed at their home area',pois:['pdo','resource']},
 {g:'Infrastructure',id:'transport',name:'🛣 Roads, rail & ferries',desc:'Main roads, motorways, railways and ferry lines (Natural Earth 1:10m)'},
 {g:'Infrastructure',id:'health',name:'🏥 Hospitals',desc:XN('hospital')+' hospitals (Wikidata)',pois:['hospital']},
 {g:'Infrastructure',id:'plants',name:'🌬 Power plants',desc:XN('plant')+' power plants with their size in MW (WRI Global Power Plant Database, 2021)',pois:['plant']},
];"""
i0 = s.index("const LENS=["); i1 = s.index("\n];", i0)
body = s[i0:i1]
G = {"'regions'": 'Map', "'landcover'": 'Nature', "'forest'": 'Nature', "'crops'": 'Nature', "'built'": 'Map', "'dens'": 'People', "'islands'": 'Map', "'mterr'": 'Map',
     "'pop'": 'People', "'gold'": 'Economy', "'gdppc'": 'Economy', "'elev'": 'Map', "'food'": 'Economy', "'prod'": 'Economy', "'disaster'": 'Climate & hazards',
     "'energy'": 'Infrastructure', "'science'": 'Culture & faith', "'travel'": 'Infrastructure'}
for k, g in G.items():
    body = body.replace(" {id:" + k + ",", " {g:'" + g + "',id:" + k + ",", 1)
body = body.replace("({id:k,name:", "({g:'Economy',id:k,name:")
s = s[:i0] + body + "\n" + NEW + s[i1 + 3:]

# lens picker grouped
rep("""modal(`<h2>Lenses</h2><div class="sub" style="margin-bottom:10px">${LENS.length} ways to look at Greece</div><div id="lenspick">${LENS.map((L,i)=>`<div class="lp ${L===lens?'on':''}" data-i="${i}">${L.name}<small>${L.desc.slice(0,90)}${L.desc.length>90?'…':''}</small></div>`).join('')}</div>`);""",
"""const GR=['Map','People','Economy','Nature','Climate & hazards','Culture & faith','Infrastructure'];
 modal(`<h2>Lenses</h2><div class="sub" style="margin-bottom:10px">${LENS.length} ways to look at Greece</div>${GR.map(g=>`<h3>${g}</h3><div class="lensgrid">${LENS.map((L,i)=>L.g===g?`<div class="lp ${L===lens?'on':''}" data-i="${i}">${L.name}<small>${L.desc.slice(0,90)}${L.desc.length>90?'…':''}</small></div>`:'').join('')}</div>`).join('')}`);""")

# 6. transport + quakes drawing
rep(" // neighbour labels\n", """ drawLines(s);
 if(lens.id==='quakes')drawQuakes(s);
 // neighbour labels
""")
rep("function drawPois(s){", r"""function drawLines(s){const full=lens.id==='transport',faint=(lens.id==='terrain'||lens.id==='landcover')&&s>4.5;if(!full&&!faint)return;
 ctx.save();ctx.lineCap='round';ctx.lineJoin='round';
 const path=pts=>{ctx.beginPath();pts.forEach(([x0,y0],i)=>{const [x,y]=w2s(x0,y0);i?ctx.lineTo(x,y):ctx.moveTo(x,y);});};
 const sty={ferry:[full?'rgba(235,245,255,.75)':null,Math.max(1,s*.07),[s*.35,s*.3]],road:[full?'rgba(235,205,150,.85)':'rgba(120,85,50,.45)',Math.max(1,s*(full?.12:.08)),null],hwy:[full?'#f2a93b':'rgba(110,70,40,.6)',Math.max(1.5,s*(full?.2:.12)),null],rail:[full?'#2a2a2a':'rgba(40,35,30,.55)',Math.max(1.5,s*(full?.16:.1)),null]};
 for(const k of ['ferry','road','hwy','rail']){const [col,w,dash]=sty[k];if(!col)continue;
  for(const [kk,pts] of TL){if(kk!==k)continue;path(pts);
   if(k==='rail'){ctx.strokeStyle=col;ctx.lineWidth=w;ctx.setLineDash([]);ctx.stroke();if(full&&s>3){ctx.strokeStyle='#eee';ctx.lineWidth=w*.45;ctx.setLineDash([w*1.6,w*1.6]);ctx.stroke();}}
   else{if(k==='hwy'&&full){ctx.strokeStyle='rgba(60,30,10,.6)';ctx.lineWidth=w+2;ctx.setLineDash([]);ctx.stroke();}ctx.strokeStyle=col;ctx.lineWidth=w;ctx.setLineDash(dash||[]);ctx.stroke();}}}
 ctx.setLineDash([]);ctx.restore();}
function drawQuakes(s){ctx.save();const big=QK.filter(q=>q.m>=5.5||(s>6&&q.m>=5));
 for(const q of big.slice().reverse()){const [x,y]=w2s(q.x,q.y);if(x<-60||y<-60||x>VW+60||y>VH+60)continue;const r=Math.max(3,(q.m-4.4)*s*.45);
  ctx.beginPath();ctx.arc(x,y,r,0,7);ctx.fillStyle=q.m>=6.5?'rgba(255,60,40,.35)':q.m>=6?'rgba(255,140,40,.3)':'rgba(255,220,80,.22)';ctx.fill();ctx.strokeStyle=q.m>=6.5?'#ff5a3c':q.m>=6?'#ffa040':'#ffe070';ctx.lineWidth=1.2;ctx.stroke();
  if(q.m>=6.3&&s>2.5){ctx.font=`bold ${Math.max(10,Math.min(13,s*.7))}px Georgia`;ctx.fillStyle='#fff';ctx.textAlign='center';ctx.fillText('M'+q.m+' · '+q.yr,x,y-r-4);}}
 ctx.restore();}
function drawPois(s){""")

# 7. tile info: climate and quakes
rep("<span>Lat / lon</span><span>${(-c.y/KY+M.lat0).toFixed(2)}, ${(c.x/KX+24).toFixed(2)}</span></div>",
    "<span>Climate (2023–24)</span><span>${c.cl[0]} °C average · Jan ${c.cl[2]}° · Jul ${c.cl[3]}° · ${c.cl[1]} mm rain</span><span>Earthquakes M4+ since 1998</span><span>${c.eq} within 25 km${c.eqmax?' · strongest M'+c.eqmax:''}</span><span>Lat / lon</span><span>${(-c.y/KY+M.lat0).toFixed(2)}, ${(c.x/KX+24).toFixed(2)}</span></div>")
rep(" ${c.pois.length?'<h3>On this tile</h3>'+c.pois.map(poiLine).join(''):''}",
    " ${c.pois.length?'<h3>On this tile</h3>'+c.pois.slice(0,30).map(poiLine).join('')+(c.pois.length>30?`<div class=\"sub\">+${c.pois.length-30} more</div>`:''):''}")

# 8. municipality: blue flags
rep("<span>Type</span><span>${m.terr}</span></div>", "<span>Type</span><span>${m.terr}</span>${m.bf?`<span>Blue Flag beaches</span><span>🏖 ${m.bf} (2024)</span>`:''}</div>")

# 9. city view: ancient name, climate, history nearby, hospital
rep("""modal(`<h2>${ct.capital?'★ ':''}${ct.name}</h2><div class="sub">${r.name} · ${r.n2name}</div>""",
    """const hist=DATA.pois.filter(p=>['site','castle','museum','monastery','cathedral','polis'].includes(p.kind)&&Math.hypot(p.cell.x-ct.cell.x,p.cell.y-ct.cell.y)<16).sort((a,b)=>(b.sl||0)-(a.sl||0)).slice(0,10);
 const hosp=DATA.pois.filter(p=>p.kind==='hospital').map(p=>[p,Math.hypot(p.cell.x-ct.cell.x,p.cell.y-ct.cell.y)]).sort((a,b)=>a[1]-b[1])[0];
 const prods=DATA.pois.filter(p=>(p.kind==='pdo'||p.kind==='resource')&&Math.hypot(p.cell.x-ct.cell.x,p.cell.y-ct.cell.y)<35);
 modal(`<h2>${ct.capital?'★ ':''}${ct.name}</h2><div class="sub">${r.name} · ${r.n2name}${ct.ancient?` · in ancient times: <b>${ct.ancient}</b>`:''}</div>""")
rep("<span>Nearest university</span><span>${ct.n_univ[0]} · ${ct.n_univ[1]} km</span><span>Nearest wonder</span><span>${ct.n_wonder[0]} · ${ct.n_wonder[1]} km</span></div>",
    "<span>Nearest university</span><span>${ct.n_univ[0]} · ${ct.n_univ[1]} km</span><span>Nearest wonder</span><span>${ct.n_wonder[0]} · ${ct.n_wonder[1]} km</span>${hosp?`<span>Nearest hospital</span><span>${hosp[0].name} · ${hosp[1]<6?'on this tile':Math.round(hosp[1])+' km'}</span>`:''}<span>Climate (2023–24)</span><span>${ct.cell.cl[0]} °C average · July ${ct.cell.cl[3]}° · ${ct.cell.cl[1]} mm rain</span><span>Earthquakes M4+</span><span>${ct.cell.eq} within 25 km since 1998${ct.cell.eqmax?' · strongest M'+ct.cell.eqmax:''}</span><span>Unemployment</span><span>${r.unemp}% (${r.n2name}) · Greece ${NUN}%</span><span>Median age</span><span>${r.medage} years (${r.name})</span></div>")
rep(" ${near.filter(p=>p.kind==='wonder'||p.kind==='natural').length?'<h3>Wonders within 30 km</h3>'",
    " ${hist.length?'<h3>History & faith within 15 km</h3>'+hist.map(poiLine).join(''):''}${prods.length?'<h3>Local products</h3>'+prods.map(p=>`<span class=\"chip\">${poiIcon(p)} ${p.name}${p.pdo?' · '+p.pdo:''}</span>`).join(''):''}\n ${near.filter(p=>p.kind==='wonder'||p.kind==='natural').length?'<h3>Wonders within 30 km</h3>'")

# 10. region view
rep("""<span>Jobs (2021)</span><span>${Math.round(r.emp.TOTAL*1000).toLocaleString()}</span></div>
 <h3>Workforce</h3>${workforce(r)}${ps.length?'<h3>Wonders, resources & sites</h3>'+ps.map(poiLine).join(''):''}`);}""",
"""<span>Jobs (2021)</span><span>${Math.round(r.emp.TOTAL*1000).toLocaleString()}</span><span>Median age</span><span>${r.medage} years · ${r.o65}% aged 65+ (2023)</span></div>
 <h3>${r.n2name} region (NUTS2)</h3><div class="kv"><span>Unemployment</span><span>${r.unemp}% · Greece ${NUN}%</span><span>University degree (25–64)</span><span>${r.tert}%</span><span>Household income</span><span>€${fmt(r.inc)} per person</span><span>Tourist nights</span><span>${fmt(r.nights)} · ${r.npr} per resident</span></div>
 <h3>Workforce</h3>${workforce(r)}
 <h3>In this regional unit</h3><div>${Object.keys(XK).map(k=>[k,ps.filter(p=>p.kind===k).length]).filter(a=>a[1]).map(([k,n])=>`<span class="chip">${PIC[k]||poiIcon(ps.find(p=>p.kind===k))} ${n} ${XK[k].toLowerCase()}${n>1&&!XK[k].endsWith('s')?'s':''}</span>`).join('')}${RBF[id]?`<span class="chip">🏖 ${RBF[id]} Blue Flag beaches</span>`:''}</div>
 ${ps.filter(p=>!XK[p.kind]).length?'<h3>Wonders, resources & sites</h3>'+ps.filter(p=>!XK[p.kind]).map(poiLine).join(''):''}
 ${ps.filter(p=>p.kind==='site'||p.kind==='castle'||p.kind==='museum').length?'<h3>Best-known history</h3>'+ps.filter(p=>p.kind==='site'||p.kind==='castle'||p.kind==='museum').sort((a,b)=>b.sl-a.sl).slice(0,8).map(poiLine).join(''):''}`);}""")

# helpers: national unemployment (pop-weighted), blue flags per region
rep("const NAT=DATA.nat;", """const NAT=DATA.nat;
const NUN=(()=>{let a=0,b=0;for(const k in DATA.regions){a+=DATA.regions[k].unemp*DATA.regions[k].pop;b+=DATA.regions[k].pop;}return (a/b).toFixed(1);})();
const RBF={};DATA.munis.forEach(m=>{if(m.bf)RBF[m.nuts]=(RBF[m.nuts]||0)+m.bf;});""")

# 11. explorer columns
rep("...Object.keys(NAMES).map(k=>['s_'+k,NAMES[k]+' %',r=>r.share[k],pct])];",
    "['medage','Median age',r=>r.medage,v=>v.toFixed(1)],['o65','Aged 65+ %',r=>r.o65/100,pct],['unemp','Unemployment % (region)',r=>r.unemp/100,pct],['tert','Degree % (region)',r=>r.tert/100,pct],['inc','Income / person (region)',r=>r.inc,v=>'€'+fmt(v)],['npr','Tourist nights / resident',r=>r.npr,v=>v.toFixed(1)],['bf','Blue Flags',r=>RBF[r.id]||0,v=>v],\n ...Object.keys(NAMES).map(k=>['s_'+k,NAMES[k]+' %',r=>r.share[k],pct])];")
rep("['built','Built-up %',m=>m.lc?m.lc[3]:0,pct],['terr','Type',m=>m.terr,null]];",
    "['built','Built-up %',m=>m.lc?m.lc[3]:0,pct],['bf','Blue Flags',m=>m.bf||0,v=>v],['terr','Type',m=>m.terr,null]];")
rep("['gdppc','Region GDP / person',c=>R[c.nuts].gdppc,v=>'€'+fmt(v)]];",
    "['gdppc','Region GDP / person',c=>R[c.nuts].gdppc,v=>'€'+fmt(v)],['tjul','July °C',c=>c.cell.cl[3],v=>v.toFixed(1)],['rain','Rain mm',c=>c.cell.cl[1],v=>Math.round(v)],['eq','Quakes M4+ nearby',c=>c.cell.eq,v=>v],['anc','Ancient name',c=>c.ancient||'',null]];")

# 12. search: labels for new kinds + ancient names
rep("resource:'Product',disaster:'Disaster'}[p.kind]),sub:''",
    "resource:'Product',disaster:'Disaster',...XK}[p.kind]),el:p.el||'',sub:p.kind==='plant'?p.sub+' · '+p.mw+' MW':p.pdo||''")
rep("IDX.forEach(o=>o.s=nrm(o.n+' '+(o.el||'')));",
    "DATA.cities.concat(DATA.towns).forEach(c=>{if(c.ancient)IDX.push({n:c.ancient,k:'⚱️ Ancient name',sub:'today '+c.name,fly:()=>goPlace(c.cell?c.cell.x:c.x,c.cell?c.cell.y:c.y,c.cell,8)});});\nIDX.forEach(o=>o.s=nrm(o.n+' '+(o.el||'')));")

# 13. advisors
rep(" ['🌋','Disaster advisor',", r""" ['🌡','Climate advisor',`The hottest summers are in <b>${CLX.hot.name}</b> (July average ${CLX.hot.v} °C); the coldest winters in the mountains of <b>${CLX.cold.name}</b> (${CLX.cold.v} °C in January). The wettest unit is <b>${CLX.wet.name}</b> (${CLX.wet.v} mm a year), the driest <b>${CLX.dry.name}</b> (${CLX.dry.v} mm).`],
 ['💥','Seismic advisor',`${DATA.quakes.length.toLocaleString()} earthquakes of magnitude 4 or more shook our land and seas since 1998. The strongest was M${DATA.quakes[0][2]} in ${DATA.quakes[0][3]}. The most shaken units are ${CLX.shaky}.`],
 ['👴','Demography advisor',`Our oldest regional unit is <b>${CLX.old.name}</b> (median age ${CLX.old.medage}); the youngest is <b>${CLX.young.name}</b> (${CLX.young.medage}). Unemployment is highest in <b>${CLX.unH[0]}</b> (${CLX.unH[1]}%) and lowest in <b>${CLX.unL[0]}</b> (${CLX.unL[1]}%).`],
 ['🏖','Tourism advisor',`<b>${CLX.tour[0]}</b> hosts ${CLX.tour[2]} tourist nights per resident a year. We fly ${DATA.munis.reduce((s,m)=>s+(m.bf||0),0)} Blue Flags; ${CLX.bfTop.el} (${CLX.bfTop.name}) alone has ${CLX.bfTop.bf}.`],
 ['☦️','Faith & history advisor',`The map shows ${XN('site')} archaeological sites, ${XN('castle')} castles, ${XN('museum')} museums, ${XN('monastery')} monasteries and ${XN('cathedral')} cathedrals. ${DATA.cities.concat(DATA.towns).filter(c=>c.ancient).length} of our towns stand on or beside an ancient city.`],
 ['🧀','Food advisor',`${XN('pdo')} protected local products are placed on the map, from Kalamata olives to Chios mastic. National ones cover all of Greece: ${DATA.pdo_nat.join(', ')}.`],
 ['🌋','Disaster advisor',""")
rep("function advisors(){", r"""function advisors(){
 const CLX=(()=>{const by={};for(const c of land){const b=by[c.nuts]=by[c.nuts]||{n:0,t:0,j:0,r:0,e:0,lo:0};b.n++;b.t+=c.cl[3];b.j+=c.cl[2];b.r+=c.cl[1];b.e+=c.eq;}
  const L=Object.entries(by).map(([k,b])=>({id:k,name:R[k].name,jul:b.t/b.n,jan:b.j/b.n,rain:b.r/b.n,eq:b.e/b.n}));const mx=(f)=>L.slice().sort((a,b)=>f(b)-f(a));
  const hot=mx(x=>x.jul)[0],cold=mx(x=>-x.jan)[0],wet=mx(x=>x.rain)[0],dry=mx(x=>-x.rain)[0];
  const ages=RIDS.map(k=>R[k]).sort((a,b)=>b.medage-a.medage);const n2=[...new Set(RIDS.map(k=>R[k].nuts2))].map(n=>{const r=R[RIDS.find(k=>R[k].nuts2===n)];return [N2NAME[n],r.unemp,r.npr];});
  const un=n2.slice().sort((a,b)=>b[1]-a[1]),tr=n2.slice().sort((a,b)=>b[2]-a[2]);const bfTop=DATA.munis.slice().sort((a,b)=>(b.bf||0)-(a.bf||0))[0];
  return {hot:{name:hot.name,v:hot.jul.toFixed(1)},cold:{name:cold.name,v:cold.jan.toFixed(1)},wet:{name:wet.name,v:Math.round(wet.rain)},dry:{name:dry.name,v:Math.round(dry.rain)},
   shaky:mx(x=>x.eq).slice(0,3).map(x=>'<b>'+x.name+'</b>').join(', '),old:ages[0],young:ages.at(-1),unH:un[0],unL:un.at(-1),tour:tr[0],bfTop};})();""")

# 14. tour: two new stops
rep("  [21.73,38.25,6,'univ','Patras','Gateway to the West and a university city'],",
    "  [21.73,38.25,6,'univ','Patras','Gateway to the West and a university city'],\n  [22.5,38.3,2.2,'quakes','A restless land',DATA.quakes.length.toLocaleString()+' earthquakes of magnitude 4+ since 1998'],\n  [22.4,37.5,3.5,'history','Layers of history','Ancient cities, castles and monasteries from Wikidata'],")
rep("regions:'regions',univ:'science'};", "regions:'regions',univ:'science',quakes:'quakes',history:'history'};")

# 15. help: sources
rep("<li>Regional boundaries: Eurostat GISCO NUTS 2021 (via eurostat/Nuts2json)</li>",
"""<li>Regional boundaries: Eurostat GISCO NUTS 2021 (via eurostat/Nuts2json)</li>
<li>Median age and people aged 65+: Eurostat demo_r_pjanind3 (2023, NUTS3). Unemployment, university degrees, household income and tourist nights: Eurostat regional tables (latest year, 2022–2023, NUTS2)</li>
<li>Climate: ERA5 reanalysis via the Open-Meteo archive API, 2023–24 averages at ${'{'}DATA.quakes?116:0} points, spread to tiles and corrected for height (−0.65 °C per 100 m)</li>
<li>Earthquakes: EMSC catalogue (seismicportal.eu), magnitude 4+, 1998 to Nov 2026, within 40 km of Greek land</li>
<li>Roads, railways and ferry lines: Natural Earth 1:10m (main routes only)</li>
<li>Archaeological sites, castles, museums, monasteries, cathedrals, hospitals, ancient cities and Natura 2000 areas: Wikidata (CC0). Only places with enough Wikipedia articles are shown, so smaller ones are missing</li>
<li>Power plants: WRI Global Power Plant Database (2021, CC BY 4.0) — big plants only; many small wind and solar parks are missing</li>
<li>Blue Flag beaches: 2024 list of 625 Greek beaches (Blue Flag / EEPF, via travel.gr)</li>
<li>PDO / PGI products: Ministry of Rural Development and Food list (2014), placed by hand at their home area</li>""")
s = s.replace("${'{'}DATA.quakes?116:0}", "116")

rep("  if(lens.pois||lens.id==='growth'){col=shadeHex(c.paint,-.35);}","  if(lens.pois||lens.id==='growth'||lens.id==='transport'){col=shadeHex(c.paint,-.35);}")
rep(" if(painted||lens.id==='regions'||lens.pois||lens.id==='growth'){const vs=[]"," if(painted||lens.id==='regions'||lens.pois||lens.id==='growth'||lens.id==='transport'){const vs=[]")
# 16. CSS for grouped lens picker
rep("#lensbar{position:fixed;", ".lensgrid{display:grid;grid-template-columns:repeat(auto-fill,minmax(150px,1fr));gap:8px}\n#lensbar{position:fixed;")
open(P, 'w').write(s)
print('patched')
