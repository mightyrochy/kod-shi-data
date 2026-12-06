"""Запуск вимір.py з кодом гілки (НОВЕ) чи зі старими `_сім_я_вікна` / `_роль_вікна` — копією з `main` (СТАРЕ); пише
вікна, які питали суд і пул, у файл, і відбиток усіх відповідей протоколу (той самий відбиток — той самий вихід ядра).
Запуск: python3 стара.py <СТАРЕ|НОВЕ> <вікна.json> -- <джерела> <записане складання> <сцена>"""
import cProfile, pstats, sys, runpy, hashlib, json, os
ТУТ = os.path.dirname(os.path.abspath(__file__))
вар, вікна_ф = sys.argv[1], sys.argv[2]; sys.argv = [sys.argv[0]] + sys.argv[4:]
sys.path.insert(0, sys.argv[1]); os.chdir(sys.argv[1])
import колір_річ as КР, колір_тон as КТ
бачені = set()
нова_с, нова_р = КР._сім_я_вікна, КР._роль_вікна
if вар == "СТАРЕ":
    def с(в):
        сім = {КТ.код_сім_ї(lab) for lab in КР.точки_вікна(в)}
        return next(iter(сім)) if len(сім) == 1 else КТ.НЕ_ПЕВНИЙ
    def р(м):
        т = list(КР.точки_вікна(м)); n = len(т)
        перші = list(dict.fromkeys(і for і in (0, n - 1, n // 2, n // 4, 3 * n // 4) if 0 <= і < n))
        рр = set()
        for і in перші + [і for і in range(n) if і not in перші]:
            рр.add(КР.роль_точки(т[і]))
            if len(рр) > 1 or "невідомо" in рр:
                return "невідомо"
        return "так" if рр == {"так"} else "ні" if рр == {"ні"} else "невідомо"
else:
    с, р = нова_с, нова_р
def с_з(в): бачені.add(в); return с(в)
def р_з(в): бачені.add(в); return р(в)
КР._сім_я_вікна, КР._роль_вікна = с_з, р_з
import ядро.протокол as П
сирий = П.виклик; відбитки = []
def виклик(д):
    в = сирий(д); відбитки.append(hashlib.sha1(в.encode()).hexdigest()[:10]); return в
П.виклик = виклик
try:
    runpy.run_path(ТУТ + "/вимір.py", run_name="__main__")
finally:
    print("відбиток", вар, hashlib.sha1("".join(відбитки).encode()).hexdigest()[:12], len(відбитки), "вікон", len(бачені))
    json.dump(sorted((list(в) for в in бачені), key=repr), open(вікна_ф, "w"))
