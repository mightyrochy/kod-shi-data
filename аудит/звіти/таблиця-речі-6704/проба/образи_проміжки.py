"""Крок 8 удруге: рівень образу — спільна частина проміжків (чинне правило ядра) поруч із середнім."""
import sys,json,collections
from pathlib import Path
sys.path[:0]=[str(Path(__file__).parent)]; import образи_правило as Р
def ош(o,L,Т,Д):
    t=Т[o['день']];(x,y),ст=Д[o['день']];R=o['речі'];F=[];N=[]
    B=[(n,*Р.щ(L[n])) for n in R if (Р.місце(n) in Р.НОСІЇ or (Р.місце(n)=='верхній шар' and t>=10)) and Р.щ(L[n])]
    if B:
        lo=max(b[1] for b in B);hi=min(b[2] for b in B)
        р=(lo,hi) if lo<=hi else ((lo+hi)//2,(lo+hi+1)//2)
        к=x-р[1] if р[1]<x else р[0]-y if р[0]>y else 0
        if к>=МЕЖА: F.append(к)
        elif к>=1: N.append(к)
        if lo-hi>2: N.append('злам')
    for n in R:
        if 'звичайне' not in Р.л(L[n]['призначення']): F.append('пр')
        if ст and 'святкове' in Р.л(L[n]['характер']): N.append('св')
    return F,N
for МЕЖА in(2,3):
  S=collections.Counter()
  for спосіб in('середнє','проміжки'):
    for набір in(1,2):
        d=json.load(open(Р.ТУТ/f'образи_набір_{набір}.json'));O,P=d['образи'],d['правда'];Т,Д=Р.ДНІ[набір]
        for i in(1,2):
            L=json.load(open(Р.ТУТ/f'образи_відповідь_{i}.json'));c=collections.Counter()
            for o,v in O.items():
                if {'60','12'}&set(v['речі']): continue
                a,b=[p[o]['ошатність'] for p in P]
                т='межовий' if 'межа' in(a,b) or (a=='годиться')!=(b=='годиться') else 'добрий' if a=='годиться' else 'поганий'
                if спосіб=='середнє':
                    W,F,N=Р.суд(v,L,Т,Д);N=[z for z in N if z!='тепло на межі']
                else: F,N=ош(v,L,Т,Д)
                c[т,'далеко' if F else 'названо' if N else 'мовчить']+=1
            print(МЕЖА,спосіб,набір,i,dict(sorted(c.items())))
print('=== разом')
МЕЖА=2
for спосіб in('середнє','проміжки'):
    for набір in(1,2):
        d=json.load(open(Р.ТУТ/f'образи_набір_{набір}.json'));O,P=d['образи'],d['правда'];Т,Д=Р.ДНІ[набір]
        for i in(1,2):
            L=json.load(open(Р.ТУТ/f'образи_відповідь_{i}.json'));c=collections.Counter()
            for o,v in O.items():
                if {'60','12'}&set(v['речі']): continue
                def пр(q):
                    a,b=[p[o][q] for p in P]
                    return None if 'межа' in(a,b) or (a=='годиться')!=(b=='годиться') else a=='годиться'
                z=[пр('тепло'),пр('ошатність')];т='поганий' if False in z else 'межовий' if None in z else 'добрий'
                W,F,N=Р.суд(v,L,Т,Д)
                if спосіб=='проміжки':
                    F,n=ош(v,L,Т,Д);N=[z for z in N if z=='тепло на межі']+n
                c[т,'далеко' if W+F else 'названо' if N else 'мовчить']+=1
            print(спосіб,набір,i,dict(sorted(c.items())))
