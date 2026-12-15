"""Схема кольорів і мета дня, які читають кілька величин (акцент схеми, кольори великих речей). Не величина: заяв не
пише."""
from dataclasses import dataclass, field

from ..місце_речі import місця_акценту as _місця_речі


@dataclass(frozen=True)
class Схема:
    """Схема кольорів, обрана для дня (одна, не «не обирала»): код схеми й місця акценту, які назвала при виборі
    палітри вона чи стилістка (`accent_place`, K-PAL-18); порожні — акценту ніхто не називав або окремого нема."""
    код: str
    місця: frozenset = frozenset()
    великі: bool = field(default=False, compare=False)
    кольори: dict | None = field(default=None, compare=False)
    автор: str | None = field(default=None, compare=False)
    автор_гами: str | None = field(default=None, compare=False)

    @property
    def її_гама(self):
        return self.автор_гами in ("her", "conversation")

    @property
    def її_вибір(self):
        return self.автор in ("her", "conversation")


@dataclass(frozen=True)
class ВхідСхеми:
    схема: Схема | None = None
    брак: str | None = None


def схема_дня(ситуація):
    """Схема з вибору жінки або стилістки, без автоматичної підстановки."""
    return вхід_схеми(ситуація).схема


def вхід_схеми(ситуація):
    """Вибір схеми, його автор і місце акценту мають різні джерела."""
    from внутрішня_мова import код_або_невідомо
    from statements import автор
    from ..кольори_схеми import ВЕЛИКІ_СХЕМИ

    план = getattr(ситуація, "план_палітри", None) or {}
    схема = (план.get("дані") or {}).get("scheme")
    факт = (getattr(ситуація, "сказала", None) or {}).get("схема")
    if not схема:
        return ВхідСхеми(брак="палітра.схема" if getattr(факт, "джерело", None) else None)
    код = код_або_невідомо("palette_scheme", схема)
    автори = (план.get("вибір_схеми") or {}).get("обрала") or {}
    вибір = автори.get("scheme")
    хто = автор(вибір) if вибір is not None else None
    if хто is None and код != "unknown" and getattr(факт, "значення", None) == код:
        хто = "conversation" if факт.джерело == "її_слова" else "her"
    return ВхідСхеми(Схема(код, місця_акценту(план), схема in ВЕЛИКІ_СХЕМИ, план.get("кольори"), хто,
                          автор(автори.get("saturation"))))


def місця_акценту(план):
    """K-PAL-18 має вхід лише за явно обраним місцем акценту."""
    return frozenset(_місця_речі(план.get("місце_акценту")))


def мета_вище(ситуація):
    """Чи серед її пріоритетів дня — довша лінія (`мета_важливо`, код taller)."""
    факт = (getattr(ситуація, "сказала", None) or {}).get("мета_важливо")
    значення = getattr(факт, "значення", None)
    return "taller" in (значення if isinstance(значення, (list, tuple, set, frozenset)) else (значення,))


def одяг_заняття(ситуація):
    """Чи одяг задає саме заняття: кожна відома смуга нагоди — дня чи кожного етапу, ті самі, що в пулі й ошатності
    (`під_день.смуга_нагоди`, `нагоди_етапів`), — лежить у найнижчому щаблі драбини (`формальність.ДРАБИНА`, «home»:
    «nobody outside her household sees her, or the activity sets its own»). K-CRA-01 BREAKS «strict uniform codes»
    (рішення менеджера 13.12, #5652). Смуги нема — не заняття: щабель — число розмови, з назви події код його не
    виводить (рішення менеджера 10.12)."""
    from формальність import ДРАБИНА

    from ..під_день import нагоди_етапів, смуга_нагоди

    if ситуація is None:
        return False
    смуги = [с for _, с in нагоди_етапів(ситуація)] or [с for с in (смуга_нагоди(ситуація),) if с is not None]
    верх = ДРАБИНА[0]["смуга"][1]
    return bool(смуги) and all(с[1] <= верх for с in смуги)
