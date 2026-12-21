"""Лічба проби «впізнання»: які питання правил опис лишає без відповіді й котрі з них закрив допис кожної руки.

    python3 лічба.py судити     # два виклики на річ, без фото -> відповіді/суд/<ід>.json
    python3 лічба.py питання    # один виклик на річ -> відповіді/питання/<ід>.json
    python3 лічба.py            # -> лічба.json

Суддя не знає, з якої руки рядок: дописи всіх рук перемішано. Чи рядок правдивий, він не судить — це `око.json`.
"""
import collections, json, random, statistics, sys
from concurrent.futures import ThreadPoolExecutor

from впізнання import КОРІНЬ, НЕ_ВИДНО, ТУТ, модель

sys.path.insert(0, str(КОРІНЬ / "джерела"))
from ядро import запис as З  # noqa: E402

РУКИ = ("сусіди", "двійники", "поруч", "допиши")
МОВЧИТЬ = """Below are a codebook and a description of one item. For every field of the codebook decide what the description itself does about it:
- "said": its words settle the field, in any wording, or say that the feature is absent; give the words;
- "hidden": it says that this cannot be seen or known;
- "silent": it does not mention it, or too vaguely to choose a value. What such items usually are does not count.

{кодбук}

=== DESCRIPTION ===
{опис}

Return only raw JSON {{field: {{"state": "said"|"hidden"|"silent", "words": words or null}}}} with every field: {поля}."""
РЯДКИ = """Below are a codebook, a description of one item and numbered sentences later added to it. For each sentence: which fields of the codebook does it settle, and with which value? Only fields whose value can be chosen from the sentence itself (that a feature is absent is a value, "none"). Most sentences settle one field or none.

{кодбук}

=== DESCRIPTION ===
{опис}

=== ADDED ===
{рядки}

Return only raw JSON {{number: {{field: value}}}}, {{}} for a sentence that settles none."""


ПИТАННЯ = """Below are a codebook and numbered open points about an item ("part: property"). Which field of the codebook does each point ask about? Most ask about one field or none; do not stretch.

{кодбук}

=== POINTS ===
{рядки}

Return only raw JSON {{number: [fields]}}, [] for a point no field asks about."""


def рядки_руки(ід, рука):
    шлях = ТУТ / "відповіді" / рука / f"{ід}.json"
    д = json.loads(шлях.read_text(encoding="utf-8"))
    вих = []
    for н, к in enumerate(д["кола"], 1):
        for т in к["відкрите"]:
            л = т.get("line")
            вих.append({"рука": рука, "коло": н, "line": л, "видно": bool(л) and not НЕ_ВИДНО.search(л), "seen": т.get("seen")})
    return вих, д


def судити(р):
    шлях = ТУТ / "відповіді" / "суд" / f'{р["id"]}.json'
    if шлях.exists():
        return
    поля = [п for п in З.поля_правил(р["місце"]) if п != "kind"]
    ряд = [т for рука in РУКИ for т in рядки_руки(р["id"], рука)[0] if т["видно"]]
    random.Random(р["id"]).shuffle(ряд)
    try:
        м, ц = модель(МОВЧИТЬ.format(кодбук=З.кодбук_полів(поля), опис=р["опис"], поля=", ".join(поля)))
        л, ц2 = модель(РЯДКИ.format(кодбук=З.кодбук_полів(поля), опис=р["опис"],
                                    рядки="\n".join(f"{н}. {т['line']}" for н, т in enumerate(ряд, 1)))) if ряд else ({}, 0)
    except Exception as е:  # noqa: BLE001
        print("ЗБІЙ", р["id"], repr(е)[:300], flush=True)
        return
    for н, т in enumerate(ряд, 1):
        т["поля"] = {п: v for п, v in (л.get(str(н)) or {}).items() if п in поля}
    шлях.parent.mkdir(parents=True, exist_ok=True)
    шлях.write_text(json.dumps({"id": р["id"], "поля": м, "рядки": ряд, "ціна": ц + ц2}, ensure_ascii=False, indent=1) + "\n",
                    encoding="utf-8")


def питання(р):
    """Про котрі поля правил питали читачі без фото — разом із тими питаннями, на які фото відповіло «не видно»."""
    шлях = ТУТ / "відповіді" / "питання" / f'{р["id"]}.json'
    if шлях.exists():
        return
    поля = [п for п in З.поля_правил(р["місце"]) if п != "kind"]
    ряд = [{"рука": рука, "коло": н, **{к: т.get(к) for к in ("place", "property", "line")}}
           for рука in ("сусіди", "двійники") for н, к in enumerate(рядки_руки(р["id"], рука)[1]["кола"], 1) for т in к["відкрите"]]
    try:
        в, ц = модель(ПИТАННЯ.format(кодбук=З.кодбук_полів(поля),
                                     рядки="\n".join(f"{н}. {т['place']}: {т['property']}" for н, т in enumerate(ряд, 1))))
    except Exception as е:  # noqa: BLE001
        print("ЗБІЙ", р["id"], repr(е)[:300], flush=True)
        return
    for н, т in enumerate(ряд, 1):
        т["поля"] = [п for п in в.get(str(н)) or [] if п in поля]
    шлях.parent.mkdir(parents=True, exist_ok=True)
    шлях.write_text(json.dumps({"id": р["id"], "питання": ряд, "ціна": ц}, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


def лічба(речі):
    вих = {"речей": len(речі)}
    вибір = [json.loads((ТУТ / "відповіді/вибір" / f'{р["id"]}.json').read_text(encoding="utf-8")) for р in речі]
    for к in ("цілий", "речення"):
        вих[f"упізнано за фото, {к}"] = sum(в[к]["вибрано"] == "свій" for в in вибір)
    суд = {р["id"]: json.loads((ТУТ / "відповіді/суд" / f'{р["id"]}.json').read_text(encoding="utf-8")) for р in речі}
    мовчать = {(ід, п) for ід, с in суд.items() for п, v in с["поля"].items() if v.get("state") == "silent"}
    вих["питань правил"] = sum(len(с["поля"]) for с in суд.values())
    вих["мовчить опис"] = len(мовчать)
    вих["мовчить за полем"] = dict(collections.Counter(п for _, п in мовчать).most_common())
    for рука in РУКИ:
        ряд, ціни, виклики, невиключені, відкрито = [], [], [], [], collections.Counter()
        for р in речі:
            л, д = рядки_руки(р["id"], рука)
            ряд += л
            ціни.append(д["ціна"]); виклики.append(д["виклики"])
            for н, к in enumerate(д["кола"], 1):
                відкрито[н] += len(к["відкрите"])
                if к.get("виключено"):
                    невиключені.append((н, sum(str(х).lower().startswith("none") for х in к["виключено"].values())))
        закрито = {(ід, п) for ід, с in суд.items() for т in с["рядки"] if т["рука"] == рука for п in т["поля"]} & мовчать
        вих[рука] = {"питань": len(ряд), "«не видно»": sum(not т["видно"] for т in ряд), "дописів": sum(т["видно"] for т in ряд),
                     "дописів про питання правил": sum(bool(т["поля"]) for с in суд.values() for т in с["рядки"] if т["рука"] == рука),
                     "закрито мовчазних питань": len(закрито), "за полем": dict(collections.Counter(п for _, п in закрито).most_common()),
                     "відкрито за колом": dict(відкрито),
                     "сусідів, яких опис не виключив, за колом": {н: sum(к for м, к in невиключені if м == н) for н in {м for м, _ in невиключені}},
                     "викликів на річ": round(statistics.mean(виклики), 2), "доларів на річ": round(statistics.mean(ціни), 4)}
    for рука in ("сусіди", "двійники"):
        питано, питань = collections.defaultdict(list), 0
        for р in речі:
            for т in json.loads((ТУТ / "відповіді/питання" / f'{р["id"]}.json').read_text(encoding="utf-8"))["питання"]:
                if т["рука"] == рука:
                    питань += bool(т["поля"])
                    for п in т["поля"]:
                        питано[р["id"], п].append(bool(т["line"]) and not НЕ_ВИДНО.search(т["line"]))
        вих[рука]["ланцюг"] = {"питань про поля правил": питань, "мовчазних полів": len(мовчать),
                               "про них спитано": len(мовчать & set(питано)),
                               "з них фото відповіло": sum(any(питано[к]) for к in мовчать & set(питано)),
                               "не спитано, за полем": dict(collections.Counter(п for _, п in мовчать - set(питано)).most_common(8))}
    # ті самі мовчазні питання, поставлені прямо (проба «повернення», цілий кадр), проти правди оком `повернення/ламання/правда.py`
    sys.path.insert(0, str(ТУТ.parent / "повернення" / "ламання"))
    from правда import ПРАВДА
    прямо = {}
    for р in речі:
        в = json.loads((ТУТ.parent / "повернення/відповіді" / f'{р["id"]}_цілий.json').read_text(encoding="utf-8"))["прямо"]
        прямо.update({(р["id"], п): в[п].get("answer") for п in в if (р["id"], п) in мовчать})
    вих["питання, які ставила й проба «повернення»"] = {
        "усього": len(прямо), "пряме питання: відповіло": sum(а not in ("hidden", "unknown") for а in прямо.values()),
        "пряме питання: код збігся з правдою": sum(str(а) in (ПРАВДА[і].get(п) or "").split("|") for (і, п), а in прямо.items()),
        **{рука: len({(ід, п) for ід, с in суд.items() for т in с["рядки"] if т["рука"] == рука for п in т["поля"]} & set(прямо))
           for рука in РУКИ}}
    око = json.loads((ТУТ / "око.json").read_text(encoding="utf-8"))
    вих["око"] = {рука: dict(collections.Counter(т["око"] for т in око if т["рука"] == рука)) for рука in ("сусіди", "поруч")}
    (ТУТ / "лічба.json").write_text(json.dumps(вих, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(json.dumps(вих, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    речі = json.loads((ТУТ / "речі.json").read_text(encoding="utf-8"))
    if sys.argv[1:] in (["судити"], ["питання"]):
        with ThreadPoolExecutor(6) as п:
            list(п.map(globals()[sys.argv[1]], речі))
    else:
        лічба(речі)
