"""Її задум і бажана увага (тема 4, XII.4 K-PER-00, ПРОДУКТ, п. 9 і 17).

Сміливий намір може пояснити помітний образ. Пряма відповідь про увагу
уточнює саме цю вісь. Зони її постаті залишаються завданням крою.
"""
from dataclasses import dataclass

from .мета_дня import мета_дня

# Словник внутрішньої мови. Немає наміру за замовчуванням.
НАМІРИ = ("conventional", "fashion_forward", "editorial", "statement", "comfort_first", "context_optimal")
_ПОМІТНІ = frozenset(("fashion_forward", "editorial", "statement"))
# Вісь «увага» (K-PER-00): помітні наміри проти стриманих (`conventional` — основа, `comfort_first` і `context_optimal`
# додають до неї своє: стелю каблука, вужчий допуск смуги). Суперечать лише ці дві групи; в одній групі наміри діють разом.
_СТРИМАНІ = frozenset(НАМІРИ) - _ПОМІТНІ


_КОДИ = {к: к for к in НАМІРИ}
_КОДИ.update({"fashion-forward": "fashion_forward", "comfort-first": "comfort_first",
              "context-optimal": "context_optimal"})


def код(значення):
    """Лише коди договору та їхній попередній запис із дефісом."""
    return _КОДИ.get(значення) if isinstance(значення, str) else None


@dataclass(frozen=True)
class Задум:
    намір: str | None
    увага: str | None
    наміри: tuple = ()

    @property
    def тихо(self):
        return self.увага == "quiet"

    @property
    def помітно(self):
        return self.увага == "noticeable"

    def для_стилістки(self):
        """Відсутність відповіді не перетворюється на прохання про звичний образ."""
        return {"attention": self.увага} if self.увага else {}


def чинні(історія):
    """Коди чинних намірів (`чинні_факти`)."""
    return tuple(код(ф.значення) for ф in чинні_факти(історія))


def чинні_факти(історія):
    """Наміри по ходах («новий доповнює, про те саме новіше сильніше») → чинні факти з відомим кодом у порядку слів; новий
    намір іншої групи осі «увага» знімає наміри першої, наміри однієї групи лишаються разом. Один перелік для складання
    й рядків картки дня."""
    результат = []
    for факт in _кортеж(історія):
        к = код(getattr(факт, "значення", None))
        if к is None:
            continue
        результат = [(х, ф) for х, ф in результат if (х in _ПОМІТНІ) == (к in _ПОМІТНІ) and х != к]
        результат.append((к, факт))
    return tuple(ф for _, ф in результат)


def _кортеж(історія):
    return історія if isinstance(історія, tuple) else ()


def _головний(наміри):
    """Намір, яким судять знання з одним `intent`: останній, що додає своє до `conventional`; інакше він сам."""
    for к in reversed(наміри):
        if к != "conventional":
            return к
    return наміри[-1] if наміри else None


def прочитати(ситуація):
    сказала = getattr(ситуація, "сказала", None) or {}
    мета = мета_дня(ситуація).мета
    наміри = чинні(сказала.get("намір"))
    намір = _головний(наміри)
    if мета == "conceal":
        return Задум(намір, "quiet", наміри)
    if мета == "express" or any(к in _ПОМІТНІ for к in наміри):
        return Задум(намір, "noticeable", наміри)
    return Задум(намір, None, наміри)
