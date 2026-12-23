"""Крок 10: скільки деталей назвав кожен спосіб. python3 деталі_лічба.py"""
import json, collections as C, pathlib
Т = pathlib.Path(__file__).parent
Ч = lambda n: json.loads((Т / n).read_text())
правда, вироки, розбіг = Ч('деталі_правда.json'), Ч('деталі_вироки.json'), Ч('деталі_розбіжності.json')
s, зайві, край = C.defaultdict(C.Counter), C.defaultdict(C.Counter), C.defaultdict(C.Counter)
цілі = C.Counter()
for набір in вироки['набори']:
    for n, v in набір['вирок'].items():
        for б, спосіб in набір['літери'].items():
            к = (набір['половина'], спосіб)
            втрат = 0
            for д, q in zip(правда[n]['деталі'], v['правда']):
                інде = q[б] == 'нема' and набір['половина'] == 1 and q.get('інде') and б in str(q['інде'])
                в = 'інде' if інде else q[б]
                s[к + (д['помітно'],)][в] += 1
                втрат += д['помітно'] == 'одразу' and в in ('нема', 'загально')
            цілі[к] += втрат == 0
            зайві[к].update(z['вирок'] for z in v.get('зайві_' + б, []))
            if v.get('край') and v['край'].get(б): край[к][v['край'][б]] += 1
for к in sorted(s): print(*к, dict(s[к]))
for к in sorted(цілі): print(*к, 'речей без утрат', цілі[к], '| зайві', dict(зайві[к]), '| край', dict(край[к]))
t = C.defaultdict(C.Counter)
for n, l in розбіг['вирок'].items():
    for r in l:
        а = розбіг['літери'][f"{n}|{r['питання']}"]
        for б, сп in (('А', а), ('Б', 'самефото' if а == 'опис' else 'опис')): t[сп][r[б]] += 1
print('решта питань, де розійшлись:', {k: dict(v) for k, v in t.items()})
