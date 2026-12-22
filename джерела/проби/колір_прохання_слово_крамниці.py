"""Чи прохання й відмова за кольором бачать річ тим словом, яким її зве картка (#5652): увесь каталог, без моделі.

Для кожного слова прохання — скільки речей воно знаходить за самим блоком відтінку і скільки зі словом крамниці, і якими
словами звуться додані та зняті речі.

Запуск із теки `джерела`: python3 проби/колір_прохання_слово_крамниці.py [слово …]
"""
import collections
import gzip
import shutil
import sys
import tempfile
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path.cwd()))
import фід_варіант as ВАР  # noqa: E402
from фід_розбір import читати_yml  # noqa: E402
from ядро import записи_речей, назва_з_запису as НЗ  # noqa: E402
from ядро.річ import читати  # noqa: E402
from ядро.слово_кольору import збіг_речі  # noqa: E402

СЛОВА = sys.argv[1:] or ["white", "milky", "cream", "beige", "sand", "grey", "black", "yellow", "pink", "powder", "peach",
                         "brown", "camel", "burgundy", "red", "orange", "green", "blue"]
with tempfile.TemporaryDirectory() as тека:
    фід = Path(тека) / "каталог_повний.xml"
    with gzip.open("../каталог_повний.xml.gz", "rb") as з, фід.open("wb") as у:
        shutil.copyfileobj(з, у)
    офери, _ = читати_yml(str(фід))
сестри = ВАР.сестри_варіантів(офери)
рядки = [{"id": o["id"], "слот": None,
          "колір_крамниці": None if ВАР.слово_моделі(o, сестри) else ВАР.поле_одного_кольору(o)} for o in офери]
речі = [читати(р) for р in записи_речей.вкласти(рядки) if "мітки_речі" in р]


def знайдені(слово):
    return {р.ід: р for р in речі if збіг_речі(р, (слово,)).певний}


def звуться(іди, усі):
    return collections.Counter((НЗ.слово_крамниці(усі[і]) or ("—",))[0] for і in іди).most_common(6)


print("речей:", len(речі), "зі словом крамниці:", sum(НЗ.слово_крамниці(р) is not None for р in речі))
for слово in СЛОВА:
    стало = знайдені(слово)
    with mock.patch.object(НЗ, "слово_крамниці", lambda річ: None):
        було = знайдені(слово)
    print(f"{слово}: {len(було)} → {len(стало)}; знято {звуться(було.keys() - стало.keys(), було)}; "
          f"додано {звуться(стало.keys() - було.keys(), стало)}")
