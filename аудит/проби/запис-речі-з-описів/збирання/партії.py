"""Готує описані в оцінка.md рядки та повертає відповідь до того самого товару."""
import gzip
import json
import sys
from pathlib import Path

ТУТ = Path(__file__).resolve().parent
sys.path.insert(0, str(ТУТ.parents[3] / "джерела"))
import оцінка  # noqa: E402


def підготувати(знімок, тека, груп):
    if груп < 1 or any(тека.glob("адреси-*.json")) or any(тека.glob("оцінки-*.txt")):
        raise ValueError("Потрібні окрема тека без попередніх партій і додатне число груп")
    # Число виконавців на зміст картки та відбиток не впливає.
    def порядок(пара):
        ід, р = пара
        return str(р["місце"]), str(р["код"].get("kind")), ід
    with gzip.open(знімок) as файл:
        усі = sorted(map(json.loads, файл), key=порядок)
    тека.mkdir(exist_ok=True)
    for г in range(груп):
        адреси = []
        with (тека / f"описи-{г}.txt").open("w") as описи:
            for н, (ід, р) in enumerate(усі[г::груп]):
                print(н, оцінка.дати_моделі(р), file=описи)
                адреси.append([ід, оцінка.відбиток(р)])
        (тека / f"адреси-{г}.json").write_text(json.dumps(адреси, ensure_ascii=False))


def відповіді(тека):
    всі = {}
    for файл in sorted(тека.glob("адреси-*.json")):
        адреси = json.loads(файл.read_text())
        вхід = файл.with_name(файл.stem.replace("адреси-", "оцінки-") + ".txt")
        н = 0
        for рядок in вхід.read_text().splitlines():
            if not рядок.strip():
                continue
            перша, *коди = рядок.split()
            if int(перша) != н:
                raise ValueError((вхід, перша, н))
            for код in коди:
                ід, слід = адреси[н]
                if ід in всі:
                    raise ValueError(f"Повтор {ід}")
                всі[ід] = (слід, код.split("/"))
                н += 1
        if н != len(адреси):
            raise ValueError(f"Неповна відповідь {вхід}")
    return всі


def зберегти(знімок, тека, вихід):
    коди = відповіді(тека)
    журнал = {}
    with gzip.open(знімок) as файл:
        for ід, р in map(json.loads, файл):
            слід, (ціле, *частини) = коди.pop(ід)
            рядок = журнал[ід] = {"вхід": слід, "річ": ціле}
            if оцінка.відбиток(р) != слід:
                raise ValueError(f"Відповідь до іншої версії опису {ід}")
            склад = р["код"].get("parts")
            if isinstance(склад, list):
                рядок["частини"] = [[ч.get("kind"), None if в == "-" else в]
                                     for ч, в in zip(склад, частини, strict=True)]
            elif частини:
                raise ValueError(f"Зайві частини {ід}")
            оцінка.вкласти(р, рядок)
    if коди:
        raise ValueError(f"Зайві відповіді {len(коди)}")
    текст = json.dumps(журнал, ensure_ascii=False, separators=(",", ":"), sort_keys=True)
    вихід.write_bytes(gzip.compress(текст.encode(), mtime=0))


if __name__ == "__main__":
    дія, архів, куди, аргумент = sys.argv[1:]
    if дія == "підготувати":
        підготувати(архів, Path(куди), int(аргумент))
    elif дія == "зберегти":
        зберегти(архів, Path(куди), Path(аргумент))
    else:
        raise ValueError(дія)
