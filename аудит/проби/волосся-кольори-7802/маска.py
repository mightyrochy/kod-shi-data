import sys,glob,numpy as np
from PIL import Image
from ai_edge_litert.interpreter import Interpreter
it=Interpreter('/tmp/w/порт/модель/seg.tflite'); it.allocate_tensors()
i,o=it.get_input_details()[0],it.get_output_details()[0]
def маска(p):
    im=Image.open(p).convert('RGB'); a=np.asarray(im.resize((256,256),Image.BILINEAR),np.float32)/255
    it.set_tensor(i['index'],a[None]); it.invoke(); s=it.get_tensor(o['index'])[0]
    e=np.exp(s-s.max(-1,keepdims=True)); return im,e/e.sum(-1,keepdims=True)
if __name__=='__main__':
    ряд=[]
    for p in sorted(glob.glob('/tmp/w/порт/ж/*.jpg')):
        im,m=маска(p); print(p[-20:],im.size,m.argmax(-1).__eq__(1).mean().round(3),m.argmax(-1).__eq__(3).mean().round(3))
        h=np.asarray(Image.fromarray((m[...,1]*255).astype('uint8')).resize(im.size,Image.BICUBIC))
        x=np.asarray(im).copy(); x[...,0]=np.maximum(x[...,0],h//2)
        t=Image.new('RGB',(480,320)); a=im.copy(); a.thumbnail((240,320)); b=Image.fromarray(x); b.thumbnail((240,320)); t.paste(a,(0,0)); t.paste(b,(240,0)); ряд.append(t)
    w=Image.new('RGB',(480*4,320*((len(ряд)+3)//4)))
    for k,t in enumerate(ряд): w.paste(t,(480*(k%4),320*(k//4)))
    w.save('/tmp/w/порт/усі.jpg',quality=85)
