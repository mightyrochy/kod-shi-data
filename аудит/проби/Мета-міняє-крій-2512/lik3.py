import sys,glob,json
sys.path[:0]=['/tmp/sp']
from zv8 import обмін
from meta_an import J
import lik_meta as M, collections as C
def тека(t,ж):
    A=C.defaultdict(list); n=0; розм=[]; поз=0
    for d in sorted(glob.glob(f'/tmp/sim/{t}/{ж}__*__с*01')):
        X=[(t_,json.loads(t_),a) for _,t_,a in обмін(d) if t_.startswith('{"version"')]
        for т,j,a in [x for x in X if 'verdict' not in x[1] and 'pool' in x[1]][-2:]:
            розм.append(len(т)); поз+=т.count('for the longer line she wants'); R={x[0]:x for x in j['pool']['rows']}
            for o in J(a)['outfits']:
                n+=1
                for k,v in M.ознаки(o,R).items():
                    if v is not None: A[k].append(bool(v))
    return n,A,розм,поз
X=[тека(t,sys.argv[1]) for t in sys.argv[2].split(',')]
print([x[0] for x in X],'знаків',[max(x[2]) for x in X],'позначок',[x[3] for x in X])
for k in X[0][1]: print(f'  {k:32}',*[f"{round(100*sum(x[1][k])/max(1,len(x[1][k]))):4}%({len(x[1][k])})" for x in X])
