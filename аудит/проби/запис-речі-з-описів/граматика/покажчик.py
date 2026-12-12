"""Покажчик граматичних конструкцій з адресами згадок в оригінальному тексті."""
from collections import Counter, defaultdict
import gzip
import hashlib
import json
from pathlib import Path
import sys

from аналіз import читати, відбиток
from граматика import звязки


def ключ(слова, ребро):
    а, роль, б, опора, маркери = ребро
    початок = слова[а][2].lower()
    кінець = слова[б][2].lower()
    звязка = слова[опора][2].lower()
    if роль == "amod" or (роль == "acomp" and звязка == "be"):
        відношення = "ознака"
    elif роль in ("compound", "nummod", "poss"):
        відношення = роль
    else:
        відношення = f"{роль}/{звязка}"
    м = tuple((слова[д][2].lower(), слова[д][5] == а, слова[д][5] == б) for д in маркери)
    return початок, відношення, кінець, м


def підпис(хеші):
    return hashlib.sha256(json.dumps(sorted(хеші.items()), ensure_ascii=False).encode()).hexdigest()


def звести(тека, файл):
    адреси = defaultdict(list)
    форми = defaultdict(Counter)
    хеші = {}
    for ч in range(3):
        for і, х, слова in читати(тека / f"{ч}.jsonl.gz"):
            assert і not in хеші
            хеші[і] = х
            for ребро in звязки(слова):
                к = ключ(слова, ребро)
                if к[1] == "ознака":
                    форми[к][ребро[1]] += 1
                а, _, б, г, м = ребро
                найперше, останнє = min(а, б, г, *м), max(а, б, г, *м)
                адреси[к].append((і, слова[найперше][0], слова[останнє][0] + len(слова[останнє][1])))
    номери = {і: н for н, і in enumerate(sorted(хеші))}
    разом = повтори = 0
    with gzip.GzipFile(файл, "wb", mtime=0) as ф:
        ф.write((json.dumps([підпис(хеші), len(хеші)]) + "\n").encode())
        for к in sorted(адреси):
            місця = sorted((номери[і], а, б) for і, а, б in адреси[к])
            речей = len({і for і, _, _ in місця})
            разом += len(місця)
            if речей > 1:
                повтори += len(місця)
            рядок = json.dumps([к, речей, місця], separators=(",", ":"), ensure_ascii=False)
            ф.write((рядок + "\n").encode())
    print("Згадок, груп, згадок у групах з двома чи більше товарами", разом, len(адреси), повтори)
    подвійні = [(к, р) for к, р in форми.items() if len(р) == 2]
    print("Ознак з двома формами, згадок у них", len(подвійні), sum(р.total() for _, р in подвійні))
    for к, р in sorted(подвійні, key=lambda пара: -min(пара[1].values()))[:10]:
        print(к, dict(р))


def знайти(файл, архів, перше, друге):
    with gzip.open(архів) as ф:
        описи = {і: р["опис"] for і, р in map(json.loads, ф)}
    хеші = {і: відбиток(т) for і, т in описи.items()}
    іди = sorted(описи)
    покажчик = читати(файл)
    if next(покажчик) != [підпис(хеші), len(іди)]:
        raise ValueError("Змінився опис або склад каталогу. Треба перебудувати покажчик.")
    for ключі, речей, адреси in покажчик:
        if ключі[0] == перше and ключі[2] == друге:
            yield ключі, речей, [(іди[н], а, б, описи[іди[н]][а:б]) for н, а, б in адреси]


if __name__ == "__main__":
    файл = Path(__file__).with_name("групи.jsonl.gz")
    if len(sys.argv) == 2:
        звести(Path(sys.argv[1]), файл)
    else:
        for к, н, згадки in знайти(файл, *sys.argv[1:]):
            print(к, н, "товарів", len(згадки), "згадок")
            for приклад in згадки[:3]:
                print(*приклад)
