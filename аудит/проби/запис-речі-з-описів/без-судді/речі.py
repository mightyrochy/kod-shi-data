"""Жереб речей, де правду знає крамниця, а не модель, і пар «та сама модель, інший колір» (#6473) -> речі.json.

Правда — лише власні параметри крамниці (назви з «~»), поставлені на коди таблиці нижче; ознака з кількома чесними
кодами приймає кожен. Довжина в сантиметрах: край стоїть на висоті «сьомий шийний хребець (0,86 зросту) − довжина».

    python3 речі.py
"""
import collections, gzip, html, json, random, re
from pathlib import Path

ТУТ = Path(__file__).resolve().parent
КОРІНЬ = ТУТ.parents[3]
СКІЛЬКИ = {"сукня": 10, "верх": 8, "верхній_шар": 10, "низ": 5, "взуття": 12}
ПАР = {"сукня": 4, "верх": 4, "верхній_шар": 3, "низ": 2, "взуття": 2}
# параметр крамниці, вираз у його значенні -> ознака, чесні коди; перший збіг на ознаку перемагає
ПРАВИЛА = [
    (r"довжина рукава|рукав", r"без рукав", "sleeve_length", "sleeveless straps shoulder"),
    (r"довжина рукава|рукав", r"3/4|три чверт", "sleeve_length", "below_elbow elbow"),
    (r"довжина рукава|рукав", r"коротк", "sleeve_length", "shoulder above_elbow elbow"),
    (r"довжина рукава|рукав", r"довг", "sleeve_length", "wrist hand"),
    (r"рукав", r"реглан", "shoulder_position", "no_seam"),
    (r"рукав", r"спущен", "shoulder_position", "dropped"),
    (r"рукав", r"^втачний, довгий рукав$", "shoulder_position", "at_shoulder"),
    (r"комір|горловина", r"v-", "neckline", "v"),
    (r"комір|горловина", r"^кругл", "neckline", "round"),
    (r"комір|горловина", r"каре", "neckline", "square"),
    (r"комір", r"^(стійка|англійський|сорочковий|відкладний|лацкан|апаш|шалевий|гольф)", "neckline", "collar"),
    (r"довжина", r"міні|до стегна|вище колін", "length", "hip mid_thigh above_knee"),
    (r"довжина", r"до колін", "length", "above_knee knee below_knee"),
    (r"довжина", r"міді|за коліно", "length", "below_knee mid_calf low_calf"),
    (r"довжина", r"максі|до підлоги|щиколот", "length", "low_calf ankle foot floor"),
    (r"принт|візерунок", r"однотон|без принт", "print", "none"),
    (r"принт|візерунок", r"квітк", "print", "floral botanical"),
    (r"принт|візерунок", r"клітк|клітинк|картат|гусяч", "print", "check houndstooth plaid"),
    (r"принт|візерунок", r"горош", "print", "dots polka_dots"),
    (r"принт|візерунок", r"смуж|смуг", "print", "stripes"),
    (r"принт|візерунок", r"анімал|тварин", "print", "animal_skin animal"),
    (r"тип носка|форма носка|носок", r"округл", "toe_contour", "round almond"),
    (r"тип носка|форма носка|носок", r"гостр", "toe_contour", "pointed"),
    (r"тип носка|форма носка|носок", r"квадрат", "toe_contour", "square"),
    (r"посадка", r"висок|на талії", "rise", "high"),
    (r"посадка", r"середн", "rise", "mid"),
    (r"посадка", r"низьк", "rise", "low"),
    (r"силует", r"оверсайз", "fit", "oversized relaxed"),
    (r"силует", r"прилегл", "fit", "tight regular"),
    (r"силует", r"приталений|х-силует", "silhouette", "fitted a_line flared"),
    (r"силует", r"трапец|а-силует", "silhouette", "a_line flared"),
    (r"силует", r"^прямий( силует)?$", "silhouette", "straight wide"),
    (r"силует", r"бочонок", "silhouette", "cocoon tapered"),
]
ТІЛО = [(.62, "waist"), (.575, "high_hip"), (.52, "hip"), (.38, "mid_thigh"), (.325, "above_knee"), (.285, "knee"),
        (.25, "below_knee"), (.205, "mid_calf"), (.12, "low_calf"), (.05, "ankle"), (.02, "foot"), (0, "floor")]
КОЛЬОРИ = r"чорн|біл|молоч|беж|сір|син|блакит|рожев|червон|бордо|зелен|оливк|корич|шоколад|жовт|лаванд|бузк|кемел|капучино|пудр|" \
          r"персик|хакі|графіт|фісташ|фукс|марсал|гірчи|ментол|айвор|крем|мокко|електрик|теракот|помаранч|смарагд"


def картки():
    текст = gzip.open(КОРІНЬ / "каталог_повний.xml.gz", "rt", encoding="utf-8").read()
    for м in re.finditer(r'<offer id="([^"]+)" available="true">(.*?)</offer>', текст, re.S):
        взяти = lambda т: [html.unescape(х) for х in re.findall(f"<{т}>(.*?)</{т}>", м[2], re.S)]  # noqa: B023,E731
        yield м[1], {"назва": взяти("name")[0], "код": (взяти("vendorCode") or [""])[0], "url": (взяти("url") or [""])[0],
                     "кадри": взяти("picture"), "п": [(html.unescape(а), html.unescape(б)) for а, б in re.findall(
                         r'<param name="([^"]+)"[^>]*>(.*?)</param>', м[2], re.S)]}


def число(т):
    м = re.match(r"\D{0,14}(\d+(?:[.,]\d+)?)\s*(?:см)?\.?\s*(?:$|[;,(])", т.strip())
    return float(м[1].replace(",", ".")) if м else None


def правда(к, місце):
    є, звідки = {}, {}
    свої = [(а.strip("~: ").lower(), б.strip().lower()) for а, б in к["п"] if а.startswith("~")]
    for назва, зн in свої:
        for п, в, поле, коди in ПРАВИЛА:
            if поле == "print" and "вишив" in к["назва"].lower():  # крамниця зве візерунком вишивку, а таблиця — ні
                continue
            if поле not in є and re.fullmatch(п, назва) and re.search(в, зн):
                є[поле], звідки[поле] = коди.split(), f"{назва}: {зн}"
        if місце == "взуття" and re.match(r"висота (каблука|підбор)", назва) and "до " not in зн and "від " not in зн \
                and "більше" not in зн and число(зн) is not None:
            є["heel_height_by_eye"], звідки["heel_height_by_eye"] = [f"{число(зн) - 1.5}–{число(зн) + 1.5}"], f"{назва}: {зн}"
    зріст = next((float(м[0]) for а, б in к["п"] if "зріст" in а.lower() for м in [re.findall(r"1[5-9]\d", б)] if м), None)
    довжина = next((число(зн) for назва, зн in свої if re.fullmatch(r"довжина (виробу(, см)?|по спині)", назва)), None)
    if місце in ("сукня", "верхній_шар", "верх") and зріст and довжина and 40 < довжина < 150:
        край = .86 - довжина / зріст
        і = min(range(len(ТІЛО)), key=lambda н: abs(ТІЛО[н][0] - край))
        є["length"] = [ТІЛО[н][1] for н in (і - 1, і, і + 1) if 0 <= н < len(ТІЛО) and (н == і or abs(ТІЛО[н][0] - край) < .05)]
        звідки["length"] = f"{довжина} см на зріст {зріст:.0f}"
    return є, звідки


def головна():
    архів = {}
    with gzip.open(КОРІНЬ / "джерела/каталог_записи_речей_v2.jsonl.gz", "rt", encoding="utf-8") as потік:
        for рядок in потік:
            ід, з = json.loads(рядок)
            if isinstance(з.get("місце"), str) and з["місце"] in СКІЛЬКИ and isinstance(з.get("опис"), str):
                архів[ід.split("@")[0]] = з
    пул, коди = collections.defaultdict(list), collections.defaultdict(list)
    for ід, к in картки():
        з = архів.get(ід)
        if not з or len(к["кадри"]) < 2:
            continue
        є, звідки = правда(к, з["місце"])
        річ = {"id": ід, "місце": з["місце"], "вид": з["код"].get("kind") or з["місце"], "назва": к["назва"],
               "кадри": к["кадри"][:5], "опис": з["опис"], "код": з["код"], "правда": є, "звідки": звідки}
        крамниця = к["url"].split("/")[2] if "//" in к["url"] else ""
        if len(є) >= (2 if з["місце"] in ("взуття", "низ") else 3):
            пул[з["місце"]].append((крамниця, річ))
        if к["код"]:
            коди[крамниця, к["код"], re.sub(rf"\w*({КОЛЬОРИ})\w*", "", к["назва"].lower()).strip()].append(річ)
    кості, вихід = random.Random(64732), []
    for місце, скільки in СКІЛЬКИ.items():
        за = collections.defaultdict(list)
        for крамниця, річ in пул[місце]:
            if річ["назва"] not in {х["назва"] for х in за[крамниця]}:
                за[крамниця].append(річ)
        print(місце, {к: len(х) for к, х in за.items()})
        черга = [кості.sample(х, min(len(х), 9)) for _, х in sorted(за.items())]
        взяте = [х[н] for н in range(9) for х in черга if н < len(х)][:скільки]
        вихід += [{**р, "набір": "крамниця"} for р in взяте]
    пари = collections.defaultdict(list)
    for (крамниця, *_), р in sorted(коди.items()):
        if len(р) >= 2 and р[0]["місце"] == р[1]["місце"] and р[0]["кадри"][0] != р[1]["кадри"][0] and \
                re.findall(КОЛЬОРИ, р[0]["назва"].lower()) != re.findall(КОЛЬОРИ, р[1]["назва"].lower()):
            пари[р[0]["місце"]].append((крамниця, р[:2]))
    for місце, скільки in ПАР.items():
        print("пари", місце, len(пари[місце]), len({к for к, _ in пари[місце]}))
        були = set()
        for крамниця, пара in кості.sample(пари[місце], len(пари[місце])):
            if крамниця not in були or len({к for к, _ in пари[місце]}) < скільки:
                були.add(крамниця)
                вихід += [{**р, "набір": "пара", "пара": f"{місце}-{len(були)}-{пара[0]['id']}"} for р in пара]
                скільки -= 1
            if not скільки:
                break
    (ТУТ / "речі.json").write_text(json.dumps(вихід, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    for р in вихід:
        print(р["набір"], р["id"], р["місце"], р["назва"][:50], р["правда"] if р["набір"] == "крамниця" else р["пара"])


if __name__ == "__main__":
    головна()
