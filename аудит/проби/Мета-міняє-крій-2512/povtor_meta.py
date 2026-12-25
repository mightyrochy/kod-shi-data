import sys,json,glob,re,os,copy
sys.path[:0]=['/tmp/sp']
from concurrent.futures import ThreadPoolExecutor
import sp
from zv8 import обмін
from meta_an import J
os.makedirs('/tmp/sp/t',exist_ok=True); OUT='/tmp/sp/povt_meta'+os.environ.get('TEKA',''); os.makedirs(OUT,exist_ok=True)
def запити(ж,t='мета1'):
    for d in sorted(glob.glob(f'/tmp/sim/{t}/{ж}__*__с*01')):
        X=[json.loads(t_) for _,t_,a in обмін(d) if t_.startswith('{"version"')]
        S=[j for j in X if 'verdict' not in j and 'pool' in j][-2:]
        for i,j in enumerate(S): yield f"{ж}-{d.split('__')[1]}-{i}",j
def без(j):
    j=copy.deepcopy(j); j['case']['goal_priorities']='not_said'; j.pop('silhouette',None); j['style_rules']=[r for r in j['style_rules'] if r['id']!='K-SIL-04']; return j
def як_є(j): return j
def словами(j):
    j=copy.deepcopy(j); j['case']['her_day_in_words']+=' She wants a longer line.'; return j
ТЕКСТ=("She asked for a longer line: build every outfit as one unbroken vertical, several means together, not one: top and bottom in one "
 "colour, or a dress; mid/high waistband showing; trousers down to the shoe; shoes in the tone of the hem, or tights in the tone of the "
 "shoes; pointed or almond toe, low vamp, no ankle strap; an open long layer.")
def обов(j):
    j=copy.deepcopy(j)
    for r in j['style_rules']:
        if r['id']=='K-SIL-04': r['rule']=ТЕКСТ
    return j
def перше(j):
    j=обов(j); j['style_rules'].sort(key=lambda r:r['id']!='K-SIL-04'); return j
ЗАВД=("What she asked of the look itself (case.goal, goal_priorities, goal_zones; taller means a longer line) holds in every outfit, "
 "whatever its idea: choose the pieces that do it together, by the style rule about it.")
def завд(j):
    j=copy.deepcopy(j); r=j['task']['rules']; i=next(i for i,x in enumerate(r) if x.startswith('Respect what she refused')); r.insert(i,ЗАВД); return j
def обидва(j): return завд(обов(j))
import re as _re
from linia import кол
def _рід(r):
    k=кол(r[3]); return k
def _тон(a,b): return a and b and a[1]==b[1] and a[1] not in (None,'other') and abs((a[2] or 3)-(b[2] or 3))<=1
def познач(j):
    j=copy.deepcopy(j); R=j['pool']['rows']; К={r[0]:кол(r[3]) for r in R}
    вз=[r for r in R if r[2]=='shoes']; вх=[r for r in R if r[2]=='top']
    for r in R:
        if r[2]=='shoes':
            m=_re.search(r'toe shape ([^;|¦\n]+)',r[3])
            if m and _re.search('pointed|almond',m[1]) and not _re.search('straps around ankle',r[3]): r[-1]=list(r[-1])+['its toe carries the longer line she wants']
        if r[2]=='bottom':
            a=[x[0] for x in вз if _тон(К[x[0]],К[r[0]])]; b=[x[0] for x in вх if _тон(К[x[0]],К[r[0]])]
            т=[]
            if a: т.append('shoes in its tone '+', '.join(a))
            if b: т.append('tops in its tone '+', '.join(b))
            if т: r[-1]=list(r[-1])+['for the longer line she wants: '+'; '.join(т)]
    return j
def познач_обов(j): return познач(обов(j))
КОР=("She asked for a longer line. Every outfit joins several means: one tone top to bottom or a dress, mid/high waistband showing, full-length "
 "trousers, shoes close in tone to the hem, tights or skin%s, pointed toe, low vamp, no ankle strap, open long layer.")
def текстом(j,т):
    j=copy.deepcopy(j)
    for r in j['style_rules']:
        if r['id']=='K-SIL-04': r['rule']=т
    return j
def рядки(j): return познач(текстом(j,КОР%''))
def окремо(j):
    п=познач(j); j=текстом(j,КОР%' (tone_matches lists them)'); т=[]
    for r in п['pool']['rows']:
        for n in r[-1]:
            if n.startswith('for the longer line she wants: '):
                d={'bottom':r[0]}
                for ч in n[len('for the longer line she wants: '):].split('; '):
                    к,с=ч.split(' in its tone '); d[к]=с.split(', ')
                т.append(d)
    j['tone_matches']=т; return j
def без_позн(j):
    j=copy.deepcopy(j)
    for r in j['pool']['rows']: r[-1]=[n for n in r[-1] if not n.startswith('for the longer line she wants')]
    return j
def нове(j): return j
ВАР={'без_позн':без_позн,'нове':нове,'рядки':рядки,'окремо':окремо,'познач':познач,'познач_обов':познач_обов,'завд':завд,'обидва':обидва,'обов':обов,'перше':перше,'без':без,'як_є':як_є,'словами':словами}
def один(a):
    ім,j,в=a; f=f'{OUT}/{ім}__{в}.json'
    if os.path.exists(f): return
    q=ВАР[в](j); r=sp.call(json.dumps(q,ensure_ascii=False,separators=(',',':')))
    json.dump(dict(q=q,r=r),open(f,'w'),ensure_ascii=False); print(ім,в,r['s'],r['out'],flush=True)
if __name__=='__main__':
    ж,вар,скільки=sys.argv[1],sys.argv[2].split(','),int(sys.argv[3])
    З=[(і,j,в) for і,j in list(запити(ж,os.environ.get('TEKA','мета1'))) for в in вар if і.endswith('-1') or скільки>3]
    with ThreadPoolExecutor(4) as ex: list(ex.map(один,З))
