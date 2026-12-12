"""Повтор тих самих запитань у менших пачках. Порівнюємо тільки спільні тексти."""
from pathlib import Path
import sys

from підготувати import ТУТ, читати, відбиток
from привязка import вхід


def короткі(тека):
    завдання = (ТУТ / "завдання.txt").read_text()
    дані = list(читати(ТУТ / "спостереження.jsonl.gz"))
    for бік in "ab":
        for н in range(3):
            рядки = sorted(дані, key=lambda р: відбиток(бік + р[0]))[н::3]
            лишити = {р[0] for р in sorted((р for р in рядки if р[2] != "контроль"),
                                           key=lambda р: відбиток("5654" + р[0]))[:3]}
            менше = [вхід(т, а) for к, і, тип, т, а, е in рядки if е or к in лишити]
            (тека / f"s{бік}{н}.txt").write_text(завдання+"\n"+"\n".join(менше)+"\n")
            print(бік, н, len(менше))


if __name__ == "__main__":
    короткі(Path(sys.argv[1]))
