import json,math
S='/private/tmp/claude-501/s/382520373341/scratchpad'
def dp(pts,eps):
    if len(pts)<3: return pts
    a,b=pts[0],pts[-1];dx,dy=b[0]-a[0],b[1]-a[1];L=math.hypot(dx,dy) or 1e-12
    i,dm=0,0
    for k in range(1,len(pts)-1):
        p=pts[k];d=abs(dy*p[0]-dx*p[1]+b[0]*a[1]-b[1]*a[0])/L
        if d>dm: i,dm=k,d
    if dm>eps: return dp(pts[:i+1],eps)[:-1]+dp(pts[i:],eps)
    return [a,b]
r5=lambda p:[round(p[0],4),round(p[1],4)]
land=[]
for f in json.load(open(f'{S}/ne/countries.geojson'))['features']:
    iso=f['properties'].get('ADM0_A3')
    if iso not in('KWT','IRQ','SAU','IRN'): continue
    g=f['geometry'];polys=g['coordinates'] if g['type']=='MultiPolygon' else [g['coordinates']]
    for poly in polys:
        ring=poly[0]
        if not any(45.5<x<49.5 and 27.5<y<31 for x,y in ring): continue
        # crop crudely: keep points, clamp to window
        ring=[[min(max(x,45.0),50.0),min(max(y,27.0),31.5)] for x,y in ring]
        e=0.0015 if iso=='KWT' else 0.01;h=len(ring)//2;ring=dp(ring[:h+1],e)[:-1]+dp(ring[h:],e)
        if len(ring)>3: land.append({'k':iso,'r':[r5(p) for p in ring]})
roads=[]
for e in json.load(open(f'{S}/osm/roads.json'))['elements']:
    g=[[p['lon'],p['lat']] for p in e.get('geometry',[])]
    g=dp(g,0.0004)
    if len(g)>=2: roads.append({'h':e['tags'].get('highway')[0],'g':[r5(p) for p in g]})
places=[]
for e in json.load(open(f'{S}/osm/places.json'))['elements']:
    t=e['tags'];n=t.get('name:ar') or t.get('name')
    if n: places.append([n,t.get('name:en',''),round(e['lat'],4),round(e['lon'],4),t.get('place')])
json.dump({'land':land,'roads':roads,'places':places},open(f'{S}/build/basemap.json','w'),ensure_ascii=False,separators=(',',':'))
import os;print(len(land),len(roads),len(places),os.path.getsize(f'{S}/build/basemap.json'))
