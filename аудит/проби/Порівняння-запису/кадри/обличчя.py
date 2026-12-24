"""Обличчя жінки-основи — в кадр: пошук місця (масштаб, зсув, нахил) за кореляцією, вклейка з м'яким краєм і тоном кадру.
python3 -I lytse.py вхід.png вихід.png"""
import sys,math
import numpy as np
from PIL import Image,ImageFilter
B=Image.open('/tmp/kadry/zhinka.png').convert('RGB')
# риси на основі: очі ~ (479,160),(536,160); рот ~ (507,218); підборіддя ~ (507,254)
C=(507,190); BOX=(456,140,558,236)
def gray(im): return np.asarray(im.convert('L').filter(ImageFilter.GaussianBlur(1)),float)
def ncc(a,b):
    a=a-a.mean(); b=b-b.mean(); return (a*b).sum()/math.sqrt((a*a).sum()*(b*b).sum()+1e-9)
def warp(im,s,r,cx,cy,size):
    # точка C основи -> (cx,cy) кадру
    k=math.cos(r)/s; m=math.sin(r)/s
    return im.transform(size,Image.AFFINE,(k,m,C[0]-k*cx-m*cy,-m,k,C[1]+m*cx-k*cy),Image.BICUBIC)
def find(F):
    G=gray(F); best=(-1,)
    def score(s,r,cx,cy):
        w,h=int(102*s),int(96*s); x0,y0=round(cx-51*s),round(cy-50*s)
        if x0<0 or y0<0 or y0+h>G.shape[0] or x0+w>G.shape[1]: return -1
        k=math.cos(r)/s; m=math.sin(r)/s; ox,oy=x0-cx,y0-cy
        T=Bg.transform((w,h),Image.AFFINE,(k,m,C[0]+k*ox+m*oy,-m,k,C[1]-m*ox+k*oy),Image.BILINEAR)
        return ncc(np.asarray(T,float),G[y0:y0+h,x0:x0+w])
    for s in np.arange(.8,1.3,.05):
        for cy in range(110,260,5):
            for cx in range(470,550,5):
                v=score(s,0,cx,cy)
                if v>best[0]: best=(v,s,0,cx,cy)
    for ds,dr,d in((.02,.02,2),(.01,.01,1),(.005,.005,.5)):
        for _ in range(3):
            v,s,r,cx,cy=best
            for a in(-ds,0,ds):
                for b in(-dr,0,dr):
                    for x in(-d,0,d):
                        for y in(-d,0,d):
                            q=score(s+a,r+b,cx+x,cy+y)
                            if q>best[0]: best=(q,s+a,r+b,cx+x,cy+y)
    return best
Bg=B.convert('L').filter(ImageFilter.GaussianBlur(1))
def put(fi,fo):
    F=Image.open(fi).convert("RGB"); v,s,r,cx,cy=map(float,find(F)); W=warp(B,s,r,cx,cy,F.size)
    M=Image.new('L',B.size,0); from PIL import ImageDraw
    d=ImageDraw.Draw(M); d.ellipse((455,137,559,252),fill=255); d.rectangle((0,0,1024,140),fill=0)
    m=warp(M,s,r,cx,cy,F.size).filter(ImageFilter.GaussianBlur(5*s)); a=np.asarray(m,float)[...,None]/255
    f=np.asarray(F,float); w=np.asarray(W,float); k=20*s
    # тон: різниця низьких частот у межах маски
    def low(x):
        n=np.dstack([np.asarray(Image.fromarray((x[...,i]*(a[...,0]>.05)).astype('float32')).filter(ImageFilter.GaussianBlur(k)) if False else blur(x[...,i]*(a[...,0]>.05),k)) for i in range(3)])
        return n/(blur((a[...,0]>.05).astype(float),k)[...,None]+1e-3)
    o=w+low(f)-low(w); out=np.clip(f*(1-a)+o*a,0,255).astype('uint8'); Image.fromarray(out).save(fo)
    print(fi.split('/')[-1],'збіг',round(v,3),'масштаб',round(s,3),'нахил',round(math.degrees(r),1),'центр',(round(cx),round(cy)))
def blur(x,k):
    n=int(k*3); g=np.exp(-np.arange(-n,n+1)**2/(2*k*k)); g/=g.sum()
    ys,xs=np.nonzero(MASKBOX) if False else (None,None)
    y=np.apply_along_axis(lambda v:np.convolve(v,g,'same'),0,x[40:420,330:690]); y=np.apply_along_axis(lambda v:np.convolve(v,g,'same'),1,y)
    o=np.zeros_like(x,float); o[40:420,330:690]=y; return o
if __name__=='__main__': put(sys.argv[1],sys.argv[2])
