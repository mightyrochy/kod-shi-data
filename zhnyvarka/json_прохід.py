"""Позиція й збережені сторінки JSON-пагінації (Shopify, Woo): обірваний перелік іде далі з тієї самої сторінки."""
import json
import os
from pathlib import Path
import sys

МЕЖА_СТОРІНОК = 120


def прочитати_json(файл):
    """Читає словник стану; пошкодження пише в журнал, і стан починається наново."""
    try:
        дані = json.loads(Path(файл).read_bytes())
        if not isinstance(дані, dict):
            raise ValueError("STATE_INVALID")
        return дані
    except FileNotFoundError:
        return {}
    except ValueError:
        print(f"JOURNAL_CORRUPT: {файл}", file=sys.stderr)
        return {}


def записати(файл, дані):
    """Атомарно замінює JSON після синхронізації та закриття тимчасового файлу."""
    файл = Path(файл)
    файл.parent.mkdir(parents=True, exist_ok=True)
    тимчасовий = файл.with_suffix(".tmp")
    with тимчасовий.open("w", encoding="utf-8") as ф:
        json.dump(дані, ф, ensure_ascii=False)
        ф.flush()
        os.fsync(ф.fileno())
    os.replace(тимчасовий, файл)


def сторінка(тека, номер, запис=None):
    """Зберігає відповідь сторінки до розбору карток; повтор читає її без мережі. Нема цілої — None."""
    файл = Path(тека) / "json_сторінки" / f"{номер}.json"
    if запис is not None:
        записати(файл, запис)
        return запис
    дані = прочитати_json(файл)
    речі = дані.get("речі")
    if isinstance(дані.get("префікс"), str) and isinstance(речі, list) and all(isinstance(р, dict) for р in речі):
        return дані
    return None


def позиція(тека):
    """(номер сторінки, мовний префікс), з яких іти далі; нового кола — (1, "")."""
    дані = прочитати_json(Path(тека) / "json_сторінки" / "позиція.json")
    номер = дані.get("сторінка")
    return (номер, дані.get("префікс") or "") if type(номер) is int and номер > 0 else (1, "")


def позначити(тека, номер, префікс):
    """Запам'ятовує сторінку, з якої піде наступний запуск."""
    записати(Path(тека) / "json_сторінки" / "позиція.json", {"сторінка": номер, "префікс": префікс})
