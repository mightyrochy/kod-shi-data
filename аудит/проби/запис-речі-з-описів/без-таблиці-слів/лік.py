import json,sys
from collections import Counter,defaultdict
sys.path.insert(0,'.'); import озн
Е=json.load(open('еталон.json')); I=озн.ід(); показ='-v' in sys.argv
for a in sys.argv[1].split(','):
    Т=defaultdict(Counter); прик=[]
    for i in I:
        for n in (1,2):
            o=озн.крок((i,a,n))
            if not o: Т['ЗБІЙ']['x']+=1; continue
            for ш,ск,_ in озн.П:
                м=[k for k,_ in озн.межі(ш)]; e=Е[i][озн.ключ(ш)]
                nm=lambda L,м=м:{('—' if x==0 else '?' if x=='?' else м[x-1]) for x in L}
                в=o[ш]; дано={x for x in в if x!='—' and not x.startswith('?')}
                if ск=='any':
                    must,ok=nm(e['must']),nm(e['ok'])|nm(e['must'])
                    з=дано-ok; г=must-дано-{'—','?'}
                    r='хибне' if з else 'мовчить' if not дано and (ok-{'—','?'}) else 'неповне' if г else 'так'
                else:
                    ok=nm(e); нема=ok&{'—','?'}
                    r='так' if (дано and дано<=ok) or (not дано and нема) else 'мовчить' if not дано else ('хибне' if ok-{'—','?'} or '—' in ok else 'без підстав')
                Т[ш][r]+=1
                if r in('хибне','мовчить') and n==1: прик.append((ш,i,в,sorted(ok)))
    print('==',a); С=Counter()
    for ш,к in Т.items(): print(f'{ш:20}',dict(к)); С.update(к)
    print('РАЗОМ',dict(С))
    if показ:
        for p in sorted(прик): print(*p)
