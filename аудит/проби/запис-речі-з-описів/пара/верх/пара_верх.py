"""Друге відношення пари (#6473): чи визирає верх з-під жакета чи куртки. Правда — сантиметри крамниці; різниці тут удвічі
менші, ніж у пальта й сукні. Кожну пару прочитано двічі; міряно час відповіді. Будова й руки — з `../пара.py`.

    python3 пара_верх.py вибірка | (без нічого) | лічба
"""
import collections, gzip, json, random, re, sys, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ТУТ = Path(__file__).resolve().parent
sys.path.insert(0, str(ТУТ.parent))
import пара as Пр  # noqa: E402

У, Ч, Р = Пр.У, Пр.Ч, Пр.Р
ДОВЖИНА = re.compile(r"довжина (виробу(, см)?|по спині|по спинці верх|переду верх)")
ВИД = {"верхній_шар": "jacket", "верх": "top"}
ПАРА = """The first {а} photos show a jacket or coat, the next {б} photos show a top. They are different products, photographed on different women. Picture both on the same woman of average height, the jacket over the top, the top worn untucked. First say where on the body the hem of each one comes, going by where it reaches on the woman in its own photos. Then answer: does the top show below the hem of the jacket? Return only raw JSON:
{{"jacket_hem": words, "top_hem": words, "answer": "top_shows_a_lot" (a hand's length or more) | "top_shows_a_little" | "level" (within two or three fingers) | "jacket_longer"}}"""
КОДИ = {"top_shows_a_lot": "видно", "top_shows_a_little": "видно", "level": "рівно", "jacket_longer": "жакет довший"}
БЛИЗЬКО = 4


def вибірка():
    архів, пул = {}, collections.defaultdict(dict)
    with gzip.open(Р.КОРІНЬ / "джерела/каталог_записи_речей_v2.jsonl.gz", "rt", encoding="utf-8") as потік:
        for рядок in потік:
            ід, з = json.loads(рядок)
            if isinstance(з.get("місце"), str) and з["місце"] in ВИД:
                архів[ід.split("@")[0]] = з
    for ід, к in Р.картки():
        if ід in архів and к["кадри"]:
            см = next((Р.число(б) or next((float(х) for х in re.findall(r"- (\d+)", б)), None) for а, б in к["п"]
                       if а.startswith("~") and ДОВЖИНА.fullmatch(а.strip("~: ").lower())), None)
            if см and 35 <= см <= 90:
                пул[архів[ід]["місце"]].setdefault(к["назва"], {"id": ід, "назва": к["назва"], "см": см, "кадри": к["кадри"][:3],
                                                                "архів": архів[ід]["код"].get("length")})
    кості, вихід = random.Random(64734), {}
    for місце, межі in (("верхній_шар", ((45, 58), (58, 68), (68, 82))), ("верх", ((45, 56), (56, 64), (64, 78)))):
        вихід[місце] = []
        for від, до in межі:
            є = [р for р in пул[місце].values() if від <= р["см"] < до]
            print(місце, від, до, len(є))
            вихід[місце] += кості.sample(є, 8)
        кості.shuffle(вихід[місце])
    а, б = вихід["верхній_шар"], вихід["верх"]
    вихід["пари"] = [[а[н]["id"], б[(н + зсув) % len(б)]["id"]] for зсув in (0, 7) for н in range(len(а))]
    (ТУТ / "речі.json").write_text(json.dumps(вихід, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


def читати():
    д = json.loads((ТУТ / "речі.json").read_text(encoding="utf-8"))
    У.КОЛІР = Path("/")
    речі = {р["id"]: {**р, "вид": ВИД[м]} for м in ВИД for р in д[м]}

    def одна(х):
        а, б = речі[х[0]]["знімки"], речі[х[1]]["знімки"]
        т = time.time()
        return Пр.тричі(а + б, ПАРА.format(а=len(а), б=len(б))), round(time.time() - т, 1)

    with ThreadPoolExecutor(8) as п:
        for р, ф in zip(речі.values(), п.map(lambda р: [х for х in map(Ч.кадр, р["кадри"]) if х], речі.values())):
            р["знімки"] = У.фото({"кадри": [str(х) for х in ф]}) if ф else []
        є = [ід for ід, р in речі.items() if р["знімки"]]
        щаблі = dict(zip(є, п.map(lambda ід: Пр.тричі(речі[ід]["знімки"], У.ПИТАТИ.format(
            вид=речі[ід]["вид"], питання=У.З.кодбук_полів(["length"]))), є)))
        пари = [х for х in д["пари"] if х[0] in є and х[1] in є]
        один, два = list(п.map(одна, пари)), list(п.map(одна, пари))
    (ТУТ / "відповіді.json").write_text(json.dumps({"щаблі": щаблі, "пари": [[*х, *а, *б] for х, а, б in zip(пари, один, два)]},
                                                   ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


def лічба():
    Л = Пр.util.module_from_spec(с := Пр.util.spec_from_file_location("лк", ТУТ.parents[1] / "усі-кадри" / "лічба.py"))
    с.loader.exec_module(Л)
    д = json.loads((ТУТ / "речі.json").read_text(encoding="utf-8"))
    в = json.loads((ТУТ / "відповіді.json").read_text(encoding="utf-8"))
    речі = {р["id"]: р for м in ВИД for р in д[м]}

    def місце(сире):
        к = [Пр.ШКАЛА.index(х) for х in Л.коди("length", сире) if х in Пр.ШКАЛА]
        return sum(к) / len(к) if к else None

    def знак(а, б):
        return None if а is None or б is None else "видно" if б - а >= .5 else "жакет довший" if а - б >= .5 else "рівно"
    т, рядки, час = collections.defaultdict(collections.Counter), [], []
    for а, б, в1, т1, в2, т2 in в["пари"]:
        р = речі[б]["см"] - речі[а]["см"]
        правда = {"видно"} if р > БЛИЗЬКО else {"жакет довший"} if р < -БЛИЗЬКО else {"рівно", "видно" if р > 0 else "жакет довший"}
        є = {"архів": знак(місце(речі[а]["архів"]), місце(речі[б]["архів"])),
             "щаблі": знак(місце(в["щаблі"][а].get("length")), місце(в["щаблі"][б].get("length"))),
             "пара": КОДИ.get(в1.get("answer")), "пара-2": КОДИ.get(в2.get("answer"))}
        час += [т1, т2]
        for к, х in є.items():
            т[к]["мовчить" if х is None else "правильно" if х in правда else "навпаки" if "рівно" not in правда | {х} else "поруч"] += 1
        т["двічі"]["те саме" if є["пара"] == є["пара-2"] else "різне"] += 1
        рядки.append([а, б, речі[а]["см"], речі[б]["см"], є])
    час.sort()
    (ТУТ / "лічба.json").write_text(json.dumps({"способи": т, "час, с": час, "рядки": рядки}, ensure_ascii=False, indent=1) + "\n",
                                    encoding="utf-8")
    for к, х in т.items():
        print(к, sum(х.values()), dict(х))
    print("час: половина до", час[len(час) // 2], "с, 9 з 10 до", час[len(час) * 9 // 10], "с")
    for р in sorted(рядки, key=lambda р: р[3] - р[2]):
        print(*р[:4], р[3] - р[2], *р[4].values())


if __name__ == "__main__":
    {"вибірка": вибірка, "лічба": лічба}.get((sys.argv[1:] or [""])[0], lambda: (читати(), лічба()))()
