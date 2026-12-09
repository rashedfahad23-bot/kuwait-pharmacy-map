import json, math, re, sys, duckdb, csv, os
S='/private/tmp/claude-501/s/382520373341/scratchpad'
def hav(a,b,c,d):
    R=6371000;p1,p2=math.radians(a),math.radians(c);dp=p2-p1;dl=math.radians(d-b)
    return 2*R*math.asin(math.sqrt(math.sin(dp/2)**2+math.cos(p1)*math.cos(p2)*math.sin(dl/2)**2))
def center(e):
    if 'lat' in e: return e['lat'],e['lon']
    if 'center' in e: return e['center']['lat'],e['center']['lon']
    if 'bounds' in e: b=e['bounds'];return (b['minlat']+b['maxlat'])/2,(b['minlon']+b['maxlon'])/2
    g=e.get('geometry') or []
    if g: return sum(p['lat'] for p in g)/len(g),sum(p['lon'] for p in g)/len(g)
    return None
def norm(s):
    s=(s or '').lower()
    s=re.sub(r'pharmacy|pharmacies|صيدلية|صيدليات|الدوائية|co\.?|w\.?l\.?l|kuwait|الكويت|[^\w؀-ۿ]',' ',s)
    s=s.replace('ال','')
    return ' '.join(s.split())
# --- pharmacies
ph=[]
OKNAME=r'pharm|parmac|farmac|صيدل|drug|دوائ|med|طب|care|كير|صحة|health|chem|كيم|boots|بووت|mutawa|مطوع|yiaco|ياكو|hajer|هاجري|royal|رويال'
for e in json.load(open(f'{S}/osm/pharm.json'))['elements']:
    c=center(e); t=e.get('tags',{})
    if not c: continue
    if t.get('amenity')!='pharmacy' and not re.search(r'pharm|صيدل',t.get('name','')+t.get('name:en',''),re.I): continue
    ph.append(dict(src=['OSM'],name_ar=t.get('name:ar') or (t.get('name') if re.search('[؀-ۿ]',t.get('name','')) else ''),
        name_en=t.get('name:en') or (t.get('name') if not re.search('[؀-ۿ]',t.get('name','')) else ''),
        lat=c[0],lon=c[1],phone=t.get('phone') or t.get('contact:phone') or '',hours=t.get('opening_hours',''),
        addr=' '.join(filter(None,[t.get('addr:street'),t.get('addr:city')])),osm=f"{e['type']}/{e['id']}"))
con=duckdb.connect()
rows=con.sql(f"""select name,lat,lon,phone,addr,locality,confidence,operating_status,brand from '{S}/ov_kw.parquet'
 where (cat in ('pharmacy') or basic_category='pharmacy_and_drug_store' or ((name ilike '%pharmac%' or name like '%صيدل%') and cat not in ('b2b_clinical_lab','spa','coffee_shop','religious_organization','party_and_event_planning','college_university')))
 and (confidence>=0.4 or (confidence>=0.25 and (name ilike '%pharmac%' or name like '%صيدل%'))) and coalesce(operating_status,'open')!='permanently_closed'""").fetchall()
for n,la,lo,phn,ad,loc,cf,st,br in rows:
    if re.search(r'مصبغ|laundry|salon|صالون|restaurant|مطعم|cafe|مختبر|laborator|dental|أسنان|عيادة|clinic|مركز|center|centre|hospital|مستشفى',n or '',re.I) and not re.search(r'pharmac|صيدل',n or '',re.I): continue
    if not re.search(OKNAME,n or '',re.I): continue  # Overture mislabels shops/restaurants as pharmacies
    ar=bool(re.search('[؀-ۿ]',n or ''))
    ph.append(dict(src=['Overture'],name_ar=n if ar else '',name_en='' if ar else (n or ''),lat=la,lon=lo,phone=phn or '',hours='',addr=ad or '',locality=loc or '',conf=round(cf,2)))
# chains (optional)
for cp in [f'{S}/chains/chains.csv',f'{S}/dir/daleeeel.csv']:
  if not os.path.exists(cp): continue
  for r in csv.DictReader(open(cp,encoding='utf-8')):
        try: la,lo=float(r['lat']),float(r['lon'])
        except: continue
        if not(28.5<la<30.15 and 46.5<lo<48.6): continue
        nm=(r['chain']+' - '+r['branch_name']).strip(' -')
        ar=bool(re.search('[؀-ۿ]',nm))
        ph.append(dict(src=['Chain site' if 'chains.csv' in cp else 'Daleeeel directory'],name_ar=nm if ar else '',name_en='' if ar else nm,lat=la,lon=lo,phone=r.get('phone',''),hours='',addr=r.get('address') or r.get('area',''),chain=r['chain']))
# extra sources: only add places at least 80 m from anything already loaded (avoids duplicates)
for cp,label in [(f'{S}/dir/daleeeel_all.csv','Daleeeel directory'),(f'{S}/dir/extra.csv','Pharmacy website')]:
  if not os.path.exists(cp): continue
  for r in csv.DictReader(open(cp,encoding='utf-8')):
    try: la,lo=float(r['lat']),float(r['lon'])
    except: continue
    nm=re.sub(r'\s*[-،,]\s*(الكويت|Kuwait)\s*$','',r['branch_name']).strip()
    if nm in ('صيدليات المطوع','صيدلية راما - الفحيحيل'): continue  # head office / same shop as existing Rama Pharmacy
    if not(28.5<la<30.15 and 46.5<lo<48.6): continue
    if re.search(r'عيادة|كلينك|clinic|مستشفى|hospital|أسنان|dental|صفوان|اوفرز|ديل',nm,re.I) and not re.search(r'صيدل|pharm',nm,re.I): continue
    if any(hav(la,lo,q['lat'],q['lon'])<80 for q in ph): continue
    ar=bool(re.search('[؀-ۿ]',nm))
    ph.append(dict(src=[label],name_ar=nm if ar else '',name_en='' if ar else nm,lat=la,lon=lo,phone=r.get('phone',''),hours='',addr=r.get('address',''),chain=''))
print('raw',len(ph),file=sys.stderr)
# --- dedupe
merged=[]
for p in ph:
    k=norm(p['name_ar'] or p['name_en'])
    hit=None
    for m in merged:
        d=hav(p['lat'],p['lon'],m['lat'],m['lon'])
        km=set(norm(m['name_ar']).split())|set(norm(m['name_en']).split())
        sim=bool(set(k.split())&km) if k else False
        if d<15 or (d<80 and sim): hit=m;break
    if hit:
        for f in ('name_ar','name_en','phone','hours','addr','locality','osm','chain'):
            if not hit.get(f) and p.get(f): hit[f]=p[f]
        hit['src']=sorted(set(hit['src']+p['src']))
        if 'OSM' in p['src']: hit['lat'],hit['lon']=p['lat'],p['lon']  # prefer OSM geometry
    else: merged.append(dict(p))
print('merged',len(merged),file=sys.stderr)
# --- context features
ctx=[]
def add(kind,name,lat,lon,rad,src):
    ctx.append(dict(kind=kind,name=name,lat=lat,lon=lon,rad=rad,src=src))
def bbox_rad(e,c):
    b=e.get('bounds')
    if not b: return None
    return max(hav(c[0],c[1],b['minlat'],b['minlon']),hav(c[0],c[1],b['maxlat'],b['maxlon']))
for e in json.load(open(f'{S}/osm/ctx.json'))['elements']:
    t=e.get('tags',{});c=center(e)
    if not c: continue
    n=t.get('name:ar') or t.get('name') or t.get('name:en') or ''
    r=bbox_rad(e,c)
    coop=re.search(r'جمعي|co-?op|cooperative|تعاوني',' '.join([t.get('name',''),t.get('name:en',''),t.get('name:ar','')]),re.I)
    if coop: add('coop',n,*c,min(max(r or 60,60),200),'OSM')
    elif t.get('shop') in ('mall','department_store'): add('mall',n,*c,min(max(r or 50,40),400),'OSM')
    elif t.get('aeroway')=='aerodrome': pass
    elif t.get('amenity')=='university' and r: add('university',n,*c,min(r,1200),'OSM')
    elif t.get('amenity')=='hospital' or t.get('healthcare')=='hospital': add('hospital',n,*c,min(max(r or 60,50),400),'OSM')
    elif t.get('amenity') in ('clinic','doctors') or t.get('healthcare') in ('clinic','centre','doctor'): add('clinic',n,*c,min(max(r or 30,25),120),'OSM')
for n,la,lo,cat in con.sql(f"""select name,lat,lon,cat from '{S}/ov_kw.parquet' where confidence>=0.5 and (cat in ('shopping_mall','hospital','health_care','college_university','airport','airport_terminal','dental_clinic','grocery_store','supermarket','fertility_clinic','pediatric_clinic','dialysis_clinic','public_health_clinic') or name ilike '%co-op%' or name ilike '%coop%' or name ilike '%cooperative%' or name like '%جمعية%')""").fetchall():
    nm=n or ''
    if re.search(r'جمعي|co-?op|cooperative|تعاوني',nm,re.I): add('coop',nm,la,lo,90,'Overture')
    elif cat=='shopping_mall': add('mall',nm,la,lo,60,'Overture')
    elif cat in ('airport','airport_terminal'): pass
    elif cat=='college_university' and re.search(r'university|جامعة',nm,re.I) and not re.search(r'institute|معهد|academy|training|global',nm,re.I): add('university',nm,la,lo,80,'Overture')
    elif cat=='hospital':
        k='hospital' if re.search(r'hospital|مستشفى',nm,re.I) else 'clinic'
        add(k,nm,la,lo,70 if k=='hospital' else 30,'Overture')
    elif cat in ('health_care','dental_clinic','fertility_clinic','pediatric_clinic','dialysis_clinic','public_health_clinic'): add('clinic',nm,la,lo,30,'Overture')
print('ctx',len(ctx),file=sys.stderr)
add('airport','مطار الكويت الدولي (منطقة المباني والصالات)',29.2386,47.9715,1500,'fixed')
# --- areas
areas=[]
for e in json.load(open(f'{S}/osm/places.json'))['elements']:
    t=e['tags'];n=t.get('name:ar') or t.get('name')
    if n: areas.append((n,t.get('name:en',''),e['lat'],e['lon']))
# --- classify
KW=[('coop',r'جمعي|co-?op|cooperative|تعاوني'),('mall',r'mall|مول|مجمع|avenues|أفنيوز|اڤنيوز|360|marina|مارينا|souq|سوق|plaza|بلازا|complex'),
    ('hospital',r'hospital|مستشفى'),('clinic',r'clinic|عيادة|medical|طبي|polyclinic|مستوصف'),('airport',r'airport pharmacy|صيدلية المطار|مطار الكويت'),('university',r'university|جامعة|college|كلية')]
PRI=['airport','university','hospital','coop','mall','clinic']
LBL={'coop':'جمعية تعاونية','mall':'مجمع تجاري','hospital':'مستشفى','clinic':'عيادة / مركز طبي','airport':'مطار','university':'جامعة'}
for i,p in enumerate(merged):
    p['id']=i+1
    reasons=[]
    nm=' '.join([p.get('name_ar') or '',p.get('name_en') or '',p.get('addr') or ''])
    for k,rx in KW:
        if re.search(rx,nm,re.I): reasons.append((k,'الاسم/العنوان',None))
    for c in ctx:
        d=hav(p['lat'],p['lon'],c['lat'],c['lon'])
        if d<=c['rad']: reasons.append((c['kind'],c['name'],round(d)))
    best=None
    for k in PRI:
        rs=[r for r in reasons if r[0]==k]
        if rs: best=(k,rs);break
    p['exempt']=best[0] if best else ''
    p['exempt_label']=LBL.get(p['exempt'],'')
    p['exempt_why']='; '.join(sorted(set((r[1] or '')+(f' ({r[2]}م)' if r[2] is not None else '') for r in best[1])))[:200] if best else ''
    if areas:
        a=min(areas,key=lambda a:hav(p['lat'],p['lon'],a[2],a[3]))
        p['area']=p.get('locality') if p.get('locality') and not re.search(r'kuwait city|^kuwait$',p.get('locality',''),re.I) else a[0]
        p['area']=a[0]
# --- neighbours
for p in merged:
    nb=[]
    for q in merged:
        if q is p: continue
        d=hav(p['lat'],p['lon'],q['lat'],q['lon'])
        if d<=1000: nb.append((q['id'],round(d)))
    p['nb']=sorted(nb,key=lambda x:x[1])
    p['nearest']=p['nb'][0][1] if p['nb'] else None
out=[{k:p.get(k,'') for k in ('id','name_ar','name_en','lat','lon','area','phone','hours','addr','src','exempt','exempt_label','exempt_why','nb','nearest','conf','osm')} for p in merged]
for o in out: o['lat']=round(o['lat'],6);o['lon']=round(o['lon'],6)
json.dump(out,open(f'{S}/build/pharmacies.json','w'),ensure_ascii=False)
import collections
print('exempt',collections.Counter(o['exempt'] for o in out),file=sys.stderr)
print('with nb<1000 & not exempt',sum(1 for o in out if o['nb'] and not o['exempt']),file=sys.stderr)
