"""Принцип, п.4: код кількості «one» означав «one or two» — назва казала інше, ніж межа. Код перейменовано на
«one_or_two» в таблиці; цей скрипт перейменовує його в архіві записів. Значення те саме, читання опису нема.
Запуск з `джерела/`."""
import gzip
import json

ПОЛЯ = {"details", "pockets", "handles", "settings"}
ФАЙЛ = "каталог_записи_речей_v2.jsonl.gz"
n = 0


def пройти(о, поле):
    global n
    if isinstance(о, dict):
        for к, в in list(о.items()):
            if к == "count" and в == "one" and поле in ПОЛЯ:
                о[к] = "one_or_two"
                n += 1
            else:
                пройти(в, к if к in ПОЛЯ else поле)
    elif isinstance(о, list):
        for х in о:
            пройти(х, поле)


вихід = []
for л in gzip.open(ФАЙЛ, "rt", encoding="utf-8"):
    л = л.rstrip("\n")
    if '"count":"one"' in л:
        і, р = json.loads(л)
        до = n
        пройти(р, None)
        if n != до:
            л = json.dumps([і, р], ensure_ascii=False, separators=(",", ":"))
    вихід.append(л)
with gzip.open(ФАЙЛ, "wt", encoding="utf-8", compresslevel=9) as ф:
    ф.write("\n".join(вихід) + "\n")
print(n)
