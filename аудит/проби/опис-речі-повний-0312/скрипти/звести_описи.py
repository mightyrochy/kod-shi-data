"""Зведення двох описів однієї речі текстовим викликом Haiku (без фото): спірне — як непевне, а не одне з двох.
Запуск з кореня репозиторію: python3 <цей файл> <журнал проходу 1> <журнал проходу 2> <вихід.jsonl>."""
import json, sys
sys.path.insert(0, 'аудит/проби/запис-речі-вибірка-300/скрипти')
import прохід_код as П
from concurrent.futures import ThreadPoolExecutor
СИСТЕМНИЙ = ("Two descriptions of the same catalogue item follow. They were written independently from the same photos "
 "and the same shop text. Write one description of the item for a stylist who will know about the item only what you "
 "write. Keep every fact that both state, and every fact that one states and the other does not contradict. Where the "
 "two contradict each other (a length, a count, a shape, a colour, whether a part is present), do not pick one: state "
 "it as uncertain in a few words (\"mid-calf to floor length\", \"one or two chest pockets\", \"black or a very dark "
 "red\"). Add nothing that is in neither. Do not mention that there were two descriptions. Plain prose, four to seven "
 "sentences. Answer with the description only.")
def чит(p): return {x['ід']: x for x in (json.loads(l) for l in open(p))}
a, b = чит(sys.argv[1]), чит(sys.argv[2])
def одна(k):
    облік = {"вхід": 0, "вхід_кеш_читання": 0, "вихід": 0}
    текст = "Description 1:\n%s\n\nDescription 2:\n%s" % (a[k]['запис'].get('опис'), b[k]['запис'].get('опис'))
    for _ in range(3):
        try:
            return {"ід": k, "опис": П.міст('claude-haiku-5-5', СИСТЕМНИЙ, текст, [], облік).strip(), **облік}
        except Exception as e:
            пом = repr(e)[:200]
    return {"ід": k, "збій": пом}
with ThreadPoolExecutor(4) as п, open(sys.argv[3], 'w', encoding='utf-8') as ф:
    for з in п.map(одна, list(a)): ф.write(json.dumps(з, ensure_ascii=False) + "\n")
