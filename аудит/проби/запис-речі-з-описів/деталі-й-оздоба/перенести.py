"""Перенос поля `trim` (оздоба) в `details` (деталі) у записах речей: архів каталогу й фікстури тестів.

Словник (`мітки_речі.json`) тепер має одне поле `details` на крій і оздобу. Перенос:
- коли обидва поля мають перелік пунктів, вони зливаються; однакові пункти лишаються раз;
- коли перелік має одне поле, береться він;
- «none» лишається, лише коли обидва поля кажуть «none»;
- коли одне поле «невідомо», без переліку в іншому, результат — «невідомо».

У переліках полів (`крамниця`, `from_shop`) `trim` стає `details`. У `крамниця_каже` та словах моделі (`слова.code`)
пункти зливаються так само. Інші значення `trim` (частина складу `fiber.part`) не міняються: це не поле.

З кореня репозиторію: python3 аудит/проби/запис-речі-з-описів/деталі-й-оздоба/перенести.py джерела/каталог_записи_речей_v2.jsonl.gz [фікстура.json …]
"""
import gzip
import json
import sys
from collections import Counter

НЕВІДОМО = ("невідомо", "unknown", None, "")
ЛІК = Counter()


def _перелік(в):
    if isinstance(в, list):
        return [x for x in в if x not in ("none",)]
    return None


def злити(деталі, оздоба):
    ад, ао = _перелік(деталі), _перелік(оздоба)
    if ад or ао:
        вихід = []
        for x in (ад or []) + (ао or []):
            if json.dumps(x, sort_keys=True, ensure_ascii=False) not in {json.dumps(у, sort_keys=True, ensure_ascii=False)
                                                                         for у in вихід}:
                вихід.append(x)
        return вихід
    if деталі in ("none", ["none"]) and оздоба in ("none", ["none"]):
        return "none"
    if isinstance(деталі, dict) and деталі not in НЕВІДОМО:
        return деталі
    if isinstance(оздоба, dict):
        return оздоба
    if деталі in НЕВІДОМО or оздоба in НЕВІДОМО or деталі == [] or оздоба == []:
        return "невідомо" if деталі != [] or оздоба != [] else []
    return деталі


def код(к):
    """Словник коду запису (код, частина комплекту, крамниця_каже, слова моделі): `trim` → `details`."""
    if not isinstance(к, dict) or "trim" not in к:
        return к
    оздоба = к.pop("trim")
    к["details"] = злити(к.get("details", "невідомо" if "details" not in к else к["details"]), оздоба) \
        if "details" in к else оздоба
    ЛІК["перенесено"] += 1
    return к


def запис(з):
    """Увесь запис речі: код, частини, свідчення крамниці, слова моделі, переліки полів."""
    if not isinstance(з, dict):
        return з
    for ключ, в in list(з.items()):
        if ключ in ("код", "code", "крамниця_каже", "shop_says", "уточнено") and isinstance(в, dict):
            код(в)
            for частина in в.get("parts") or () if isinstance(в.get("parts"), list) else ():
                if isinstance(частина, dict):
                    код(частина)
                    for п in ("крамниця_каже", "shop_says"):
                        код(частина.get(п))
        elif ключ in ("крамниця", "from_shop") and isinstance(в, list) and "trim" in в:
            з[ключ] = list(dict.fromkeys("details" if x == "trim" else x for x in в))
            ЛІК["перелік"] += 1
        elif ключ in ("слова", "повний_запис", "мітки_речі", "частини_запису") and isinstance(в, dict):
            запис(в)
        elif ключ in ("частини", "частини_запису") and isinstance(в, list):
            for x in в:
                запис(x)
    return з


def обійти(о):
    """Фікстура будь-якої будови: кожен словник, що має `код`/`code` чи `trim` поруч із полями коду, переноситься."""
    if isinstance(о, dict):
        if any(к in о for к in ("код", "code", "крамниця_каже", "shop_says")):
            запис(о)
        if "trim" in о and ("details" in о or "kind" in о or "colour" in о or "print" in о):
            код(о)
        for в in о.values():
            обійти(в)
    elif isinstance(о, list):
        for x in о:
            обійти(x)
    return о


def архів(шлях):
    рядки = []
    with gzip.open(шлях, "rt", encoding="utf-8") as ф:
        for рядок in ф:
            ід, з = json.loads(рядок)
            рядки.append(json.dumps([ід, запис(з)], ensure_ascii=False, separators=(",", ":")))
    with open(шлях, "wb") as сирий, gzip.GzipFile(fileobj=сирий, mode="wb", mtime=0) as ф:
        ф.write(("\n".join(рядки) + "\n").encode("utf-8"))


def _відступ(текст):
    for рядок in текст.splitlines()[1:]:
        if рядок.startswith(" "):
            return len(рядок) - len(рядок.lstrip(" "))
    return None


def фікстура(шлях):
    if шлях.endswith(".json.gz"):
        with gzip.open(шлях, "rt", encoding="utf-8") as ф:
            текст = ф.read()
        дані = обійти(json.loads(текст))
        with open(шлях, "wb") as сирий, gzip.GzipFile(fileobj=сирий, mode="wb", mtime=0) as ф:
            ф.write(json.dumps(дані, ensure_ascii="\\u04" in текст,
                               indent=_відступ(текст)).encode("utf-8") + (b"\n" if текст.endswith("\n") else b""))
        return
    with open(шлях, encoding="utf-8") as ф:
        текст = ф.read()
    дані = обійти(json.loads(текст))
    відступ = _відступ(текст)
    ascii = "\\u04" in текст
    with open(шлях, "w", encoding="utf-8") as ф:
        ф.write(json.dumps(дані, ensure_ascii=ascii, indent=відступ) + ("\n" if текст.endswith("\n") else ""))


if __name__ == "__main__":
    for ш in sys.argv[1:]:
        (архів if ш.endswith(".jsonl.gz") else фікстура)(ш)
    print(json.dumps(dict(ЛІК), ensure_ascii=False))
