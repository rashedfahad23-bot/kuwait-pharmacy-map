import subprocess,re,time,csv,html,sys,os
B='https://www.daleeeel.com';S='/private/tmp/claude-501/s/382520373341/scratchpad'
get=lambda u:(time.sleep(1),subprocess.run(['curl','-s','-L','-m','40','-A','Mozilla/5.0',u],capture_output=True,text=True).stdout)[1]
have={r['source_url'] for r in csv.DictReader(open(f'{S}/dir/daleeeel.csv',encoding='utf-8'))}
locs=[];page=1
while page<=80:
    h=get(f'{B}/ar-kw/locations/category/215/pharmacies/'+(f'?page={page}' if page>1 else ''))
    new=[l for l in dict.fromkeys(re.findall(r'/ar-kw/location/\d+/[a-z0-9-]+',h)) if l not in locs]
    if not new: break
    locs+=new;print('page',page,len(locs),file=sys.stderr,flush=True);page+=1
todo=[l for l in locs if B+l not in have];print('todo',len(todo),file=sys.stderr,flush=True)
out=[]
for i,l in enumerate(todo):
    h=get(B+l)
    m=re.search(r'q=(-?\d+\.\d+),(-?\d+\.\d+)',h)
    t=re.search(r'<h1[^>]*>(.*?)</h1>',h,re.S)
    name=html.unescape(re.sub(r'<[^>]+>|\s+',' ',t.group(1))).strip() if t else l
    out.append(dict(chain='',branch_name=name,area='',address='',lat=m.group(1) if m else '',lon=m.group(2) if m else '',phone='',source_url=B+l))
    if i%25==0: print('loc',i,name,file=sys.stderr,flush=True)
w=csv.DictWriter(open(f'{S}/dir/daleeeel_all.csv','w',encoding='utf-8',newline=''),fieldnames=['chain','branch_name','area','address','lat','lon','phone','source_url']);w.writeheader();w.writerows(out)
print('done',len(out),sum(1 for o in out if o['lat']),file=sys.stderr)
