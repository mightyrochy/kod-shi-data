"""Слово стилістки про те, чим скінчилась дія, коли це відомо лише по ній (#7796).

Перша відповідь ходу написана до дії. Коли дія вийшла так, як просили, її слова й лишаються. Заміна речі в образі, дія,
що не вдалась, і колір, який змінив більше, ніж просили, мають наслідок, якого модель тоді не знала: код дає його
фактами (`факти`), а каже про нього вона — цим коротким запитом. Текст не прийшов чи не пройшов межі — показ лишає
своє стале речення."""
from межа_текстів import Межа

from . import договір_розмови, запит, ситуація
from .поняття import Збій

# Стільки останніх реплік несуть її намір і тон.
РЕПЛІК = 6
_НЕ_ВИЙШЛО = "the change broke off; it can be asked for again"
_ПОГОДА = {"heat": "too hot for the weather that day", "cold": "too cold for the weather that day"}


def _назви(значення):
    return [в for в in (значення if isinstance(значення, (list, tuple)) else (значення,)) if isinstance(в, str) and в]


def _чому_нема(п):
    """Чому заміни нема — словами, з яких модель скаже й що можна зробити натомість."""
    бракує = п.get("бракує") or ()
    if п.get("потрібне") == "shirt" and п.get("через"):
        return f"the {п['через']} needs this shirt; take off the {п['через']} first"
    if "shirt" in бракує:
        if п.get("шукали"):
            return "a tie or bow tie needs a shirt; the search found no suitable pair for this look"
        return "a tie or bow tie needs a shirt; keep the current top unless the wearer asks to replace it"
    if "colour" in бракує:
        return "no other colour of it fits this look"
    if п.get("погода"):
        return f"what was asked for is {_ПОГОДА.get(п['погода'], _ПОГОДА['cold'])}"
    if п.get("такої"):
        return "nothing exactly as asked fits this look"
    if бракує:
        return f"no {' or '.join(бракує)} to go with it"
    return "nothing else in the shops fits this look"


def _зміна(п):
    """Одна подія заміни (`показ/картки.js`, підсумок картки) → факти."""
    вид, стара, нова, своя = п.get("вид"), _назви(п.get("стара")), _назви(п.get("нова")), _назви(п.get("своя"))
    if вид in ("замінено", "поставлено", "прибрано"):
        return {"done": True, **({"put_in": нова} if нова else {}), **({"taken_out": стара} if стара else {})}
    if вид == "повернуто":
        return {"done": True, "undone": "the look is as it was before the last change",
                **({"back_in": нова} if нова else {}), **({"taken_out": стара} if стара else {})}
    лишилась = {} if п.get("до_решти") or своя or not стара else {"stays": стара}
    річ = {"own_item" if not п.get("показана") else "item_shown_in_chat": своя} if своя else {}
    чому = {"неповний": "the look is incomplete without it; it can only be swapped for another",
            "нема": _чому_нема(п),
            "не_на_погоду": _ПОГОДА.get(п.get("погода"), _ПОГОДА["cold"]),
            "не_стає": f"no {п['бракує'][0]} to go with it" if п.get("бракує")
                       else "it does not go beside the rest of the look; ask what it should replace"}.get(вид, _НЕ_ВИЙШЛО)
    return {"done": False, "why": чому, **річ, **лишилась,
            **({"similar_found": "they can be shown on request"} if п.get("схожі") else {})}


def _звірене(п):
    """Чого з прохань заміни нова річ не виконує (`not_as_asked`) чи крамниця про це не пише (`not_known`) — без речення
    картки (`сказане_на_картці.про_зміну`): модель каже це своїми словами."""
    return [{к: в for к, в in р.items() if к != "речення"} for р in п.get("звірено") or ()]


def факти(наслідок):
    """Наслідок дії з показу → `result` запиту. Заміна несе `підсумок` картки, решта — готові коди.
    Факти не кажуть, хто людина: для жінки й чоловіка вони ті самі."""
    підсумок = наслідок.get("підсумок")
    if not isinstance(підсумок, dict):
        return {к: в for к, в in наслідок.items() if в not in (None, "", [], {})}
    решта = [_зміна(р) for р in підсумок.get("решта") or ()]
    звірено = _звірене(підсумок)
    return {**({"look": наслідок["look"]} if наслідок.get("look") else {}), **_зміна(підсумок),
            **({"checked": звірено} if звірено else {}), **({"also_asked": решта} if решта else {})}


def хід(вхід):
    """`репліки` розмови, `наслідок` дії, `модель` → (збій, текст) генератором протоколу."""
    наслідок, репліки = вхід.get("наслідок"), вхід.get("репліки")
    if not isinstance(наслідок, dict) or not isinstance(репліки, list) or not репліки:
        return Збій("схема", "слово", "наслідок", "Бракує наслідку чи розмови."), None
    з_факту = факти(наслідок)
    текст, _, збій = yield from ситуація.слово_їй(
        lambda спроба, повтор: запит.запит_слова(репліки[-РЕПЛІК:], з_факту, ситуація.порожня(None), модель=вхід.get("модель"),
                                                 спроба=спроба, повтор=повтор),
        Межа(), договір_розмови.слова_її(репліки), "слово")
    return збій, текст
