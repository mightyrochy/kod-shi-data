"""Довжина речі, знятої без тіла, за її пропорціями (#6473): двічі, проти правди судді -> довжина.json."""
import base64, json
from concurrent.futures import ThreadPoolExecutor

import справжні as С

ЗАПИТ = """The photo shows one garment that nobody wears: {вид}. Work out where its lower edge would come on a woman of average height who wears it as it is meant to be worn. Use only proportions inside the garment: first give, as ratios measured in the photo, its height from the top edge at the shoulder (or from the waistband) to the hem compared with its widest width and, when it has long sleeves, with the sleeve length. Then name the place on this scale, one landmark or a range of two neighbours:
{питання}
Return only raw JSON {{"ratios": words, "answer": code or "X–Y"}}."""

if __name__ == "__main__":
    речі = json.loads((С.ТУТ / "речі.json").read_text(encoding="utf-8"))
    правда = json.loads((С.ТУТ / "правда.json").read_text(encoding="utf-8"))
    Л = С.модуль("усі-кадри/лічба.py", "лічба_кадри")

    def один(х):
        н, _ = х
        кадр = [{"type": "image", "source": {"type": "base64", "media_type": "image/jpeg",
                                             "data": base64.b64encode((С.ФОТО / f"{н}.jpg").read_bytes()).decode()}}]
        return н, С.тричі(кадр, ЗАПИТ.format(вид=речі[н][1], питання=С.У.З.кодбук_полів(["length"])))[0]

    з = [(н, к) for н in речі if "length" in правда[н] for к in (1, 2)]
    with ThreadPoolExecutor(12) as п:
        вихід = list(п.map(один, з))
    (С.ТУТ / "довжина.json").write_text(json.dumps(вихід, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    for н, в in вихід:
        ч = [к for к in правда[н]["length"]["чесні"] if к != "?"]
        к = Л.коди("length", в.get("answer"))
        print(н, речі[н][1], ч, "–".join(sorted(к)) or "?", Л.суд("length", ч or ["?"], к), "|", str(в.get("ratios"))[:110])
