"""Мірки виробу з тексту картки крамниці, яких запис не мав.

Прохід каталогу брав мірки крамниці лише з названих параметрів картки фіду. Число в самому тексті опису крамниці
(«Довжина: 120 см», «довжина по боковому шву 108см», «Зріст моделі 173см») запис губив. Мала модель за підпискою
(Haiku) прочитала текст картки 1 095 речей одягу, у записі яких не було довжини виробу, а в тексті є числа в сантиметрах:
`вибір.json`, запит `запит.txt`. Двоє окремих читань — `відповіді.json` і `відповіді-перевірка.json`.

Що бере скрипт:
- лише мірки, які обидва читання назвали однаково: що, значення, верхня межа, розмір;
- лише мірки самого виробу й моделі: довжина виробу, рукава, ширина плечей, кроку й по боковому шву, зріст і розмір
  моделі;
- мірки окремої частини комплекту не беруться: у записі вони стоять у частині;
- мірка додається, лише якщо запис ще не мав такої самої мірки (що й розмір); зріст і розмір моделі — лише якщо
  запис не мав їх зовсім.

Скрипт моделі не кличе.

З кореня репозиторію: python3 аудит/проби/запис-речі-з-описів/мірки-з-тексту/доповнити.py джерела/каталог_записи_речей_v2.jsonl.gz
"""
import gzip
import json
import sys
from collections import Counter
from pathlib import Path

ТУТ = Path(__file__).resolve().parent
БЕРЕМО = ("garment_length", "sleeve_length", "shoulder_width", "inseam", "outseam", "model_height", "model_size")
НЕВІДОМО = "невідомо"


def _число(v):
    if isinstance(v, bool):
        return None
    if isinstance(v, (int, float)):
        return int(v) if v == int(v) else v
    try:
        return _число(float(str(v).replace(",", ".")))
    except ValueError:
        return None


def _що(в):
    """Код мірки: значення з уточненням ({"value", "exact"}) — за його кодом."""
    return в.get("value") if isinstance(в, dict) else в


def _ключ(м):
    return (м.get("what"), _число(м.get("value")), _число(м.get("to_value")), str(м.get("size") or "").strip())


def згоджені(а, б):
    ка = {_ключ(м): м for м in а if isinstance(м, dict) and м.get("what") in БЕРЕМО and not м.get("piece")}
    кб = {_ключ(м) for м in б if isinstance(м, dict) and м.get("what") in БЕРЕМО and not м.get("piece")}
    вихід = []
    for к, м in ка.items():
        if к not in кб:
            continue
        що, значення, до, розмір = к
        if що != "model_size" and значення is None:
            continue
        вихід.append({"what": що, "value": значення if що != "model_size" else НЕВІДОМО,
                      "size": (розмір or НЕВІДОМО), "from": НЕВІДОМО, "to": НЕВІДОМО,
                      "method": м.get("method") if м.get("method") in ("flat", "full") else НЕВІДОМО,
                      "tolerance": НЕВІДОМО, "to_value": до if до is not None else НЕВІДОМО,
                      "sizing_system": НЕВІДОМО})
    return вихід


def main(архів):
    вибір = json.loads((ТУТ / "вибір.json").read_text(encoding="utf-8"))
    перше = json.loads((ТУТ / "відповіді.json").read_text(encoding="utf-8"))
    друге = json.loads((ТУТ / "відповіді-перевірка.json").read_text(encoding="utf-8"))
    нові = {}
    for н, ід in enumerate(вибір):
        м = згоджені(перше.get(str(н)) or [], друге.get(str(н)) or [])
        if м:
            нові[ід] = м
    рядки, лік = [], Counter()
    with gzip.open(архів, "rt", encoding="utf-8") as ф:
        for рядок in ф:
            ід, запис = json.loads(рядок)
            код = запис.get("код")
            if ід in нові and isinstance(код, dict):
                були = код.get("shop_measurements")
                були = були if isinstance(були, list) else []
                є = {(_що(м.get("what")), str(м.get("size"))) for м in були if isinstance(м, dict)}
                є_що = {що for що, _ in є}
                додано = [м for м in нові[ід] if (м["what"], м["size"]) not in є
                          and not (м["what"] in ("model_height", "model_size") and м["what"] in є_що)]
                if додано:
                    код["shop_measurements"] = [*були, *додано]
                    лік.update(м["what"] for м in додано)
                    лік["речей"] += 1
            рядки.append(json.dumps([ід, запис], ensure_ascii=False, separators=(",", ":")))
    with open(архів, "wb") as сирий, gzip.GzipFile(fileobj=сирий, mode="wb", mtime=0) as ф:
        ф.write(("\n".join(рядки) + "\n").encode("utf-8"))
    print(json.dumps(dict(лік), ensure_ascii=False))


if __name__ == "__main__":
    main(sys.argv[1])
