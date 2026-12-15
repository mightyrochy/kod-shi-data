"""Запис ж4 без звернень до моделі. Запуск: python проба.py --до /шлях/до/джерела."""
from argparse import ArgumentParser
from pathlib import Path
import subprocess
import sys


ДЖЕРЕЛА = Path(__file__).resolve().parents[3] / "джерела"
ТЕСТ = ДЖЕРЕЛА / "ядро" / "тести" / "тест_підстава_очей.py"

# Окремий процес для кожного дерева, щоб модулі й кеш ознак належали одній версії.
ПРОХІД = """
import json
import runpy
import sys

sys.path.insert(0, sys.argv[1])
тест = runpy.run_path(sys.argv[2])
for назва, вхід in тест["СЦЕНИ"].items():
    сцена = тест["пройти"](*вхід)
    очі = сцена["очі"]
    напрям = сцена["свідчення"]
    звіт = {
        "запит": очі,
        "підстава": {к: напрям.get(к) for к in ("джерело_виміру", "довіра", "бік", "b_очей")},
        "сукні": сцена["сукні"],
    }
    print(назва, json.dumps(звіт, ensure_ascii=False))
"""


def показати(назва, джерела):
    print(назва, flush=True)
    subprocess.run([sys.executable, "-I", "-B", "-c", ПРОХІД, str(джерела), str(ТЕСТ)],
                   cwd=джерела, check=True)


def main():
    парсер = ArgumentParser(description=__doc__)
    парсер.add_argument("--до", type=Path, help="тека джерел до зміни")
    аргументи = парсер.parse_args()
    if аргументи.до:
        до = аргументи.до.resolve()
        if not (до / "face_features.py").is_file():
            парсер.error("--до має вказувати на теку джерел, що містить face_features.py")
        показати("ДО", до)
    показати("ПІСЛЯ", ДЖЕРЕЛА)


if __name__ == "__main__":
    main()
