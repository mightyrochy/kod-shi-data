import re,collections,json
txt=open('/tmp/тиждень/raw.txt',encoding='utf-8').read()
cs=[]
for blk in txt.split('\n@')[0:]:
    blk=blk.lstrip('@')
    lines=blk.split('\n')
    h,d,s=lines[0].split('|',2)
    files=[l for l in lines[1:] if l.strip()]
    cs.append(dict(h=h,d=d,s=s,f=files))
import glob,os
drop=set();over={}
for p in glob.glob('/tmp/скр/comp_*'):
    m=p.split('_')[-1]
    drop|=set(open(p).read().split())
    over[m]=[l for l in open('/tmp/скр/files_'+m).read().split('\n') if l]
cs=[c for c in cs if c['h'] not in drop]
for c in cs:
    for m,f in over.items():
        if c['h'].startswith(m): c['f']=f
RULES={'AGENTS.md','CLAUDE.md','GEMINI.md','аудит/МЕНЕДЖЕР.md','аудит/ДИСПЕТЧЕР.md','аудит/ВИКОНАВЕЦЬ.md','аудит/ПЕРЕВІРКА.md','аудит/НОУТБУК.md','аудит/CHATGPT.md','аудит/КОД.md','аудит/МОДЕЛІ.md','аудит/ПРОДУКТ.md'}
def isrule(f): return f in RULES or (f.startswith('аудит/адаптери/') and f.endswith('.md') and f.count('/')==2)
def isprod(f):
    if f.startswith('zhnyvarka/'): return True
    if f.startswith('джерела/'):
        if f.startswith('джерела/прилади/') or f.startswith('джерела/аудит/'): return False
        b=f.split('/')[-1]
        if b.startswith('тест_') or '/тести/' in f: return False
        return True
    return False
def istool(f):
    return f.startswith(('джерела/','.github/','.claude/','аудит/адаптери/gemini/')) or '/тести/' in f or f.split('/')[-1].startswith('тест_') or f.startswith('аудит/адаптери/') and not f.endswith('.md')
cnt=collections.Counter();prod=[];rc=collections.Counter();ro=0;rows=[]
for c in cs:
    if c['s'].startswith('збірка'): c['cl']='збірка'
    else:
        F=c['f']
        if any(isprod(f) for f in F): c['cl']='продукт'
        elif F and all(istool(f) for f in F) : c['cl']='прилади й CI'
        elif any(isrule(f) for f in F): c['cl']='правила'
        elif any(istool(f) for f in F): c['cl']='прилади й CI'
        else: c['cl']='документи'
        if 'аудит/РІШЕННЯ_ВЛАСНИКА.md' in F: ro+=1
        for f in set(F):
            if isrule(f): rc[f]+=1
    cnt[c['cl']]+=1
    rows.append(c)
fold=sum(1 for c in cs if c['s'].startswith('дошка й паспорти: згорнуто'));print('fold',fold)
json.dump(rows,open('/tmp/тиждень/rows.json','w'),ensure_ascii=False)
print(cnt,len(cs),ro);print(rc)
nof=[c['s'] for c in cs if not c['f'] and c['cl']!='збірка'];print('nofiles',len(nof),nof[:5])
P=[c for c in cs if c['cl']=='продукт']
def pr(s):
    m=re.search(r'#(\d+)',s);return m.group(1) if m else '?'
out=[]
for c in P:
    pf=[f for f in c['f'] if isprod(f)]
    dirs=collections.Counter((f.split('/')[1] if f.count('/')>=2 else 'корінь') if f.startswith('джерела/') else f.split('/')[0] for f in pf)
    d=c['d'];c.update(n=len(pf),dirs=dirs,pr=pr(c['s']))
    c['dd']=f"{d[8:10]}.{d[5:7]} {d[11:16]}"
dayc=collections.Counter(c['d'][:10] for c in P)
open('/tmp/тиждень/продукт.md','w').write('\n'.join(f"| {c['dd']} | #{c['pr']} | {c['s'][:110]} | {c['n']} | {', '.join(f'{k}({v})' for k,v in c['dirs'].items())} |" for c in P))
print(len(P),dayc)
print(sorted(set(c['d'][:10] for c in cs)))
for c in sorted(P,key=lambda c:-c['n'])[:30]: print(c['dd'],c['pr'],c['s'][:110],c['n'],','.join(c['dirs']))
print('---')
for c in P:
    if re.search(r'відкат|поверн|revert|виправ',c['s'],re.I): print(c['dd'],c['pr'],c['s'][:110])
for c in P: c['pr2']=c['pr'] if c['pr']!='?' else (re.search(r'#(\d+) from',c['s']).group(1) if re.search(r'#(\d+) from',c['s']) else '?')
print(cs[0]['d'],cs[-1]['d'])
print('=====')
for c in P:
    if c['pr']=='?':
        c['pr']=re.search(r'#(\d+) from',c['s']).group(1) if re.search(r'#(\d+) from',c['s']) else '?'
        c['s2']=c['s']
for c in P:
    if re.search(r'доробк|fix|ремонт|помилк|знову|повторн|ще раз|«виправ',c['s'],re.I): print('REL',c['dd'],c['pr'],c['s'][:110])
hdr='| дата UTC | PR | назва | файлів продукту | теки |\n|---|---|---|---|---|\n'
open('/tmp/тиждень/продукт.md','w').write('# Злиття класу «продукт» ('+str(len(P))+')\n\n'+hdr+'\n'.join(f"| {c['dd']} | #{c['pr']} | {c['s'][:110]} | {c['n']} | {', '.join(f'{k}({v})' for k,v in c['dirs'].items())} |" for c in P)+'\n')
days=sorted(set(c['d'][:10] for c in cs))
tab=collections.defaultdict(collections.Counter)
for c in cs: tab[c['d'][:10]][c['cl']]+=1
L=['# Злиття 26.11–03.12.2026 UTC\n','| клас | число |\n|---|---|']+[f'| {k} | {v} |' for k,v in cnt.items()]+[f'| разом | {len(cs)} |','','З них "дошка й паспорти: згорнуто" (автозгортка CI, клас документи): '+str(fold),'','## За днями (усі класи)\n','| день | '+' | '.join(cnt)+' |','|---|'+'---|'*len(cnt)]
for d in days: L.append(f'| {d} | '+' | '.join(str(tab[d][k]) for k in cnt)+' |')
L+=['','## РІШЕННЯ_ВЛАСНИКА.md: '+str(ro),'','## Файли правил','']+[f'- {k}: {v}' for k,v in rc.most_common()]
L+=['','Повний список «продукт» — у /tmp/тиждень/продукт.md']
open('/tmp/тиждень/злиття.md','w').write('\n'.join(L)+'\n')
print('\n'.join(L))
