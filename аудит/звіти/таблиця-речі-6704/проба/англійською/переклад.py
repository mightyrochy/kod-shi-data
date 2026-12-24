"""Український запис речі → англійський (#6473, крок «англійський запис»). Слова переліків — словником `слова_запису.json`; вільні (назва деталі й кольору, назва рисунка, «ще», «інше: …»)
— з готового перекладу `вільні` {укр: англ}. Чого словник не знає, збирається в `невідомі`."""
import json, re, collections
from pathlib import Path
_Д=Path(__file__).resolve().parents[5]/'джерела/ядро/дані'
С=json.loads((_Д/'слова_запису.json').read_text())
Ч_={}  # питання → {укр частина: англ частина}
for k,v in С['частини'].items():
    п,ч=k.split('.',1); Ч_.setdefault(п,{})[ч]=v.split('.',1)[1]
ЧАСТИНИ={п:list(ч) for п,ч in Ч_.items()}
П=sorted(С['питання'],key=len,reverse=True)
_МІЖ=re.compile(r'\s+/\s+')
class Перекладач:
    def __init__(self,вільні=None): self.вільні=вільні; self.зібрані=collections.Counter(); self.невідомі=collections.Counter()
    def вільне(self,т):
        т=т.strip()
        if not re.search('[а-яіїєґА-ЯІЇЄҐ]',т): return т
        self.зібрані[т]+=1
        if self.вільні is None: return т
        if т not in self.вільні: self.невідомі[('вільне',т)]+=1; return т
        return self.вільні[т]
    def слово(self,ключ,с):
        с=с.strip(); сл=С['слова'].get(ключ,{})
        if с in ('','?','-','—'): return с
        if с=='металева накладна': с='металева накладка'  # описка моделі
        if с in сл: return сл[с]
        if ключ=='матеріал.що' and с in С['слова']['справжнє.матеріал']: return С['слова']['справжнє.матеріал'][с]
        if ключ=='призначення' and с=='вода': return 'beach and water'
        if с in С['порожньо']: return С['порожньо'][с]
        if с in('немає','порожньо','нічого'): return 'none'
        м=re.match(r'^(інше|інший|інша)\s*:?\s+(.*)$',с)
        if м: return 'other: '+self.вільне(м[2])
        if ',' in с:
            а,*р=[x.strip() for x in с.split(',')]
            if а in сл: return ', '.join([сл[а],*(сл[x] if x in сл else self.вільне(x) for x in р)])
        self.невідомі[(ключ,с)]+=1; return self.вільне(с)
    def слова(self,ключ,т): return ' / '.join(self.слово(ключ,x) for x in _МІЖ.split(т.strip()))
    def деталь(self,голова,назва):
        ч=[x.strip() for x in голова.split(',')]; п=ч.pop() if len(ч)>1 else ''
        п=re.sub(r'^помітно:?\s*','',п)
        if назва.partition(':')[0].strip() in С['слова']['деталі.помітно'] and not п in С['слова']['деталі.помітно']:
            if п: ч.append(re.sub(r'\s*помітно$','',п)); 
            п,_,назва=назва.partition(':')
        де,що=ч[0],', '.join(ч[1:])
        ДЕ,ЩО=С['слова']['деталі.де'],С['слова']['деталі.що']
        лише=lambda т,а,б: all(x in а and x not in б for x in _МІЖ.split(т))
        if лише(де,ЩО,ДЕ) and лише(що,ДЕ,ЩО): де,що=що,де
        return f"d {self.слова('деталі.що',що)} at {self.слова('деталі.де',де)}, {self.слова('деталі.помітно',п)}: {self.вільне(назва)}"
    def колір(self,голова,назва):
        ч=[x.strip() for x in голова.split(',')]; в=[self.слова('кольори.де',ч.pop(0))]
        if ч and ч[0] in С['слова']['кольори.скільки']: в.append(С['слова']['кольори.скільки'][ч.pop(0)])
        if ч:
            з=ч.pop(0); зв=С['слова']['кольори.звично']; я=[x for x in _МІЖ.split(з)]
            в.append(' / '.join(зв.get(x) or ('other: '+self.вільне(x) if x not in('?','') else x) for x in я))
        for x in ч:
            п0=_МІЖ.split(x)[0]
            к=next((k for k in('кольори.родина','кольори.світлота','кольори.чистота','кольори.тепло') if п0 in С['слова'][k]),None)
            в.append(self.слова(к,x) if к else x if x in('','?','-','—') else self.слово('колір',x))
        return f"c {', '.join(в)}: {self.вільне(назва)}"
    def склад(self,т):
        if т.strip() in('нема','складу не названо','?'): return '?' if т.strip()=='?' else 'not stated'
        вих=[]
        for ш in т.split(';'):
            а,д,р=ш.partition(':'); 
            if not д: а,р='',ш
            вв=[]
            for в in р.split(','):
                м=re.match(r'^\s*(.+?)[\s:–—-]*(\d+(?:[.,]\d+)?\s*%?)?\s*$',в); 
                if not м: continue
                сл={**С['слова']['склад'],**С['наповнювачі'],'інше':'other'}
                вв.append(' '.join(filter(None,(сл.get(м[1].strip()) or self.вільне(м[1]),м[2]))))
            вих.append((С['частини_складу'].get(а.strip()) or self.вільне(а))+': '+', '.join(вв) if д else ', '.join(вв))
        return '; '.join(вих)
    def частини(self,п,т):
        вих=[]; Ч=sorted(ЧАСТИНИ[п],key=len,reverse=True)
        for і,ш in enumerate(re.split(r';\s*',т)):
            ш=ш.strip()
            if not ш: continue
            ш=re.sub(r'^погляд (?!іде)','погляд іде ',ш) if п=='голос' else ш
            ч=next((ч for ч in Ч if ш==ч or ш.startswith((ч+' ',ч+':'))),None); р=ш[len(ч):].lstrip(' :') if ч else ш
            ан=Ч_[п][ч]+' ' if ч else ''
            к=f"{п}.{ч or (ЧАСТИНИ[п][0] if ЧАСТИНИ[п][0]!='назва' else 'що')}"
            вих.append((ан+(self.вільне(р) if ч=='назва' else self.слова(к,р))).strip())
        return '; '.join(вих)
    def відповідь(self,ш):
        ш=re.sub(r'\s*\?$',' ?',ш)
        п=next((п for п in П if ш==п or ш.startswith((п+' ',п+':'))),None)
        if п=='товщина' and ш.startswith('товщина підошви'): п=None
        if п is None:
            мож=[(ч,пит) for пит in ('взуття','доповнення','сумка','прикраса','обсяг') for ч in ЧАСТИНИ[пит] if ш.startswith(ч+' ')]
            if мож: пит=max(мож,key=lambda x:len(x[0]))[1]; return f"{С['питання'][пит]} {self.частини(пит,ш)}"
            self.невідомі[('рядок',ш)]+=1; return self.вільне(ш)
        т=ш[len(п):].lstrip(' :'); а=С['питання'][п]
        if not т: return а
        if п=='на фото':
            г,*р=[x.strip() for x in т.split(';')]
            return '; '.join([f"{а} {self.слова(п,г)}",*(x.replace('номери','numbers') for x in р)])
        if п=='склад': return f'{а} {self.склад(т)}'
        if п=='опис виду': return f'{а} {self.вільне(т)}'
        if п=='стиль':
            т=re.sub(r'^стиль\s+','',т)
            в=[]
            for x in _МІЖ.split(т):
                x=re.sub(r'^стиль\s+','',x); м=re.match(r'^(.*?)\s*:?\s+(ясно|трохи)$',x); в.append(self.слово(п,м[1])+' '+С['сила'][м[2]] if м else self.слово(п,x))
            return f"{а} {' / '.join(в)}"
        if п=='справжнє':
            в=[]
            for x in re.split(r';\s*',т):
                м=re.match(r'^(.*?)\s*:?\s*((?:(?:натуральне|штучне|суміш|\?)(?:\s+/\s+)?)+)$',x)
                в.append((self.слова('матеріал.що',м[1])+' ' if м[1] else '')+self.слова(п,м[2]) if м else self.слова(п,x))
            return f"{а} {'; '.join(в)}"
        if п in ЧАСТИНИ:
            if т in('нема','?'): return а+(' none' if т=='нема' else ' ?')
            if п=='матеріал' and '; ' not in т:
                м=re.match(r'^(.*?)[\s,(]+(зверху|всередині|оздоба)\)?$',т)
                if м: return f"{а} {self.слова('матеріал.що',м[1])}; where {self.слово('матеріал.де',м[2])}"
            return f'{а} {self.частини(п,т)}'
        return f'{а} {self.слова(п,т)}'
    def запис(self,т):
        вих=[]
        for р in т.splitlines():
            р=р.strip()
            if not р: continue
            м=re.match(r'^(д)\s+(.*?,\s*(?:помітно:?\s*)?(?:головна|одразу|зблизька))\s*:\s*(.*)$',р) or re.match(r'^([дк])\s+(.*?):\s*(.*)$',р)
            if р.lstrip('\\').startswith('+') or р.startswith('='): вих.append(р)
            elif р.startswith('~'): вих.append(р)
            elif re.match(r'^(чужі )?фото\s',р): вих.append(re.sub(r'\bнема$','none',re.sub(r'^фото','photos',re.sub(r'^чужі фото','other photos',р))))
            elif м: вих.append(self.деталь(м[2],м[3]) if м[1]=='д' else self.колір(м[2],м[3]))
            elif р.startswith('ще:'): вих.append('more: '+self.вільне(р[3:]))
            else: вих.append(' | '.join(self.відповідь(x) for x in filter(None,map(str.strip,re.split(r'\s*\|\s*',р)))))
        return '\n'.join(вих)
