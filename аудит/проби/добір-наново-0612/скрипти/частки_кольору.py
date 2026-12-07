"""Вада 10 області каталогу, крок 2: її відмови зоною, кольором і великим принтом на повному каталозі — скільки речей
допускає кожну зону, великий принт і кожен колір основним відтінком (`під_день.відкриває`, `_великий_принт`,
`_колір_відмови`), і розподіл часток кольору, що є в речі лише не основним відтінком (для «РІШЕННЯ ПОТРІБНЕ» про поріг
частки: джерела порогу нема).

    python3 ../аудит/проби/добір-наново-0612/скрипти/частки_кольору.py    (з `джерела`)
"""
import sys
from collections import Counter, defaultdict
from pathlib import Path
sys.path[:0] = [str(Path(__file__).resolve().parents[2] / "слід-інформації-0312" / "скрипти")]
import ядро_локально as я
from ядро import під_день as п
from ядро.відтінки import ВІДТІНКИ
import verify, словник_кольору as СК
from colorspace import lch
from колір_тон import сім_ї_кольору
р=я.речі()
print("речей", len(р))
for з in ("neckline","shoulders","arms","legs","belly","back"):
    print(з, sum(п.відкриває(r,з) for _,r in р))
print("принт", sum(п._великий_принт(r) for _,r in р))
ц={к: sum(п._колір_відмови(r,к) for _,r in р) for к in СК.ПРОДУКТ_КОДИ}
print({к:в for к,в in ц.items() if в})
# відтінок → коди, яким він відповідає (та сама мірка, що _колір_відмови для точки)
def коди_точки(lab):
    out=set()
    L,C,h=lch(lab)
    сім={с for с,_ in сім_ї_кольору(lab)}
    for к in СК.ПРОДУКТ_КОДИ:
        слово=СК.СЛОВО.get(к); в=verify.вікно_певне(слово) if слово else None
        сім_ї={с for с,кк in СК.КОД_СІМ_Ї_МОДУЛЯ.items() if кк==к}
        if в is not None:
            a,b,c,d,дуга=в
            if a<=L<=b and c<=C<=d and (дуга is None or (C>=verify.ДРІЖ_AB and verify.у_дузі(h,дуга))): out.add(к)
        elif сім_ї & сім: out.add(к)
    return out
КТ={к: коди_точки(в["lab"]) for к,в in ВІДТІНКИ.items()}
кошики=((0,0.1),(0.1,0.2),(0.2,0.3),(0.3,0.5),(0.5,1.01))
def кошик(ч):
    for a,b in кошики:
        if a<ч<=b: return f"{a}–{b}"
    return "?"
всього=Counter(); по_коду=defaultdict(Counter); речей_з_відт=0
for _,r in р:
    з=r.поля["колір"].значення
    if not isinstance(з,dict) or not з.get("відтінки"): continue
    речей_з_відт+=1
    основні=КТ.get(з["відтінки"][0][0],set())
    макс={}
    for к,ч in з["відтінки"][1:]:
        for код in КТ.get(к,set())-основні:
            макс[код]=max(макс.get(код,0),ч)
    for код,ч in макс.items():
        всього[кошик(ч)]+=1; по_коду[код][кошик(ч)]+=1
print("речей з відтінками", речей_з_відт)
print("пар (річ, код) не основним відтінком, макс. частка:", dict(sorted(всього.items())))
for код in sorted(по_коду, key=lambda к:-sum(по_коду[к].values())):
    print(" ", код, dict(sorted(по_коду[код].items())))
