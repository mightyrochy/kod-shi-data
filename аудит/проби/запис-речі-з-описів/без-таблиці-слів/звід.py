import json,sys
sys.path.insert(0,'.'); import озн
sys.path.insert(0,'/tmp/w/картка/джерела')
from ядро.запис import діє
from collections import Counter
Е=json.load(open('еталон.json')); I=озн.ід()
рез={}
for a in 'VKCP':
    for ш,ск,_ in озн.П:
        м=[k for k,_ in озн.межі(ш)]; c=Counter()
        for i in I:
            if not діє(ш.split('.')[0],озн.Н[i]['місце']) or ш=='stride_room' and озн.Н[i]['місце'] not in('низ','сукня'): continue
            e=Е[i][озн.ключ(ш)]; nm=lambda L,м=м:{('—' if x==0 else '?' if x=='?' else м[x-1]) for x in L}
            for n in (1,2):
                в=озн.крок((i,a,n))[ш]; д={x for x in в if x!='—' and not x.startswith('?')}
                ok=nm(e['ok'])|nm(e['must']) if ск=='any' else nm(e); нема=ok&{'—','?'}; зн=ok-{'—','?'}
                c['так' if (д and д<=ok) or (not д and нема) else 'мовчить' if not д else 'хибне']+=1
        рез[a,ш]=c
print(f"{'':20}"+''.join(f'{x:>14}' for x in ('архів','картка','код+озн','означення')),'  (хибне/мовчить з усіх)')
for ш,_,_ in озн.П:
    print(f'{ш:20}'+''.join(f"{рез[a,ш]['хибне']:>5}/{рез[a,ш]['мовчить']:<3}/{sum(рез[a,ш].values()):<4}" for a in 'VKCP'))
for a in 'VKCP':
    c=Counter(); [c.update(рез[a,ш]) for ш,_,_ in озн.П]; print(a,dict(c), f"{c['так']/sum(c.values()):.1%}")
for a in 'CPK':
    s=sum(озн.крок((i,a,1))[ш]==озн.крок((i,a,2))[ш] for i in I for ш,_,_ in озн.П); print('двічі однаково',a,f'{s/(45*15):.1%}')
