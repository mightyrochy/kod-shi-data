"""Розбір прогону 06.12 і Sonnet 05.12: запит складання, відповідь → екран, текст картки. Лише читання."""
import collections
import json
import os
import re
import statistics
import sys

sys.path.insert(0, os.path.dirname(__file__))
import обміни as О  # noqa: E402

ВИХІД = {}


def тека(с):
    return os.path.join(О.SONNET, с[2:]) if с.startswith("S:") else os.path.join(О.ПРОГІН, с)


СЦЕНИ = О.сцени() + ["S:" + с for с in О.сцени(О.SONNET)]


def причини(що):
    вих = collections.Counter()
    for ч in re.split(r";\s*(?=outfits\[)", що or ""):
        м = re.match(r"outfits\[[^\]]*\]\.\w+:\s*(.*)$", ч.strip())
        вих[(м.group(1) if м else ч.strip())[:80]] += 1
    return вих


def а_запит(о):
    с = [x for x in о if x["вид"] == "складання"]
    if not с:
        return None
    б = с[0]["тіло"]
    рядки = б["pool"]["rows"]
    колонки = б["pool"]["cols"]
    і = колонки.index("description") if "description" in колонки else None
    довжини = [len(р[і] or "") for р in рядки] if і is not None else [0]
    за_колонкою = {к: sum(len(json.dumps(р[н], ensure_ascii=False)) for р in рядки) for н, к in enumerate(колонки)}
    повне = len(json.dumps(б, ensure_ascii=False))
    невідомо = {к: sum(1 for р in рядки if р[н] in (None, "unknown", "", [], {})) for н, к in enumerate(колонки)}
    правила = б.get("style_rules", [])
    return dict(
        викликів=len(с), рядків=len(рядки), колонки=колонки, видів=dict(collections.Counter(р[колонки.index("kind")] for р in рядки)),
        опис_мін=min(довжини), опис_мед=int(statistics.median(довжини)), опис_макс=max(довжини),
        симв=[x["симв"] for x in с], вхід_т=[x["вхід_т"] for x in с], вихід_т=[x["вихід_т"] for x in с],
        стоп=[x["стоп"] for x in с], с=[x["с"] for x in с],
        частка_пулу=round(len(json.dumps(б["pool"], ensure_ascii=False)) / повне, 3),
        частка_колонок={к: round(в / max(1, sum(за_колонкою.values())), 3) for к, в in за_колонкою.items()},
        невідомо=невідомо,
        полів_дня=len([к for к in б["day"] if к not in ("stages", "unknown")]), невідоме_дня=б["day"].get("unknown"),
        відомо_дня={к: (в.get("value"), в.get("source")) for к, в in б["day"].items() if isinstance(в, dict)},
        випадок=б["case"], правил_завдання=len(б["task"]["rules"]),
        style_rules=len(правила), з_missing_input=sum(1 for п in правила if "missing_input" in п),
        person_симв=len(json.dumps(б["person"], ensure_ascii=False)),
        person_кирилиця=round(len(re.findall(r"[а-яіїєґ]", json.dumps(б["person"], ensure_ascii=False), re.I))
                              / max(1, len(re.findall(r"[a-zа-яіїєґ]", json.dumps(б["person"], ensure_ascii=False), re.I))), 2),
        silhouette_мова="uk" if re.search(r"[а-яії]", json.dumps(б.get("silhouette", {}), ensure_ascii=False)) else "en",
        outfits_wanted=б.get("outfits_wanted"), polюси=[п["id"] for п in б.get("poles", [])],
        required_kinds=б.get("required_kinds"), kinds_missing=б.get("kinds_missing"),
    )


def б_складання(о, звіт):
    """Запропоновано (розбір відповіді) і що з цим зробив читач (звіт ядра)."""
    запр = []
    for x in о:
        if x["вид"] in ("складання", "ремонт", "вибір"):
            д = О.json_відповіді(x["відповідь"])
            н = len(д.get("outfits", [])) if isinstance(д, dict) and isinstance(д.get("outfits"), list) else None
            enum = None
            if x["вид"] == "вибір":
                sch = x["тіло"].get("answer_schema", {}) if isinstance(x["тіло"], dict) else {}
                enum = re.findall(r'"enum": \[([^\]]*)\]', json.dumps(sch, ensure_ascii=False))
            запр.append(dict(н=x["н"], вид=x["вид"], образів=н, стоп=x["стоп"], retry="retry" in (x["тіло"] or {}),
                             вихід_т=x["вихід_т"], с=x["с"], обрано=(д or {}).get("chosen") if x["вид"] == "вибір" else None,
                             enum=enum))
    кроки = []
    відмови = collections.Counter()
    for з in (звіт or {}).get("вироки_ядра", []):
        if "крок" not in з:
            continue
        зб = з.get("збій") or {}
        р = dict(крок=з["крок"], рука=з.get("рука"), спроба=з.get("спроба", зб.get("спроба")))
        if з.get("заява") == "verified_outfits_kept":
            р["прийнято"] = len(з["образи"])
        else:
            р["вид_збою"] = зб.get("вид")
            if з["крок"] in ("складання", "ремонт") and зб.get("вид") == "схема":
                пр = причини(зб.get("що"))
                р["відкинуто"] = sum(пр.values())
                р["причини"] = dict(пр)
                відмови.update({(з["крок"], к): в for к, в in пр.items()})
            else:
                р["що"] = (зб.get("що") or "")[:200]
        кроки.append(р)
    заяви = collections.Counter(з.get("заява") for з in (звіт or {}).get("вироки_ядра", []) if "заява" in з)
    картки = [dict(рука=к["рука"], вирок=к["вирок"], збій=к["збій"], речей=len(к["речі"]),
                   назви=[р["назва"] for р in к["речі"]]) for к in (звіт or {}).get("картки", [])]
    return dict(виклики=запр, кроки=кроки, відмови={f"{к[0]}: {к[1]}": в for к, в in відмови.items()},
                заяви=dict(заяви), картки=картки)


КІНЕЦЬ_ТЕКСТУ = re.compile(r"\n(Або додати картинку вручну|Вдягнеш\?)")
ШАБЛОН = {
    "недоступне": "Пояснення до цього образу недоступне",
    "у_складі": "У складі образу",
    "не_вдалося": "Не вдалося перевірити",
    "без_тексту": "— без тексту",
    "перед_покупкою": "Перед покупкою",
    "на_примірці": "примірц",
}


def в_текст(картка):
    т = картка.get("текст") or ""
    м = КІНЕЦЬ_ТЕКСТУ.search(т)
    return т[: м.start()] if м else т


def в_картки(звіт):
    вих = []
    for к in (звіт or {}).get("картки", []):
        т = в_текст(к)
        рядки = [р for р in т.split("\n") if р.strip()]
        вих.append(dict(рука=к["рука"], рядків=len(рядки),
                        шаблон={ш: sum(1 for р in рядки if с in р) for ш, с in ШАБЛОН.items()},
                        латиниця=sum(1 for р in рядки if re.search(r"\b[a-z]{3,}(_[a-z]+)*\b", р)),
                        текст=т[:1500]))
    return вих


def в_коди(звіт):
    """Коди розбіжностей тексту картки за рукою і спробою, зі звіту ядра."""
    вих = []
    for з in (звіт or {}).get("вироки_ядра", []):
        if з.get("крок") == "текст_картки":
            зб = з["збій"]
            коди = [ч.split(":")[0].strip() for ч in (зб.get("що") or "").split(";") if ч.strip()]
            вих.append(dict(рука=з.get("рука"), спроба=зб.get("спроба"), вид=зб.get("вид"), коди=коди))
    return вих


def в_виклики(о):
    вих = []
    for x in о:
        if x["вид"] == "текст_картки":
            тіло = x["тіло"] or {}
            факти = тіло.get("facts") or []
            if isinstance(факти, dict):
                факти = list(факти.values())
            стани = collections.Counter((ф.get("state") if isinstance(ф, dict) else "?") for ф in факти)
            правила = (тіло.get("task") or {}).get("rules", [])
            д = О.json_відповіді(x["відповідь"]) or {}
            вих.append(dict(н=x["н"], фото=x["фото"], симв=x["симв"], вхід_т=x["вхід_т"], вихід_т=x["вихід_т"],
                            с=x["с"], retry="retry" in тіло or any("попередньої відповіді" in р for р in правила),
                            фактів=len(факти), стани=dict(стани), правил=len(правила),
                            англ_правило=any("Write the sentences in English" in р for р in правила),
                            мова_відповіді="uk" if re.search(r"[а-яії]", json.dumps(д, ensure_ascii=False)) else "en",
                            розділи={к: len(в) for к, в in д.items() if isinstance(в, list)}))
    return вих


def ґ_час(тека_сцени, о):
    лог = open(os.path.join(тека_сцени, "лог.txt"), encoding="utf-8").read() if os.path.exists(
        os.path.join(тека_сцени, "лог.txt")) else ""
    рука1 = re.findall(r"рука 1: картка за ([\d.,]+) с", лог)
    усі = re.findall(r"усі картки: ([\d.,]+) с", лог)
    план = re.findall(r"ПЛАНУВАЛЬНИК[^\n]*", лог)
    за_видом = collections.defaultdict(lambda: [0, 0.0, 0])
    for x in о:
        з = за_видом[x["вид"]]
        з[0] += 1
        з[1] += x["с"] or 0
        з[2] += x["вихід_т"] or 0
    проксі = os.path.join(тека_сцени, "проксі.txt")
    перемикань, перемик_с = 0, 0.0
    if os.path.exists(проксі):
        т = open(проксі, encoding="utf-8").read()
        мм = re.findall(r"(?:завантаж|перемик|load)[^\n]*?([\d.]+)\s*с", т, re.I)
        перемикань = len(мм)
        перемик_с = sum(float(м) for м in мм)
    return dict(рука1=рука1, усі=усі, планувальник=план[:3], викликів=len(о),
                за_видом={к: dict(викликів=в[0], с=round(в[1], 1), вихід_т=в[2]) for к, в in за_видом.items()},
                модель_с=round(sum(x["с"] or 0 for x in о), 1), перемикань=перемикань, перемик_с=round(перемик_с, 1))


for с in СЦЕНИ:
    т = тека(с)
    о = О.обміни(т)
    звіт = О.звіт_ядра(т)
    ВИХІД[с] = dict(а=а_запит(о), б=б_складання(о, звіт), в_коди=в_коди(звіт), в_виклики=в_виклики(о),
                    в_картки=в_картки(звіт), ґ=ґ_час(т, о))

json.dump(ВИХІД, open("/tmp/розбір/стилістка-картка/аналіз.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("ok", len(ВИХІД))
