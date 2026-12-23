"""Картка речі: як річ каталогу чи гардероба стає записом.

1. Модель дивиться на фото й описує річ словами (`запит_опису`). Опис читає стилістка.
2. Та сама модель без фото читає опис і на кожне питання відповідає кодом кодбука `дані/мітки_речі.json`
   (`запит_картки`). Під кожним варіантом стоїть його означення — те саме, за яким код читає правило, — тож між словами
   опису й полем правила нема проміжного словника. Не підходить жоден код — модель пише кілька власних слів: у записі
   вони лишаються, а правило на них мовчить.
3. Відповіді стають записом тієї самої форми, що й в архіві каталогу (`запис`): його читає `річ.читати`.

Питання — `дані/картка_речі.json`. Колір модель називає звичним словом (`КОЛЬОРИ`), рахунок ведеться за Lab цього слова.
Склад, підкладку, сезон і сантиметри картка не питає: їх каже крамниця (`параметри_крамниці.py`).
"""
import json
from pathlib import Path

from . import запис as З, читач
from .item_record import SLOT_CODES
from .поняття import НЕВІДОМО, НЕ_ПЕВНИЙ

ТАБЛИЦЯ = json.loads(Path(__file__).with_name("дані").joinpath("картка_речі.json").read_text(encoding="utf-8"))
ПИТАННЯ = {f"{п['поле']}_{п['частина']}" if "частина" in п else п["поле"]: п for п in ТАБЛИЦЯ["питання"]}
КОЛЬОРИ = ТАБЛИЦЯ["кольори"]
_МІСЦЯ_КОЛЬОРУ = ТАБЛИЦЯ["місця_кольору"]
_МІСЦЯ = {SLOT_CODES[місце]: місце for місце in З.МІСЦЯ if місце != "комплект"}

ЗАПИТ_ОПИСУ = ("Look closely at the photos and describe in detail the item named in the caption. Describe only this item "
               "and only what you see. Write in English, in plain prose.")

_ЗАПИТ_ОПИСІВ = """The numbered photos are a shop's gallery of one item sold in several colours. The shop does not say which photo shows which colour.

Caption: {назва}
Colours on sale, in the shop's own words:
{кольори}

1. For every photo say which of these colours the item has in it. Look only at this item, not at what is worn with it. The shop's colour names can be fanciful, so weigh each photo against the whole list and against the other photos. Photos given the same number must show the same shade. Answer null when the photo shows none of the listed colours, shows several at once, or two names fit equally well. Some colours may have no photo.
2. Then take the colours that have a photo one by one. For each, look closely at its photos and describe in detail the item in them, as if you had been shown no other. Describe only this item and only what you see. Write in English, in plain prose, two or three paragraphs.

Reply with JSON only: {{"photos": [{{"photo": 1, "looks": "the item's colour as you see it", "colour": 2 or null}}, ...], "descriptions": {{"2": "...", ...}}}}"""

_ВСТУП = """An app that puts outfits together knows an item only by your answers. Read the whole description of the item, then answer each question with the code that is true of this item. "one": the single closest code. "one or two": the same, but when the truth lies between two neighbouring codes, or the description leaves both open, a list of the two. "any": a list of all the codes that are true, in brackets even when there is one.

Judge by the meaning of the code and by everything the description says. If the item has no such thing at all (the sleeve of a skirt, the pattern of a plain item), answer 0. If the item has it but none of the codes is true of it, answer with a few words of your own instead of a code. If the description gives nothing to judge by, answer null.

Answer about the item described, not about what it is worn with. Several garments sold together as a set get one object each. One garment shown in several colours, or made of several parts or colours, is one object: take the colour the description names first."""

_КРАМНИЦЯ = ("The name tells what the item is. The rest settles only what a photo does not show: the season, the insulation and "
             "its filling, how the item fastens, a stated heel or bag size, whether it is made for swimming, sport or sleep. "
             "Whatever can be seen, the colours above all, comes from the description.")

_ЗІ_СЛІВ = """There is no photo of this item: the description is only what its owner said. Answer only what her words say or leave no doubt about; answer null to every other question, the colours too."""


def запит_опису(назва):
    """Текст поруч із фото: опис словами. `назва` лише показує, котра річ на фото продається."""
    return f"{ЗАПИТ_ОПИСУ}\n\nCaption: {назва}"


def запит_описів(назва, кольори):
    """Текст після пронумерованих кадрів товару, якому крамниця дала одну галерею на всі кольори: котрий колір на кожному
    кадрі й опис речі в кожному кольорі, який видно."""
    перелік = "\n".join(f"{н}. {колір}" for н, колір in enumerate(кольори, 1))
    return _ЗАПИТ_ОПИСІВ.format(назва=назва, кольори=перелік)


def прочитати_описи(відповідь, кольори, кадрів):
    """Відповідь на `запит_описів` → {колір: (номери кадрів, опис)} лише для кольорів, які видно. Пропущений кадр, чужий
    номер чи колір із кадром без опису — ValueError."""
    дані, _, вада = читач.перший_обʼєкт(відповідь)
    if вада:
        raise ValueError(вада)
    фото, описи = дані.get("photos"), дані.get("descriptions")
    if not isinstance(фото, list) or not isinstance(описи, dict) or not all(isinstance(ф, dict) for ф in фото):
        raise ValueError('no "photos" or "descriptions"')
    if len(фото) != кадрів or not all(any(ф.get("photo") == н for ф in фото) for н in range(1, кадрів + 1)):
        raise ValueError(f"every photo from 1 to {кадрів} must be listed once")
    if any(ф.get("colour") not in (None, *range(1, len(кольори) + 1)) for ф in фото):
        raise ValueError('"colour" is not a number from the list')
    чий = {ф["photo"]: ф.get("colour") for ф in фото}
    вихід = {}
    for н, колір in enumerate(кольори, 1):
        кадри, опис = tuple(к for к in sorted(чий) if чий[к] == н), описи.get(str(н))
        if кадри and (not isinstance(опис, str) or not опис or опис.isspace()):
            raise ValueError(f"no description for colour {н}")
        if кадри:
            вихід[колір] = кадри, опис
    return вихід


def _коди(форма):
    """Варіанти відповіді з означеннями — рядок на код."""
    межі = форма.get("межі") or {}
    return [f"  {к} = {межі[к]}" if межі.get(к, к) != к else f"  {к}" for к in форма["коди"]]


def _рядки_питання(ключ, питання):
    форма, частина = З.ПОЛЯ[питання["поле"]]["значення"], питання.get("частина")
    початок = f"{ключ} ({питання['скільки']}) — {питання['питання']}"
    if частина:
        return [початок, *_коди(форма["частини"][частина])]
    if "частини" not in питання:
        return [початок, *(_коди(форма) if "коди" in форма else ())]
    головна, *решта = питання["частини"]
    обʼєкт = ", ".join(f'"{ч}": code' for ч in питання["частини"])
    рядки = [f"{початок} A list of {{{обʼєкт}}}.", *_коди(форма["частини"][головна])]
    return рядки + [f"  {ч}: " + ", ".join(форма["частини"][ч]["коди"]) for ч in решта]


def _рядки_виду():
    види = З.ПОЛЯ["kind"]["значення"]["за_місцем"]
    рядки = ["place (one) — What is the item, by where it is worn?",
             *(f"  {код} = {З.ВИЗНАЧЕННЯ['місця_en'][місце]}" for код, місце in _МІСЦЯ.items()),
             "kind (one) — What exactly is it? A code listed under its place."]
    for код, місце in _МІСЦЯ.items():
        рядки += [f"  [{код}]", *_коди(види[місце])]
    return рядки


def _слова_крамниці(крамниця):
    """Назва, текст і параметри картки крамниці — даними, з межею, про що їх питати."""
    є = {к: в for к, в in (крамниця or {}).items() if в}
    return ["## what the shop says (data)", _КРАМНИЦЯ, json.dumps(є, ensure_ascii=False), ""] if є else []


def запит_картки(опис, *, крамниця=None, зі_слів=False, помилка=None):
    """Запит до моделі без фото: питання з кодами й опис. `крамниця` — назва, опис і параметри її картки: з них
    видно те, чого не видно на фото. `зі_слів` — фото речі нема, а опис — слова жінки; `помилка` — чому не прочитано попередньої
    відповіді."""
    рядки = [_ВСТУП, *(["", _ЗІ_СЛІВ] if зі_слів else []), "", *_рядки_виду(),
             "colours (any) — What colours is the item, the largest first? Not the lining or anything else hidden when it is "
             'worn. A list of {"name": code, "share": part of the visible surface from 0 to 1, "on": '
             + " | ".join(f'"{м}"' for м in _МІСЦЯ_КОЛЬОРУ)
             + ', "at_neck": true for the colour that lies next to the face, at the neck or collar; false for the others; '
             "null if the description does not say}. A collar or panel of another colour is \"body\"; \"trim\" is only narrow "
             "edging, piping and stitching; \"belt\" and \"handle\" are the item's own belt and a bag's handle or strap.",
             *(f"  {к} = {о['пояснення']}" for к, о in КОЛЬОРИ.items())]
    for ключ, питання in ПИТАННЯ.items():
        if крамниця or not питання.get("крамниця"):
            рядки += _рядки_питання(ключ, питання)
    рядки += ["", *_слова_крамниці(крамниця), "## description (data)", json.dumps(опис, ensure_ascii=False), "",
              *([f"Your previous answer could not be used ({помилка}). Give the whole answer again.", ""] if помилка else []),
              'Reply with one raw JSON object {"items": [{"place": ..., "kind": ..., "colours": [...], ...}]} with every '
              "question and nothing else."]
    return "\n".join(рядки)


# ---------------------------------------------------------------- відповідь → поля кодбука
def _є(в):
    """Чи сказано щось: 0, null, порожнє й `none` кажуть, що ознаки нема."""
    return в not in (None, 0, "0", "", "none") and в != [] and not isinstance(в, bool)


def _пункти(в):
    return [x for x in (в if isinstance(в, list) else [в]) if _є(x)]


def _проміжок(форма, в):
    """Кілька щаблів шкали — її проміжок; власні слова лишаються словами."""
    щаблі = [к for к in форма["коди"] if к in в]
    if not щаблі:
        return ", ".join(map(str, в))
    return щаблі[0] if len(щаблі) == 1 else f"{щаблі[0]}–{щаблі[-1]}"


def _кольори(в):
    """Кольори картки → відтінки кодбука з назвою картки. Назва поза переліком лишається словом моделі."""
    кольори = [к for к in (в if isinstance(в, list) else ()) if isinstance(к, dict) and isinstance(к.get("name"), str)]
    частки = [к.get("share") if type(к.get("share")) in (int, float) and к["share"] > 0 else 0 for к in кольори]
    усього = sum(частки)
    return [{"shade": КОЛЬОРИ[к["name"]]["shade"] if к["name"] in КОЛЬОРИ else к["name"], "name": к["name"],
             **({"share": round(ч / max(усього, 1), 3)} if усього else {}),
             **_МІСЦЯ_КОЛЬОРУ.get(к.get("on"), _МІСЦЯ_КОЛЬОРУ["body"]),
             **({"part": "collar"} if len(кольори) > 1 and к.get("at_neck") is True else {})} for к, ч in zip(кольори, частки)]


def _без_повторів(кольори):
    """Один відтінок на двох місцях речі — один колір із сумою часток."""
    різні = {}
    for к in кольори:
        if (є := різні.setdefault(к["shade"], к)) is not к and "share" in є:
            є["share"] = round(є["share"] + к.get("share", 0), 3)
    return sorted(різні.values(), key=lambda к: -к.get("share", 0))


def _поле(питання, в):
    """Відповідь на одне питання → значення поля чи його частини; None — про поле не сказано нічого."""
    поле, частина = питання["поле"], питання.get("частина")
    форма = З.ПОЛЯ[поле]["значення"]
    if частина:
        форма = форма["частини"][частина]
    if поле == "heel_cm":
        межі = в if isinstance(в, list) else [в]
        if not 1 <= len(межі) <= 2 or not all(type(x) in (int, float) for x in межі):
            return None
        return межі[0] if межі[0] == межі[-1] else {НЕ_ПЕВНИЙ: межі}
    пункти = _пункти(в)
    if "частини" in питання:
        головна = питання["частини"][0]
        return [x if isinstance(x, dict) else {головна: x} for x in пункти
                if not isinstance(x, dict) or _є(x.get(головна))] or "none"
    if питання["скільки"] != "one":
        # {"warmth": "light"} чи ["light"] всередині переліку — той самий код у зайвій обгортці
        пункти = [в for x in пункти for в in (x.values() if isinstance(x, dict) else x if isinstance(x, list) else (x,))
                  if isinstance(в, str) and _є(в)]
        if not пункти:
            return None
        if "шкала" in форма:
            return _проміжок(форма, пункти)
        return пункти if питання["скільки"] == "any" else пункти[0] if len(пункти) == 1 else {НЕ_ПЕВНИЙ: пункти}
    if not пункти:
        # «0» про утеплення — опис його не називає; що його нема, каже лише код `none` словами опису
        return "none" if "none" in форма["коди"] and (в == "none" or not частина) else None
    return пункти[0] if len(пункти) == 1 else пункти


def _місце(відповідь):
    """Місце речі: вид точніший за відповідь про місце, а вид двох місць (ланцюжок) чи власним словом її лишає."""
    місце, місця = _МІСЦЯ[відповідь["place"]], З.місця_виду(відповідь["kind"])
    return місце if місце in місця or not місця else місця[0]


def _код(відповідь):
    """Відповіді про одну річ → {поле кодбука: значення}."""
    місце = _місце(відповідь)
    код, частинами = {"kind": відповідь["kind"]}, {}
    if кольори := _кольори(відповідь.get("colours")):
        код["colour"] = _без_повторів({к: в for к, в in x.items() if к not in ("role", "part")} for x in кольори)
        код["colour_placements"] = [{к: x[к] for к in ("role", "part", "shade", "share") if к in x} for x in кольори]
    for ключ, питання in ПИТАННЯ.items():
        поле, частина = питання["поле"], питання.get("частина")
        if відповідь.get(ключ) is None or not З.діє(поле, місце):
            continue
        значення = _поле(питання, відповідь[ключ])
        if частина:
            частинами.setdefault(поле, {})[частина] = значення
        elif значення is not None:
            код[поле] = значення
    for поле, частини in частинами.items():
        if з := _з_частин(поле, частини):
            код[поле] = з
    виведене = {п: в for п, в in З.вивести(код, місце).items() if в != НЕВІДОМО}
    return {**код, **виведене, "slot": місце}


def _з_частин(поле, частини):
    """Відповіді на питання про частини одного поля → його значення: для переліку — по пункту на кожен код головної частини."""
    головна = next(iter(З.ПОЛЯ[поле]["значення"]["частини"]))
    if З.ПОЛЯ[поле]["кратність"] != "кілька":
        return {ч: в for ч, в in частини.items() if в is not None}
    решта = {ч: в for ч, в in частини.items() if ч != головна and в is not None and в != "none"}
    return [{головна: в, **решта} for в in частини.get(головна) or ()] or "none"


def прочитати(відповідь, *, зі_слів=False, остання=False):
    """Відповідь моделі → [поля речі], у комплекті — по одних на кожен одяг. Без місця, виду, кольору чи з пропущеним
    питанням запису нема — ValueError, і той, хто питав, питає ще раз. Слова жінки (`зі_слів`) можуть лишити невідомим
    усе, крім самої речі. `остання` — більше не питаємо: пропущене питання чи назва кольору поза
    переліком лишається невідомим, а річ не губиться; без жодного кольору опис речі не бачив, і запису нема."""
    if isinstance(відповідь, str):
        відповідь, _, вада = читач.перший_обʼєкт(відповідь)
        if вада:
            raise ValueError(вада)
    речі = відповідь.get("items") if isinstance(відповідь, dict) else None
    if not isinstance(речі, list) or not речі or not all(isinstance(р, dict) for р in речі):
        raise ValueError('no list "items" with the answers')
    for р in речі:
        if р.get("place") not in _МІСЦЯ:
            raise ValueError('"place" is not one of the listed codes')
        if not isinstance(р.get("kind"), str) or not _є(р["kind"]):
            raise ValueError('no "kind"')
        if зі_слів:
            continue
        кольори = _кольори(р.get("colours"))
        if not кольори or кольори[0]["name"] not in КОЛЬОРИ and not остання:
            raise ValueError('the first of "colours" is not one of the listed names, written exactly as listed')
        місце = _місце(р)
        if not остання and (пропущені := [к for к, п in ПИТАННЯ.items()
                                          if к not in р and not п.get("крамниця") and З.діє(п["поле"], місце)]):
            raise ValueError("no answer to: " + ", ".join(пропущені))
    return [_код(р) for р in речі]


# ---------------------------------------------------------------- поля → запис
def _разом(коди):
    """Комплект: вид `set` із частинами. Спільні в нього — колір, нагода, стиль, рисунок, оздоба й метал, а крій і
    довжина є лише в частин."""
    комплект = {"slot": "комплект", "kind": "set", "parts": коди}
    вага = {}
    for код in коди:
        for к in код.get("colour", ()):
            пункт = вага.setdefault(к["shade"], {**к, "share": 0})
            пункт["share"] += к.get("share", 1 / len(код["colour"])) / len(коди)
    if вага:
        комплект["colour"] = [{**к, "share": round(к["share"], 3)} for к in sorted(вага.values(), key=lambda к: -к["share"])]
    if not {"верх", "сукня"} & {ч["slot"] for ч in коди}:
        # Жилет із самим низом носять на тіло: його виріз і пройми відкривають те саме, що й у топа.
        for жилет in [ч for ч in коди if ч.get("kind") == "vest"][:1]:
            комплект.update({п: жилет[п] for п in ("neckline", "sleeve_length", "exposure") if п in жилет})
    for поле in ("dressiness", "purpose", "register", "print", "details", "metal_tone", "material", "fabric_type"):
        значення = [ч[поле] for ч in коди if поле in ч]
        if len(значення) == len(коди) and all(з == значення[0] for з in значення):
            комплект[поле] = значення[0]
        elif поле == "dressiness" and значення:
            межі = [м for м in (З.можливі_щаблі("ошатність", з) for з in значення) if м]
            if межі:
                комплект[поле] = _проміжок(З.ПОЛЯ[поле]["значення"], [щ for м in межі for щ in м])
        elif є := [з for з in значення if isinstance(з, list)]:
            комплект[поле] = list({json.dumps(п, sort_keys=True): п for з in є for п in з}.values())
    комплект.update({п: в for п, в in З.вивести(комплект, "комплект").items() if п != "slot"})
    return комплект


def запис(опис, коди):
    """Запис речі тієї самої форми, що в архіві каталогу: опис для стилістки й поля для правил."""
    код = коди[0] if len(коди) == 1 else _разом(коди)
    return {"місце": код["slot"], "джерело_місця": "код", "опис": опис, "код": код, "повний_запис": True, "крамниця": []}


def точка_кольору(назва):
    """Lab, hex і світлота кольору картки: точніші за блок ISCC, до якого він належить."""
    from .вимір_кольору import hex_з_lab, lch

    lab = tuple(КОЛЬОРИ[назва]["lab"])
    return {"lab": lab, "hex": hex_з_lab(lab), "L": round(lch(lab)[0])}
