"""Показує словосполучення, пропозицію та означення без частот і товарів."""
import json
from pathlib import Path
import random
import sys

from дані_словника import ПОЛЯ


def пояснення(шлях, код):
    п, _, ч = шлях.partition(".")
    сп = ПОЛЯ[п]["значення"]
    if ч:
        сп = сп.get("частини", {}).get(ч, {})
    if "за_місцем" in сп:
        сп = next((опис for опис in сп["за_місцем"].values() if код in опис["коди"]), {})
    return сп.get("межі", {}).get(код, "")


def пачки(файл):
    with open(файл, encoding="utf-8") as ф:
        перелік = [json.loads(next(ф)) for _ in range(450)]
    for літера in "ab":
        черга = list(перелік)
        random.Random(5654 + ord(літера)).shuffle(черга)
        for н in range(3):
            yield літера + str(н), черга[н::3]


if __name__ == "__main__":
    тека = Path(sys.argv[1])
    for пачка, групи in пачки(тека / "черга"):
        with (тека / пачка).open("w", encoding="utf-8") as ф:
            for номер, трійка, варіанти in групи:
                _, п, к, *_ = варіанти[0]
                print(номер, *трійка, "=>", п + "=" + к, пояснення(п, к), file=ф)
    шкали = [(н, к, в[0][1]) for _, матеріал in пачки(тека / "черга") for н, к, в in матеріал
             if "шкала" in ПОЛЯ[в[0][1].split(".")[0]]["значення"]]
    шкали = sorted({(н, tuple(к), п) for н, к, п in шкали})
    for зерно in (1, 2):
        with (тека / f"шкали{зерно}").open("w", encoding="utf-8") as ф:
            for поле in sorted({п for н, к, п in шкали}):
                опис = ПОЛЯ[поле]["значення"]
                print(поле, опис["коди"], опис["межі"], file=ф)
            random.Random(зерно).shuffle(шкали)
            for н, к, п in шкали:
                print(н, п, *к, file=ф)
