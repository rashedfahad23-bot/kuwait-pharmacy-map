import subprocess,re,time,csv,html,sys
B='https://www.daleeeel.com'
chains=[('Boots','2033/boots'),('Pharmazone','5293/pharmazone-pharmacy'),('Royal','5329/royal-pharmacy'),('Al-Hajery','5333/al-hajery-pharmacy'),('Al-Dawaeya','6245/aldawaeya-pharmacies-kuwait'),('Mezzan','6265/mezzan-pharmacy')]
get=lambda u:(time.sleep(1),subprocess.run(['curl','-s','-L','-m','40','-A','Mozilla/5.0',u],capture_output=True,text=True).stdout)[1]
out=[]
for ch,slug in chains:
    locs=[];page=1
    while True:
        h=get(f'{B}/ar-kw/chain/{slug}/locations/'+(f'?page={page}' if page>1 else ''))
        new=[l for l in dict.fromkeys(re.findall(r'/ar-kw/location/\d+/[a-z0-9-]+',h)) if l not in locs]
        if not new: break
        locs+=new;page+=1
        if page>15: break
    print(ch,len(locs),file=sys.stderr,flush=True)
    for l in locs:
        h=get(B+l)
        m=re.search(r'q=(-?\d+\.\d+),(-?\d+\.\d+)',h)
        t=re.search(r'<h1[^>]*>(.*?)</h1>',h,re.S)
        name=html.unescape(re.sub(r'<[^>]+>|\s+',' ',t.group(1))).strip() if t else l
        out.append(dict(chain=ch,branch_name=name,area='',address='',lat=m.group(1) if m else '',lon=m.group(2) if m else '',phone='',source_url=B+l))
w=csv.DictWriter(open('/private/tmp/claude-501/s/382520373341/scratchpad/dir/daleeeel.csv','w',encoding='utf-8',newline=''),fieldnames=list(out[0].keys()));w.writeheader();w.writerows(out)
print('done',len(out),sum(1 for o in out if o['lat']),file=sys.stderr)
