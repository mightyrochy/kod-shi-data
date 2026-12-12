"""Фіксуємо точні уривки. Ані поля, ані запропоновані коди до читача не передаємо."""
import gzip
import json
from pathlib import Path
import sys

from привязка import вхід
from аналіз import читати, відбиток
from дані_словника import ТУТ as СЛОВНИК

ТУТ = Path(__file__).resolve().parent


def справжні(архів, розмітка):
    вибір = {і: ("картки", х) for і, х, в in читати(ТУТ.parent / "згадування/картки.jsonl.gz")}
    for к, і, текст, _, перевірка in читати(розмітка):
        if і:
            assert і not in вибір
            вибір[і] = ("описи", відбиток(текст))
    підказки = {і: р for і, р in читати(СЛОВНИК / "кандидати.jsonl.gz") if і in вибір}
    for і, запис in читати(архів):
        if і not in вибір:
            continue
        тип, х = вибір.pop(і)
        текст = запис["опис"]
        assert х == відбиток(текст)
        адреси = sorted([а, б, н] for п, к, підтримка in підказки.get(і, []) for н, а, б in підтримка)
        if адреси:
            yield [х[:6], і, тип, текст, адреси, []]
    assert not вибір


def зібрати(архів, розмітка):
    описи = list(справжні(архів, розмітка))
    for к, і, текст, слова, еталон in читати(розмітка):
        if еталон:
            слово = еталон[0][0]
            assert текст.count(слово) == 1
            а = текст.index(слово)
            описи.append([к, None, "контроль", текст, [[а, а+len(слово), None]], еталон])
    assert len({р[0] for р in описи}) == len(описи)
    with gzip.GzipFile(ТУТ / "спостереження.jsonl.gz", "wb", mtime=0) as ф:
        for р in описи:
            ф.write((json.dumps(р, ensure_ascii=False)+"\n").encode())


def аркуші(тека):
    завдання = (ТУТ / "завдання.txt").read_text()
    for бік in "ab":
        дані = sorted(читати(ТУТ / "спостереження.jsonl.gz"), key=lambda р: відбиток(бік + р[0]))
        for н in range(3):
            рядки = []
            for к, і, тип, текст, адреси, еталон in дані[н::3]:
                рядки.append(вхід(текст, адреси))
            (тека / f"{бік}{н}.txt").write_text(завдання+"\n"+"\n".join(рядки)+"\n")


if __name__ == "__main__":
    if len(sys.argv) > 2:
        зібрати(*sys.argv[2:])
    аркуші(Path(sys.argv[1]))
