"""Схема кольорів і мета дня, які читають кілька величин (акцент схеми, кольори великих речей). Не величина: заяв не
пише."""
from dataclasses import dataclass, field


@dataclass(frozen=True)
class Схема:
    """Схема кольорів, обрана для дня (одна, не «не обирала»): код схеми й місця з роллю «акцент», де вона чекає
    кольору (K-PAL-18); порожні — акценту схема тут не чекає."""
    код: str
    місця: frozenset = frozenset()
    слоти: dict = field(default_factory=dict, compare=False)
    великі: bool = field(default=False, compare=False)
    сімʼї: tuple = field(default=(), compare=False)
    автор: str | None = field(default=None, compare=False)

    @property
    def її_вибір(self):
        return self.автор in ("her", "conversation")


@dataclass(frozen=True)
class ВхідСхеми:
    схема: Схема | None = None
    брак: str | None = None


def схема_дня(ситуація):
    """`Схема`, обрану для дня, чи None: схеми не обирали (`default_branch`), специфікації нема чи нагода траурна, де
    схему взяв код. Схема великих поверхонь (K-COL-03) не виділяє окремих місць акценту."""
    return вхід_схеми(ситуація).схема


def вхід_схеми(ситуація):
    """Одне читання обраної схеми з її автором і ролями місць."""
    from внутрішня_мова import код_або_невідомо
    from statements import автор

    план = getattr(ситуація, "план_палітри", None) or {}
    спец = план.get("спец") or {}
    слоти = спец.get("слоти") or {}
    if (план.get("дані") or {}).get("default_branch") or слоти.get("_траур"):
        return ВхідСхеми()
    факт = (getattr(ситуація, "сказала", None) or {}).get("схема")
    if not спец:
        return ВхідСхеми(брак="профіль.колір" if getattr(факт, "джерело", None) else None)
    if not слоти:
        return ВхідСхеми()
    код = код_або_невідомо("palette_scheme", спец.get("схема", слоти.get("_схема")))
    вибір = ((план.get("вибір_схеми") or {}).get("обрала") or {}).get("scheme")
    хто = автор(вибір) if вибір is not None else None
    if хто is None and код != "unknown" and getattr(факт, "значення", None) == код:
        хто = "conversation" if факт.джерело == "її_слова" else "her"
    великі = спец.get("поверхні") == "великі"
    місця = місця_акценту(спец)
    return ВхідСхеми(Схема(код, місця, слоти, великі, tuple(спец.get("сім_ї_схеми") or ()), хто))


def місця_акценту(спец):
    """Місця обраної схеми, у яких є зміст перевіряти акцент."""
    слоти = спец.get("слоти") or {}
    if спец.get("поверхні") == "великі" or слоти.get("_траур"):
        return frozenset()
    return frozenset(
        с for с, сп in слоти.items() if isinstance(сп, dict) and сп.get("роль") == "акцент")


def мета_вище(ситуація):
    """Чи серед її пріоритетів дня — довша лінія (`мета_важливо`, код taller)."""
    факт = (getattr(ситуація, "сказала", None) or {}).get("мета_важливо")
    значення = getattr(факт, "значення", None)
    return "taller" in (значення if isinstance(значення, (list, tuple, set, frozenset)) else (значення,))


def _значення(ситуація, поле):
    from ..під_день import _факт

    return getattr(_факт(ситуація, поле), "значення", None) if ситуація is not None else None


def тихий_образ(ситуація):
    """Чи вона просила тихого образу — мета «приховати» (`goal` conceal): K-CRA-01 BREAKS «deliberate minimalism»,
    K-CRA-02 — тихий образ за відповідного наміру припустимий (рішення менеджера 13.12, #5652)."""
    return _значення(ситуація, "мета") == "conceal"


def помітний_образ(ситуація):
    """Чи вона просила помітного образу — мета «експресія» (`goal` express) чи сміливий намір (K-PER-00:
    fashion_forward, statement, editorial — `реєстр_намір.сміливі_наміри`)."""
    from реєстр_намір import канон_намір, сміливі_наміри

    наміри = (getattr(ситуація, "сказала", None) or {}).get("намір")
    # наміри по ходах розмови: новий доповнює, про те саме новіше сильніше (`знання.день_правил`, «intent»)
    намір = наміри[-1].значення if isinstance(наміри, tuple) and наміри else None
    return _значення(ситуація, "мета") == "express" or (
        isinstance(намір, str) and канон_намір(намір) in сміливі_наміри())


def одяг_заняття(ситуація):
    """Чи одяг задає саме заняття — нагода найбуденнішого щабля (дім, спорт): K-CRA-01 BREAKS «strict uniform codes»
    (рішення менеджера 13.12, #5652)."""
    return _значення(ситуація, "подія") in ("home", "sport", "вдома", "спорт")
