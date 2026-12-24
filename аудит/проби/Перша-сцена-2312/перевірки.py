#!/usr/bin/env python3
"""Дві перевірки живої сцени: `python3 перевірки.py <тека прогону> [дерево коду]`.

1. Значення запису речі в розмові (бажання, відмови, названі речі) — переліками, а не одним рядком.
2. Англійський код запису не в словах для жінки: картки, тексти екранів (картка, картка дня, пояснення), репліки.
"""
import gzip, json, re, sys
from pathlib import Path

тека = Path(sys.argv[1]).resolve()
дерево = Path(sys.argv[2] if len(sys.argv) > 2 else "/tmp/дерево-гілка")
sys.path.insert(0, str(дерево / "джерела"))
from ядро import договір_розмови

поля = договір_розмови._спільне()["item_record"]["properties"]
словник = set()
for ключ, опис in поля.items():
    словник.add(ключ)
    словник.update(str(з) for з in опис.get("items", опис).get("enum", ()))
словник = {с for с in словник if re.fullmatch(r"[a-z][a-z0-9_. ]+", с)}


def відповідь(шлях):
    текст = шлях.read_text(encoding="utf-8")
    for м in reversed([м.start() for м in re.finditer(r'\{"reply"', текст)]):
        try:
            return json.JSONDecoder().raw_decode(текст[м:])[0]
        except ValueError:
            pass


записи, рядки_замість_переліків, репліки = 0, [], []
for ф in sorted(тека.glob("VIDPOVIDI/*розмов*")):
    в = відповідь(ф)
    if not в:
        continue
    репліки.append((ф.name, в.get("reply") or ""))
    for поле in ("refusals", "wishes", "named_items"):
        for р in в.get(поле) or []:
            for ключ, значення in (р.get("record") or {}).items():
                записи += 1
                if not isinstance(значення, list):
                    рядки_замість_переліків.append((ф.name, поле, ключ, значення))

тексти = [(str(ф.relative_to(тека)), ф.read_text(encoding="utf-8")) for ф in sorted(тека.glob("**/*.txt"))
          if ф.name in ("картки.txt", "текст_екранів.txt")] + репліки
# Латиниця з назв крамниць — не код запису.
каталог = дерево / "джерела/ядро/тести/фікстури/каталог_проб/каталог_повний.xml.gz"
назви = " ".join(re.findall(r"<(?:name|vendor)>(.*?)</", gzip.decompress(каталог.read_bytes()).decode("utf-8"), re.S)).lower()
знахідки = []
for звідки, текст in тексти:
    без_адрес = re.sub(r"https?://\S+|\S+@\S+", " ", текст)
    for м in re.finditer(r"(?<![\w.-])[a-z]+(?:[_.][a-z]+)*(?![\w-])", без_адрес):
        слово = м.group(0)
        if (слово in словник or "_" in слово) and not re.search(rf"\b{re.escape(слово)}\b", назви):
            знахідки.append((звідки, слово, без_адрес[max(0, м.start() - 40):м.end() + 40].replace("\n", " ")))

print(f"значень запису в розмові: {записи}, не переліком: {len(рядки_замість_переліків)}")
for х in рядки_замість_переліків:
    print("  ", х)
print(f"текстів для жінки: {len(тексти)} (репліки розмови: {len(репліки)}), латинських кодів запису: {len(знахідки)}")
for х in знахідки[:40]:
    print("  ", х)
