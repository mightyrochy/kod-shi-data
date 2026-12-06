"""Покриття коду блиску запису речі (`shine`, джерело — фото) за слотом. Запуск: `python3 аудит/проби/суд-блиск-удень-0612/покриття.py джерела`."""
import os, sys, re
from collections import Counter, defaultdict
os.chdir(sys.argv[1]); sys.path.insert(0, sys.argv[1])
from ядро import протокол
from ядро.річ import читати
каталог = list(протокол._каталог({"каталог": "каталог_повний.xml"}))
лік = defaultdict(Counter)
слова = re.compile(r"паєт|люрекс|страз|блискіт|глітер|металік|sequin|lurex", re.I)
за_словом = Counter()
for з in каталог:
    try:
        р = читати(з)
    except Exception:
        лік["?"]["збій"] += 1; continue
    к = р.код or {}
    б = к.get("shine")
    лік[р.слот]["усього"] += 1
    лік[р.слот][str(б)] += 1
    if слова.search(str(з.get("name", "")) + " " + str(з.get("description", ""))[:400]):
        за_словом[(р.слот, str(б))] += 1
for слот, л in sorted(лік.items(), key=lambda x: -x[1]["усього"]):
    print(слот, dict(л))
print("слово блиску в назві/описі → код shine:", dict(за_словом))
