"""Картка: чого стилістка не взяла до образу й чому (`left_out` ремонту; т6 §4.4, #6720).

Картка каже це, лише коли вона про це просила (рішення менеджера 25.12, #5653). Просила річ, якої в образі нема, — причину
дає рядок стилістки, і каже її text тим самим реченням, що й незакрите прохання. Просила зібрати зі свого (`не_купує`,
#7033) — про кожну її річ, якої тут нема, є окрема частина відповіді. Частина необов'язкова: відхилене речення зникає, і
повтору через нього нема. Коли її речі не пустив у добір день, причину знає код (`Пул.знято_її`); коли стилістка бачила їх
і взяла інше — каже вона, номером речі; про решту — знов код, зі складу образу: ремонт бачить її речі лише тих місць, які є
в запропонованих образах, тож про штани поруч із самими сукнями стилістка промовчить.
"""
from межа_текстів import ПРЕДМЕТ, ПРОПУЩЕНЕ

from . import зайняте
from .види_доповнень import види_речі
from .місце_речі import СЛОТИ, з_каталогу
from .поняття import НЕВІДОМО
from .придатність import ТЕПЛО_СМУГИ, середній_шар
from .правила_речі.основа import НЕ

ЧАСТИНА = "left_out"

ПРО_ЇЇ_РЕЧІ = (
    "Rows priced hers are things she already owns, everything else she would have to buy. Among the outfits that serve her "
    "day, choose the one built most on hers. In the chosen outfit a piece of hers stays: replace it only when a finding, the "
    "weather or her own words speak against it, not because a shop item looks smarter. Where one of hers can take the place "
    "of a shop item without harm to the outfit, put it there. When one of them could have a place in this outfit and is "
    "left out, name hers in left_out too: its exact n in item, and in why what the outfit does better for her and her day "
    "without it. "
    "Begin with every one of hers of the same kind as a shop item in this outfit, each with what makes it unfit for this day; "
    "if nothing does, take hers instead of the shop item. After them, three others at most, the likeliest to be missed.")

# Чому день не пустив її речі: вісь суду дня → слова факту; решта осей — загальними словами (`чому_знято`).
_ВІДМОВА, _НАГОДА = "she asked not to wear things like this", "it does not suit where she goes that day"
_ЧОМУ = {"її_відмова": _ВІДМОВА, **dict.fromkeys(
    ("K-OCC-01", "K-OCC-01-M", "K-KOH-05", "K-KOH-10", "K-KOH-07"), _НАГОДА), **dict.fromkeys(
    ("K-WEA-05", "K-WEA-08", "K-WEA-01-M", "K-WEA-06", "K-OUT-20"), "it does not suit that day's weather"),
         "R-PRN-07": "its pattern sits right where she wants no attention"}


def чому_знято(вирок, погода):
    """Причина, з якої день (`під_день.судити`) не пускає її річ у добір, англійською для факту."""
    if вирок.не_знає_відмови:
        return "it is not known whether it has what she asked to avoid"
    вісь = next((код for код, (стан, *_) in вирок.свідчення.items() if стан == НЕ), None)
    if вісь in ("K-WEA-04", "K-WEA-04-M"):
        return "it is not warm enough for that day" if погода in ТЕПЛО_СМУГИ else "it is too warm for that day"
    if вісь == "показ":
        return "too little is known about it"
    return _ЧОМУ.get(вісь, "other things suit her day and what she asked for better")


def з_відповіді(рядки, пул, речі):
    """`left_out` відповіді → `Образ.поза`. Її річ стилістка називає номером: на картку йде назва, яку дала вона. Річ
    гардероба, що стоїть у складі, пропущеною не є, а чужий номер лишає рядок звичайним."""
    склад, вихід = {р["н"] for р in речі}, []
    for з in рядки:
        її = з.get("item") in пул.гардероб
        if її and з["item"] in склад:
            continue
        назва = пул.записи[з["item"]].назва if її else None
        вихід.append({"що": назва or з["what"], "чому_en": з["why"], **({"її": True} if її else {})})
    return tuple(вихід)


def поза_складом(поза, речі, записи):
    """Рядки `поза`, що лишаються правдою для складу `речі`: без її речей, які в ньому стоять."""
    склад = {записи[р["н"]].назва for р in речі if р["н"] in записи}
    return tuple(з for з in поза if not (з.get("її") and з["що"] in склад))


def _куплене(речі):
    """Товари крамниць, які обрав цей образ: без її речей, без обраного нею товару й без названого без посилання."""
    return [р for р in речі if not (р.get("власна") or р.get("закріплена") or р.get("без_каталогу"))]


def _чому_без_неї(річ, склад):
    """Чому її придатної речі в образі нема, коли стилістка про неї промовчала: що стоїть на її місці."""
    основа = зайняте.запис(річ).основа
    замість = [р for р in склад if основа & зайняте.запис(р).основа and середній_шар(р) == середній_шар(річ)
               and (з_каталогу(річ.слот) != "інше" or {*види_речі(річ)} & {*види_речі(р)})]
    if any(р.слот == річ.слот for р in замість):
        return "another one like it is worn in its place"
    if замість:
        return f"in this outfit its place is taken by the {' and the '.join(dict.fromkeys(СЛОТИ[р.слот] for р in замість))}"
    return "this outfit is complete without it"


def решта_її(речі, пул, поза):
    """Її речі, яких в образі нема й про які стилістка не сказала (`поза`), — рядками `поза`: спершу зняті днем, далі
    придатні. Де образ купує, причина своя на місце; решта — одним рядком на причину, тож і великий гардероб картки не
    заливає."""
    місця, сказано = {р["слот"] for р in _куплене(речі)}, {з["що"] for з in поза if з.get("її")}
    склад, іди = [пул.записи[р["н"]] for р in речі if р["н"] in пул.записи], {р["ід"] for р in речі}
    невзяті = [(р.слот, р.назва, _чому_без_неї(р, склад))
               for р in (пул.записи[н] for н in пул.гардероб) if р.ід not in іди]
    гурти = {}
    for слот, назва, чому in (*((з["слот"], з["назва"], з["чому"]) for з in пул.знято_її if з["ід"] not in іди), *невзяті):
        if назва and назва != НЕВІДОМО and назва not in сказано:
            гурти.setdefault((слот if слот in місця else None, чому), []).append(назва)
    return tuple({"що": ", ".join(назви[:3]) + (f" and {len(назви) - 3} more of hers" if len(назви) > 3 else ""),
                  "чому_en": чому, "її": True} for (_, чому), назви in гурти.items())


def додати_факти(межа, поза, *, не_купує=False):
    """Пропущене складання — фактами межі картки: її речі — коли вона просила зібрати зі свого (`не_купує`), решта — коли
    в образі нема речі, про яку вона просила."""
    for з in поза:
        if not (не_купує if з.get("її") else межа.прошені_види):
            continue
        межа.факт(ПРОПУЩЕНЕ, dict(what=з["що"], why=з["чому_en"], **({"hers": True} if з.get("її") else {})))


def правила(межа):
    """Рядки договору про пропущене — лише коли вона про нього просила."""
    її, решта = [], []
    for н, ф in межа.факти.items():
        if ф["state"] == ПРОПУЩЕНЕ:
            (її if ф.get("hers") else решта).append(н)
    return [
        *([f"Чого ти не додала й чому — {', '.join(решта)}. Візьми звідти лише причину її незакритого прохання: скажи її в text "
           "тим самим реченням, що й про прохання, з обома номерами в about. Про решту мовчи."] if решта else []),
        *([f"Її речі, яких в образі нема, — {', '.join(її)}: у {ЧАСТИНА} — по одному короткому реченню про кожен факт, чому не "
           "вони (what і why); назви їх як її («твої …»). Нових причин не додавай. У text і advice про них не кажи."]
          if її else [])]


def схема(опора, рядок):
    """Договір частини: опора й текст, як у речень картки."""
    return {"type": "array", "minItems": 0, "items": {
        "type": "object", "properties": {"about": опора, "says": рядок},
        "required": ["about", "says"], "additionalProperties": False}}


def речення(межа, дані):
    """(речення картки про її речі, яких в образі нема, причини знятих). Опора — рівно один такий факт і речі складу; про
    кожен — одне речення."""
    частина = дані.get(ЧАСТИНА)
    зняті = ["left_out_in_text"] * len(межа.судити(дані)["пропущене_в_тексті"])
    прийняті, сказано = [], set()
    for ч in частина if isinstance(частина, list) else ():
        р, причина = межа._речення(ч, ЧАСТИНА)
        if р is None:
            зняті.append(причина["чому"])
            continue
        пропущені = [н for н, стан in р["about"].items() if стан == ПРОПУЩЕНЕ]
        if len(пропущені) != 1 or set(р["about"].values()) - {ПРОПУЩЕНЕ, ПРЕДМЕТ}:
            чому = "left_out_support"
        elif not межа.факти[пропущені[0]].get("hers"):
            чому = "left_out_not_asked"
        elif пропущені[0] in сказано:
            чому = "left_out_repeated"
        else:
            сказано.add(пропущені[0])
            прийняті.append(р)
            continue
        зняті.append(чому)
    return прийняті, зняті


def злити(перші, другі):
    """Частина двох спроб: спершу речення першої відповіді, тож повтор прийнятого не забирає."""
    return [ч for дані in (перші, другі) if isinstance(дані.get(ЧАСТИНА), list) for ч in дані[ЧАСТИНА]]
