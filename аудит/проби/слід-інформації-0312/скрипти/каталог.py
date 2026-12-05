"""Каталог ядра з диска без мережі: `каталог_повний.xml.gz` (джерело збірки, zbirka.yml) → розпакувати в тимчасову
теку → `фід_каталог.база_прогону(шлях, ліміт_фото=0)` — той самий виклик, що `протокол._каталог` для шляху.
Кеш результату — /tmp/слід-каталог.pkl. Для свіжого виміру `LYUSTERKO_TRACE_CACHE` задає окремий шлях."""
import gzip
import os
import pickle
import shutil
import sys
import tempfile
import time
from pathlib import Path

КОРІНЬ = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(КОРІНЬ / "джерела"))
КЕШ = Path(os.environ.get("LYUSTERKO_TRACE_CACHE", "/tmp/слід-каталог.pkl"))


def каталог():
    if КЕШ.exists():
        return pickle.loads(КЕШ.read_bytes())
    from фід_каталог import база_прогону
    with tempfile.TemporaryDirectory() as тека:
        xml = Path(тека) / "каталог_повний.xml"
        with gzip.open(КОРІНЬ / "каталог_повний.xml.gz", "rb") as в, open(xml, "wb") as н:
            shutil.copyfileobj(в, н)
        cwd = os.getcwd()
        os.chdir(тека)  # кеш="кеш.json" пишеться в теку, не в репозиторій
        try:
            т = time.time()
            б = база_прогону(str(xml), ліміт_фото=0, кеш="кеш.json")
            print(f"база_прогону: {time.time() - т:.1f} с", file=sys.stderr)
        finally:
            os.chdir(cwd)
    к = б["каталог"]
    КЕШ.write_bytes(pickle.dumps(к))
    return к


if __name__ == "__main__":
    к = каталог()
    print(len(к), sorted(к[0])[:40])
