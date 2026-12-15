"""Записані речі без моделі. --до приймає теку джерел попередньої версії."""
import argparse
import json
from pathlib import Path
import subprocess
import sys

КОРІНЬ = Path(__file__).resolve().parents[3]
СВІДКИ = КОРІНЬ / "джерела" / "ядро" / "тести" / "тест_зайняте_комплект.py"


def зняти(джерела):
    return json.loads(subprocess.check_output(
        [sys.executable, "-BI", "-c", """
import json
import runpy
import sys

sys.path.insert(0, sys.argv[1])
модуль = runpy.run_path(sys.argv[2])
ключі = ("закріплення", "добір_і_пари", "заміна_і_картка", "перетин_у_збереженому_складі")
print(json.dumps({ключ: модуль[ключ]() for ключ in ключі}, ensure_ascii=False))
""", str(джерела), str(СВІДКИ)], text=True))


if __name__ == "__main__":
    парсер = argparse.ArgumentParser(description=__doc__)
    парсер.add_argument("--до", type=Path, help="тека джерел попередньої версії")
    аргументи = парсер.parse_args()
    результат = {}
    if аргументи.до:
        результат["до"] = зняти(аргументи.до.resolve())
    результат["після"] = зняти(КОРІНЬ / "джерела")
    print(json.dumps(результат, ensure_ascii=False, indent=2))
