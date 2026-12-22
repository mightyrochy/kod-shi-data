import json,sys
from PIL import Image,ImageDraw,ImageFont
sys.path[:0]=['/tmp/w/головна/джерела']
from ядро.відтінки import ВІДТІНКИ
from ядро.вимір_кольору import *
import ядро.вимір_кольору as вк
print([x for x in dir(вк) if not x.startswith('_')])
р=json.load(open('речі.json')); E=json.load(open('/tmp/w/колір/в/E_стор_1.json'))['в']; F=json.load(open('/tmp/w/колір/в/F_стор_1.json'))['в']
P={a:c for a,b,c in json.load(open('/tmp/w/колір/назви2.json'))}
def rgb(l):
    L,a,b=l; y=(L+16)/116;x=y+a/500;z=y-b/200
    q=lambda t:t**3 if t>6/29 else 3*(6/29)**2*(t-4/29)
    X,Y,Z=.95047*q(x),q(y),1.08883*q(z)
    m=[3.2406*X-1.5372*Y-.4986*Z,-.9689*X+1.8758*Y+.0415*Z,.0557*X-.2040*Y+1.0570*Z]
    return tuple(round(255*max(0,min(1,12.92*c if c<=.0031308 else 1.055*c**(1/2.4)-.055))) for c in m)
json.dump({k:'#%02x%02x%02x'%rgb(v) for k,v in P.items()},open('hex.json','w'))
if __name__=='__main__':
  for с in range(2):
    им=Image.new('RGB',(5*330,4*330),'white'); d=ImageDraw.Draw(им)
    for n,x in enumerate(р[с*20:с*20+20]):
        X,Y=(n%5)*330,(n//5)*330; f=Image.open(x['фото']).convert('RGB'); f.thumbnail((200,290)); им.paste(f,(X,Y+18)); d.text((X,Y+2),str(с*20+n+1),fill='black')
        c=x['код'] if isinstance(x['код'],list) else []
        for j,q in enumerate(c[:4]):
            h=ВІДТІНКИ.get(q.get('shade')); d.rectangle((X+205,Y+20+j*34,X+260,Y+50+j*34),fill=h['hex'] if h else 'white',outline='black')
        for j,q in enumerate((E.get(x['ід']) if isinstance(E.get(x['ід']),list) else [])[:4]):
            if q.get('name') in P: d.rectangle((X+268,Y+20+j*34,X+323,Y+50+j*34),fill=rgb(P[q['name']]),outline='black')
            d.text((X+205,Y+165+j*14),str(q.get('name'))[:20],fill='black')
        for j,q in enumerate(c[:4]): d.text((X+205,Y+225+j*14),str(q.get('shade'))[:20],fill='gray')
    им.save(f'аркуш{с}.png')
  for n,x in enumerate(р,1): print(n,x['ід'],x['місце'],'|',str(x['слова'])[:150])
