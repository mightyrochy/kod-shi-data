"""Кадр образу на одній згенерованій жінці через міст. python3 -I kadr.py base | <NNА|NNБ> [примітка до переробки]"""
import base64,io,json,subprocess,sys,time,re,urllib.request,urllib.parse
from pathlib import Path
from PIL import Image,ImageOps
T=Path('/tmp/kadry'); OUT=T/'kadry'; OUT.mkdir(exist_ok=True); CACHE=T/'foto'; CACHE.mkdir(exist_ok=True)
URL='https://lyusterko-mist.mighty-rochy.workers.dev/'; M='gpt-image-2.6-sunburst'; CAP=6.0; LOG=T/'vyklyky.jsonl'
def spent(): return sum(json.loads(l).get('usd') or 0 for l in LOG.read_text().splitlines()) if LOG.exists() else 0
def b64(im,q=82):
    b=io.BytesIO(); im.save(b,'JPEG',quality=q); return base64.b64encode(b.getvalue()).decode()
def block(d): return {'type':'image','source':{'type':'base64','media_type':'image/jpeg','data':d}}
def call(tag,imgs,text,note=''):
    if spent()>CAP-0.13*3: sys.exit('СТОП: стеля грошей')
    body={'model':M,'max_tokens':4000,'messages':[{'role':'user','content':[*map(block,imgs),{'type':'text','text':text}]}]}
    t=time.time(); p=subprocess.run(['curl','-s','-m','300','-D','-','-X','POST','-H','Origin: https://mightyrochy.github.io','-H','Content-Type: application/json','--data-binary','@-',URL],input=json.dumps(body).encode(),capture_output=True).stdout
    i=p.rfind(b'\r\n\r\n'); head,raw=p[:i].decode('utf8','replace'),p[i+4:]
    code=int(re.findall(r'HTTP/\S+ (\d+)',head)[-1]); h=dict(re.findall(r'(?im)^(x-[\w-]+|retry-after): (.*?)\r?$',head))
    rec=dict(tag=tag,code=code,sec=round(time.time()-t,1),left=h.get('x-runs-left'),usd=float(h['x-cost-usd']) if re.fullmatch(r'[\d.]+',h.get('x-cost-usd','')) else None,note=note,imgs=len(imgs),prompt=text)
    f=None
    try:
        d=json.loads(raw)
        if rec['usd'] is None: rec['usd']=d.get('_вартість_usd')
        im=next((c for c in d.get('content') or [] if c.get('type')=='image'),None)
        if im:
            n=1+len(list(OUT.glob(tag+'-*.png'))); f=OUT/f'{tag}-{n}.png'
            Image.open(io.BytesIO(base64.b64decode(im['source']['data']))).convert('RGB').save(f); rec['file']=f.name
        else: rec['err']=json.dumps(d,ensure_ascii=False)[:600]
    except Exception as e: rec['err']=raw[:400].decode('utf8','replace')+' '+repr(e)
    with LOG.open('a') as w: w.write(json.dumps(rec,ensure_ascii=False)+'\n')
    print({k:v for k,v in rec.items() if k!='prompt'},'разом $',round(spent(),3)); return f
def photo(urls):
    for u in urls:
        c=CACHE/(re.sub(r'\W','_',u)[-90:]+'.jpg')
        if not c.exists():
            try:
                q=urllib.request.Request(urllib.parse.quote(u,safe=':/?=&%#'),headers={'User-Agent':'Mozilla/5.0'})
                Image.open(io.BytesIO(urllib.request.urlopen(q,timeout=40).read(15_000_000))).convert('RGB').save(c,quality=93)
            except Exception as e: print('фото не взято',type(e).__name__); continue
        return Image.open(c).convert('RGB')
    return None
SLOT={'верхній_шар':'outer layer','сукня':'dress','комплект':'suit / set','верх':'top','низ':'bottom','взуття':'shoes','сумка':'bag','головний_убір':'headwear','шарф':'scarf','сережки':'earrings','намисто':'necklace','кольє':'necklace','браслет':'bracelet','пояс':'belt','рукавички':'gloves'}
DROP=('dressiness','character','presence','warms','season','rain and snow','wind','style','fits under','removable','adds width','vertical lines','stride','worn as','purpose','logo','place','eye goes','stretch','holds shape','origin','carried')
def tuck(i): return i['slot']=='верх' and not i['own'] and 'лонгслів' not in i['name'] and any(w in i['name'] for w in('сорочка','блуз','топ'))
def facts(r,t=False):
    keep=[]
    for l in r.split('\n'):
        if l[:2]=='c ': continue
        if l[:2]=='d ': keep.append(re.sub(r'^d (.+?) at (.+?), (main|at once|up close): ',r'\2: ',l) if l[0]=='d' else 'colour '+l.split(':')[-1].strip()+' ('+l[2:].split(',')[0]+', '+l.split(',')[1].strip()+')')
        elif l.startswith('more:'): keep.append(l[5:].strip())
        else: keep+=[p.strip() for p in l.split(' | ') if p.strip() and not p.strip().startswith(DROP) and '?' not in p]
    h=re.search(r'(?:^|\n| \| )hem ([^|\n]+)',r)
    if t: keep=[k for k in keep if not re.search(r'hem|bottom edge|shirttail',k)]; h=None
    return ('ITS HEM ENDS AT: '+h[1].strip().replace(' / ',' to ')+' — keep exactly this length on her. ' if h else '')+'; '.join(keep)
def base(note):
    c=Image.new('RGB',(1024,1536),(226,226,224))
    return call('base',[b64(c)],"Photo 1 is an empty light grey studio backdrop. Create on it a photorealistic full-length studio photograph of one invented adult woman about 35 years old, not resembling any real or famous person. Average build, average height, calm neutral expression, light-brown hair pulled back into a low bun so both ears are visible, minimal makeup. She stands straight facing the camera, weight even on both feet, feet slightly apart, arms relaxed and slightly away from the body, hands empty and visible. She wears a plain light-grey crew-neck T-shirt, plain light-grey straight trousers and plain white flat shoes. Soft even daylight, plain seamless light grey background, soft shadow under the feet. The whole figure from the top of the head to below the shoes is inside the frame with a margin of about 6 percent above and below. Portrait 2:3, one frame, no text.",note)
def frame(tag,note):
    o=json.loads((T/'obrazy.json').read_text())[tag]; B=Image.open(T/'zhinka.png').convert('RGB')
    order=['сукня','комплект','верх','низ','верхній_шар','взуття','головний_убір','шарф','сумка','намисто','кольє','сережки','браслет','пояс','рукавички']
    its=sorted(o['items'],key=lambda i:order.index(i['slot']) if i['slot'] in order else 99); withp,without=[],[]
    for i in its:
        im=Image.open(T/'bluzka.jpg').convert('RGB') if i['own'] and i['slot']=='верх' else photo(i['photos'])
        if i['name'].startswith('коричневий комплект із сукні'):
            q=photo(i['photos'][2:]); W=Image.new('RGB',(im.width+q.width,max(im.height,q.height)),'white'); W.paste(q,(0,0)); W.paste(im,(q.width,0)); im=W
        if im is None and i['photos']: sys.exit('нема фото '+i['id'])
        (withp if im else without).append((i,im))
    side=640; BA=json.loads((T/'barva.json').read_text())
    while True:
        enc=[]
        for i,im in withp:
            j=im.copy(); j.thumbnail((side if i['slot'] in('сукня','комплект','верх','низ','верхній_шар','шарф') else side*7//10,)*2,Image.LANCZOS); enc.append(b64(j))
        bb=b64(B.resize((768,1152),Image.LANCZOS),88); ff=b64(B.crop((372,40,652,320)).resize((640,640),Image.LANCZOS),90)
        if sum(map(len,enc))+len(bb)+len(ff)<560000: break
        side-=60
    have=lambda x: any(i["slot"]==x for i in its)
    L=["Photo 1 is an invented, computer-generated woman in a studio. Dress her in the complete outfit listed below. Her face, hair, body, pose, light, background, framing and scale stay exactly as on photo 1; only the clothes, shoes and accessories change. Remove the grey T-shirt, grey trousers and white shoes of photo 1.",
       "Photo 2 is a close-up of the face of the same woman. The face in the result is this very face: the same age, about 35 to 40, the same natural skin texture with fine lines and slight redness, the same warm brown eyes, brows, nose, thin lips, jaw and face width. Do not make her younger, smoother, slimmer or more made-up. Under a hat the hair stays pulled back.",
       "COLOUR: the photo of each item alone decides its colour. Reproduce the exact hue, undertone and depth seen on the photo: a white with a bluish tint stays bluish, a blue-grey stays blue-grey, a cream stays cream, a near-black stays near-black. Do not neutralise, warm up, lighten or darken it.",
       "Items on the attached photos. From each photo take only the named item; ignore the other clothes, the model and the background. Draw its exact colour, cut, length, fabric and details as on its photo:"]
    L+=[f"- photo {n}: {SLOT.get(i['slot'],'item')} — {'COLOUR AS SEEN ON ITS PHOTO: '+BA[k]+'. ' if (k:='bluzka' if i['own'] else i['id']) in BA else ''}{'TUCKED INTO THE WAISTBAND, its hem is not visible. ' if tuck(i) else ''}{facts(i['record'],tuck(i)) or i['name']}" for n,(i,_) in enumerate(withp,3)]
    if without: L+=["Items without a photo, draw them from the words:"]+[f"- {EXTRA.get(i['name'],i['name'])}" for i,_ in without]
    L+=["She wears every listed item and nothing else: no other clothes, jewellery, belt, hat, glasses or bag.",
        "The same wearing rules hold for every outfit: a shirt or blouse with a woven body is tucked into the waistband; a blouse with a gathered elastic hem, knitwear, sweatshirts, T-shirts and tops hang over the waistband at their own length; hoods are down; belts that belong to trousers or dresses are fastened. Coats, jackets and other outer layers are worn open, unfastened, so that the clothes underneath are clearly seen. If a jacket and a coat are both listed, the jacket is under the coat, both open. The two fronts of every open garment hang clearly apart, at least a hand's width, with the clothes underneath visible from neck to hem; a cardigan or jacket under a coat is open in the same way; a double-breasted jacket is one open layer, not a vest under a jacket. An open garment keeps its buttons, zip, pockets and lapels as on the photo, and its own belt hangs loose from its loops. Lengths, colour depth (very dark stays very dark) and trouser length are the same as on the photos. Shoes keep the exact heel height, toe and sole of their photo; a flat shoe stays flat. Her eyes are brown as on photo 1; the figure keeps the scale of photo 1, with the same margins above the head and below the feet.",
        "A bag is held low at her side in her left hand by its handle or strap, not covering the clothes, with nothing on it that is not on its photo or in its description." + (" Gloves are on the hands." if have("рукавички") else " No gloves: bare hands.") + (" A scarf is wrapped around the neck so that its ends hang no lower than the hips and the top under it stays visible." if have("шарф") else " No scarf or shawl: the neck is as the clothes leave it.") + ("" if have("головний_убір") else " No hat.") + ("" if have("сережки") else " No earrings."),
        "An umbrella is closed and held in the free hand." if any('парасол' in i['name'] for i,_ in without) else "",
        "Photorealistic, one frame, one woman, full length from head to shoes, both shoes fully visible, portrait 2:3, no text or logos added."]
    if note: L+=["The previous attempt was wrong, correct this: "+note]
    return call(tag,[bb,ff,*enc],'\n'.join(x for x in L if x),note)
EXTRA={'чоботи':'her own suede boots, plain, mid-brown (about #6b4a35), ankle-high, low heel, round toe'}
if __name__=='__main__':
    a=sys.argv[1]; n=' '.join(sys.argv[2:]); base(n) if a=='base' else frame(a,n)
