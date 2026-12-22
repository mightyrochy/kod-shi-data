from urllib.parse import urlsplit
import gzip,json,hashlib,sys,subprocess,re
import xml.etree.ElementTree as ET
sys.path[:0]=['/tmp/w/колір','/tmp/w/головна/джерела']
import проба
from concurrent.futures import ThreadPoolExecutor
А={}
for l in gzip.open('/tmp/w/головна/джерела/каталог_записи_речей_v2.jsonl.gz','rt'):
    i,z=json.loads(l); А[i]=z
ф={}
for _,e in ET.iterparse(gzip.open('/tmp/w/головна/каталог_повний.xml.gz')):
    if e.tag=='offer':
        i=e.get('id')+'@'+urlsplit(e.findtext('url') or '').hostname.removeprefix('www.'); ф[i]=([p.text for p in e.findall('picture')],e.findtext('name'),e.findtext('url')); e.clear()
print(len(ф),list(ф)[:3],list(А)[:3])
к=sorted((i for i in А if i in ф and А[i].get('опис') and ф[i][0]),key=lambda i:hashlib.md5(('сторінка40'+i).encode()).hexdigest())
в=[]
def тягни(i):
    for u in ф[i][0][:1]:
        п='фото/'+hashlib.md5(i.encode()).hexdigest()[:10]
        r=subprocess.run(['curl','-sSL','-m','30','-A','Mozilla/5.0','-o',п,'-w','%{http_code}',u],capture_output=True,text=True)
        return i,п,r.stdout,r.stderr[-150:]
with ThreadPoolExecutor(8) as p: р=list(p.map(тягни,к[:48]))
print([(x[2],x[3]) for x in р if x[2]!='200'])
ок=[x for x in р if x[2]=='200'][:40]
проба.прогін('E','стор',1,{x[0]:А[x[0]]['опис'] for x in ок}); проба.прогін('F','стор',1,{x[0]:А[x[0]]['опис'] for x in ок})
json.dump([dict(ід=i,фото=п,назва=ф[i][1],місце=А[i].get('місце'),опис=А[i]['опис'],код=А[i]['код'].get('colour'),слова=А[i]['код'].get('colour_regions'),назв=А[i].get('названі_кольори')) for i,п,_,_ in ок],open('речі.json','w'),ensure_ascii=False,indent=1); print(len(ок))
