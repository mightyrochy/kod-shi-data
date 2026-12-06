"""Живий перепис: які знахідки з ремонтом доходять до суду складу (не утримані й не питання) і з якими кодами
`ремонт_заяви`. Обгортає `ядро.знання._суд_складу` і проганяє `вимір.py` (записане складання ж8 Sonnet 05.12 на пулі
сцени). Аргументи — як у `вимір.py`: <джерела> <00006.json> <сцена>."""
import cProfile  # noqa: F401 — до `джерела` в sys.path: там `profile.py` затуляє бібліотечний
import collections
import os
import runpy
import sys
from pathlib import Path

сцена = sys.argv[3]
sys.path.insert(0, sys.argv[1])
os.chdir(sys.argv[1])
import ядро.знання as З  # noqa: E402

сирий = З._суд_складу
лік = collections.Counter()


def обгортка(*а, **к):
    for зн in сирий(*а, **к):
        сила, рег = зн.get("сила"), зн.get("регістр")
        if зн.get("ремонт") and not зн.get("без_входу") and not {"питання", "утримано"} & {сила, рег}:
            коди = tuple(з.get("code") for з in зн.get("заяви", ()) if isinstance(з, dict))
            рз = tuple(з.get("code") for з in зн.get("ремонт_заяви", ()) if isinstance(з, dict))
            р = зн["ремонт"]
            лік[(зн["правило"], коди, рз, рег, (р if isinstance(р, str) else " / ".join(map(str, р)))[:60])] += 1
        yield зн


З._суд_складу = обгортка
try:
    runpy.run_path(str(Path(__file__).with_name("вимір.py")), run_name="__main__")
finally:
    for к, н in лік.most_common():
        print("ЖИВИЙ", сцена, н, *к, sep=" | ")
