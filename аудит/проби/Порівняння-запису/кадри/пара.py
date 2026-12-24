"""Картинка пари з двох готових кадрів: номер, слова дня з погодою, А і Б поруч. python3 -I para.py NN кадрА кадрБ вихід"""
import sys,json,re
from PIL import Image,ImageDraw,ImageFont
sys.path.insert(0,'/tmp/porivn/аудит/проби/Порівняння-запису')
from дні import ДНІ
n,a,b,out=sys.argv[1:]; sc=json.load(open('/tmp/kadry/obrazy.json'))[n+'А']['scene']; d=next(x for x in ДНІ if x['сцена']==sc)
F=lambda s: ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',s)
W,G=1600,20; w=(W-G)//2; im=Image.new('RGB',(W,2200),'white'); dr=ImageDraw.Draw(im); y=16
def text(t,s,x,width,y):
    line=''
    for word in t.split()+[None]:
        if word is None or dr.textlength((line+' '+word).strip(),font=F(s))>width:
            dr.text((x+width/2,y),line,font=F(s),fill=(25,25,25),anchor='ma'); y+=int(s*1.3); line=word or ''
        else: line=(line+' '+word).strip()
    return y
y=text(f'Пара {int(n)}',56,0,W,y); y=text(f"«{d['слова']}»",44,20,W-40,y+4); y=text('Погода: '+d['погода'],40,20,W-40,y)+8
bot=0
for k,(l,p) in enumerate((('А',a),('Б',b))):
    x=k*(w+G); yy=text(l,90,x,w,y); f=Image.open(p).convert('RGB'); f=f.resize((w,round(f.height*w/f.width)),Image.LANCZOS); im.paste(f,(x,yy+6)); bot=max(bot,yy+6+f.height)
im.crop((0,0,W,bot)).save(out,'JPEG',quality=90); print(out,W,bot)
