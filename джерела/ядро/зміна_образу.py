"""Модельний вибір однієї речі для образу, який уже на екрані."""
from dataclasses import replace

from . import запит, знання, розбір
from .поняття import Збій
from .пул import СЛОТИ


def її_річ(річ):
    """Річ, яку вона принесла або вибрала сама."""
    return any(річ.get(поле) for поле in ("її", "власна", "закріплена", "за_бажанням"))


def кандидати(пул, каталог, образ, слот, відхилені):
    """Виключає зі слота свої, зайняті, відхилені речі та двійників."""
    виключені = {р["ід"] for р in образ.речі}.union(відхилені)
    записи = {str(р.get("id")): р for р in каталог}
    ознаки = ("group_id", "фото_ключ")
    двійники = {поле: {записи.get(ід, {}).get(поле) for ід in виключені} for поле in ознаки}
    рядки = []
    for р in пул.речі:
        if пул.записи[р["н"]].слот != слот or р["ід"] in виключені:
            continue
        запис = записи.get(р["ід"], {})
        if її_річ(запис) or any(запис.get(поле) and запис[поле] in двійники[поле] for поле in ознаки):
            continue
        рядки.append(р)
    return tuple(рядки)


def _запит(вид, тіло, образ, сід, ситуація, модель, спроба, збій, номери=()):
    """Збирає модельний виклик з тією самою мірою вікна, що й решта запитів Ч4."""
    if збій:
        тіло["retry"] = {"field": збій.поле, "reason": збій.що}
    виклик = запит._запит_мови(вид, тіло, ситуація, модель, спроба)
    if isinstance(виклик, Збій):
        return виклик
    return replace(виклик, рука=образ.рука, сід=сід, номери=номери)


def вибір(образ, пул, рядки, ситуація, профіль, модель, стара, слот, слова, зламані, спроба, збій):
    """Дає стилістці той самий день, незмінний склад і кандидати з пулу."""
    за_номером = {р["н"]: р for р in пул.речі}
    склад = [р["н"] for р in образ.речі]
    номери = tuple(р["н"] for р in рядки)
    сирі = {н: запит._рядок(н, пул.записи[н], за_номером[н]) for н in (*склад, *номери)}
    колонки = запит._колонки_запису(запит._КОЛОНКИ, [пул.записи[н] for н in сирі], False)

    def рядок(н):
        return [сирі[н][к] for к in колонки]

    тіло = {
        "task": {
            "role": "Choose one catalogue replacement for the indicated item in the outfit you styled.",
            "rules": ["Keep every other item in the outfit. Consider her request, the day and how the pieces work together.",
                      "Return a JSON object with the exact number (n) of one candidate, or null if none suits her."],
        },
        "case": запит._випадок(ситуація),
        "day": запит._день(ситуація),
        "person": запит._людина(ситуація, профіль, "складання", знання.прогін_поломок(зламані)),
        "replacement": {"old": стара, "kind": СЛОТИ[слот], "wish": слова or None},
        "outfit": {"cols": колонки, "rows": [рядок(н) for н in склад]},
        "candidates": {"cols": колонки},
        "answer_schema": розбір.схема("заміна"),
    }

    def за_розміром(кількість):
        тіло["candidates"]["rows"] = [рядок(н) for н in номери[:кількість]]
        return _запит("заміна", тіло, образ, пул.сід, ситуація, модель, спроба, збій, номери[:кількість])

    виклик = за_розміром(len(номери))
    if not isinstance(виклик, Збій) or виклик.вид not in ("вікно_моделі", "межа_транспорту"):
        return виклик
    виклик = за_розміром(1)
    if isinstance(виклик, Збій):
        return виклик
    ліва, права = 1, len(номери) - 1
    while ліва < права:
        середина = (ліва + права + 1) // 2
        проба = за_розміром(середина)
        if isinstance(проба, Збій):
            права = середина - 1
        else:
            ліва, виклик = середина, проба
    return replace(виклик, знято=len(номери) - ліва)


def вигадана(образ, сід, ситуація, профіль, модель, стара, слот, слова, спроба, збій):
    """Просить руку 3 або 4 описати одну нову річ у складі, який вона вже запропонувала."""
    тіло = {
        "task": {
            "role": "Describe one new item to replace the indicated piece in the outfit you styled.",
            "rules": ["Keep every other item and follow her request and the kind of item in replacement.",
                      "Return is_outfit: yes and exactly one new worn item. It must not be her own.",
                      "If no replacement suits her, return is_outfit: no and an empty items list."],
        },
        "case": {**запит._випадок(ситуація), "day": запит._день(ситуація)},
        "person": запит._особа(ситуація, профіль) if образ.рука == 3 else None,
        "outfit": [dict(р) for р in образ.речі],
        "replacement": {"old": стара, "kind": СЛОТИ[слот], "wish": слова or None},
        "answer_schema": розбір.схема("перелік"),
    }
    return _запит("вигадана_заміна", тіло, образ, сід, ситуація, модель, спроба, збій)
