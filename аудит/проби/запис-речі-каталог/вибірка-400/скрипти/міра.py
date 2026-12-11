"""Дві вади другого кроку на журналі вибірки (останній ok-рядок речі) проти чинного файла записів:
1) опис мовчить про видиме — таблиця «невідомо», де чинний файл (читання фото) каже «нема» (`none` чи словами);
2) значення поза визначенням гасить поле — поле «невідомо», а слово моделі пішло в `слова` (збій форми).
Ще — хибне «нема»: нове «none», де чинний файл знає значення.
  python3 міра.py <журнал> [--поля] [--приклади поле]"""
import collections, gzip, json, pathlib, sys
КОРІНЬ = pathlib.Path(__file__).resolve().parents[5]
sys.path.insert(0, str(КОРІНЬ / 'джерела'))
from ядро import запис as З
журнал = sys.argv[1]
v1 = json.load(gzip.open(КОРІНЬ / 'каталог_записи_речей_v1.json.gz'))
рядки = {}
for л in open(журнал):
    р = json.loads(л)
    if р.get('статус') == 'ok':
        рядки[р['ід']] = р
# Чого на фото не видно — лише зі слів крамниці (лист менеджера 11.12 16:51): ці поля в ваду 1 не йдуть.
НЕВИДИМІ = {"insulation", "lining", "fiber", "water_resistance", "breathability", "care", "uniform_status", "denier",
            "sole_material", "metal", "fineness", "plating", "shop_occasion", "shop_season", "shop_measurements"}
_СТАНИ = (З.НЕВІДОМО, "unknown", "не_стосується", "uncertain")


def нема_подібне(в):
    """Значення чинного файла, яке каже «нема» словами («No visible defects», `{"open_back": "none", …}` з самих «нема»
    й «невідомо»): нове «none» тут — те саме, а не хибне «нема»."""
    if в == "none":
        return True
    if isinstance(в, str):
        с = в.strip().lower()
        return с.startswith(("none", "no ", "no;", "no,", "not ", "nothing", "good")) or any(
            x in с for x in ("no visible", "no wear", "no defect", "no damage", "no pilling", "no scratch", "undamaged",
                             "not applicable"))
    if isinstance(в, dict) and в:
        return all(нема_подібне(x) or x in _СТАНИ for x in в.values()) and any(нема_подібне(x) for x in в.values())
    if isinstance(в, list) and в:
        return all(нема_подібне(x) for x in в)
    return False


ПРИХОВАНІ_НЕМА = collections.Counter()
ВИДИМІ_НЕМА = collections.Counter(); ВСЬОГО = collections.Counter(); ХИБНЕ_НЕМА = collections.Counter()
ЗГАСЛО = collections.Counter(); ЗБОЇ = collections.Counter(); СЛОВА_КРАМНИЦІ = collections.Counter()
приклади = collections.defaultdict(list)
for ід, р in рядки.items():
    з = р['запис']; к = з['код']; місце = з['місце'] if з['місце'] in З.МІСЦЯ else None
    с = (v1.get(ід) or {}).get('код', {})
    for п in З.поля_таблиці():
        if п in З.ВИД or (місце and not З.діє(п, місце)):
            continue
        ВСЬОГО[п] += 1
        if нема_подібне(с.get(п)) and к.get(п, З.НЕВІДОМО) == З.НЕВІДОМО and п in НЕВИДИМІ:
            ПРИХОВАНІ_НЕМА[п] += 1
        elif нема_подібне(с.get(п)) and к.get(п, З.НЕВІДОМО) == З.НЕВІДОМО:
            ВИДИМІ_НЕМА[п] += 1
            приклади[п].append(ід)
        if к.get(п) == 'none' and с.get(п) not in (None, З.НЕВІДОМО) and not нема_подібне(с.get(п)):
            ХИБНЕ_НЕМА[п] += 1
    for п in (з.get('слова') or {}).get('code', {}):
        if к.get(п, З.НЕВІДОМО) == З.НЕВІДОМО:
            ЗГАСЛО[п] += 1
    for п in (з.get('слова') or {}).get('shop_says', {}):
        СЛОВА_КРАМНИЦІ[п] += 1
    for зб in з.get('збої', []):
        ЗБОЇ[зб.split(':')[0]] += 1
print(f"речей {len(рядки)}")
print(f"вада 1 — чинний «none», новий «невідомо»: {sum(ВИДИМІ_НЕМА.values())} полів у "
      f"{sum(1 for ід, р in рядки.items() if any(ід in приклади[п] for п in ВИДИМІ_НЕМА))} речах")
print("   ", ", ".join(f"{п} {ч}" for п, ч in ВИДИМІ_НЕМА.most_common()))
print(f"невидиме (лише зі слів крамниці, не вада): {sum(ПРИХОВАНІ_НЕМА.values())}: "
      + ", ".join(f"{п} {ч}" for п, ч in ПРИХОВАНІ_НЕМА.most_common()))
print(f"хибне «нема» — новий «none», чинний знає значення: {sum(ХИБНЕ_НЕМА.values())}")
print("   ", ", ".join(f"{п} {ч}" for п, ч in ХИБНЕ_НЕМА.most_common()))
print(f"вада 2 — поле згасло (слово моделі в `слова`, код «невідомо»): {sum(ЗГАСЛО.values())}")
print("   ", ", ".join(f"{п} {ч}" for п, ч in ЗГАСЛО.most_common()))
print(f"слова крамниці, що не лягли у форму: {sum(СЛОВА_КРАМНИЦІ.values())}")
print("   ", ", ".join(f"{п} {ч}" for п, ч in СЛОВА_КРАМНИЦІ.most_common()))
print(f"збої (поле: скільки): {sum(ЗБОЇ.values())}")
print("   ", ", ".join(f"{п} {ч}" for п, ч in ЗБОЇ.most_common()))
if '--приклади' in sys.argv:
    п = sys.argv[sys.argv.index('--приклади') + 1]
    for ід in приклади[п][:8]:
        print(ід, '|', рядки[ід]['запис']['опис'][:300].replace('\n', ' '))
