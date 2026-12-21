"""Скільки хибних відповідей перевертають рішення відмови від відкритої зони (`під_день.ЗОНИ_ЗАПИСУ`) -> друк."""
import collections, json
from pathlib import Path

ТУТ = Path(__file__).resolve().parent
ТІЛО = ["neck", "collarbone", "bust", "underbust", "waist"]
КРАЙ = ["underbust", "waist", "high_hip", "hip", "mid_thigh", "above_knee", "knee", "below_knee", "mid_calf", "low_calf",
        "ankle", "foot", "floor"]
РУКАВ = ["straps", "sleeveless", "shoulder", "above_elbow", "elbow", "below_elbow", "wrist", "hand"]
# ознака -> шкала, чи відкриває зону щабель (як у ЗОНИ_ЗАПИСУ: допускає хоч один код)
МЕЖІ = {"neckline_depth": lambda к: к in ТІЛО and ТІЛО.index(к) >= 2, "length": lambda к: к in КРАЙ and КРАЙ.index(к) <= 6,
        "sleeve_length": lambda к: к in РУКАВ and РУКАВ.index(к) <= 2}
т, рядки = collections.defaultdict(collections.Counter), []
речі = {р["id"]: р["місце"] for р in json.loads((ТУТ.parent / "усі-кадри" / "речі.json").read_text(encoding="utf-8"))}
for ід, поле, чесні, є in json.loads((ТУТ / "лічба.json").read_text(encoding="utf-8"))["рядки"]:
    if поле not in МЕЖІ or (поле == "length" and речі[ід] not in ("низ", "сукня")) or (
            поле != "length" and речі[ід] not in ("верх", "сукня")):
        continue
    справді = {МЕЖІ[поле](к) for к in чесні.split("|")}
    for спосіб, (к, _) in є.items():
        каже = any(МЕЖІ[поле](х) for х in к.split("–"))
        в = "рішення те саме" if каже in справді else "лишить відкрите проти її слова" if not каже else "даремно зніме"
        т[спосіб][в] += 1
        if каже not in справді:
            рядки.append((спосіб, ід, поле, чесні, к, в))
for к, в in т.items():
    print(к, dict(в))
print(*рядки, sep="\n")
