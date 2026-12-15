"""Одна геометрія одягнених шарів для пропорції, халяви, покриття та світлоти.

Кожна межа належить частині, адреса — усьому предмету. Видимий проміжок між
краями не свідчить про голу шкіру. Тема 4 §VIII, тема 10 §II та K-HOS-02.
"""
from dataclasses import dataclass
from functools import cached_property

from slots import КЛЮЧІ

from .запис import ШКАЛИ, межі_шкали
from .поняття import НЕВІДОМО
from .правила_речі.основа import кандидати


_ТІЛО = ШКАЛИ["тіло"]


@dataclass(frozen=True)
class Краї:
    низ: tuple
    пари: tuple
    подоли: tuple
    взуття: tuple
    верхні: tuple
    колготи: tuple
    приховане: bool
    вид_непевний: bool
    поза_каталогом: bool

    @cached_property
    def стик(self):
        return self._зіставити(self.подоли)

    @cached_property
    def з_полами(self):
        return self._зіставити(self.подоли + self.верхні) if self.верхні else self.стик

    def покриття(self, *, з_верхом, лише_видиме=False):
        """Геометрія країв не розкриває, що надягнуто на ногу під ними."""
        відповідь = self.з_полами if з_верхом else self.стик
        if відповідь[0] is False and (лише_видиме or self.приховане):
            return None, ()
        return відповідь

    def _зіставити(self, подоли):
        """Краї напевно зустрілись, напевно розійшлись або інтервали не дають відповіді."""
        if not self.взуття or any(межі is None for _, межі in self.взуття):
            return None, ()
        певні = [межі[0] for _, межі in подоли if межі is not None and межі[0] is not None]
        низький_край = max(межі[1] for _, межі in self.взуття)
        if певні and max(певні) >= низький_край:
            return True, ()
        if not подоли or any(межі is None for _, межі in подоли):
            return None, ()
        поділ = max(межі[1] for _, межі in подоли)
        край = min(межі[0] for _, межі in self.взуття)
        if поділ >= край:
            return None, ()
        іди = tuple(dict.fromkeys(ід for ід, _ in (*подоли, *self.взуття)))
        return False, (іди, _ТІЛО[поділ], _ТІЛО[край])

    def відкритий_край(self, рівень):
        """Верх взуття точно нижче за кожен можливий поділ, включно із застебнутими полами."""
        return not self.поза_каталогом and all(
            межі is not None and межі[1] < рівень for _, межі in self.подоли + self.верхні)


def прочитати(речі, вдягнено, поза_каталогом, шари=None):
    if шари is None:
        from .величини.тепло import шари_складу

        шари = шари_складу(речі, вдягнено)
    приховане = bool(поза_каталогом)
    вид_непевний = False
    низ, пари, верхні, колготи = [], [], [], []
    for шар in шари:
        місце = шар.річ.слот
        if місце in ("комплект", НЕВІДОМО):
            приховане = True
        if місце == НЕВІДОМО:
            вид_непевний = True
        if місце in ("інше", КЛЮЧІ["tights"], КЛЮЧІ["socks"]):
            види = set(кандидати(шар.річ, "kind"))
            if види == {"tights"}:
                колготи.append(шар)
                continue
            вид_непевний |= not види or "tights" in види
            # Висота шкарпеток невідома. Вони можуть закривати частину ноги.
            приховане |= not види or bool(види & {"socks", "tights"})
        elif місце == "взуття":
            пари.append(шар)
        elif місце in ("низ", "сукня", "комплект"):
            низ.append(шар)
        elif місце == "верхній_шар" and шар.поли not in ("open", "unbuttoned"):
            межі = шар.поділ
            if межі is not None and шар.поли is None:
                межі = (None, межі[1])
            верхні.append((шар.ід, межі))
    подоли = tuple((ш.ід, ш.поділ) for ш in низ)
    взуття = tuple((ш.ід, межі_шкали("тіло", кандидати(ш.річ, "shoe_height"))) for ш in пари)
    return Краї(tuple(низ), tuple(пари), подоли, взуття, tuple(верхні), tuple(колготи),
                приховане, вид_непевний, bool(поза_каталогом))
