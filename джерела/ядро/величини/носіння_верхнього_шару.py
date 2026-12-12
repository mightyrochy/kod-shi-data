"""Будова верхнього шару задає доступні способи носіння (тема 11, K-OUT-35 і K-OUT-40).

Розстібнутий двобортний шар без пояса можливий за відомої погоди поза морозом (Д4).
Певний запис про знімний капюшон дає варіант із ним і без нього (Д5).
"""
from сценарій import МЕЖІ_СМУГ, МОРОЗНІ_СМУГИ

from ..правила_речі.основа import код

_ВІДКРИТІ_ПОЛИ = "double_breasted_outer_can_be_worn_open"
_КАПЮШОН = "detachable_hood_configuration_axis"
ПРАВИЛА = {_ВІДКРИТІ_ПОЛИ: "K-OUT-35", _КАПЮШОН: "K-OUT-40"}
ЧИСЛА = frozenset(ПРАВИЛА)
СЛОВА = {
    _ВІДКРИТІ_ПОЛИ: ("belt", {
        "none": "цей двобортний верхній шар можна носити розстібнутим",
        "detachable": "цей двобортний верхній шар можна носити розстібнутим, якщо зняти пояс",
    }),
    _КАПЮШОН: "капюшон можна залишити або зняти",
}


def _пояс(річ):
    деталі = код(річ, "extras")
    if деталі == "none":
        return "none"
    if not деталі or not isinstance(деталі, (tuple, list)):
        return None
    if not all(isinstance(д, dict) and isinstance(д.get("what"), str) and д["what"] != "невідомо" for д in деталі):
        return None
    пояси = [д for д in деталі if д["what"] == "belt"]
    if not пояси:
        return "none"
    return "detachable" if all(д.get("detachable") == "yes" for д in пояси) else None


def причини(речі, д, поза_каталогом=0, вдягнено=None):
    return (), frozenset()


def числа(речі, д, поза_каталогом=0, вдягнено=None):
    """Факти конфігурації для стилістки й картки поза порівнянням ремонтів."""
    for річ in речі:
        if річ.слот != "верхній_шар":
            continue
        if код(річ, "hood") == "detachable":
            yield _КАПЮШОН, {}, (річ.ід,)
        if (д.погода in МЕЖІ_СМУГ and д.погода not in МОРОЗНІ_СМУГИ
                and код(річ, "front_closure") == "double_breasted" and (пояс := _пояс(річ))):
            yield _ВІДКРИТІ_ПОЛИ, {"belt": пояс}, (річ.ід,)
