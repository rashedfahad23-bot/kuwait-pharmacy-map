import json,sys,csv
W=sys.argv[1];S='/private/tmp/claude-501/s/382520373341/scratchpad/build'
h=open(f'{S}/index.html',encoding='utf-8').read()
B=open(f'{S}/basemap.json',encoding='utf-8').read();P=open(f'{S}/pharmacies.json',encoding='utf-8').read()
marker='<script>\n{';assert h.count(marker)==1
safe=lambda s:s.replace('</','<\\/')
open(f'{W}/kuwait_pharmacy_map.html','w',encoding='utf-8').write(h.replace(marker,'<script>window.__DATA={B:'+safe(B)+',P:'+safe(P)+'};</script>\n'+marker))
d=json.loads(P)
L={'':'عادية','coop':'جمعية تعاونية','mall':'مجمع تجاري','hospital':'مستشفى','clinic':'عيادة / مركز طبي','airport':'مطار','university':'جامعة'}
w=csv.writer(open(f'{W}/kuwait_pharmacies.csv','w',encoding='utf-8-sig',newline=''))
w.writerow(['id','الاسم بالعربي','Name (EN)','المنطقة','lat','lon','الهاتف','نوع الموقع (مستنتج)','سبب التصنيف','عدد الصيدليات خلال 1000م','أقرب صيدلية (م)','المصدر','رابط خرائط جوجل'])
for o in d: w.writerow([o['id'],o['name_ar'],o['name_en'],o['area'],o['lat'],o['lon'],o['phone'],L[o['exempt']],o['exempt_why'],len(o['nb']),o['nearest'] or '','+'.join(o['src']),f"https://www.google.com/maps/search/?api=1&query={o['lat']},{o['lon']}"])
print(len(d))
