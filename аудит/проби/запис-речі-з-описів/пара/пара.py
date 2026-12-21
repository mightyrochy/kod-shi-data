"""Чи точніше питати про пару речей одразу, ніж порівнювати щаблі двох записів (#6473).

Правило `K-OUT-01`…`05` питає не «яка довжина», а «чи виглядає сукня з-під пальта». Правда — сантиметри крамниці
(довжина по спині чи виробу), а не суддя: 24 верхні шари, 24 сукні, 48 пар, кожна річ у двох парах.
    архів — щаблі `length` чинного запису, порівнює код;
    щаблі — щабель кожної речі з її фото окремо, порівнює код;
    пара  — модель бачить фото обох речей і відповідає про пару.

    python3 пара.py вибірка | (без нічого) | лічба
"""
import collections, gzip, json, random, re, sys
from concurrent.futures import ThreadPoolExecutor
from importlib import util
from pathlib import Path

ТУТ = Path(__file__).resolve().parent
sys.path.insert(0, str(ТУТ.parent / "без-судді"))
import читати as Ч  # noqa: E402

У = Ч.У
с = util.spec_from_file_location("речі_крамниці", ТУТ.parent / "без-судді" / "речі.py")
Р = util.module_from_spec(с)
с.loader.exec_module(Р)
ДОВЖИНА = re.compile(r"довжина (виробу(, см)?|по спині|по спинці верх)")
ШКАЛА = [к for _, к in Р.ТІЛО]
ПАРА = """The first {а} photos show a coat or jacket, the next {б} photos show a dress. They are different products, photographed on different women. Picture both on the same woman of average height, the coat over the dress. First say where on the body the hem of each one comes, going by where it reaches on the woman in its own photos. Then answer: does the dress show below the hem of the coat? Return only raw JSON:
{{"coat_hem": words, "dress_hem": words, "answer": "dress_shows_a_lot" (a hand's length or more) | "dress_shows_a_little" | "level" (within two or three fingers) | "coat_longer"}}"""
ЩАБЕЛЬ = У.ПИТАТИ


def вибірка():
    архів = {}
    with gzip.open(Р.КОРІНЬ / "джерела/каталог_записи_речей_v2.jsonl.gz", "rt", encoding="utf-8") as потік:
        for рядок in потік:
            ід, з = json.loads(рядок)
            if з.get("місце") in ("сукня", "верхній_шар"):
                архів[ід.split("@")[0]] = з
    пул = collections.defaultdict(dict)
    for ід, к in Р.картки():
        if ід not in архів or not к["кадри"]:
            continue
        см = next((Р.число(б) for а, б in к["п"] if а.startswith("~") and ДОВЖИНА.fullmatch(а.strip("~: ").lower())), None)
        if см and 45 <= см <= 150:
            пул[архів[ід]["місце"]].setdefault(к["назва"], {"id": ід, "назва": к["назва"], "см": см, "кадри": к["кадри"][:3],
                                                            "архів": архів[ід]["код"].get("length")})
    кості, вихід = random.Random(6473), {}
    for місце, межі in (("верхній_шар", ((45, 75), (75, 105), (105, 151))), ("сукня", ((75, 95), (95, 115), (115, 151)))):
        вихід[місце] = []
        for від, до in межі:                      # по третині з кожного проміжку, щоб були й короткі, й довгі
            є = [р for р in пул[місце].values() if від <= р["см"] < до]
            print(місце, від, до, len(є))
            вихід[місце] += кості.sample(є, min(8, len(є)))
        кості.shuffle(вихід[місце])
    в, с_ = вихід["верхній_шар"], вихід["сукня"]
    вихід["пари"] = [[в[н]["id"], с_[(н + зсув) % len(с_)]["id"]] for зсув in (0, 7) for н in range(len(в))]
    (ТУТ / "речі.json").write_text(json.dumps(вихід, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


def тричі(зображення, текст):
    for _ in range(3):
        try:
            return У.модель(зображення, текст)[0]
        except (json.JSONDecodeError, RuntimeError) as е:
            print("ЗБІЙ", repr(е)[:90], flush=True)
    return {}


def читати():
    д = json.loads((ТУТ / "речі.json").read_text(encoding="utf-8"))
    Ч.КЕШ.mkdir(exist_ok=True)
    У.КОЛІР = Path("/")
    речі = {р["id"]: р for м in ("верхній_шар", "сукня") for р in д[м]}
    with ThreadPoolExecutor(12) as п:
        for р, ф in zip(речі.values(), п.map(lambda р: [x for x in map(Ч.кадр, р["кадри"]) if x], речі.values())):
            р["знімки"] = У.фото({"кадри": [str(x) for x in ф]}) if ф else []
        є = [ід for ід, р in речі.items() if р["знімки"]]
        вид = {р["id"]: н for м, н in (("верхній_шар", "coat or jacket"), ("сукня", "dress")) for р in д[м]}
        щаблі = dict(zip(є, п.map(lambda ід: тричі(речі[ід]["знімки"], ЩАБЕЛЬ.format(вид=вид[ід], питання=У.З.кодбук_полів(["length"]))), є)))
        пари = [х for х in д["пари"] if х[0] in є and х[1] in є]
        разом = list(п.map(lambda х: тричі(речі[х[0]]["знімки"] + речі[х[1]]["знімки"], ПАРА.format(
            а=len(речі[х[0]]["знімки"]), б=len(речі[х[1]]["знімки"]))), пари))
    (ТУТ / "відповіді.json").write_text(json.dumps({"щаблі": щаблі, "пари": [[*х, в] for х, в in zip(пари, разом)]},
                                                   ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


def лічба():
    Л = util.module_from_spec(м := util.spec_from_file_location("лічба_кадри", ТУТ.parent / "усі-кадри" / "лічба.py"))
    м.loader.exec_module(Л)
    д = json.loads((ТУТ / "речі.json").read_text(encoding="utf-8"))
    в = json.loads((ТУТ / "відповіді.json").read_text(encoding="utf-8"))
    речі = {р["id"]: р for м_ in ("верхній_шар", "сукня") for р in д[м_]}

    def місце(сире):
        к = [ШКАЛА.index(х) for х in Л.коди("length", сире) if х in ШКАЛА]
        return sum(к) / len(к) if к else None

    def знак(а, б):
        return None if а is None or б is None else "видно" if б - а >= .75 else "пальто довше" if а - б >= .75 else "рівно"
    т, рядки = collections.defaultdict(collections.Counter), []
    for п, с2, відп in в["пари"]:
        р = речі[с2]["см"] - речі[п]["см"]
        правда = {"видно"} if р >= 8 else {"пальто довше"} if р <= -8 else {"рівно", "видно" if р > 0 else "пальто довше"}
        є = {"архів": знак(місце(речі[п]["архів"]), місце(речі[с2]["архів"])),
             "щаблі": знак(місце(в["щаблі"][п].get("length")), місце(в["щаблі"][с2].get("length"))),
             "пара": {"dress_shows_a_lot": "видно", "dress_shows_a_little": "видно", "level": "рівно",
                      "coat_longer": "пальто довше"}.get(відп.get("answer"))}
        for к, х in є.items():
            т[к]["мовчить" if х is None else "правильно" if х in правда else "навпаки" if "рівно" not in правда | {х} else "поруч"] += 1
        рядки.append([п, с2, речі[п]["см"], речі[с2]["см"], р, є])
    (ТУТ / "лічба.json").write_text(json.dumps({"способи": т, "рядки": рядки}, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    for к, х in т.items():
        print(к, sum(х.values()), dict(х))
    for р in sorted(рядки, key=lambda р: р[4]):
        print(*р)


if __name__ == "__main__":
    {"вибірка": вибірка, "лічба": лічба}.get((sys.argv[1:] or [""])[0], lambda: (читати(), лічба()))()
