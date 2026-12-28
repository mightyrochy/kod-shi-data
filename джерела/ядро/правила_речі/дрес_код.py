"""Дрес-код — склад образу, а не лише рівень: правило корпусу K-KOH-05 (тема 4, IX.2; тема 5 §1.1) про одну річ.

Рівень коду вже дає драбина (`драбина.щабель_дрес_коду`, K-KOH-07). Тут — те, що корпус називає складником і що запис речі
каже певно:
- довжина сукні чи спідниці: white tie — «floor-length», тож поділ до щиколотки не під код; black tie —
  «floor-length або бездоганне midi»; cocktail — «knee-to-midi», тож не під код лише коротша (довша — ошатніша, а це
  K-KOH-07 дозволяє);
- business formal — «closed shoes»: взуття з відкритим носком не під код;
- business casual — «no spaghetti straps, no décolletage»: верх, сукня чи комплект на тонких бретелях або з вирізом до
  грудей не під код. Це звична норма офісу (тема 5 §1.6), тож діє й без письмового коду: коли етап її дня має
  ділову норму, а де норми не знаємо — за діловою нагодою чи місцем (`відкритість`). K-KOH-10 цього не бачить: одну
  відкриту зону він дозволяє й удень. Виріз до грудей має й розстебнута сорочка чи светр, які корпус приймає, тож річ
  зі стриманим `характером` за вирізом не судимо. Business formal вимагає не менше. Комплект із верхнім
  шаром не судимо: жакет закриває.
Костюм, стриманість кольорів, «elegant footwear» — судження: їх несе слово K-KOH-05 (`слова_правил/нагода.py`). Штани,
комбінезон і смокінг правило не судить: жіночий смокінг під black tie допустимий (K-MEN-10).

Для чоловіка (`_дрес_код_чоловіка`) складник коду інший — чоловічий рядок K-MEN-10. Що певно не з нього, тримає таблиця
`НЕ_З_КОДУ`: до якого коду, на якому місці, з яким записом і за яким винятком. Смокінг, костюм, метелик, чиноси й чаки
розрізняє лише його запис; спільний про них каже «не знаємо», і рядок мовчить. Чого в образі бракує, каже величина
`чоловічий_дрес_код`. Фрака запис не має, тож до white tie найближчий смокінг не відсуваємо.

Правило міняє чергу, а не знімає річ (`М_ЯКІ`): невдала для коду йде лише до підлоги місця. Прохану нею довжину, виріз,
бретелі чи взуття (`основа.просить`) пропускає. Запис мовчить чи межа посередині — правило не каже нічого, і місце речі
не міняється."""
from ..драбина import НОМЕР
from ..поняття import НЕВІДОМО, Факт
from ..стать import ЖІНКА, ЧОЛОВІК
from .відкритість import ДІЛОВІ_КОДИ, ДІЛОВІ_МІСЦЯ, ДІЛОВІ_НАГОДИ, ЗОНИ, відкриті_зони
from .основа import МОВЧИТЬ, НЕ, ТАК, запис, певна_вада, просить, смуга, щаблі

М_ЯКІ = ("K-KOH-05",)

# Код → найкоротший поділ сукні чи спідниці, який він дозволяє (сходинки відповіді «край»).
ПОДІЛ_ВІД = {"white_tie": "foot", "black_tie": "below knee", "cocktail": "knee"}
ЗАКРИТЕ_ВЗУТТЯ = frozenset(("business_formal",))
_КРІЙ = ("верх", "сукня", "комплект")
# Чого business casual не приймає, рядками таблиці зон (`відкритість.ЗОНИ`): декольте й тонкі бретелі.
НЕ_ДІЛОВЕ = {"decollete": (ЗОНИ["decollete"][0], ({"neckline.lowest": ЗОНИ["decollete"][1][0]["neckline.lowest"]},)),
             "straps": (ЗОНИ["decollete"][0], ({"sleeve": ["strapless", "straps"]},))}

_КОСТЮМНІ = ("white_tie", "black_tie", "creative_black_tie", "black_tie_optional", "business_formal", "cocktail",
             "semi_formal", "festive")
_ВЕЧІРНІ = ("white_tie", "black_tie", "creative_black_tie")
_БАЛЬНІ = ("white_tie", "black_tie")
_З_ПІДЖАКОМ = (*_КОСТЮМНІ, "business_casual")
_З_КОМІРОМ = (*_З_ПІДЖАКОМ, "smart_casual")
_НЕ_БУДЕННІ = (*_З_КОМІРОМ, "dressy_casual")
# Ділова норма без письмового коду.
_ОФІС = "office"
_СМОКІНГ = {"kind": ["dinner jacket", "dinner suit"]}
# Рядок цих кодів — темний костюм; середній тон запису не судимо.
_ТЕМНИЙ_КОСТЮМ = ("black_tie_optional", "business_formal", "cocktail", "semi_formal")
_СВІТЛИЙ_КОСТЮМ = {"kind": ["suit", "suit jacket"], "colours.amount": ["main"], "colours.lightness": ["very light", "light"]}
_БІЛА = {"colours.family": ["white"], "colours.amount": ["main"]}
# Штани, про які запис вагається між джогерами й звичайними: джогери вони, коли низ зібрано чи зверху спортивна тканина
# (K-MEN-47). Класичні з м'яким поясом лишаються штанами.
_МОЖЕ_ДЖОГЕРИ = {"kind": ["joggers", "trousers"]}
ЗІБРАНИЙ_НИЗ = {**_МОЖЕ_ДЖОГЕРИ, "details.what": ["elastic", "tie or cord", "gathers"], "details.where": ["bottom edge"]}
СПОРТИВНА_ТКАНИНА = {**_МОЖЕ_ДЖОГЕРИ, "material.what": ["sweatshirt fabric", "technical sports", "raincoat fabric"],
                     "material.where": ["outside"]}
# «Distressed» край — лише необроблений: костюмні штани, які підшиють за зростом.
_ВИБІЛЕНЕ = {"details.what": ["distressed"], "details.where": ["front", "hips", "back", "side", "all over"]}
# K-MEN-10, чого чоловічий рядок коду певно не приймає: (коди, місця запису, умови запису — досить однієї, виняток).
НЕ_З_КОДУ = (
    (_З_ПІДЖАКОМ, ("bottom",), ({"kind": ["jeans"]},), None),
    (_НЕ_БУДЕННІ, ("bottom",), ({"kind": ["joggers", "leggings", "shorts", "bike shorts", "swim shorts"]},
                                ЗІБРАНИЙ_НИЗ, СПОРТИВНА_ТКАНИНА,
                                {"details.what": ["ripped"]}, _ВИБІЛЕНЕ), None),
    (("casual",), ("bottom",), ({"kind": ["shorts", "bike shorts", "swim shorts"]},), None),
    (tuple(к for к in _КОСТЮМНІ if к != "festive"), ("bottom",), ({"kind": ["chinos"]},), None),
    (_З_КОМІРОМ, ("top",), ({"kind": ["t-shirt", "long-sleeve tee", "sweatshirt", "hoodie"]},), None),
    ((*_НЕ_БУДЕННІ, _ОФІС), ("top",), ({"kind": ["tank top"]},), None),
    ((*_БАЛЬНІ, "business_formal"), ("top",), ({"kind": ["polo"]},), None),
    (_БАЛЬНІ, ("top",), ({"kind": ["sweater", "fine roll-neck"]},), None),
    ((*_БАЛЬНІ, "black_tie_optional"), ("top",), ({"kind": ["shirt"]},), _БІЛА),
    (_З_ПІДЖАКОМ, ("top",), ({"collar.type": ["camp"]},), None),
    (_БАЛЬНІ, ("top",), ({"collar.type": ["button-down"]},), None),
    (_ВЕЧІРНІ, ("outer layer", "set"), ({"kind": ["suit jacket", "suit"]},), None),
    (_БАЛЬНІ, ("outer layer",), ({"kind": ["tailored jacket"]},), None),
    (("business_formal", "cocktail", "semi_formal", "business_casual", "smart_casual", "dressy_casual", "casual", _ОФІС),
     ("outer layer", "set"), (_СМОКІНГ,), None),
    (_ТЕМНИЙ_КОСТЮМ, ("outer layer", "set"), (_СВІТЛИЙ_КОСТЮМ,), None),
    (_ВЕЧІРНІ, ("scarf",), ({"kind": ["necktie"]},), {"kind": ["bow tie"]}),
    (_ВЕЧІРНІ, ("belt",), ({"kind": ["buckle belt"]},), None),
    (_З_КОМІРОМ, ("shoes",), ({"kind": ["sneakers", "plimsolls", "espadrilles"]},), None),
    ((*_НЕ_БУДЕННІ, _ОФІС), ("shoes",), ({"shoe.toes": ["open"]}, {"kind": ["slides", "flat sandals", "clogs"]}), None),
    # K-MEN-12: порядок ошатності туфель — до вечірнього коду лише гладкі, до ділового не замша й не чака.
    (_ВЕЧІРНІ, ("shoes",), ({"kind": ["monks", "chelsea boots"]}, {"details.what": ["perforation"]}), None),
    (_БАЛЬНІ, ("shoes",), ({"colours.amount": ["main"]},), {"colours.family": ["black"], "colours.amount": ["main"]}),
    (_БАЛЬНІ, ("shoes",), ({"kind": ["loafers"]},), {"material.what": ["patent leather", "velvet"]}),
    ((*_ВЕЧІРНІ, "black_tie_optional", "business_formal"), ("shoes",),
     ({"kind": ["chukka boots"]}, {"material.what": ["suede"]}), None),
)


def _ділова_норма(подія, місце, ошатність, гілка):
    """Чи норма етапу ділова: за її гілкою, а без гілки — за нагодою чи місцем, якщо щабель не буденний."""
    if гілка is not None:
        return гілка == "business"
    відомо = смуга(ошатність)
    if відомо and щаблі(відомо)[1] < НОМЕР["neat"]:
        return False
    return подія in ДІЛОВІ_НАГОДИ or місце in ДІЛОВІ_МІСЦЯ


def _діловий(сказала, код):
    if код is not None:
        return код in ДІЛОВІ_КОДИ
    подія, ошатність = (сказала.get(п, Факт()) for п in ("подія", "ошатність"))
    етапи = сказала.get("етапи", НЕВІДОМО)
    if not isinstance(етапи, (list, tuple)) or not етапи:
        return _ділова_норма(подія.значення, НЕВІДОМО, ошатність.значення, ошатність.гілка_ошатності)
    подія_дня = подія.значення if len(етапи) == 1 else НЕВІДОМО
    return any(_ділова_норма(подія_дня if е.подія == НЕВІДОМО else е.подія, е.місце, е.ошатність, е.гілка_ошатності)
               for е in етапи)


def факти_дня(ситуація, _профіль, _прогін=None):
    сказала = getattr(ситуація, "сказала", None) or {}
    код = getattr(сказала.get("письмовий_код"), "значення", None)
    код = None if код == НЕВІДОМО else код
    return {"код": код, "діловий": _діловий(сказала, код)}


def _поділ(річ, д, код):
    if код not in ПОДІЛ_ВІД:
        return None
    свій = запис(річ)
    if річ.слот == "комплект" and свій.речі:
        return МОВЧИТЬ, None  # Поділ комплекту — у його речей (`правила_речі._частинами`).
    край = свій["hem"]
    if not край.знаємо or not (свій["place"].є("dress") or свій["kind"].є("skirt")):
        return None
    if край.від(ПОДІЛ_ВІД[код]) is not False or any(просить(річ, д, "hem", с) for с in край.слова):
        return ТАК, None
    return НЕ, "hem_too_short_for_dress_code", {"dress_code": код}


def _ділове(річ, д):
    """Тонкі бретелі чи декольте на роботі — «не»; закрите — «так»; комплект із верхнім шаром і річ без запису — None."""
    свій = запис(річ)
    if річ.запис is None or any("outer layer" in ч.місця for ч in свій.речі):
        return None
    зони = відкриті_зони(річ, д, НЕ_ДІЛОВЕ)
    if свій["character"].є("restrained"):
        зони = tuple(з for з in зони if з != "decollete")
    if зони:
        return НЕ, "straps_or_low_neckline_at_work", {"zones": list(зони)}
    return ТАК, None


def _дрес_код(річ, д):
    факти = д.частини.get("дрес_код") or {}
    код = факти.get("код")
    if факти.get("діловий") and річ.слот in _КРІЙ:
        return _ділове(річ, д)
    if код is None:
        return None
    if річ.слот != "взуття":
        return _поділ(річ, д, код)
    пальці = запис(річ)["shoe.toes"]
    if код not in ЗАКРИТЕ_ВЗУТТЯ or not пальці.знаємо:
        return None
    if not пальці.є("open") or просить(річ, д, "shoe.toes", "open"):
        return ТАК, None
    return НЕ, "open_toe_against_dress_code", {"dress_code": код}


def _дрес_код_чоловіка(річ, д):
    """K-KOH-05 за чоловічим рядком коду (K-MEN-10): річ, якої в ньому певно нема, — «не»."""
    from ..умови_речі import Збіг, звірити

    факти = д.частини.get("дрес_код") or {}
    код = факти.get("код") or (_ОФІС if факти.get("діловий") else None)
    if any(код in коди and певна_вада(річ, д, місця, умови) and (виняток is None or звірити(запис(річ), виняток) is Збіг.НІ)
           for коди, місця, умови, виняток in НЕ_З_КОДУ):
        return НЕ, "outside_written_dress_code_row", {} if код == _ОФІС else {"dress_code": код}
    return None


ПРАВИЛА = (("K-KOH-05", _дрес_код), ("K-KOH-05", _дрес_код_чоловіка))
КОМУ = {_дрес_код: ЖІНКА, _дрес_код_чоловіка: ЧОЛОВІК}
