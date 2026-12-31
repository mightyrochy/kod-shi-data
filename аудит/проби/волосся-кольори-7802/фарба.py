"""Перефарбовує волосся вигаданих портретів за маскою: пасма, кінці, коріння, біля обличчя, усе."""
import sys; sys.path.insert(0,'/tmp/w/порт')
import numpy as np
from PIL import Image, ImageFilter
from маска import маска
def lab(a):
    a=a/255.; a=np.where(a<=.04045,a/12.92,((a+.055)/1.055)**2.4)
    x=a@np.array([[.4124,.2126,.0193],[.3576,.7152,.1192],[.1805,.0722,.9505]])/np.array([.9505,1,1.089])
    f=np.where(x>.008856,np.cbrt(x),7.787*x+16/116); return np.stack([116*f[...,1]-16,500*(f[...,0]-f[...,1]),200*(f[...,1]-f[...,2])],-1)
def rgb(l):
    y=(l[...,0]+16)/116; f=np.stack([y+l[...,1]/500,y,y-l[...,2]/200],-1)
    x=np.where(f>.2069,f**3,(f-16/116)/7.787)*np.array([.9505,1,1.089])
    a=x@np.array([[3.2406,-.9689,.0557],[-1.5372,1.8758,-.2040],[-.4986,.0415,1.0570]]); a=np.clip(a,0,1)
    return (np.where(a<=.0031308,a*12.92,1.055*a**(1/2.4)-.055)*255).round().astype('uint8')
def м(g,r): return np.asarray(Image.fromarray((np.clip(g,0,1)*255).astype('uint8')).filter(ImageFilter.GaussianBlur(r)),np.float32)/255
def фарба(p,як,ціль,контраст=.8,зерно=3):
    im,m=маска(p); W,H=im.size
    h=np.asarray(Image.fromarray((m[...,1]*255).astype('uint8')).resize(im.size,Image.BICUBIC),np.float32)/255
    ob=np.asarray(Image.fromarray(((m.argmax(-1)==3)*255).astype('uint8')).resize(im.size),np.float32)>127
    h=np.clip((h-.35)/.4,0,1); L=lab(np.asarray(im,np.float32)); yy,xx=np.mgrid[:H,:W].astype(np.float32)
    ys=np.where((h>.5).any(1))[0]; y0,y1=ys[0],ys[-1]; t=(yy-y0)/(y1-y0)
    fy,fx=np.where(ob); cx=fx.mean(); fw=np.ptp(fx)/2; fyt,fyb=fy.min(),fy.max(); r=np.random.default_rng(зерно)
    if як=='кінці': w=np.clip((t-.52)/.22,0,1)
    elif як=='коріння':
        верх=np.array([np.argmax(h[:,x]>.5) if (h[:,x]>.5).any() else H for x in range(W)],np.float32); w=1-np.clip((yy-верх[None])/ (H*.075)-.35,0,1)
        w=w*(np.abs(xx-cx)<fw*1.15)
    elif як=='пасма':
        # смуги вздовж волосся: горизонтальний шум, розтягнутий по висоті
        n=r.random((5,260)); n=np.asarray(Image.fromarray((n*255).astype('uint8')).resize((W,H),Image.BICUBIC),np.float32)/255; w=.75*np.clip((n-.5)/.3,0,1)*np.clip((t-.04)/.12,0,1)
    elif як=='лице': хв=np.interp(yy[:,0],np.linspace(0,H,24),r.random(24)*.16)[:,None]; w=np.clip(1.25-np.abs(np.abs(xx-cx)-fw*(1.0+хв))/(fw*.17),0,1)*np.clip((yy-fyt)/(.16*H),0,1)*(.65+.35*np.asarray(Image.fromarray((r.random((4,200))*255).astype('uint8')).resize((W,H),Image.BICUBIC),np.float32)/255)
    else: w=np.ones((H,W),np.float32)
    w=(м(w,2.5)*h)[...,None]; мас=h>.7
    c=np.median(L[мас&(w[...,0]>.4)],0); n=L.copy(); n[...,0]=np.clip(ціль[0]+(L[...,0]-c[0])*контраст,2,97)
    k=np.clip(n[...,0]/max(ціль[0],1),.5,1.15); n[...,1]=ціль[1]*k; n[...,2]=ціль[2]*k
    return Image.fromarray(rgb(L*(1-w)+n*w))
Н={ 'мелір-темна':('ж2','пасма',(70,6,26)),'мелір-русява':('ж11','пасма',(82,2,20)),
 'омбре-русяве':('ж11','кінці',(80,3,24)),'омбре-ж2':('ж2','кінці',(74,6,28)),
 'коріння':('ж1','коріння',(20,3,5)),'сиві-скроні':('ж2','лице',(76,0,2)),
 'рожеве':('ж1','усе',(62,48,-4)),'сині-кінці':('ж3','кінці',(38,2,-40)),'світлі-біля-обличчя':('ж2','лице',(78,4,24)),'зелене':('ж8','усе',(45,-34,14))}
if __name__=='__main__':
    import os; os.makedirs('/tmp/w/порт/к',exist_ok=True); ряд=[]
    for n,(ж,як,ц) in Н.items():
        i=фарба(f'/tmp/w/порт/ж/{ж}-портрет.jpg',як,ц); i.save(f'/tmp/w/порт/к/{n}.jpg',quality=92); i=i.copy(); i.thumbnail((380,512)); ряд.append(i)
    w=Image.new('RGB',(380*5,512*2)); [w.paste(i,(380*(k%5),512*(k//5))) for k,i in enumerate(ряд)]; w.save('/tmp/w/порт/к_усі.jpg',quality=88)
