"""Проба #6473: як часто картка крамниці дає числа, з яких можна було б узяти товщину тканини й посадку.

Запуск: `python3 аудит/проби/запис-речі-з-описів/числа-крамниць/що_пише_крамниця.py`. Без моделі й мережі.
Читає `каталог_записи_v1.jsonl.gz` (опис і параметри картки) і місце речі з `джерела/каталог_записи_речей_v2.jsonl.gz`.
Лічить картки одягу, де трапляється вираз; вираз — груба сітка, тож числа — верхня межа. Пише `що_пише_крамниця.json`.
"""
import gzip
import json
import re
from collections import Counter
from pathlib import Path

ТУТ = Path(__file__).resolve().parent
КОРІНЬ = ТУТ.parents[3]
ОДЯГ = ("сукня", "верх", "верхній_шар", "низ")
ВИРАЗИ = {
    "густина тканини в г/м²": re.compile(r"\d{2,3}\s*(?:г|гр|g)\s*/\s*(?:м|m)\s*(?:2|²|кв)?", re.IGNORECASE),
    "слова «заміри виробу»": re.compile(r"замір\w*\s+(?:виробу|речі|одягу)|фактичн\w+\s+замір", re.IGNORECASE),
    "обхват чи півобхват грудей з числом (виробу або тіла)": re.compile(
        r"(?:пів)?обхват\w*\s+груд\w*[^.;\d]{0,25}\d{2,3}", re.IGNORECASE),
    "три обхвати моделі": re.compile(
        r"параметр\w*\s+модел\w*[^\d]{0,15}\d{2,3}\s*[/\-–—х x]\s*\d{2,3}\s*[/\-–—х x]\s*\d{2,3}", re.IGNORECASE),
}


def лічба():
    місце = {}
    with gzip.open(КОРІНЬ / "джерела" / "каталог_записи_речей_v2.jsonl.gz", "rt", encoding="utf-8") as потік:
        for рядок in потік:
            ід, запис = json.loads(рядок)
            місце[ід.split("@")[0]] = запис.get("місце") if isinstance(запис.get("місце"), str) else None
    лік = Counter()
    with gzip.open(КОРІНЬ / "каталог_записи_v1.jsonl.gz", "rt", encoding="utf-8") as потік:
        for рядок in потік:
            картка = json.loads(рядок)
            if місце.get(картка.get("ід")) not in ОДЯГ:
                continue
            параметри = " ; ".join(f"{п[0]}: {п[1]}" for п in картка.get("параметри") or []
                                   if isinstance(п, list) and len(п) >= 2 and п[0] != "таблиця_мірок")
            текст = f"{картка.get('опис') or ''} ; {параметри}"
            лік["карток одягу"] += 1
            for назва, вираз in ВИРАЗИ.items():
                лік[назва] += bool(вираз.search(текст))
    return dict(лік)


if __name__ == "__main__":
    вихід = лічба()
    (ТУТ / "що_пише_крамниця.json").write_text(json.dumps(вихід, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(json.dumps(вихід, ensure_ascii=False, indent=1))
