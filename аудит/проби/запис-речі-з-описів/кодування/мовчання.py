"""Проба #6473: що в чинному записі стоїть там, де опис про ознаку мовчить.

Три лічби по всьому файлу `джерела/каталог_записи_речей_v2.jsonl.gz`, лише код, мовної моделі нема:

- `стани` — кожна клітинка, що стосується речі, має один із трьох станів: значення, «none» (нема) чи «невідомо».
  Для пар «та сама річ в іншому кольорі» (`../сестри/родини.json`) — які два стани дістала та сама річ.
- `слово` — для кількох ознак, які опис називає одним словом (кишені, каптур, підкладка, лацкани, застібка): що
  каже опис там, де клітинка має значення, «none» чи «невідомо», — каже ствердно, заперечує чи мовчить. І для пар,
  де одна річ має значення, а її сестра ні: чи каже про ознаку опис тієї, що мовчить.
- `тиха сестра` — у парах, де одна річ має значення, а її сестра ні: чи мала «тиха» менше фото в картці крамниці
  (`каталог_записи_v1.jsonl.gz`, `кадри`) і чи коротший її опис.
- `крок` — `stride_room`, порахований кодом з довжини, силуету й деталей за власним означенням поля, проти того, що
  написала модель.

    python3 аудит/проби/запис-речі-з-описів/кодування/мовчання.py   # -> мовчання.json
"""
import collections
import gzip
import itertools
import json
import re
from pathlib import Path

ТУТ = Path(__file__).resolve().parent
КОРІНЬ = ТУТ.parents[3]
НЕВІДОМО, НЕМА, Є = "невідомо", "нема", "значення"
СЛОВО_НЕМА = re.compile(r"^(?:none|no |not applicable|n/a)", re.IGNORECASE)
ВИЩЕ_КОЛІНА = {"underbust", "waist", "high_hip", "hip", "mid_thigh", "above_knee"}
НИЖЧЕ_КОЛІНА = {"below_knee", "mid_calf", "low_calf", "ankle", "foot", "floor"}
ШТАНИ = re.compile(r"trousers|pants|jeans|shorts|leggings|culottes|joggers|jumpsuit|overalls|romper|playsuit")


def листки(значення):
    if isinstance(значення, dict):
        for частина in значення.values():
            yield from листки(частина)
    elif isinstance(значення, list):
        for частина in значення:
            yield from листки(частина)
    else:
        yield значення


def стан(значення):
    """Значення, «нема» чи «невідомо»: клітинка з частин має значення, коли його має хоч одна частина."""
    усі = [л for л in листки(значення) if л is not None]
    if not усі or all(л == "невідомо" for л in усі):
        return НЕВІДОМО
    if all(л == "невідомо" or (isinstance(л, str) and СЛОВО_НЕМА.match(л)) for л in усі):
        return НЕМА
    return Є


def коди(значення):
    """Коди клітинки множиною; None — клітинка з вільних слів чи з частин."""
    if isinstance(значення, str):
        return set(значення.split("–"))
    if isinstance(значення, dict) and "не_певний" in значення:
        частини = [коди(одне) for одне in значення["не_певний"]]
        return set().union(*частини) if all(частина is not None for частина in частини) else None
    return None


def читати():
    мітки = json.loads((КОРІНЬ / "джерела" / "ядро" / "дані" / "мітки_речі.json").read_text(encoding="utf-8"))["поля"]
    записи = {}
    with gzip.open(КОРІНЬ / "джерела" / "каталог_записи_речей_v2.jsonl.gz", "rt", encoding="utf-8") as потік:
        for рядок in потік:
            ід, запис = json.loads(рядок)
            if isinstance(запис.get("місце"), str) and isinstance(запис.get("код"), dict):
                записи[ід.split("@")[0]] = запис
    return мітки, записи


def стосується(мітки, поле, запис):
    де = мітки[поле].get("де")
    return not де or запис["місце"] in де


def стани(мітки, записи, родини):
    вихід = {}
    for поле, означення in мітки.items():
        клітинки, пари = collections.Counter(), collections.Counter()
        for запис in записи.values():
            if стосується(мітки, поле, запис) and поле in запис["код"]:
                клітинки[стан(запис["код"][поле])] += 1
        if not клітинки:
            continue
        for родина in родини:
            свої = [записи[ід] for ід in родина if ід in записи]
            for а, б in itertools.combinations(свої, 2):
                if not (стосується(мітки, поле, а) and поле in а["код"] and поле in б["код"]):
                    continue
                стан_а, стан_б = sorted((стан(а["код"][поле]), стан(б["код"][поле])))
                назва = f"{стан_а} / {стан_б}"
                if стан_а == стан_б == Є:
                    коди_а, коди_б = коди(а["код"][поле]), коди(б["код"][поле])
                    if коди_а is not None and коди_б is not None:
                        назва = "значення спільне" if коди_а & коди_б else "значення різні"
                пари[назва] += 1
        вихід[поле] = {"джерела": означення.get("джерела", []), "клітинки": dict(клітинки), "пари": dict(пари)}
    return вихід


ЗАПЕРЕЧЕННЯ = re.compile(r"\b(?:no|not|without|non|lacks?|absence of|rather than|instead of|nor)\b[^.;]{0,60}$",
                         re.IGNORECASE)
ТЕМИ = {"pockets": r"\bpockets?\b", "hood": r"\bhood(?:ed|ie)?\b", "lining": r"\blin(?:ed|ing)\b",
        "lapel_type": r"\blapels?\b",
        "fastening": r"\bzip|\bbutton|\bsnap|\bhook|\bbuckle|drawstring|\bties?\b|lace-up|velcro|\bclasp"}


def ствердно(опис, вираз):
    return any(not ЗАПЕРЕЧЕННЯ.search(опис[max(0, збіг.start() - 70):збіг.start()]) for збіг in вираз.finditer(опис))


def слово(мітки, записи, родини):
    """Що каже опис про ознаку там, де клітинка — значення, «нема» чи «невідомо»; і опис сестри, що мовчить."""
    вихід = {}
    for поле, тема in ТЕМИ.items():
        вираз, лік, сестри = re.compile(тема, re.IGNORECASE), collections.Counter(), collections.Counter()
        for запис in записи.values():
            опис = запис.get("опис")
            if not (isinstance(опис, str) and стосується(мітки, поле, запис) and поле in запис["код"]):
                continue
            каже = "каже" if ствердно(опис, вираз) else "заперечує" if вираз.search(опис) else "мовчить"
            лік[f"{стан(запис['код'][поле])} | опис {каже}"] += 1
        for родина in родини:
            свої = [записи[ід] for ід in родина if ід in записи]
            for а, б in itertools.combinations(свої, 2):
                if not (стосується(мітки, поле, а) and поле in а["код"] and поле in б["код"]):
                    continue
                має_а, має_б = (стан(запис["код"][поле]) == Є for запис in (а, б))
                if має_а != має_б:
                    тиха = б if має_а else а
                    каже = isinstance(тиха.get("опис"), str) and ствердно(тиха["опис"], вираз)
                    сестри["опис тихої теж каже" if каже else "опис тихої мовчить чи заперечує"] += 1
        вихід[поле] = {"клітинки": dict(sorted(лік.items())), "пари: одна має значення, друга ні": dict(сестри)}
    return вихід


def тиха_сестра(мітки, записи, родини):
    """Чи пояснює мовчання однієї з двох однакових речей число фото чи довжина опису."""
    кадри = {}
    with gzip.open(КОРІНЬ / "каталог_записи_v1.jsonl.gz", "rt", encoding="utf-8") as потік:
        for рядок in потік:
            картка = json.loads(рядок)
            if "ід" in картка:
                кадри[картка["ід"]] = len(картка.get("кадри") or [])
    вихід = {}
    for поле in ("pockets", "fastening", "collar", "exposure", "volume_zones", "sleeve_shape", "details"):
        лік, слів = collections.Counter(), []
        for родина in родини:
            свої = [ід for ід in родина if ід in записи and ід in кадри and isinstance(записи[ід].get("опис"), str)]
            for а, б in itertools.combinations(свої, 2):
                запис_а, запис_б = записи[а], записи[б]
                if not (стосується(мітки, поле, запис_а) and поле in запис_а["код"] and поле in запис_б["код"]):
                    continue
                має_а, має_б = (стан(запис["код"][поле]) == Є for запис in (запис_а, запис_б))
                if має_а == має_б:
                    continue
                каже, тиха = (а, б) if має_а else (б, а)
                лік["фото порівну" if кадри[тиха] == кадри[каже] else
                    "у тихої фото менше" if кадри[тиха] < кадри[каже] else "у тихої фото більше"] += 1
                слів.append(len(записи[тиха]["опис"].split()) - len(записи[каже]["опис"].split()))
        слів.sort()
        вихід[поле] = {**dict(sorted(лік.items())), "слів в описі тихої мінус у сестри, медіана": слів[len(слів) // 2]}
    return вихід


def крок_кодом(запис):
    """`stride_room` за означенням поля: довжина, ширина крою, розріз чи складки. None — код не може сказати."""
    код = запис["код"]
    if ШТАНИ.search(str(код.get("kind") or "")):
        return "free"
    довжина = коди(код.get("length"))
    if not довжина:
        return None
    if довжина <= ВИЩЕ_КОЛІНА:
        return "free"
    деталі = json.dumps([код.get("details"), код.get("silhouette"), код.get("volume_zones")], ensure_ascii=False).lower()
    if re.search(r"slit|vent|pleat|flare|a[-_ ]line|godet|wrap|tiered|full skirt|gather|circle", деталі):
        return "free"
    if довжина <= НИЖЧЕ_КОЛІНА and re.search(r"pencil|column|sheath|straight|narrow|bodycon|fitted", деталі):
        return "restricted"
    return None


def крок(записи):
    лік = collections.Counter()
    for запис in записи.values():
        if запис["місце"] not in ("низ", "сукня"):
            continue
        модель = запис["код"].get("stride_room")
        модель = модель if модель in ("free", "restricted") else "модель: невідомо"
        лік[f"{модель} | код: {крок_кодом(запис) or 'не може сказати'}"] += 1
    return dict(sorted(лік.items()))


if __name__ == "__main__":
    мітки, записи = читати()
    родини = json.loads((ТУТ.parent / "сестри" / "родини.json").read_text(encoding="utf-8"))
    вихід = {"речей": len(записи), "стани": стани(мітки, записи, родини), "слово": слово(мітки, записи, родини),
             "тиха сестра": тиха_сестра(мітки, записи, родини),
             "крок": крок(записи)}
    (ТУТ / "мовчання.json").write_text(json.dumps(вихід, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print("речей", вихід["речей"])
    for поле, рядок in sorted(вихід["стани"].items(), key=lambda п: -п[1]["клітинки"].get(НЕВІДОМО, 0)):
        к, п = рядок["клітинки"], рядок["пари"]
        print(f'{поле:20} зн {к.get(Є, 0):6} нема {к.get(НЕМА, 0):6} нев {к.get(НЕВІДОМО, 0):6} | пари: '
              f'спільне {п.get("значення спільне", 0):5} різні {п.get("значення різні", 0):5} '
              f'зн/зн {п.get("значення / значення", 0):5} зн/нема {п.get("значення / нема", 0):5} '
              f'зн/нев {п.get("значення / невідомо", 0):5} нема/нев {п.get("невідомо / нема", 0):5} '
              f'нема/нема {п.get("нема / нема", 0):5} нев/нев {п.get("невідомо / невідомо", 0):5}')
    print(json.dumps(вихід["слово"], ensure_ascii=False, indent=1))
    print(json.dumps(вихід["тиха сестра"], ensure_ascii=False, indent=1))
    print(json.dumps(вихід["крок"], ensure_ascii=False, indent=1))
