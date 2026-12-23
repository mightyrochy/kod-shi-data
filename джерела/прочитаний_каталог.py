"""Складає файл прочитаного каталогу з вантажу сторінки (`ядро/готовий_каталог.py`).

Вжиток:  python3 прочитаний_каталог.py <зібрана сторінка index.html> <вихідний файл>

Команду кличе викладка; збірка (`build_артефакт.py`) складає той самий файл тим самим `скласти`. Читає код і каталог,
які вже лежать у сторінці, тож файл відповідає саме їй; вміст не з тим sha256 чи розміром, що вшиті в сторінку, —
відмова. Складає CPython
3.12.1, як байткод (`build_байткод`): та сама версія Python, що в Pyodide телефона; інший інтерпретатор задають
змінною `LYUSTERKO_PYC_PYTHON`.

Той самий вміст — від тієї самої сторінки, того самого Python і тієї самої libm: тека, час і `PYTHONHASHSEED` на нього
не впливають, а zlib міняє лише стиснуті байти, яких сторінка не звіряє.
"""
import base64
import io
import json
import os
import re
import subprocess
import sys
import tempfile
import zipfile

from build_байткод import інтерпретатор

НАЗВА = "каталог_прочитаний.bin"

# Виконується в розпакованому вантажі, як на телефоні: каталог — той самий `протокол._каталог` за іменем зі сторінки.
_СКЛАДАЧ = r'''
import json, os, sys
if sys.version_info[:3] != (3, 12, 1):
    sys.exit("прочитаний каталог: потрібен CPython 3.12.1")
тека, фід, вихід = sys.argv[1:]
sys.path.insert(0, тека)
os.chdir(тека)
from ядро import готовий_каталог, протокол
дані = готовий_каталог.скласти(протокол._каталог({"каталог": фід}))
with open(вихід, "wb") as файл:
    файл.write(дані)
print(*готовий_каталог.підпис(дані))
'''


def скласти(вантаж, фід, вихід):
    """Пише файл прочитаного каталогу вантажу `вантаж` (zip сторінки) і повертає (sha256, розмір) його вмісту."""
    python = інтерпретатор()
    вихід = os.path.abspath(вихід)
    оточення = {к: в for к, в in os.environ.items() if к not in ("PYTHONPATH", "PYTHONHOME")}
    with tempfile.TemporaryDirectory(prefix="liusterko-catalog-") as тека:
        with zipfile.ZipFile(io.BytesIO(вантаж)) as архів:
            архів.extractall(тека)
        складач = subprocess.run([python, "-s", "-P", "-B", "-X", "utf8", "-c", _СКЛАДАЧ, тека, фід, вихід],
                                 check=True, env=оточення, cwd=тека, stdout=subprocess.PIPE, text=True)
    сума, розмір = складач.stdout.split()[-2:]
    return сума, int(розмір)


def _зі_сторінки(html, назва):
    """Значення сталої сторінки `const <назва> = <рядок чи число>;`."""
    збіг = re.search(r'const %s = ("[^"\\]*(?:\\.[^"\\]*)*"|\d+);' % назва, html)
    if not збіг:
        raise SystemExit("у сторінці нема сталої " + назва)
    return json.loads(збіг[1])


def main(сторінка, вихід):
    with open(сторінка, encoding="utf-8") as файл:
        html = файл.read()
    є = скласти(base64.b64decode(_зі_сторінки(html, "МОДУЛІ_ПОКАЗУ")), _зі_сторінки(html, "ФІД_П"), вихід)
    чекає = _зі_сторінки(html, "СУМА_КАТАЛОГУ_П"), _зі_сторінки(html, "РОЗМІР_КАТАЛОГУ_П")
    if є != чекає:
        raise SystemExit("прочитаний каталог: вміст %s, %d Б, а сторінка чекає %s, %d Б" % (*є, *чекає))
    print("прочитаний каталог: %s · %d Б, вміст %d Б · sha256 %s" % (вихід, os.path.getsize(вихід), є[1], є[0]))


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit(__doc__)
    main(sys.argv[1], sys.argv[2])
