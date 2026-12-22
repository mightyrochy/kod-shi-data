"""Якими словами описи каталогу звуть головний колір: перші слова кольору в colour_regions; і вимір каталогу до них."""
import gzip,json,re,sys
from collections import Counter,defaultdict
from statistics import median
sys.path[:0]=['/tmp/w/головна/джерела']
from ядро.вимір_кольору import hx,de00
Н='black white off-white cream ivory milky ecru beige nude oatmeal greige sand stone taupe mushroom camel tan caramel cognac latte cappuccino mocha cocoa coffee brown chocolate espresso chestnut walnut rust terracotta brick copper ginger red scarlet crimson cherry burgundy wine oxblood maroon bordeaux marsala raspberry pink blush rose fuchsia magenta coral salmon peach apricot orange tangerine yellow lemon mustard ochre gold golden champagne khaki olive moss sage pistachio lime green emerald forest bottle mint teal turquoise aqua petrol blue sky powder baby denim indigo cobalt royal cornflower periwinkle navy midnight lilac lavender mauve purple violet plum aubergine eggplant grey gray charcoal graphite silver slate anthracite pearl'.split()
М='very pale light soft muted dusty mid medium warm cool deep dark bright vivid saturated rich hot neon pastel heathered faded washed deep-toned'.split()
сл=set(Н)|{x+'y' for x in()}
def фраза(т):
    т=т.lower(); т=re.sub(r'^[^:]{0,20}ground[^:]{0,12}:','',т)
    w=re.findall(r'[a-z]+',т.replace('off-white','offwhite').replace('off white','offwhite'))
    for k,x in enumerate(w):
        if x=='offwhite' or x in сл:
            a=k
            while a>0 and w[a-1] in М: a-=1
            b=k
            while b+1<len(w) and (w[b+1] in сл or w[b+1]=='offwhite'): b+=1
            return ' '.join(w[a:b+1]),x if b==k else w[b]
зб=json.load(gzip.open('/tmp/w/головна/джерела/каталог_збагачення.json.gz'))
ф=Counter(); г=Counter(); в=defaultdict(list)
for l in gzip.open('/tmp/w/головна/джерела/каталог_записи_речей_v2.jsonl.gz','rt'):
    i,z=json.loads(l); r=z['код'].get('colour_regions')
    if not isinstance(r,str) or r=='невідомо': continue
    x=фраза(r)
    if not x: continue
    ф[x[0]]+=1; г[x[1]]+=1
    h=((зб.get(i) or {}).get('колір_основний') or {}); 
    if h.get('hex') and (h.get('частка') or 0)>=.7 and (зб[i].get('впевненість') or 0)>=.7: в[x[0]].append(hx(h['hex']))
if __name__=='__main__':
    print(sum(ф.values()),len(ф)); print(г.most_common())
    for p,n in ф.most_common(230):
        v=в[p]
        if v:
            m=[round(median(q[j] for q in v)) for j in range(3)]; print(p,n,len(v),m,'розкид',round(median(de00(m,q) for q in v),1),sep='; ')
        else: print(p,n,0,sep='; ')
