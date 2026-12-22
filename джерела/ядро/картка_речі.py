"""Картка речі: як річ каталогу чи гардероба стає записом.

1. Модель дивиться на фото й описує річ словами (`запит_опису`). Опис читає стилістка.
2. Модель без фото заповнює за описом картку (`запит_картки`): відповіді — слова зі списків, якими речі звуть у житті.
3. Що кожне слово означає для правил — довжину на тілі, точку кольору, ошатність — каже таблиця
   `дані/картка_речі.json`, одна для всіх речей. Вона ж складає запит, тож питання й значення не розходяться.

У записі лежать опис і слова картки; факти рахує `факти` під час читання. Склад, підкладку, сезон і сантиметри картка не
питає: їх каже крамниця (`параметри_крамниці.py`).
"""
import json
from pathlib import Path

from . import читач
from .поняття import НЕВІДОМО, Факт

ТАБЛИЦЯ = json.loads(Path(__file__).with_name("дані").joinpath("картка_речі.json").read_text(encoding="utf-8"))
ПИТАННЯ = {п["поле"]: п for п in ТАБЛИЦЯ["питання"]}
КОЛЬОРИ = ТАБЛИЦЯ["кольори"]
_МІСЦЯ_КОЛЬОРУ = ТАБЛИЦЯ["місця_кольору"]
_ШКАЛИ = {"dressiness": ("home", "everyday", "neat", "smart", "formal", "very_smart", "ceremonial"),
          "warmth": ("light", "medium", "warm")}
_РИСУНОК = ("pattern", "pattern_size", "pattern_contrast", "pattern_place")
# У чому йдуть по вулиці на роботу: картка каже «вулиця», а роботі така річ не завада.
_ДОРОГОЮ = ("верхній_шар", "головний_убір", "шарф", "рукавички")
_ОЦІНКИ = ("dressiness", "warmth", "purpose")
_БЕЗ_РОЗТЯГУ = ("leather", "patent_leather", "suede", "shearling", "fur", "rubber", "plastic", "metal", "straw")

ЗАПИТ_ОПИСУ = ("Look closely at the photos and describe in detail the item named in the caption. Describe only this item "
               "and only what you see. Write in English, in plain prose.")

_ВСТУП = """You fill in the card of an item of clothing or an accessory from its description. An app that puts outfits together knows the item only by this card.

Read the whole description first, then answer with the listed words, copied exactly, the way a person who sells clothes would say it about this item. "one": the single best answer. "any": a list of all that are true.

Answer every question of "everything" and of the one group this item belongs to, and no other group. The description is complete: what it does not mention (a hood, metal, pockets, decoration, a slit) is not there. A plain property it leaves unsaid (thickness, how it closes, how warm) is the usual one for such an item of such a fabric. Leave a question out only if it cannot be asked about this item at all (sleeves of a skirt).

Answer about the item described, not about what it is worn with. Several garments sold together as a set get one card each."""


_ЗІ_СЛІВ = """There is no photo of this item: the description is only what its owner said. Answer only what her words say or leave no doubt about, and leave every other question out, the colours too."""


def запит_опису(назва):
    """Текст поруч із фото: опис словами. `назва` лише показує, котра річ на фото продається."""
    return f"{ЗАПИТ_ОПИСУ}\n\nCaption: {назва}"


def _рядки_питання(питання):
    слова = питання["слова"]
    пояснення = "; ".join(f"{с} = {о['пояснення']}" for с, о in слова.items() if "пояснення" in о)
    return [f"{питання['поле']} ({питання['скільки']}) — {питання['питання']}", "  " + " | ".join(слова),
            *([f"  ({пояснення})"] if пояснення else [])]


def запит_картки(опис, *, зі_слів=False, помилка=None):
    """Запит до моделі без фото: питання картки й опис. `зі_слів` — фото речі нема, а опис — слова жінки; `помилка` — чому
    не прочитано попередньої відповіді."""
    рядки = [_ВСТУП, *(["", _ЗІ_СЛІВ] if зі_слів else []), "", "## everything", "",
             'colours — a list, the largest first. Each: {"name": one of the names below, "share": part of the visible '
             'surface from 0 to 1, "on": ' + " | ".join(f'"{м}"' for м in _МІСЦЯ_КОЛЬОРУ) + "}. An item in several colours "
             "with no main one still gets the whole list.", *(f"  {к} = {о['пояснення']}" for к, о in КОЛЬОРИ.items())]
    for група, заголовок in ((None, None), *ТАБЛИЦЯ["групи"].items()):
        if заголовок:
            рядки += ["", f"## {заголовок}", ""]
        for питання in ПИТАННЯ.values():
            if питання.get("група") == група:
                рядки += _рядки_питання(питання)
    рядки += ["", "## description (data)", json.dumps(опис, ensure_ascii=False), "",
              *([f"Your previous answer could not be used ({помилка}). Give the whole card again.", ""] if помилка else []),
              'Reply with one raw JSON object {"items": [{"type": ..., "colours": [...], ...}]} and nothing else.']
    return "\n".join(рядки)


def _кольори(відповідь):
    кольори = []
    for к in відповідь if isinstance(відповідь, list) else ():
        if not isinstance(к, dict) or к.get("name") not in КОЛЬОРИ:
            continue
        частка = к.get("share")
        частка = min(max(float(частка), 0), 1) if type(частка) in (int, float) else 0
        кольори.append({"name": к["name"], "share": частка, "on": к["on"] if к.get("on") in _МІСЦЯ_КОЛЬОРУ else "body"})
    return кольори


def _картка(відповідь):
    картка = {}
    for поле, питання in ПИТАННЯ.items():
        дано = відповідь.get(поле)
        слова = [с for с in dict.fromkeys(с for с in (дано if isinstance(дано, list) else [дано]) if isinstance(с, str))
                 if с in питання["слова"]]
        if слова:
            картка[поле] = слова if питання["скільки"] == "any" else слова[0]
    if кольори := _кольори(відповідь.get("colours")):
        картка["colours"] = кольори
    return картка


def прочитати(відповідь, *, зі_слів=False):
    """Відповідь моделі → картки речі: одна, а в комплекті — по одній на кожен одяг. Без виду чи кольору картки нема —
    ValueError, і той, хто питав, питає ще раз. Колір речі без фото може бути невідомий (`зі_слів`)."""
    if isinstance(відповідь, str):
        відповідь, _, вада = читач.перший_обʼєкт(відповідь)
        if вада:
            raise ValueError(вада)
    речі = відповідь.get("items") if isinstance(відповідь, dict) else None
    if not isinstance(речі, list) or not речі or not all(isinstance(р, dict) for р in речі):
        raise ValueError("no list \"items\" with the cards")
    картки = [_картка(р) for р in речі]
    for картка in картки:
        for поле in ("type",) if зі_слів else ("type", "colours"):
            if поле not in картка:
                raise ValueError(f"a card without a listed word in \"{поле}\"")
    return картки


def _значення(картка, поле):
    """Факти слів, якими відповіла картка на питання `поле`."""
    дано = картка.get(поле, [])
    return [ПИТАННЯ[поле]["слова"].get(с, {}).get("факти", {}) for с in (дано if isinstance(дано, list) else [дано])]


def _рисунок(картка):
    спільне = {}
    for поле in _РИСУНОК[1:]:
        for ф in _значення(картка, поле):
            спільне.update(ф)
    мотиви = [ф["motif"] for ф in _значення(картка, "pattern") if ф]
    return [{"motif": м, **спільне} for м in мотиви] or "none"


def _щаблі(поле, значення):
    """Крайні щаблі ошатності місць чи тепла погоди, на які річ годиться, — одним словом чи «від–до»."""
    є = sorted(значення, key=_ШКАЛИ[поле].index)
    return є[0] if є[0] == є[-1] else f"{є[0]}–{є[-1]}"


def _колір(картки):
    """Кольори карток разом: частки кожної картки важать порівну."""
    вага = {}
    for картка in картки:
        for к in картка.get("colours", ()):
            пункт = вага.setdefault(КОЛЬОРИ[к["name"]]["shade"], [к["name"], 0])
            пункт[1] += к["share"] / len(картки)
    усього = max(sum(ч for _, ч in вага.values()), 1)
    return [{"shade": в, "share": round(ч / усього, 3), "name": н}
            for в, (н, ч) in sorted(вага.items(), key=lambda п: -п[1][1])]


def точка_кольору(назва):
    """Lab, hex і світлота кольору картки: точніші за блок ISCC, до якого він належить."""
    from .вимір_кольору import hex_з_lab, lch

    lab = tuple(КОЛЬОРИ[назва]["lab"])
    return {"lab": lab, "hex": hex_з_lab(lab), "L": round(lch(lab)[0])}


def _факти_картки(картка):
    from .запис import вільний_крок

    вихід, деталі = {}, []
    for поле in ПИТАННЯ:
        if поле in _РИСУНОК:
            continue
        for ф in _значення(картка, поле):
            for ключ, значення in ф.items():
                if ключ == "details":
                    деталі += значення if isinstance(значення, list) else [{"what": значення}]
                elif ключ in ("purpose", "carry", "dressiness", "warmth", "settings", "bare"):
                    вихід.setdefault(ключ, [])
                    if значення not in вихід[ключ]:
                        вихід[ключ].append(значення)
                else:
                    вихід.setdefault(ключ, значення)
    відкрите, розмір = вихід.pop("bare", []), вихід.pop("details_scale", None)
    if "neckline" in картка:
        вихід["exposure"] = {"back_depth": "waist" if "back" in відкрите else "neck"}
        if "neckline" in відкрите:
            вихід["neckline"] = {"depth": "bust", **вихід["neckline"]}
    if вихід.get("slot") in _ДОРОГОЮ and "everyday" in вихід.get("dressiness", ()):
        вихід["dressiness"].append("neat")
    for поле in _ШКАЛИ.keys() & вихід.keys():
        вихід[поле] = _щаблі(поле, вихід[поле])
    if "settings" in вихід:
        вихід["settings"] = [{"what": к} for к in вихід["settings"]]
    if "pattern" in картка:
        вихід["print"] = _рисунок(картка)
    if "decoration" in картка or деталі:
        вихід["details"] = list({д["what"]: {**д, **({"scale": розмір} if розмір else {})} for д in деталі}.values()) or "none"
    if вихід.get("construction") in ("jersey", "knit"):
        вихід["stretch"] = "stretch"
    elif вихід.get("material") in _БЕЗ_РОЗТЯГУ:
        вихід["stretch"] = "no_stretch"
    if вихід.get("toe_opening") == "open":
        вихід["toe_shape"] = "open"
    elif "toe_contour" in вихід:
        вихід["toe_shape"] = вихід["toe_contour"]
    if вільний_крок(вихід) == "free":  # ногавиці й край над коліном кроку не тримають, хай яка вузька річ
        вихід["stride_room"] = "free"
    if картка.get("colours"):
        вихід["colour"] = _колір([картка])
        вихід["colour_placements"] = [{"role": _МІСЦЯ_КОЛЬОРУ[к["on"]], "shade": КОЛЬОРИ[к["name"]]["shade"],
                                       "share": к["share"]} for к in картка["colours"]]
    return вихід


def код(картки):
    """Картки речі → поля, які читають правила. Комплект — вид `set` із частинами; спільне в нього — колір, нагода,
    стиль, оздоба й метал, а крій і довжина є лише в частин."""
    from .запис import діє

    # питання спільне для всього одягу («як застібається»), а поле правил стосується не кожного місця
    частини = [{п: в for п, в in ф.items() if діє(п, ф["slot"])} for ф in map(_факти_картки, картки)]
    if len(частини) == 1:
        return частини[0]
    вихід = {"slot": "комплект", "kind": "set", "parts": частини}
    if колір := _колір(картки):
        вихід["colour"] = колір
    місця = [м for ф in (_значення(к, "wear_to") for к in картки) for м in ф]
    if місця:
        вихід["purpose"] = list(dict.fromkeys(м["purpose"] for м in місця))
        вихід["dressiness"] = _щаблі("dressiness", [м["dressiness"] for м in місця])
    if not {"верх", "сукня"} & {ч["slot"] for ч in частини}:
        # Жилет із самим низом носять на тіло: його виріз і пройми відкривають те саме, що й у топа.
        for жилет in [ч for ч in частини if ч.get("kind") == "vest"][:1]:
            вихід.update({п: жилет[п] for п in ("neckline", "sleeve_length", "exposure") if п in жилет})
    for поле in ("register", "print", "details", "metal_tone", "material", "fabric_type"):
        значення = [ч[поле] for ч in частини if поле in ч]
        if len(значення) == len(частини) and all(з == значення[0] for з in значення):
            вихід[поле] = значення[0]
        elif є := [з for з in значення if isinstance(з, list)]:
            вихід[поле] = list({json.dumps(п, sort_keys=True): п for з in є for п in з}.values())
    if частини[0]["slot"] != частини[-1]["slot"] and any(ч.get("kind") in ("jacket", "vest") for ч in частини) \
            and len({(ч["colour"][0]["shade"] if "colour" in ч else None, ч.get("fabric_type")) for ч in частини}) == 1:
        вихід["nickname"] = "suit"
    return вихід


def запис(опис, картки):
    """Те, що зберігаємо про річ: її опис і слова картки."""
    return {"опис": опис, "картка_речі": картки}


def розгорнути(збережене):
    """Збережений запис → він же з полями для правил. Запис давнього архіву й уже розгорнутий повертається, як є."""
    if not isinstance(збережене, dict) or "картка_речі" not in збережене or "код" in збережене:
        return збережене
    поля = код(збережене["картка_речі"])
    return {**збережене, "місце": поля.get("slot", НЕВІДОМО), "код": поля, "повний_запис": True,
            "крамниця": list(збережене.get("крамниця") or ()), "джерело_місця": "код"}


def факти(поля, крамниця=()):
    """Поля картки → {поле: Факт}. Поле, яке назвала крамниця, має джерело «крамниця»."""
    return {п: Факт(в, "крамниця" if п in крамниця else "модель_каталогу" if п in _ОЦІНКИ else "фото")
            for п, в in поля.items() if в != НЕВІДОМО}
