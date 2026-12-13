"""Візерунок, довжина, висота підбора й блиск, дочитані малою моделлю з повних описів записів.

Карта (`карта.py`) показала, що ці поля порожні в 13 337 речах, тому правила корпусу на них мовчать. Мала модель за
підпискою (Haiku) прочитала опис кожної такої речі й назвала лише ті поля, яких бракує. Запит — `запит.txt`, перше
читання — `відповіді.json`.

Друге, окреме читання (`відповіді-перевірка.json`) отримали:
- усі речі, де перше читання дало значення, а не «нема» чи «unknown»;
- контрольна вибірка з 300 речей із «нема візерунка»; там читання розійшлися лише в 4 речах.

Що бере скрипт:
- **«нема візерунка»** — з першого читання;
- **інші значення** — лише там, де обидва читання згодні;
- **довжина** — якщо читання розійшлися на сусідні мітки тіла, записується проміжок двох сусідів, у який потрапляють
  обидві відповіді (словник дозволяє «a–b»);
- **висота підбора** — проміжок «a–b» записується як `{"не_певний": [a, b]}`, у тому ж вигляді, що вже є в каталозі.

Скрипт моделі не кличе й ставить поле лише там, де запис його не мав.

З кореня репозиторію: python3 аудит/проби/запис-речі-з-описів/правила-без-входу/доповнити.py джерела/каталог_записи_речей_v2.jsonl.gz
"""
import gzip
import json
import sys
from collections import Counter
from pathlib import Path

ТУТ = Path(__file__).resolve().parent
КОРІНЬ = ТУТ.parents[3]
НЕМА = (None, "невідомо", "unknown", "")
ДОВЖИНИ = json.loads((КОРІНЬ / "джерела/ядро/дані/мітки_речі.json").read_text(encoding="utf-8"))["поля"]["length"][
    "значення"]["коди"]
ЧАСТИНИ_ВІЗЕРУНКА = ("motif", "technique", "scale", "placement", "contrast")


def _межі_довжини(v):
    if not isinstance(v, str):
        return None
    частини = v.replace("-", "–").split("–")
    if not all(ч in ДОВЖИНИ for ч in частини) or len(частини) > 2:
        return None
    місця = [ДОВЖИНИ.index(ч) for ч in частини]
    return min(місця), max(місця)


def довжина(а, б):
    ма, мб = _межі_довжини(а), _межі_довжини(б)
    if ма is None or мб is None:
        return None
    низ, верх = min(ма[0], мб[0]), max(ма[1], мб[1])
    if верх - низ > 1:
        return None
    return ДОВЖИНИ[низ] if низ == верх else f"{ДОВЖИНИ[низ]}–{ДОВЖИНИ[верх]}"


def _число(v):
    if isinstance(v, (int, float)) and not isinstance(v, bool):
        return v
    if isinstance(v, str):
        частини = v.replace("-", "–").replace(" ", "").split("–")
        try:
            числа = [float(ч) for ч in частини]
        except ValueError:
            return None
        числа = [int(ч) if ч == int(ч) else ч for ч in числа]
        if len(числа) == 1:
            return числа[0]
        if len(числа) == 2 and числа[0] < числа[1]:
            return {"не_певний": числа}
    return None


def підбор(а, б):
    ча, чб = _число(а), _число(б)
    return ча if ча is not None and ча == чб else None


def візерунок(а, б):
    if not (isinstance(а, list) and isinstance(б, list)) or not а:
        return None
    мотиви = lambda в: sorted(str(x.get("motif")) for x in в if isinstance(x, dict))  # noqa: E731
    if мотиви(а) != мотиви(б) or "unknown" in мотиви(а) or "None" in мотиви(а):
        return None
    за_мотивом = {x["motif"]: x for x in б if isinstance(x, dict)}
    вихід = []
    for x in а:
        друга = за_мотивом.get(x.get("motif"), {})
        вихід.append({ч: (x.get(ч) if x.get(ч) == друга.get(ч) and x.get(ч) not in НЕМА else "невідомо")
                      for ч in ЧАСТИНИ_ВІЗЕРУНКА})
    return вихід


def значення(поле, а, б):
    if поле == "print":
        if а == "none":
            return "none"
        return візерунок(а, б)
    if а in НЕМА or б in НЕМА:
        return None
    if поле == "length":
        return довжина(а, б)
    if поле == "heel_cm":
        return підбор(а, б)
    if поле == "shine":
        return а if а == б else None
    return None


def main(архів):
    перше = json.loads((ТУТ / "відповіді.json").read_text(encoding="utf-8"))
    друге = json.loads((ТУТ / "відповіді-перевірка.json").read_text(encoding="utf-8"))
    рядки, лік = [], Counter()
    with gzip.open(архів, "rt", encoding="utf-8") as ф:
        for рядок in ф:
            ід, запис = json.loads(рядок)
            код = запис.get("код")
            if ід in перше and isinstance(код, dict):
                for поле, а in перше[ід].items():
                    if код.get(поле) not in НЕМА:
                        continue
                    в = значення(поле, а, (друге.get(ід) or {}).get(поле))
                    if в is not None:
                        код[поле] = в
                        лік[поле if поле != "print" or в != "none" else "print: none"] += 1
            рядки.append(json.dumps([ід, запис], ensure_ascii=False, separators=(",", ":")))
    with open(архів, "wb") as сирий, gzip.GzipFile(fileobj=сирий, mode="wb", mtime=0) as ф:
        ф.write(("\n".join(рядки) + "\n").encode("utf-8"))
    print(json.dumps(dict(лік), ensure_ascii=False))


if __name__ == "__main__":
    main(sys.argv[1])
