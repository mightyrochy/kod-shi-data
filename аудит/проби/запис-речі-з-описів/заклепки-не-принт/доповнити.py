"""Принт «горох» чи «геометрія», який давній прохід каталогу записав заклепкам, стразам, паєткам чи стьобанню.

Прогін 14.12-1 (#6058): картка назвала сірі стьобані черевики із заклепками «у горох». У 372 записах принт — «polka_dot»
чи «geometric», а опис каже про заклепки, стрази, паєтки чи стьобання (`ід.json`). Мала модель за підпискою (Haiku)
двічі, окремо, прочитала поле принту з опису запису. Запит — `запит.txt`, у ньому сказано, що заклепки й стрази — деталі,
а не принт. Відповіді — `відповіді.json` і `відповіді-перевірка.json`.

Скрипт ставить принт «none» лише там, де обидва читання сказали «none». Де обидва назвали мотив, запис не змінюється.
Моделі не кличе.

З кореня репозиторію: python3 аудит/проби/запис-речі-з-описів/заклепки-не-принт/доповнити.py джерела/каталог_записи_речей_v2.jsonl.gz
"""
import gzip
import json
import sys
from pathlib import Path

ТУТ = Path(__file__).resolve().parent


def main(архів):
    ід = json.loads((ТУТ / "ід.json").read_text(encoding="utf-8"))
    а = json.loads((ТУТ / "відповіді.json").read_text(encoding="utf-8"))
    б = json.loads((ТУТ / "відповіді-перевірка.json").read_text(encoding="utf-8"))
    без_принту = {ід[int(н)] for н in а if (а[н] or {}).get("print") == "none" and (б.get(н) or {}).get("print") == "none"}
    рядки, змінено = [], 0
    with gzip.open(архів, "rt", encoding="utf-8") as ф:
        for рядок in ф:
            і, запис = json.loads(рядок)
            if і in без_принту and isinstance(запис.get("код"), dict) and isinstance(запис["код"].get("print"), list):
                запис["код"]["print"] = "none"
                змінено += 1
            рядки.append(json.dumps([і, запис], ensure_ascii=False, separators=(",", ":")))
    with open(архів, "wb") as сирий, gzip.GzipFile(fileobj=сирий, mode="wb", mtime=0) as ф:
        ф.write(("\n".join(рядки) + "\n").encode("utf-8"))
    print(json.dumps({"принт_none": змінено}, ensure_ascii=False))


if __name__ == "__main__":
    main(sys.argv[1])
