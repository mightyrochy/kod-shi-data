"""Тон шкіри обличчя й шиї — як на основі. python3 -I ton.py кадр.png … (править на місці)"""
import sys
import numpy as np
from PIL import Image,ImageDraw,ImageFilter
B=np.asarray(Image.open('/tmp/kadry/zhinka.png').convert('RGB'),float)
def cheeks(a,cx,cy): # щоки й ніс відносно центру обличчя (507,190)
    return np.median(np.concatenate([a[cy+y-6:cy+y+7,cx+x-6:cx+x+7].reshape(-1,3) for x,y in((-32,10),(32,10),(0,-4),(0,48))]),0)
T=cheeks(B,507,190)
for f in sys.argv[1:]:
    a=np.asarray(Image.open(f).convert('RGB'),float)
    from importlib.machinery import SourceFileLoader
    v,s,r,cx,cy=SourceFileLoader('l','/tmp/kadry/lytse.py').load_module().find(Image.open(f).convert('RGB')); cx,cy=round(cx),round(cy)
    F=cheeks(a,cx,cy); g=T/F
    M=Image.new('L',(a.shape[1],a.shape[0]),0); ImageDraw.Draw(M).ellipse((cx-85,cy-95,cx+85,cy+125),fill=255)
    m=np.asarray(M.filter(ImageFilter.GaussianBlur(8)),float)/255
    L=a.sum(2)+1; ch=a/L[...,None]; fc=F/F.sum(); d=np.sqrt(((ch-fc)**2).sum(2)); lum=L/F.sum()
    w=np.clip(1.6-d/.03,0,1)*np.clip((lum-.25)/.2,0,1)
    w=np.asarray(Image.fromarray((w*255).astype('uint8')).filter(ImageFilter.GaussianBlur(1.5)),float)/255*m
    out=np.clip(a*(1+w[...,None]*(g-1)),0,255).astype('uint8'); Image.fromarray(out).save(f); print(f.split('/')[-1],np.round(g,2))
