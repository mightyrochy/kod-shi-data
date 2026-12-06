"""Рівність вердиктів вікна: старе `_сім_я_вікна` / `_роль_вікна` (копія з main) проти нового — на вікні кожного коду
відтінку (`ядро/відтінки.py`, КОДИ), кожної пари сусідніх кодів і кожному вікні, яке питали суд і пул сцен с1–с8."""
import sys, os, json, time, itertools
джерела = sys.argv[1]; os.chdir(джерела); sys.path.insert(0, джерела)
import колір_річ as КР, колір_тон as КТ
from ядро import відтінки
def стара_сім_я(в):
    сім = {КТ.код_сім_ї(lab) for lab in КР.точки_вікна(в)}
    return next(iter(сім)) if len(сім) == 1 else КТ.НЕ_ПЕВНИЙ
def стара_роль(м):
    т = list(КР.точки_вікна(м)); n = len(т)
    перші = list(dict.fromkeys(і for і in (0, n - 1, n // 2, n // 4, 3 * n // 4) if 0 <= і < n))
    р = set()
    for і in перші + [і for і in range(n) if і not in перші]:
        р.add(КР.роль_точки(т[і]))
        if len(р) > 1 or "невідомо" in р:
            return "невідомо"
    return "так" if р == {"так"} else "ні" if р == {"ні"} else "невідомо"
вікна = {відтінки.межі((к,)) for к in відтінки.КОДИ}
коди = list(відтінки.КОДИ)
вікна |= {відтінки.межі((а, б)) for а, б in zip(коди, коди[1:])}
if len(sys.argv) > 2:
    вікна |= {tuple(None if x is None else (tuple(x) if isinstance(x, list) else x) for x in в) for в in json.load(open(sys.argv[2]))}
розбіжні = []; t_ст = t_нов = 0.0; лічба = {}
for в in sorted(вікна, key=repr):
    for назва, стара, нова in (("сім'я", стара_сім_я, КР._сім_я_вікна), ("роль", стара_роль, КР._роль_вікна)):
        t = time.perf_counter(); с = стара(в); t_ст += time.perf_counter() - t
        t = time.perf_counter(); н = нова(в); t_нов += time.perf_counter() - t
        лічба[(назва, с)] = лічба.get((назва, с), 0) + 1
        if с != н: розбіжні.append((назва, в, с, н))
print("вікон", len(вікна), "розбіжних", len(розбіжні), розбіжні[:5])
print("вердикти:", sorted(лічба.items(), key=lambda п: -п[1])[:12])
print(f"с: стара {t_ст:.1f} · нова {t_нов:.1f} (нова питає точки з кешу старої — час лише орієнтир)")
