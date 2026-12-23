# рядки запису → той самий запис для запиту складання: без рядків, яких стилістці при складанні не треба
import re,json,sys
НІ={'дощ і сніг','вітер','пора','крок','тримається','призначення звичайне','знімається','знак бренду','тягнеться','місце','справжня військова форма чи відзнаки','прямовисні лінії нема','додає ширини ніде','характер звичайне','донизу','опис виду'}
def сжати(b):
    d=[];к=[];р=[];щ=''
    for l in b.splitlines():
        l=l.strip()
        if not l: continue
        m=re.match(r'^(д|к)\s+(.*?):\s*(.*)$',l)
        if m and m[1]=='д':
            д=m[2].split(',')[0].strip();н=m[3];d.append(н)
        elif m:
            ч=[x.strip() for x in m[2].split(',')];
            к.append((ч[0]+' ' if ч[0]!='основа' else '')+m[3]+' ('+', '.join(x for x in ч[4:6] if x!='?')+')')
        elif l.startswith('ще:'): щ=l[3:].strip()
        elif l=='+' or re.match(r'^\+',l): р.append('+')
        else:
            for s in re.split(r'\s*\|\s*',l):
                s=s.strip()
                if not s or s.endswith('?') or any(s==x or s.startswith(x+' ') for x in НІ): continue
                s=re.sub(r'(; )?(де по всій речі|іскриться ні|де зверху)','',s);s=re.sub(r'^(вид|матеріал що|матеріал|справжнє|рисунок що|блиск скільки|голос наскільки) ','',s)
                р.append(s)
    return '. '.join(filter(None,['; '.join(d),'; '.join(к),'; '.join(р),щ]))
if __name__=='__main__':
    import statistics as S
    r=json.load(open(sys.argv[1]));B=[b for x in r for b in re.split(r'^=',x['текст'],flags=re.M)[1:]]
    L=[len(json.dumps(сжати(b.partition('\n')[2]),ensure_ascii=False)) for b in B];print(S.mean(L),S.median(L),max(L))
    for b in B[:3]: print(сжати(b.partition('\n')[2]),'\n')
