"""Запит до моделі про чоловіка — той самий, що про жінку, іншим займенником (#7493, крок 2).

Джерело одне: текст запиту, яким його складає ядро. Для жінки його ніхто не торкається; для чоловіка `запит` проходить готове
тіло на виході з ядра (`ядро/протокол.py`), а `відповідь` повертає кодам ту назву, яку знає ядро. Другої копії запитів нема.

- Прозу міняємо лише там, де стоять указівки (`ВКАЗІВКИ`): її чи його слова, розповідь дня, назви й записи речей кажуть і про
  інших людей («his wife … she»), тож у них не міняється нічого.
- Код (`her_things`, `she_means`) міняємо всюди, де він стоїть, і так само назад.
- «her» — це «his» перед іменником і «him» решту разів. Слово після нього вирішує це саме (`_НЕ_ІМЕННИК`); де воно буває і
  тим, і тим, стоїть вислів (`_ВИСЛОВИ`). Нове двозначне місце показує `ядро/тести/тест_слова_про_нього.py`.
- Українські вказівки (картка образу) — ті самі займенники; де «її» каже про річ, пораду чи стилістку, вислів стоїть у
  `_УКР_ВИСЛОВИ`.
- Готові речення ядра до людини («Ти просила золоті прикраси…») `до_нього` каже чоловічим родом — і в картці, і у факті, з
  якого пише модель.
"""
import functools
import json
import re

ВКАЗІВКИ = frozenset({
    "task", "now", "tools", "style_rules", "statement_codes", "reason_codes", "ready_reasons", "item_keys", "pool_keys",
    "knowledge_legend", "answer_schema", "selection_policy", "poles", "poles_unavailable", "kind_notes", "formality_ladder",
    "still_unknown", "typed_into", "notes", "format_error"})
# Ключ, що лише всередині названого — вказівка: деінде ним стоять слова моделі чи людини.
_ВКАЗІВКИ_В = {"needed": frozenset({"why"}), "retry": frozenset({"reason", "instruction", "rejected"})}
# Сталий вислів ядра в записі речі: далі йдуть слова самої людини.
_У_ЗАПИСІ = ("she corrects the photo", "he corrects the photo")
ВІН = {
    "en": " This client is a man: every Ukrainian word that agrees with him is masculine («ти хотів», «готовий»); you, the "
          "stylist, are a woman and say of yourself «я обрала».",
    "uk": " Він чоловік: усе, що узгоджене з ним, — у чоловічому роді («ти хотів», «готовий»); про себе кажеш у жіночому "
          "(«я обрала»)."}
_УКРАЇНСЬКОЮ = frozenset({"розмова", "опис", "текст_картки"})

_НЕ_ІМЕННИК = frozenset(
    "a about after again an and are around as at based because before between but by can cannot could depends did directly do does during for from had "
    "has have how if in into is it makes may might must near nor now of on or over shall should since so than that the there these "
    "they this those through to today under until was were what when where whether which while who why will with without would you your "
    "yourself".split())
_ВИСЛОВИ = (
    "serves her better", "serve her better", "suits her best", "best for her first", "let her step", "keep her warm",
    "give her warmth", "answers her right after", "made for her last", "suits her fills")
_УКР_ВИСЛОВИ = {
    **{в: в for в in ("в ній таке", "з чого вона", "скажи її", "з неї починай", "з її forms", "advice її не повторюй",
                      "її власний текст про цей образ", "вона його складала")},
    "що вона її": "що вона його"}
_УКР = {"її": "його", "їй": "йому", "вона": "він", "неї": "нього", "нею": "ним", "ній": "ньому", "жінка": "чоловік",
        "жінки": "чоловіка", "жінці": "чоловікові", "жінку": "чоловіка", "жінкою": "чоловіком"}
_АНГ = {"she": "he", "hers": "his", "herself": "himself", "woman": "man", "women": "men"}

_КОД = re.compile(r"(?<![A-Za-z0-9_])(?=[a-z0-9_]*_)[a-z0-9_]+(?![A-Za-z0-9_])")
_ЧАСТИНИ = {"her": "his", "she": "he", "woman": "man", "women": "men"}
_ЧАСТИНИ_НАЗАД = {в: з for з, в in _ЧАСТИНИ.items()}
_ЦІЛЕ = {"her": "him", "hers": "his"}
_ЦІЛЕ_НАЗАД = re.compile(r'"(him|his)"')
_ВИСЛІВ = re.compile(r"(?<![A-Za-z])(%s)(?![A-Za-z])" % "|".join(map(re.escape, _ВИСЛОВИ)))
_ЗАЙМЕННИК = re.compile(r"(?<![A-Za-z_])([Ss]he|[Hh]ers|[Hh]erself|[Ww]om[ae]n|[Hh]er)(?![A-Za-z_])(?=( +)?([A-Za-z-]+)?)")
_УКР_МИНУЛЕ = re.compile(
    r"(?<![А-Яа-яІіЇїЄєҐґ’])([Вв]она|[Тт]и)((?: (?:не|її|його|їх|вже|ще|й|сама))*) ([а-яіїєґ’]+)ла(с[ья])?(?![а-яіїєґ’])( сама)?")
# «її-ф1» — номер її речі, а не займенник
_УКР_СЛОВО = re.compile(r"(?<![А-Яа-яІіЇїЄєҐґ’_])(%s)(?![а-яіїєґ’_-])" % "|".join(_УКР), re.IGNORECASE)
_УКР_ВИСЛІВ = re.compile("(%s)" % "|".join(map(re.escape, _УКР_ВИСЛОВИ)))


def _регістр(зразок, слово):
    return слово[0].upper() + слово[1:] if зразок[0].isupper() else слово


def _займенник(м):
    слово, пробіл, далі = м[1], м[2], м[3]
    мале = слово.lower()
    if мале in _АНГ:
        return _регістр(слово, _АНГ[мале])
    return _регістр(слово, "his" if пробіл and далі and далі.lower() not in _НЕ_ІМЕННИК else "him")


def _він_зробив(основа, ся):
    """Основа жіночого минулого часу → чоловічий рід: хоті|ла → хотів, вдяг|ла → вдяг, йш|ла → йшов."""
    if основа[-1] in "аеиіоуяюєї":
        слово = основа + "в"
    elif основа[-1] == "ш":
        слово = {"піш": "пішов"}.get(основа, основа + "ов")
    else:
        слово = {"мог": "міг", "змог": "зміг", "допомог": "допоміг", "нес": "ніс"}.get(основа, основа)
    return слово + ("ся" if ся else "")


def _минуле(м):
    хто, між, основа, ся, сама = м.groups()
    if хто.lower() == "вона":
        хто = _регістр(хто, "він")
    між = "".join(" " + {"сама": "сам"}.get(с, с) for с in між.split())
    return f"{хто}{між} {_він_зробив(основа, ся)}{' сам' if сама else ''}"


def _минуле_у_вказівці(м):
    # «ти» вказівки — сама стилістка («ти не додала», «ти її почула»); до людини — лише «ти хотіла…» зразка
    return _минуле(м) if м[1].lower() == "вона" or м[3] == "хоті" else м[0]


def _українське(шматок):
    шматок = _УКР_МИНУЛЕ.sub(_минуле_у_вказівці, шматок)
    return _УКР_СЛОВО.sub(lambda м: _регістр(м[1], _УКР[м[1].lower()]), шматок)


def код(слово, частини=_ЧАСТИНИ):
    return "_".join(частини.get(ч, ч) for ч in слово.split("_"))


@functools.lru_cache(maxsize=4096)
def коди(текст):
    """Лише коди: слова людини й записи речей лишаються, якими є."""
    if текст in _ЦІЛЕ:
        return _ЦІЛЕ[текст]
    return _КОД.sub(lambda м: код(м[0]), текст.replace(*_У_ЗАПИСІ))


@functools.lru_cache(maxsize=4096)
def вказівка(текст):
    """Указівка про неї → та сама про нього."""
    if текст in _ЦІЛЕ:
        return _ЦІЛЕ[текст]
    текст = _ВИСЛІВ.sub(lambda м: м[0].replace("her", "him"), коди(текст))
    текст = _ЗАЙМЕННИК.sub(_займенник, текст)
    частини = _УКР_ВИСЛІВ.split(текст)
    return "".join(_УКР_ВИСЛОВИ[ч] if н % 2 else _українське(ч) for н, ч in enumerate(частини))


def до_нього(значення):
    """Речення ядра до людини — у чоловічому роді: «Ти просила перли» → «Ти просив перли»."""
    if isinstance(значення, str):
        return _УКР_МИНУЛЕ.sub(lambda м: _минуле(м) if м[1].lower() == "ти" else м[0], значення)
    if isinstance(значення, (list, tuple)):
        return [до_нього(в) for в in значення]
    if isinstance(значення, dict):
        return {к: до_нього(в) for к, в in значення.items()}
    return значення


def тіло(значення, указівка=False, у=None):
    """Тіло запиту про нього. `у` — ключ, під яким стоїть значення. Рядок таблиці (`cols` + рядки) дістає назву колонки."""
    if isinstance(значення, str):
        return вказівка(значення) if указівка else до_нього(коди(значення)) if у == "label" else коди(значення)
    if isinstance(значення, list):
        return [тіло(в, указівка, у) for в in значення]
    if not isinstance(значення, dict):
        return значення
    колонки = значення.get("cols")
    if isinstance(колонки, list):
        return {коди(к): _рядки(в, колонки, указівка) if к in ("rows", "groups") else тіло(в, указівка)
                for к, в in значення.items()}
    тут = _ВКАЗІВКИ_В.get(у, ())
    return {коди(к): тіло(в, указівка or к in ВКАЗІВКИ or к in тут, к) for к, в in значення.items()}


def _рядки(значення, колонки, указівка):
    if isinstance(значення, dict):
        return {коди(к): _рядки(в, колонки, указівка) for к, в in значення.items()}
    return [[тіло(в, указівка or н < len(колонки) and колонки[н] in ВКАЗІВКИ) for н, в in enumerate(рядок)]
            if isinstance(рядок, list) else тіло(рядок, указівка) for рядок in значення]


def запит(вид, модель):
    """Поле `модель` готового запиту → те саме про чоловіка. Запис речі має власне чоловіче завдання: його зміст — блоки, а не
    рядок, і вони лишаються, якими є."""
    повідомлення = [_повідомлення(вид, п) for п in модель.get("messages", ())]
    if any(п is None for п in повідомлення):
        return None
    формат = модель.get("response_format")
    return {**модель, "messages": повідомлення, **({"response_format": тіло(формат, True)} if формат else {})}


def _повідомлення(вид, повідомлення):
    зміст = повідомлення.get("content")
    if not isinstance(зміст, str):
        return None
    д = тіло(json.loads(зміст))
    задача = д.get("task")
    if вид in _УКРАЇНСЬКОЮ and isinstance(задача, dict) and isinstance(задача.get("role"), str):
        мова = "uk" if re.search("[а-яіїєґ]", задача["role"]) else "en"
        д["task"] = {**задача, "role": задача["role"] + ВІН[мова]}
    просторо = re.match(r'\{"[^"]*": ', зміст)
    return {**повідомлення, "content": json.dumps(д, ensure_ascii=False, separators=None if просторо else (",", ":"))}


def відповідь(текст):
    """Відповідь моделі на запит про нього: коди — знову ті, які знає ядро; слів не торкаємось."""
    if not isinstance(текст, str):
        return текст
    текст = _ЦІЛЕ_НАЗАД.sub(lambda м: '"her"' if м[1] == "him" else '"hers"', текст)
    return _КОД.sub(lambda м: код(м[0], _ЧАСТИНИ_НАЗАД), текст)
