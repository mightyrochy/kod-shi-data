"""Читання фото проходу каталогу (#6058) → записи речей в архіві. Перетворення — `ядро.запис_з_фото.застосувати`:
поля, які читають правила, з фото за погодженим форматом; поле крамниці лишається її; решта запису — як була.

З кореня репозиторію:
python3 аудит/проби/запис-речі-з-описів/прохід-каталогу/записати.py джерела/каталог_записи_речей_v2.jsonl.gz <читання>…
Читання — `.json` чи `.json.gz`: перелік відповідей моделі з «id» чи об'єкт {ід: відповідь}. Перше читання першої
порції (два окремі читання) — `порція-1/читання.json`, ключ «1»: скрипт бере його. Речі з `не_записувати.json` поруч
із читанням ({ід: чому}) — читання, яким виконавець не певен (кадри однієї речі могли відійти сусідній), — лишаються
як були. Моделі не кличе.
"""
import gzip
import json
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[4] / "джерела"))
from ядро import запис_з_фото  # noqa: E402


def читання(шлях):
    шлях = Path(шлях)
    сире = json.loads(gzip.decompress(шлях.read_bytes()) if шлях.suffix == ".gz" else шлях.read_bytes())
    if isinstance(сире, dict) and "1" in сире and isinstance(сире["1"], dict):
        сире = сире["1"]
    if isinstance(сире, list):
        сире = {в["id"]: в for в in сире if isinstance(в, dict) and isinstance(в.get("id"), str)}
    сумнівні = шлях.with_name("не_записувати.json")
    без = json.loads(сумнівні.read_text(encoding="utf-8")) if сумнівні.exists() else {}
    return {ід: в for ід, в in сире.items() if isinstance(в, dict) and ід not in без}


def main(архів, *шляхи):
    усі = {}
    for шлях in шляхи:
        усі.update(читання(шлях))
    рядки, лік, поля, є = [], Counter(), Counter(), set()
    with gzip.open(архів, "rt", encoding="utf-8") as ф:
        for рядок in ф:
            ід, запис = json.loads(рядок)
            є.add(ід)
            if ід in усі:
                новий = запис_з_фото.застосувати(запис, усі[ід])
                if "з_фото" in новий:
                    лік["записів"] += 1
                    поля.update(п for п in новий["з_фото"]["поля"] if новий["код"][п] != запис["код"].get(п))
                else:
                    лік["жоден кадр не про ціль"] += 1
                запис = новий
            рядки.append(json.dumps([ід, запис], ensure_ascii=False, separators=(",", ":")))
    лік["читань без запису в архіві"] = len(set(усі) - є)
    with open(архів, "wb") as сирий, gzip.GzipFile(fileobj=сирий, mode="wb", mtime=0) as ф:
        ф.write(("\n".join(рядки) + "\n").encode("utf-8"))
    print(json.dumps({**лік, "поле змінилось": dict(поля.most_common())}, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main(*sys.argv[1:])
