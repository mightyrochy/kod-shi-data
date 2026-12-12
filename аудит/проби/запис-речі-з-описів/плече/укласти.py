"""З'єднати відповідь про шов із незалежно вказаним доказом за тим самим спостереженням."""
import hashlib
import json
from collections import Counter
from pathlib import Path

ТУТ = Path(__file__).resolve().parent
ВИХІД = ТУТ.parents[3] / "джерела/ядро/дані/плечові_шви.json"
ПОЛОЖЕННЯ = {"n": "at_shoulder", "d": "dropped", "r": "no_seam", "o": "other", "u": "different_sides",
             "b": {"не_певний": ["at_shoulder", "dropped"]}}
СИМЕТРІЯ = {"s": "symmetric", "a": "asymmetric"}


def зіставити(текст, відповідь, свідчення):
    факти = {}
    for поле, шкала, код in (("shoulder_position", ПОЛОЖЕННЯ, відповідь[0]),
                             ("shoulder_symmetry", СИМЕТРІЯ, відповідь[1])):
        if код == "x" or set(свідчення).intersection(шкала) != {код}:
            continue
        цитата = свідчення[код]
        if цитата and цитата.casefold() in " ".join(текст.split()).casefold():
            факти[поле] = шкала[код]
    return факти


def укласти():
    відповіді = json.loads((ТУТ / "відповіді.json").read_text(encoding="utf-8"))
    відхилені = json.loads((ТУТ / "зауваження.json").read_text(encoding="utf-8"))
    лічба = Counter()
    вихід = {}
    for текст, (слово, доказ) in відповіді.items():
        лишилися = {к: в for к, в in доказ.items() if к not in відхилені.get(текст, {})}
        if факти := зіставити(текст, слово, лишилися):
            лічба.update(факти.keys())
            вихід[hashlib.sha256(текст.encode()).hexdigest()] = факти
    print(len(відповіді), len(вихід), лічба)
    ВИХІД.write_text(json.dumps(вихід, ensure_ascii=False, sort_keys=True, indent=1) + "\n", encoding="utf-8")


if __name__ == "__main__":
    укласти()
