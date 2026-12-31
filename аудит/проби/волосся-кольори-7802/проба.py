import json,sys,os,base64,io
from concurrent.futures import ThreadPoolExecutor
sys.path[:0]=['/tmp/w/чол/джерела','/tmp/w/чол/джерела/прилади']; os.chdir('/tmp/w/чол/джерела')
from виклик_запису import спитати
import міст_вхід, портрет_вхід
from PIL import Image
стать=os.environ.get('СТАТЬ','woman'); П=міст_вхід.промпт_кольору(стать)
def йди(a):
    p,k=a; im=Image.open(p).convert('RGB'); b=io.BytesIO(); im.save(b,'JPEG',quality=90)
    try: в=спитати('Follow the task in the message exactly. Return only the answer in the form it asks for.',[{'type':'image','source':{'type':'base64','media_type':'image/jpeg','data':base64.b64encode(b.getvalue()).decode()}},{'type':'text','text':П}])
    except Exception as e: return p,k,repr(e)[:200],None
    r=портрет_вхід.прийняти_колір(в); return p,k,r,в
ф=sys.argv[2:]; N=int(sys.argv[1])
with ThreadPoolExecutor(5) as e, open('/tmp/w/порт/відповіді.jsonl','a') as f:
    for p,k,r,в in e.map(йди,[(x,k) for x in ф for k in range(N)]):
        n=os.path.basename(p)[:-4]
        if в is None: print(n,k,r); continue
        q=(r['колорит'] or {}).get('поля') or {}; f.write(json.dumps([n,k,r,в],ensure_ascii=False)+'\n')
        print(n,k,r['стан'],r['відмова'] or '',q.get('hair_depth'),q.get('hair_tone'),q.get('hair_grey'),[tuple(x.values()) for x in q.get('hair_more') or []],(r['зразки'] or {}).get('волосся_частини'),в[в.find('hair_more'):][:230].replace(chr(10),' ') if 'natural' in в else '',flush=True)
