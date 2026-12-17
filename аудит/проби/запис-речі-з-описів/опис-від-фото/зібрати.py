"""Записи з двох кроків (#6058; паспорт `Річ-запис-речі`, пп.1, 6, 10): опис першого кроку (модель із зором, лише
продана річ) і код другого (`ядро.запис.з_опису` з опису й слів крамниці). Ошатність і тепло — з першого кроку; тепло
другий крок міг уточнити лише словами крамниці про тканину, підкладку й утеплення. Моделі скрипт не кличе.

З `джерела/`: python3 ../аудит/проби/запис-речі-з-описів/опис-від-фото/зібрати.py <тека> <вихід.jsonl.gz>
Пише [ід, запис] на рядок; архіву не міняє."""
import gzip
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, os.getcwd())
from ядро import запис  # noqa: E402
from ядро.записи_речей import записи  # noqa: E402


def _шкала(в):
    if isinstance(в, dict) and {"from", "to"} <= set(в):
        return в["from"] if в["from"] == в["to"] else f"{в['from']}–{в['to']}"
    return None


def main(тека, вихід):
    тека = Path(тека).resolve()
    рядки, лік = [], {"записів": 0, "без опису": 0, "без коду": 0}
    відповіді = {}
    for файл in (тека / "код").glob("код_*.json"):
        сире = json.loads(файл.read_text(encoding="utf-8"))
        if isinstance(сире, dict) and all(isinstance(в, dict) for в in сире.values()) and "code" not in сире:
            відповіді.update({ід: json.dumps(в, ensure_ascii=False) for ід, в in сире.items()})  # пачка {ід: відповідь}
        else:
            відповіді[файл.stem[4:]] = json.dumps(сире, ensure_ascii=False)  # одна річ, файл код_<номер>.json
    for файл in sorted(тека.glob("опис_*.json")):
        for відповідь in json.loads(файл.read_text(encoding="utf-8")):
            ід, опис = відповідь.get("id"), відповідь.get("description")
            if ід not in записи() or not isinstance(опис, str) or not опис.strip():
                лік["без опису"] += 1
                continue
            код = відповіді.get(ід) or відповіді.get(ід.split("@")[0])
            if код is None:
                лік["без коду"] += 1
                continue
            новий = запис.з_опису(опис, код, записи()[ід].get("місце"), картка=True)
            ошатність = _шкала(відповідь.get("dressiness"))
            if ошатність:
                значення, збій = запис.поле_запису("dressiness", ошатність, новий["місце"], повний=True)
                if not збій:
                    новий["код"]["dressiness"] = значення
            підстава = відповідь.get("dressiness_basis")
            if isinstance(підстава, str) and підстава.strip():
                новий["код"]["dressiness_basis"] = підстава
            новий["кадри"] = [{"річ": к.get("item"), "колір": к.get("colour")} if "item" in к else к.get("shows")
                              for к in відповідь.get("photos") or [] if isinstance(к, dict)]
            новий["опис_з"] = "фото"
            рядки.append(json.dumps([ід, новий], ensure_ascii=False, separators=(",", ":")))
            лік["записів"] += 1
    with gzip.open(вихід, "wt", encoding="utf-8") as ф:
        ф.write("\n".join(рядки) + "\n")
    print(json.dumps(лік, ensure_ascii=False))


if __name__ == "__main__":
    main(*sys.argv[1:])
