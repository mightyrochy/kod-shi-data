"""Її задум і бажана увага (тема 4, XII.4 K-PER-00, ПРОДУКТ, п. 9 і 17).

Сміливий намір може пояснити помітний образ. Пряма відповідь про увагу
уточнює саме цю вісь. Зони її постаті залишаються завданням крою.
"""
from dataclasses import dataclass

# Словник внутрішньої мови. Немає наміру за замовчуванням.
НАМІРИ = ("conventional", "fashion_forward", "editorial", "statement", "comfort_first", "context_optimal")
_ПОМІТНІ = frozenset(("fashion_forward", "editorial", "statement"))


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

    @property
    def тихо(self):
        return self.увага == "quiet"

    @property
    def помітно(self):
        return self.увага == "noticeable"

    def для_стилістки(self):
        """Відсутність відповіді не перетворюється на прохання про звичний образ."""
        return {"attention": self.увага} if self.увага else {}


def прочитати(ситуація):
    сказала = getattr(ситуація, "сказала", None) or {}
    мета = getattr(сказала.get("мета"), "значення", None)
    історія = сказала.get("намір")
    останнє = історія[-1] if isinstance(історія, tuple) and історія else None
    намір = код(getattr(останнє, "значення", None))
    if мета == "conceal":
        return Задум(намір, "quiet")
    if мета == "express" or намір in _ПОМІТНІ:
        return Задум(намір, "noticeable")
    return Задум(намір, None)
