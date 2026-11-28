# -*- coding: utf-8 -*-
"""Виведені поля коду речі за правилами `проєкт_коду.yaml`, розділ «виведення» (місце, прізвисько, розтяжність, як носять;
ошатність і тепло — діапазони, які пише модель, код їх не виводить).

`вивести(пр, П)` → {поле: (значення, слід)}. Значення — код, перелік кодів чи «невідомо»; поля, яке місцю не
стосується, у виході нема. Слід — якими кроками й з яких полів вийшло значення: ним пояснено розбіжності в
`дані/виведення.md`. Код продукту не імпортується: таблиці й джерела порогів — у YAML.
"""

НЕВІДОМО = "невідомо"
ВОВНА = ("wool", "cashmere", "alpaca", "mohair", "angora")
ТКАНІ = ("woven", "lace", "mesh", "nonwoven", "braided")


def зн(код, поле):
    """Відоме значення поля; None — нема, «невідомо», «не певний»."""
    в = код.get(поле)
    if в is None or в == НЕВІДОМО or (isinstance(в, dict) and "не_певний" in в):
        return None
    return в


def основа(код):
    """Волокна основи [(волокно, частка чи None)]; одне волокно без частки — 100 %."""
    в = [(x["fiber"], x.get("share")) for x in код.get("fiber") or [] if isinstance(x, dict)
         and x.get("part", "shell") == "shell" and x.get("fiber") not in (None, НЕВІДОМО)]
    if len(в) == 1 and в[0][1] is None:
        return [(в[0][0], 100)]
    return в


def домінантне(код):
    """Волокно з найбільшою часткою основи; частки невідомі при кількох волокнах — None."""
    в = основа(код)
    if not в or any(ч is None for _, ч in в):
        return None
    return max(в, key=lambda x: x[1])[0]


def частка_вовни(код):
    в = основа(код)
    if not в or any(ч is None for в_, ч in в if в_ in ВОВНА):
        return None
    return sum(ч for в_, ч in в if в_ in ВОВНА)


def в_шкалі(П, шкала, з, від):
    ш = list(П["шкали"][шкала])
    return з in ш and ш.index(з) >= ш.index(від)


def між(П, шкала, з, від, до):
    ш = list(П["шкали"][шкала])
    return з in ш and ш.index(від) <= ш.index(з) <= ш.index(до)


def каблук(код, поріг):
    """True — каблук ≥ поріг; False — нижче; None — невідомо чи інтервал навколо порогу."""
    в = код.get("heel_cm")
    if isinstance(в, (int, float)) and not isinstance(в, bool):
        return в >= поріг
    if isinstance(в, dict) and "не_певний" in в:
        ч = [float(x) for x in str(в["не_певний"]).replace("[", "").replace("]", "").replace("–", ",").split(",")
             if x.strip().replace(".", "").isdigit()]
        if ч and all(x >= поріг for x in ч):
            return True
        if ч and all(x < поріг for x in ч):
            return False
    return None


def є(код, поле, що, ключ="what"):
    """Чи складене поле має частину зі значенням `що` (рядок чи кортеж)."""
    що = (що,) if isinstance(що, str) else що
    return any(isinstance(x, dict) and x.get(ключ) in що for x in код.get(поле) or [])


# ---------------------------------------------------------------- місце
def місце(пр, П):
    вид = зн(пр["код"], "kind")
    if not вид:
        return НЕВІДОМО, "вид невідомо"
    де = [м for м, зн_ in П["поля"]["kind"]["значення_за_місцем"].items() if вид in зн_]
    if len(де) == 1:
        return де[0], "вид %s — у переліку місця %s" % (вид, де[0])
    if "кольє" in де and пр["код"].get("drop") not in (None, НЕВІДОМО):
        return "кольє", "вид %s — у %s; довжина на тілі відома → кольє" % (вид, " і ".join(де))
    return {"не_певний": де}, "вид %s — у %s, довжина на тілі невідома" % (вид, " і ".join(де))


# ---------------------------------------------------------------- прізвисько
def умови_прізвиська(к, П, м):
    вид = зн(к, "kind")
    різн = зн(к, "fabric_type")
    мат = зн(к, "material")
    засіб = lambda що: є(к, "fastening", що, "means")
    def костюм():
        ч = к.get("parts") or []
        if not ч or not any(x.get("kind") in ("jacket", "vest") for x in ч):
            return False
        р = {x.get("fabric_type", різн) for x in ч}
        кл = {str(x.get("colour", к.get("colour"))) for x in ч}
        return None not in р and len(р) == 1 and len(кл) == 1
    return {
        "suit": lambda: вид == "set" and костюм(),
        "jeans": lambda: вид == "trousers" and різн == "denim",
        "leggings": lambda: вид == "trousers" and зн(к, "fit") == "tight" and зн(к, "construction") == "jersey",
        "longsleeve": lambda: вид == "t_shirt" and зн(к, "sleeve_length") in ("wrist", "hand"),
        "polo": lambda: вид == "t_shirt" and зн(к, "collar") == "shirt_collar" and any(
            isinstance(x, dict) and x.get("means") == "buttons" and x.get("where") == "neckline" for x in к.get("fastening") or []),
        "hoodie": lambda: вид == "pullover" and зн(к, "hood") in ("yes", "detachable"),
        "sweatshirt": lambda: вид == "pullover" and різн == "french_terry",
        "turtleneck": lambda: вид == "pullover" and зн(к, "collar") == "turtleneck",
        "sheath": lambda: вид == "dress" and зн(к, "silhouette") in ("straight", "fitted")
                          and зн(к, "fit") in ("tight", "regular")
                          and між(П, "тіло", зн(к, "length"), "above_knee", "below_knee"),
        "trench": lambda: вид == "coat" and різн == "raincoat_fabric" and зн(к, "front_closure") == "double_breasted"
                         and є(к, "extras", "belt"),
        "puffer": lambda: вид in ("outer_jacket", "coat") and (зн(к, "insulation") or {}).get("filling") == "down",
        "fur_coat": lambda: вид in ("coat", "outer_jacket") and мат in ("fur", "faux_fur"),
        "sheepskin_coat": lambda: вид in ("coat", "outer_jacket") and мат == "shearling",
        "over_knee_boots": lambda: вид == "boots" and між(П, "тіло", зн(к, "shoe_height"), "earlobe", "above_knee"),
        "chelsea": lambda: вид == "ankle_boots" and засіб("elastic_gores"),
        "uggs": lambda: вид in ("ankle_boots", "boots") and мат == "shearling" and зн(к, "heel_shape") == "none",
        "heeled_ankle_boots": lambda: вид == "ankle_boots" and каблук(к, 4) is True,
        "heeled_sandals": lambda: вид == "sandals" and каблук(к, 3) is True,
        "pumps": lambda: вид == "shoes" and зн(к, "fastening") == "none" and каблук(к, 3) is True,
        "wrap_scarf": lambda: вид == "scarf" and зн(к, "scarf_width") == "wide",
        "baseball_cap": lambda: вид == "cap" and зн(к, "structure") == "soft",
        "flat_cap": lambda: вид == "cap" and зн(к, "structure") == "rigid",
    }


def прізвисько(пр, П):
    умови = умови_прізвиська(пр["код"], П, пр["місце"])
    for назва in П["поля"]["nickname"]["виведено"]:
        if умови[назва]():
            return назва, "умова «%s» збіглась" % назва
    return None, "жодна умова не збіглась — у рядку вид"


# ---------------------------------------------------------------- розтяжність, як носять
def розтяжність(пр, П):
    к = пр["код"]
    пол, мат = зн(к, "construction"), зн(к, "material")
    ел = [ч for в, ч in основа(к) if в == "elastane"]
    if пол in ("jersey", "knit"):
        return "stretch", "полотно %s" % пол
    if ел and ел[0] is not None and ел[0] >= 2:
        return "stretch", "еластан %g %% ≥ 2" % ел[0]
    if мат and мат != "textile":
        return "no_stretch", "матеріал %s" % мат
    в = основа(к)
    if пол in ТКАНІ and в and all(ч is not None for _, ч in в):
        return "no_stretch", "полотно %s, склад відомий, еластану < 2 %%" % пол
    return НЕВІДОМО, "полотно %s, склад %s" % (пол or НЕВІДОМО, "без часток" if в else НЕВІДОМО)


def як_носять(пр, П):
    к = пр["код"]
    вид = зн(к, "kind")
    if вид == "backpack":
        return ["on_back"], "backpack"
    if вид == "belt_bag":
        return ["on_waist"], "belt_bag"
    способи = {"top_handle": ["in_hand"], "shoulder": ["on_shoulder"], "crossbody": ["crossbody"],
               "chain": ["on_shoulder", "crossbody"]}
    вих = ["in_hand"] if вид == "clutch" else []
    for р in к.get("handles") or []:
        if isinstance(р, dict):
            вих += [с for с in способи.get(р.get("kind"), []) if с not in вих]
    if not вих:
        return НЕВІДОМО, "ручки невідомі"
    return вих, "ручки: " + ", ".join(вих)


# ---------------------------------------------------------------- усе разом
def вивести(пр, П, місця_поля):
    вих = {}
    з, с = місце(пр, П)
    вих["slot"] = (з, с)
    прізв, с = прізвисько(пр, П)
    if прізв:
        вих["nickname"] = (прізв, с)
    if пр["місце"] in місця_поля("stretch"):
        вих["stretch"] = розтяжність(пр, П)
    if пр["місце"] in місця_поля("carry"):
        вих["carry"] = як_носять(пр, П)
    return вих
