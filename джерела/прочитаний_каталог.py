"""Складає файл прочитаного каталогу з вантажу сторінки (`ядро/готовий_каталог.py`).

Вжиток:  python3 прочитаний_каталог.py <зібрана сторінка index.html> <вихідний файл>

Команду кличе викладка; збірка (`build_артефакт.py`) складає той самий файл тим самим `скласти`. Читає код і каталог,
які вже лежать у сторінці, тож файл відповідає саме їй; не той sha256, що вшитий у сторінку, — відмова. Складає CPython
3.12.1, як байткод (`build_байткод`): та сама версія Python, що в Pyodide телефона; інший інтерпретатор задають
змінною `LYUSTERKO_PYC_PYTHON`.

Ті самі байти — від тієї самої сторінки, того самого Python і тієї самої системи (zlib, libm): тека, час і
`PYTHONHASHSEED` на них не впливають.
"""
import base64
import hashlib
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
'''


def скласти(вантаж, фід, вихід):
    """Пише файл прочитаного каталогу вантажу `вантаж` (zip сторінки) і повертає його sha256."""
    python = інтерпретатор()
    вихід = os.path.abspath(вихід)
    оточення = {к: в for к, в in os.environ.items() if к not in ("PYTHONPATH", "PYTHONHOME")}
    with tempfile.TemporaryDirectory(prefix="liusterko-catalog-") as тека:
        with zipfile.ZipFile(io.BytesIO(вантаж)) as архів:
            архів.extractall(тека)
        subprocess.run([python, "-s", "-P", "-B", "-X", "utf8", "-c", _СКЛАДАЧ, тека, фід, вихід],
                       check=True, env=оточення, cwd=тека)
    with open(вихід, "rb") as файл:
        return hashlib.sha256(файл.read()).hexdigest()


def _зі_сторінки(html, назва):
    """Значення рядкової сталої сторінки `const <назва> = "…";`."""
    збіг = re.search(r'const %s = ("[^"\\]*(?:\\.[^"\\]*)*");' % назва, html)
    if not збіг:
        raise SystemExit("у сторінці нема сталої " + назва)
    return json.loads(збіг[1])


def main(сторінка, вихід):
    with open(сторінка, encoding="utf-8") as файл:
        html = файл.read()
    сума = скласти(base64.b64decode(_зі_сторінки(html, "МОДУЛІ_ПОКАЗУ")), _зі_сторінки(html, "ФІД_П"), вихід)
    чекає = _зі_сторінки(html, "СУМА_КАТАЛОГУ_П")
    if сума != чекає:
        raise SystemExit("прочитаний каталог: sha256 %s, а сторінка чекає %s" % (сума, чекає or "(порожньо)"))
    print("прочитаний каталог: %s · %d Б · sha256 %s" % (вихід, os.path.getsize(вихід), сума))


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit(__doc__)
    main(sys.argv[1], sys.argv[2])
