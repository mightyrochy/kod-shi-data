"""Вимір 13: сезон тканини (K-MAT-03) з каталогу проти запису речі — скільки речей має смугу з кожного джерела і чи
вони сходяться.

Каталог: `річ.поля["сезон_тканини"]` (слова назви, `verify.СЕЗОН_ТКАНИНИ`). Запис: ті самі корені таблиці через коди
запису — `fabric_type` (chiffon, tweed, boucle, velvet, velour, fleece) і найбільша частка волокна оболонки `fiber`
(linen, wool, cashmere, mohair, angora); обидва — об'єднання смуг. Скільки речей морозу мали б «fabric_off_temperature»
з кожного джерела (смуга frost поза смугою речі далі за допуск — `verify.поза_смугою_тканини`). Без мережі й моделі."""
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ядро_локально as я  # noqa: E402
from ядро import річ  # noqa: E402
from ядро.місце_речі import ДОБІР  # noqa: E402
from verify import СЕЗОН_ТКАНИНИ, поза_смугою_тканини  # noqa: E402

КОРІНЬ = {"chiffon": "шифон", "tweed": "твід", "boucle": "букле", "velvet": "оксамит", "velour": "велюр",
          "fleece": "фліс", "linen": "льон", "wool": "вовн", "cashmere": "кашемір", "mohair": "мохер", "angora": "ангор"}


def смуга_запису(р):
    код = р.код or {}
    смуги = set()
    тип = код.get("fabric_type")
    if тип is not None and тип.значення in КОРІНЬ:
        смуги |= СЕЗОН_ТКАНИНИ[КОРІНЬ[тип.значення]]
    волокно = код.get("fiber")
    частини = [ч for ч in (волокно.значення if волокно is not None and isinstance(волокно.значення, (list, tuple)) else ())
               if isinstance(ч, dict) and ч.get("part") == "shell" and isinstance(ч.get("share"), (int, float))]
    if частини:
        головне = max(частини, key=lambda ч: ч["share"])
        if головне.get("fiber") in КОРІНЬ:
            смуги |= СЕЗОН_ТКАНИНИ[КОРІНЬ[головне["fiber"]]]
    return tuple(смуги) or None


лік = Counter()
поза = Counter()
for рядок in я.каталог():
    р = річ.читати(рядок)
    кат = р.поля["сезон_тканини"].значення
    кат = tuple(кат) if isinstance(кат, (list, tuple)) and кат else None
    зап = смуга_запису(р)
    лік[("каталог" if кат else "-", "запис" if зап else "-")] += 1
    if кат and зап:
        лік["сходяться" if set(кат) == set(зап) else "різні"] += 1
    for назва, смуга in (("каталог", кат), ("запис", зап)):
        if смуга:
            відстань = поза_смугою_тканини(смуга, "frost")
            if відстань is not None and відстань > ДОБІР["допуск_погоди"]:
                поза[(назва, р.слот)] += 1
print("речей зі смугою (каталог, запис):", sorted((str(к), в) for к, в in лік.items()))
print("мороз — fabric_off_temperature за джерелом і місцем:", sorted((str(к), в) for к, в in поза.items()))
