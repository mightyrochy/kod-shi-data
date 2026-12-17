"""Звіряє висновок про тепло у виборі, описі й картці зі справжнім судом її складу."""
import argparse
import json
from pathlib import Path
import runpy
import sys


def головна():
    """Друкує обидва проходи; повертає 1 за розбіжності складу чи висновку суду."""
    джерела = Path(__file__).resolve().parents[3] / "джерела"
    читач = argparse.ArgumentParser(description=__doc__)
    читач.add_argument("--джерела", type=Path, default=джерела, help="тека коду, який проходить пробу")
    параметри = читач.parse_args()
    sys.path.insert(0, str(параметри.джерела.resolve()))
    прогін = runpy.run_path(str(джерела / "ядро/тести/тест_склад_з_доповненням.py"))["прогін"]

    звіт = {"без доповнення": прогін(False), "із шапкою": прогін(True),
            "із сережками": прогін(True, "Сережки", "drops")}
    print(json.dumps(звіт, ensure_ascii=False, indent=2))
    збігається = all(дані[крок][поле] == дані["суд_складу"][поле]
                    for дані in звіт.values() for крок in ("вибір", "опис", "картка")
                    for поле in ("склад", "легше", "тепло"))
    return int(not збігається)


if __name__ == "__main__":
    raise SystemExit(головна())
