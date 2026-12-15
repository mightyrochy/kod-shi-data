"""Локальна звірка блиску на картках прогону 14.12, хмара 3."""
import argparse
from collections import Counter
from contextlib import nullcontext
import gzip
import io
import json
from pathlib import Path
import subprocess
import sys
from types import ModuleType

КОРІНЬ = Path(__file__).resolve().parents[3]
ПРОГІН = КОРІНЬ / "аудит/проби/Прогін-пачки-1214-хмара-3"
ЗНІМОК = "2553515:джерела/каталог_записи_речей_v2.jsonl.gz"
СТАРИЙ_БЛИСК = "2553515:джерела/ядро/величини/блиск.py"

sys.path.insert(0, str(КОРІНЬ / "джерела"))

from ядро.правила_речі.основа import кандидати
from ядро.річ import читати
from ядро.величини import блиск


def з_git(обʼєкт):
    return subprocess.check_output(["git", "show", обʼєкт], cwd=КОРІНЬ)


def картки():
    return [
        (шлях.parents[1].name.removesuffix("__ПІСЛЯ"), картка)
        for шлях in sorted(ПРОГІН.glob("*/знімки/вихід_збору_seed3.json"))
        for картка in json.loads(шлях.read_text(encoding="utf-8"))["картки"]
        if картка["рука"] in (1, 2)
    ]


def записи(іди, шлях):
    файл = шлях.open("rb") if шлях else nullcontext(io.BytesIO(з_git(ЗНІМОК)))
    with файл as стислий, gzip.open(стислий, "rt", encoding="utf-8") as джерело:
        потрібні = {}
        for рядок in джерело:
            ід, запис = json.loads(рядок)
            if ід in іди:
                потрібні[ід] = запис
    return потрібні


def старий_рахунок():
    імʼя = "ядро.величини._блиск_до"
    модуль = ModuleType(імʼя)
    sys.modules[імʼя] = модуль
    exec(compile(з_git(СТАРИЙ_БЛИСК), СТАРИЙ_БЛИСК, "exec"), модуль.__dict__)
    return модуль.числа


def випадки(речі, до):
    yield "без запису носіння", {}
    видно = {річ.ід: {"visible_under_coat": "yes"} for річ in речі}
    yield "усім yes", видно
    for _, _, іди in до(речі, None, 0, видно):
        for ід in іди:
            yield f"{ід} no", {**видно, ід: {"visible_under_coat": "no"}}


def опис_поля(річ, поле):
    значення = кандидати(річ, поле)
    return "/".join(map(str, значення)) if значення else "невідомо"


def підсумок(заяви):
    return ", ".join(f"{код} count={факти['count']} ({', '.join(іди)})"
                     for код, факти, іди in заяви) or "—"


def main():
    парсер = argparse.ArgumentParser(description=__doc__)
    парсер.add_argument("--каталог", type=Path, help="Локальна копія " + ЗНІМОК)
    арг = парсер.parse_args()
    сцени = картки()
    assert len(сцени) == 16 and len({сцена for сцена, _ in сцени}) == 8
    іди = {річ["id"] for _, картка in сцени for річ in картка["речі"]}
    знімок = записи(іди, арг.каталог)
    до = старий_рахунок()
    лічба = Counter()
    поля = {"shine": Counter(), "surface": Counter()}
    for сцена, картка in сцени:
        print(f"\n{сцена}, рука {картка['рука']}, {картка['вирок']}")
        речі = []
        for рядок in картка["речі"]:
            ід = рядок["id"]
            if ід not in знімок:
                лічба["поза знімком"] += 1
                print(f"  {ід} · {рядок['назва']} · поза знімком")
                continue
            запис = знімок[ід]
            річ = читати({"id": ід, "слот": рядок["слот"], "назва": рядок["назва"], "мітки_речі": запис})
            речі.append(річ)
            лічба["із записом"] += 1
            значення = {поле: опис_поля(річ, поле) for поле in поля}
            for поле, опис in значення.items():
                поля[поле][опис] += 1
            лічба["visible_under_coat у коді запису"] += "visible_under_coat" in запис["код"]
            print(f"  {ід} · {річ.слот} · {річ.назва} · "
                  + ", ".join(f"{поле}={опис}" for поле, опис in значення.items()))
        for назва, вдягнено in випадки(речі, до):
            було = tuple(до(речі, None, 0, вдягнено))
            стало = tuple(блиск.числа(речі, None, 0, вдягнено))
            група = "одне no" if назва.endswith(" no") else назва
            лічба[група] += 1
            лічба[f"{група}: було число"] += bool(було)
            лічба[f"{група}: стало число"] += bool(стало)
            лічба[f"{група}: змінилося"] += було != стало
            print(f"  {назва} · було {підсумок(було)} → стало {підсумок(стало)}")
    print(f"\n{len(сцени)} карток · {len(знімок)} різних каталожних ід із {len(іди)} ід карток")
    for поле, підрахунок in поля.items():
        print(f"{поле}: {dict(sorted(підрахунок.items()))}")
    for назва, число in лічба.items():
        print(f"{назва}: {число}")


if __name__ == "__main__":
    main()
