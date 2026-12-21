"""Контрольні приклади задачі #6473: комір іншого кольору, паєтки, кишеня збоку, комплект -> речі.json, відповіді/.

Правду (ПРАВДА) написано за фото ДО запуску. Питання й запит — ті самі, що в `../усі-кадри/`; для комплекту питання
ставлять про кожну його частину окремо.

    python3 контрольні.py [лічба]
"""
import gzip, json, re, sys, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ТУТ = Path(__file__).resolve().parent
sys.path.insert(0, str(ТУТ.parent / "без-судді"))
import читати as Ч  # noqa: E402

У = Ч.У
БІЛЕ, ТЕМНЕ = "white|cream|ivory|off|ecru|milk", "black|dark|brown|chocolate|charcoal|espresso"
# частина -> якого вона кольору словами; «кишені»: вид, місце; блиск і поверхня — чесні коди
ПРАВДА = {
    "ж-00569": {"комір": БІЛЕ, "решта": "black", "кишені": "side hip waist front"},
    "ж-04893": {"комір": ТЕМНЕ, "решта": "beige|camel|tan|brown|khaki|sand", "кишені": "front hip side"},
    "ж-04938": {"комір": ТЕМНЕ, "решта": "blue", "кишені": "front hip side"},
    "ж-11153": {"комір": БІЛЕ, "решта": "red|pink", "кишені": "chest bust front"},
    "ж-14997": {"комір": БІЛЕ, "решта": "blue"},
    "ж53-b838954feeef5415d363": {"комір": БІЛЕ, "решта": "pink|peach"},
    "ж53-2c3b1561dcaa40422d40": {"комір": БІЛЕ, "решта": "gr[ae]y"},
    "ж53-250adfe38d6df5067f66": {"комір": БІЛЕ, "решта": "black|green|dark"},
    "ж-00005": {"shine": "sparkly", "surface": "textured"}, "ж-00628": {"shine": "sparkly", "surface": "textured"},
    "ж-01569": {"shine": "sparkly", "surface": "textured"}, "ж-07329": {"shine": "sparkly", "surface": "textured"},
    "ж-07328": {"shine": "sparkly", "surface": "textured"},
    "ж53-3316573a26b46794540a": {"shine": "matte silky", "surface": "smooth", "кишені": "side hip front back"},
    "ж-04608": {"кишені": "side front hip"}, "ж-05968": {"кишені": "side hip front"}, "ж-07480": {"кишені": "side hip front back"},
    "ж53-2ce935b98e0f431c54b9": {"кишені": "side hip front"}, "ж-00978": {"кишені": "side hip"},
    "ж-04844": {"частини": {"jacket|bomber|cardigan|zip": "waist high_hip hip", "trousers|pants|jogger": "low_calf ankle foot"}},
    "ж-07022": {"частини": {"jacket|blazer": "hip mid_thigh", "trousers|pants": "ankle foot floor"}},
    "ж-02319": {"частини": {"top|sweater|jumper|blouse|cardigan": "waist high_hip hip mid_thigh", "trousers|pants": "low_calf ankle foot"}},
    "ж53-3ffc1dc07c68a5ec9904": {"частини": {"jacket|blazer": "waist high_hip hip", "trousers|pants": "ankle foot floor"}},
    "ж53-5399453baf10e1e2bb58": {"частини": {"blouse|top|shirt": "waist high_hip hip", "skirt": "mid_thigh above_knee"}}}
НАЗВИ = {"сукня": "dress", "верх": "top", "низ": "bottom", "верхній_шар": "outer layer", "комплект": "set"}
КОМПЛЕКТ = У.ПИТАТИ.replace("Return only raw JSON {{question: {{\"seen\": words, \"answer\": code}}}}.",
                            "The item is a set of garments sold together. Name its pieces by their garment, then answer every question for "
                            "each piece on its own. A garment, shoe or bag that only goes with the look in the photo is not a piece. Return "
                            "only raw JSON {{\"piece name\": {{question: {{\"seen\": words, \"answer\": code}}}}}}.")
ПОЛЯ = ["colour_placements", "pockets", "surface", "shine", "print", "length", "neckline"]


def головна():
    from importlib import util
    с = util.spec_from_file_location("речі", ТУТ.parent / "без-судді" / "речі.py")
    м = util.module_from_spec(с)
    с.loader.exec_module(м)
    усі = {ід: к for ід, к in м.картки() if ід in ПРАВДА}
    архів = {}
    with gzip.open(У.П.КОРІНЬ / "джерела/каталог_записи_речей_v2.jsonl.gz", "rt", encoding="utf-8") as потік:
        for рядок in потік:
            ід, з = json.loads(рядок)
            if ід.split("@")[0] in усі:
                архів[ід.split("@")[0]] = з
    речі = [{"id": ід, "назва": усі[ід]["назва"], "місце": архів.get(ід, {}).get("місце"), "кадри": усі[ід]["кадри"][:5],
             "правда": ПРАВДА[ід], "архів": архів.get(ід, {}).get("код")} for ід in ПРАВДА if ід in усі]
    (ТУТ / "речі.json").write_text(json.dumps(речі, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")

    def один(р):
        файли = [ф for ф in map(Ч.кадр, р["кадри"]) if ф]
        шлях = ТУТ / "відповіді" / f'{р["id"]}.json'
        if шлях.exists() or not файли:
            return
        комплект = "частини" in р["правда"]
        запит = (КОМПЛЕКТ if комплект else У.ПИТАТИ).format(
            вид="set" if комплект else НАЗВИ.get(р["місце"], "garment"),
            питання=У.З.кодбук_полів([п for п in ПОЛЯ if п != "neckline" or р["місце"] != "низ"]))
        for спроба in range(3):
            try:
                в, ц = У.модель(У.фото({"кадри": [str(ф) for ф in файли]}), запит)
                break
            except (json.JSONDecodeError, RuntimeError) as е:
                print("ЗБІЙ", р["id"], спроба, repr(е)[:160], flush=True)
        else:
            return
        шлях.parent.mkdir(exist_ok=True)
        шлях.write_text(json.dumps({"id": р["id"], "кадрів": len(файли), "фото": в, "ціна": ц}, ensure_ascii=False, indent=1) + "\n",
                        encoding="utf-8")
    Ч.КЕШ.mkdir(exist_ok=True)
    У.КОЛІР = Path("/")
    первинне = У.фото
    У.фото = lambda р: первинне(р)
    with ThreadPoolExecutor(12) as п:
        list(п.map(один, речі))


def друк():
    for р in json.loads((ТУТ / "речі.json").read_text(encoding="utf-8")):
        ш = ТУТ / "відповіді" / f'{р["id"]}.json'
        д = json.loads(ш.read_text(encoding="utf-8"))["фото"] if ш.exists() else None
        а = р["архів"] or {}
        print("##", р["id"], р["місце"], р["назва"][:50], "| правда:", р["правда"])
        for поле in ПОЛЯ[:6]:
            є = {ч: (в.get(поле) or {}).get("answer") for ч, в in д.items()} if д and "частини" in р["правда"] else (д or {}).get(поле, {}).get("answer")
            if поле in ("colour_placements", "pockets") or поле in р["правда"] or (поле == "length" and "частини" in р["правда"]):
                print("  ", поле, "| архів:", re.sub(r'["{}]', "", json.dumps(а.get(поле), ensure_ascii=False))[:330], "\n       ФОТО:",
                      re.sub(r'["{}]', "", json.dumps(є, ensure_ascii=False))[:480])


if __name__ == "__main__":
    т = time.time()
    if sys.argv[1:] != ["лічба"]:
        головна()
        print(round(time.time() - т), "с")
    друк()
