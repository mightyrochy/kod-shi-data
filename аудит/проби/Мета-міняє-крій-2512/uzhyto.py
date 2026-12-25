import sys,glob,json,re
sys.path[:0]=['/tmp/sp']
from meta_an import J
D=sys.argv[1]; П={}
for f in glob.glob(f'{D}/*__нове.json'):
    d=json.load(open(f)); П[f.split('/')[-1].split('__')[0]]={r[0]:{к:с.split(', ') for ч in n.split(': ',1)[1].split('; ') for к,с in [ч.split(' in its tone ')]} for r in d['q']['pool']['rows'] for n in r[-1] if n.startswith('for the longer line')}
for в in sys.argv[2].split(','):
    a=[0,0];b=[0,0]; низів=0; образів=0
    for f in sorted(glob.glob(f'{D}/*__{в}.json')):
        i=f.split('/')[-1].split('__')[0]; d=json.load(open(f))
        for o in J(d['r']['text'])['outfits']:
            образів+=1
            for x in o['items']:
                p=П[i].get(x)
                if p:
                    низів+=1
                    if 'shoes' in p: a[1]+=1; a[0]+=bool(set(p['shoes'])&set(o['items']))
                    if 'tops' in p: b[1]+=1; b[0]+=bool(set(p['tops'])&set(o['items']))
    print(в,'образів',образів,'низ із позначкою',низів,'взуття в тон',a,'верх у тон',b)
