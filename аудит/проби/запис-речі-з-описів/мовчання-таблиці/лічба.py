"""Опис називає ознаку, а запис мовчить (#6626): чи можна на тишу моделі відповідати «нема».

Для полів, де «нема» на мовчання здавалось безпечним: у скількох записах клітинка «невідомо» (без причини «не видно» чи
«не стосується») і в скількох із них опис має слово ознаки без заперечення (`../кодування/лава.py`, `каже`). Збіг слова —
грубий: привід подивитись, а не доказ («gold» буває кольором). Лише код: моделей, фото й мосту нема.

    python3 -I аудит/проби/запис-речі-з-описів/мовчання-таблиці/лічба.py
"""
import gzip
import json
import re
import sys
from pathlib import Path

ТУТ = Path(__file__).resolve().parent
КОРІНЬ = ТУТ.parents[3]
sys.path[:0] = [str(КОРІНЬ / "джерела"), str(ТУТ.parent / "кодування")]

import лава  # noqa: E402
from ядро import запис  # noqa: E402

СЛОВА_ОЗНАКИ = {
    "condition": r"\b(?:pilling|defects?|damaged?|stain(?:s|ed)?|fray(?:ed|ing)?|scuff(?:s|ed)?)\b",
    "metal_tone": r"\b(?:gold(?:en|[- ]tone)?|silver(?:y|[- ]tone)?|brass|chrome|gunmetal|metal)\b",
    "uniform_status": r"\b(?:uniform|insignia)\b",
    "waistline": r"\b(?:waist seam|waistline|empire|dropped waist)\b",
    "shoe_straps": r"\bstraps?\b",
    "settings": r"\b(?:stones?|crystals?|pearls?|rhinestones?|zirconia|diamonds?|enamel|beads?)\b",
    "print": r"\b(?:print(?:ed)?|floral|strip(?:es|ed)|checked|plaid|polka|leopard|paisley)\b",
    "hood": r"\bhood(?:ed)?\b",
    "brim": r"\bbrim(?:med)?\b",
}


def головна():
    with gzip.open(КОРІНЬ / "джерела/каталог_записи_речей_v2.jsonl.gz", "rt", encoding="utf-8") as файл:
        записи = [річ for _, річ in map(json.loads, файл)
                  if isinstance(річ.get("місце"), str) and isinstance(річ.get("код"), dict)]
    print("записів", len(записи))
    for поле, слово in СЛОВА_ОЗНАКИ.items():
        вираз = re.compile(слово, re.IGNORECASE)
        мовчать = [р for р in записи if р["місце"] in запис.ПОЛЯ[поле]["де"] and р["код"].get(поле) == "невідомо"
                   and р.get("причини", {}).get(поле) not in ("hidden", "not_applicable")]
        називає = sum(1 for р in мовчать if isinstance(р.get("опис"), str) and лава.каже(р["опис"], вираз))
        print(f"| `{поле}` | {len(мовчать)} | {називає} |")


if __name__ == "__main__":
    головна()
