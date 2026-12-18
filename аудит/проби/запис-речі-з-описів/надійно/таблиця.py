"""Таблиця коду для доказу #6473: лише поля, які читають правила, і лише видиме.

Перелік полів місця — `поля_правил_ядра.json`; означення й значення — `мітки_речі.json`. Того, чого на фото не видно
напевно (`НЕ_З_ОПИСУ`), модель не питають: це дані крамниці. Підбор — три питання (висота, товщина, обрис) замість
одного поля-назви `heel_shape`, де «stiletto» й «kitten» різнились лише висотою.

    python3 таблиця.py        # поля кожного місця й розмір таблиці
"""
import json
from pathlib import Path

ДАНІ = Path(__file__).resolve().parents[4] / "джерела" / "ядро" / "дані"
М = json.loads((ДАНІ / "мітки_речі.json").read_text(encoding="utf-8"))
ПРАВИЛА = json.loads((ДАНІ / "поля_правил_ядра.json").read_text(encoding="utf-8"))
МІСЦЯ = ("взуття", "сукня", "верх", "низ", "верхній_шар", "сумка", "головний_убір", "шарф")
НЕ_З_ОПИСУ = {"parts", "fiber", "lining", "insulation", "water_resistance", "shop_season", "heel_cm", "heel_shape",
              "heel_back", "toe_shape", "fabric_type"}
НОВІ = {
    "heel_height": ("How tall the heel is. One value.", {
        "flat": "no heel or a heel up to about 1.5 cm", "low": "about 2 to 4 cm", "mid": "about 5 to 7 cm",
        "high": "about 8 cm or more"}),
    "heel_cm_by_eye": ("The heel height in centimetres only if the description gives a number: the number or the "
                       "range it gives.", None),
    "heel_thickness": ("How thick the heel is at its narrowest, seen from the side. One value.", {
        "none": "no separate heel (flat sole or wedge)", "thin": "pin-like, about a finger's width or less",
        "medium": "clearly thicker than a pin, clearly narrower than the back of the shoe",
        "thick": "about as wide as the back of the shoe"}),
    "heel_profile": ("Outline of the heel from the side. One value.", {
        "none": "no separate heel", "straight": "the same width from top to bottom", "tapered": "narrows downwards",
        "flared": "widens towards the base, including a heel that narrows in the middle and widens again",
        "wedge": "one piece with the sole from heel to toe"}),
}
ДОДАТИ = {"взуття": ["heel_height", "heel_cm_by_eye", "heel_thickness", "heel_profile", "toe_contour", "toe_opening"]}
УСІМ = ("fit", "dressiness")


def поля(місце):
    п = [к for к in ПРАВИЛА.get(місце, [])
         if к not in НЕ_З_ОПИСУ and к in М["поля"] and "фото" in М["поля"][к]["джерела"] and місце in М["поля"][к]["де"]]
    п += ДОДАТИ.get(місце, [])
    п += [к for к in УСІМ if місце in М["поля"][к]["де"]]
    return list(dict.fromkeys(п))


def _коди(зн):
    if "коди" in зн:
        return {к: зн.get("межі", {}).get(к, "") for к in зн["коди"]}
    if "шкала" in зн:
        return {к: "" for к in М["шкали"][зн["шкала"]]}
    return None


def картка(поле, місце):
    """Питання й відповіді одного поля, як їх бачить модель-перекладач."""
    if поле in НОВІ:
        питання, коди = НОВІ[поле]
        return {"question": питання, "values": коди or "a number or a range in cm, or unknown"}
    значення = М["поля"][поле]["значення"]
    питання = М["поля"][поле]["означення"].split(". ")[0].rstrip(".") + "."
    if поле == "kind":
        за_місцем = значення["за_місцем"].get(місце)
        return {"question": "The type of item.", "values": {к: за_місцем["межі"].get(к, "") for к in за_місцем["коди"]}}
    if поле in ("dressiness", "warmth"):
        що = "dressy outfit the description says it suits" if поле == "dressiness" else "warm the description says it is"
        return {"question": f"The least and the most {що}: a list of two values of the scale, [from, to]; the same "
                            "value twice if it names one.",
                "values": list(_коди(значення))}
    if "частини" in значення:
        частини = значення["частини"]
        перша = next((ч for ч in ("what", "motif", "shape") if ч in частини), list(частини)[0])
        коди = _коди(частини[перша])
        if поле in ("details", "print"):
            return {"question": питання + " A list of [value, quote] pairs, one per thing the description names. "
                                          "Empty list if the description names none; an item it calls plain or "
                                          "solid-coloured has no print.",
                    "values": list(коди) if поле == "details" else коди}
        return {"question": f"{питання} Give the {перша}.", "values": коди}
    return {"question": питання, "values": _коди(значення)}


def таблиця(місце):
    return {п: картка(п, місце) for п in поля(місце)}


if __name__ == "__main__":
    for місце in МІСЦЯ:
        т = таблиця(місце)
        print(місце, len(т), list(т), len(json.dumps(т, ensure_ascii=False)))
