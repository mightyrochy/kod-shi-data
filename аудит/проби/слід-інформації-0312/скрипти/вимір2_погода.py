"""Вимір 2: погода в пулі, відомі входи та відсів за температурою й опадами."""
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ядро_локально as я  # noqa: E402
from суд_погода import смуга_типу  # noqa: E402

рр = я.речі()
сезон = Counter()
for _, р in рр:
    з = р.поля["сезон_тканини"].значення
    сезон["відома" if isinstance(з, (tuple, list)) and з else "невідома"] += 1
взуття = [р for _, р in рр if р.слот == "взуття"]
тип_взуття = Counter("смуга типу є" if isinstance(р.поля["тип"].значення, str) and смуга_типу(р.поля["тип"].значення)
                     else "нема" for р in взуття)
print("сезон_тканини (K-MAT-03):", dict(сезон), "з", len(рр))
print("взуття:", len(взуття), "смуга_типу (K-SHO-16):", dict(тип_взуття))
print("типи взуття без смуги:", Counter(р.поля["тип"].значення for р in взуття
                                        if not (isinstance(р.поля["тип"].значення, str)
                                                and смуга_типу(р.поля["тип"].значення))).most_common(8))
слоти_ід = {р.ід: р.слот for _, р in рр}
del рр, взуття

БАЗА = {"occasion": {"value": "work", "quote": "в офіс"}, "movement": {"value": "walk", "quote": "пішки"}}
СИТУАЦІЇ = {
    "без погоди": ({}, "в офіс пішки"),
    "мороз -8, сніг": ({"weather_band": {"value": "frost", "quote": "мороз -8"},
                        "precipitation": {"value": "snow", "quote": "сніг"}}, "в офіс пішки, мороз -8, сніг"),
    "мороз -8, без опадів": ({"weather_band": {"value": "frost", "quote": "мороз -8"}}, "в офіс пішки, мороз -8"),
    "+3, дощ": ({"weather_band": {"value": "cold", "quote": "+3"},
                 "precipitation": {"value": "rain", "quote": "дощ"}}, "в офіс пішки, +3, дощ"),
    "лише дощ (без градусів)": ({"precipitation": {"value": "rain", "quote": "дощ"}}, "в офіс пішки, дощ"),
    "+25, сухо": ({"weather_band": {"value": "warm", "quote": "+25"},
                   "precipitation": {"value": "none", "quote": "сухо"}}, "в офіс пішки, +25, сухо"),
}
for назва, (факти, слова) in СИТУАЦІЇ.items():
    с = я.ситуація_з({"facts": {**БАЗА, **факти}}, слова)
    _, _, п = я.пул_для(с)
    за_межею = defaultdict(Counter)
    for в in п.відкинуто:
        if в["межа"] in ("K-MAT-03", "K-SHO-16", "погода_запису", "вид_дня"):
            за_межею[в["межа"] + ":" + в["причина"]][в["ід"]] = 1
    пар = п.слоти.get("взуття", 0)
    print(f"\n{назва}: смуга_погоди={п.смуга_погоди}, сіль={с.виведено.get('сіль').значення if с.виведено.get('сіль') else '—'};"
          f" допущено {len(п.речі)}, з них {пар} пар взуття; обов'язкові {п.обовʼязкові}; потрібні {п.потрібні}")
    for м, ід in за_межею.items():
        print("  ", м, len(ід), dict(Counter(слоти_ід[і] for і in ід).most_common()))
    print("   невідомі межі:", п.невідомі_межі)
    del п
